"""
Vistas del módulo SaaS (M10-T5).

Expone:
  - PlanViewSet:        Catálogo de planes (lectura pública, escritura solo superusuarios Omni).
  - SuscripcionViewSet: Suscripciones de empresa, con acciones cancelar/suspender.
"""

import datetime

from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.core.permissions import tiene_permiso_admin_empresa
from apps.core.viewsets import BaseModelViewSet, get_empresas_visible

from .models import Plan, Suscripcion, suscripcion_activa
from .serializers import PlanSerializer, SignupSerializer, SuscripcionSerializer

User = get_user_model()

# Duración del trial de auto-registro.
TRIAL_DIAS = 30


def _exigir_superusuario_omni(user, accion: str = "gestionar suscripciones") -> None:
    """
    Gate de escritura del negocio SaaS. Política (Plan C — C2):
      - Crear, modificar (PATCH/PUT) o eliminar suscripciones: SOLO el proveedor
        (es_superusuario_omni). Esto evita que un tenant se auto-asigne un plan o
        REACTIVE (PATCH estado=ACTIVA) una suscripción que el proveedor suspendió.
      - Cancelar / suspender la PROPIA suscripción: permitido al tenant
        (self-service), acotado por get_queryset a sus empresas visibles.
      - Leer: abierto y acotado por tenant (R-CODE-1).
    """
    if not getattr(user, "es_superusuario_omni", False):
        raise PermissionDenied(f"Solo superusuarios Omni pueden {accion}.")


class PlanViewSet(BaseModelViewSet):
    """
    Catálogo de planes SaaS.

    GET  /saas/planes/        — listar planes activos
    GET  /saas/planes/{pk}/   — detalle de un plan
    POST/PATCH/DELETE          — solo superusuarios Omni

    Solo se muestran planes activos por defecto.
    """

    rbac_exempt = True
    queryset = Plan.objects.filter(activo=True)
    serializer_class = PlanSerializer
    search_fields = ["nombre", "nivel"]
    ordering_fields = ["precio_mensual", "nivel", "nombre"]
    ordering = ["precio_mensual"]

    def get_queryset(self):
        # Planes son globales (no por empresa); mostrar todos los activos
        incluir_inactivos = self.request.query_params.get("incluir_inactivos", "false")
        if incluir_inactivos.lower() in ("true", "1", "yes"):
            return Plan.objects.all()
        return Plan.objects.filter(activo=True)

    def perform_create(self, serializer):
        if not getattr(self.request.user, "es_superusuario_omni", False):
            from rest_framework.exceptions import PermissionDenied

            raise PermissionDenied("Solo superusuarios Omni pueden crear planes.")
        serializer.save()

    def perform_update(self, serializer):
        if not getattr(self.request.user, "es_superusuario_omni", False):
            from rest_framework.exceptions import PermissionDenied

            raise PermissionDenied("Solo superusuarios Omni pueden modificar planes.")
        serializer.save()

    def perform_destroy(self, instance):
        if not getattr(self.request.user, "es_superusuario_omni", False):
            from rest_framework.exceptions import PermissionDenied

            raise PermissionDenied("Solo superusuarios Omni pueden eliminar planes.")
        instance.activo = False
        instance.save(update_fields=["activo"])


class SuscripcionViewSet(BaseModelViewSet):
    """
    Gestión de suscripciones por empresa.

    GET  /saas/suscripciones/              — listar suscripciones de mis empresas
    POST /saas/suscripciones/              — crear nueva suscripción
    GET  /saas/suscripciones/{pk}/         — detalle
    PATCH /saas/suscripciones/{pk}/        — actualizar
    POST /saas/suscripciones/{pk}/cancelar/  — cancelar suscripción
    POST /saas/suscripciones/{pk}/suspender/ — suspender suscripción
    GET  /saas/suscripciones/activa/       — suscripción activa de mi empresa principal
    """

    queryset = Suscripcion.objects.all()
    serializer_class = SuscripcionSerializer
    search_fields = []
    ordering_fields = ["fecha_inicio", "fecha_fin", "estado"]
    ordering = ["-fecha_inicio"]

    def get_queryset(self):
        # R-CODE-1
        empresas = get_empresas_visible(self.request.user)
        qs = Suscripcion.objects.filter(id_empresa__in=empresas).select_related("id_plan", "id_empresa")

        # Filtros opcionales
        estado = self.request.query_params.get("estado")
        if estado:
            qs = qs.filter(estado=estado)
        empresa_id = self.request.query_params.get("empresa")
        if empresa_id:
            qs = qs.filter(id_empresa=empresa_id)

        return qs

    def perform_create(self, serializer):
        _exigir_superusuario_omni(self.request.user, "crear suscripciones")
        serializer.save()

    def perform_update(self, serializer):
        _exigir_superusuario_omni(self.request.user, "modificar suscripciones")
        serializer.save()

    def perform_destroy(self, instance):
        _exigir_superusuario_omni(self.request.user, "eliminar suscripciones")
        instance.delete()

    @action(detail=False, methods=["get"], url_path="activa")
    def activa(self, request):
        """
        GET /saas/suscripciones/activa/

        Retorna la suscripción activa de la primera empresa visible del usuario.
        Útil para el dashboard: ¿cuál es mi plan actual?
        """
        empresas = get_empresas_visible(request.user)
        empresa = empresas.first()
        if not empresa:
            return Response({"detail": "Sin empresa asignada."}, status=status.HTTP_404_NOT_FOUND)

        sus = suscripcion_activa(empresa)
        if not sus:
            return Response(
                {"detail": "Sin suscripción activa.", "empresa_id": str(empresa.id_empresa)},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(SuscripcionSerializer(sus).data)

    @action(detail=True, methods=["post"], url_path="cancelar")
    def cancelar(self, request, pk=None):
        """
        POST /saas/suscripciones/{pk}/cancelar/

        Cancela la suscripción. Body (opcional): {"notas": "motivo de cancelación"}

        Self-service: el tenant puede cancelar la suya (get_object la acota a sus
        empresas visibles); el proveedor puede cancelar cualquiera.
        """
        sus = self.get_object()
        if not (
            getattr(request.user, "es_superusuario_omni", False)
            or tiene_permiso_admin_empresa(request.user, sus.id_empresa)
        ):
            raise PermissionDenied("Solo administradores de la empresa pueden cancelar la suscripción.")
        if sus.estado in ("CANCELADA",):
            return Response({"detail": "La suscripción ya está cancelada."}, status=status.HTTP_400_BAD_REQUEST)
        notas = request.data.get("notas", "")
        sus.cancelar(notas=notas)
        return Response(SuscripcionSerializer(sus).data)

    @action(detail=True, methods=["post"], url_path="suspender")
    def suspender(self, request, pk=None):
        """
        POST /saas/suscripciones/{pk}/suspender/

        Suspende la suscripción (bloquea acceso sin cancelar definitivamente).

        Self-service: el tenant puede suspender la suya; el proveedor cualquiera.
        La REACTIVACIÓN (estado=ACTIVA) NO pasa por aquí — es un PATCH y queda
        restringida al proveedor en perform_update.
        """
        sus = self.get_object()
        if not (
            getattr(request.user, "es_superusuario_omni", False)
            or tiene_permiso_admin_empresa(request.user, sus.id_empresa)
        ):
            raise PermissionDenied("Solo administradores de la empresa pueden suspender la suscripción.")
        if sus.estado in ("SUSPENDIDA", "CANCELADA"):
            return Response(
                {"detail": f"La suscripción ya está en estado {sus.estado}."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        sus.suspender()
        return Response(SuscripcionSerializer(sus).data)


class SignupView(APIView):
    """
    POST /api/saas/signup/ — auto-registro de un prospecto (Plan C — Fase C3).

    Endpoint PÚBLICO y con rate-limit. Crea, en una sola transacción:
      - una Empresa nueva,
      - su usuario administrador (es_superusuario_omni e is_staff forzados a
        False — nunca se aceptan del cliente),
      - una Suscripcion TRIAL de 30 días sobre un plan activo.

    No devuelve tokens: el frontend hace login con las credenciales recién
    creadas, reutilizando el flujo seguro de sesión (cookie httpOnly de refresh).
    """

    permission_classes = [AllowAny]
    authentication_classes = []  # endpoint público: no exigir ni procesar auth
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "signup"

    _PAIS_CONFIG = {
        "VE": ("VE", "Venezuela", "USD", "VES", "USDT"),
        "CO": ("CO", "Colombia", "USD", "COP", None),
        "MX": ("MX", "México", "USD", "MXN", None),
        "ES": ("ES", "España", "EUR", "EUR", None),
        "US": ("US", "Estados Unidos", "USD", "USD", None),
        "GENERIC": ("GEN", "Internacional", "USD", "USD", None),
    }

    def post(self, request):
        serializer = SignupSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        plan = self._resolver_plan(data.get("plan_nivel"))
        if plan is None and not Plan.objects.exists():
            # Fallback defensivo Día 1: si el entorno arrancó sin correr seeds,
            # sembramos planes base + catálogo de métodos de pago una sola vez.
            from .seed_data import sembrar_planes_y_metodos_base

            sembrar_planes_y_metodos_base(solo_si_faltan_planes=True)
            plan = self._resolver_plan(data.get("plan_nivel"))

        if plan is None:
            return Response(
                {"detail": "No hay planes disponibles para el registro. " "Contacte al proveedor."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        from apps.core import rls
        from apps.core.models import Empresa, Roles, Sucursal, UsuarioRoles
        from apps.core.services_onboarding import (
            _PERFIL_MODULOS,
            inicializar_empresa_operativa,
            normalizar_slug_modulo,
        )

        codigo_pais_req = data.get("codigo_pais") or "VE"
        pais_iso, pais_nombre, mon_base, mon_pais, mon_ref = self._PAIS_CONFIG.get(
            codigo_pais_req, self._PAIS_CONFIG["VE"]
        )
        perfil = data.get("perfil_operativo") or "ERP_COMPLETO"
        permitidos_raw = getattr(plan, "modulos_permitidos", None) or []
        permitidos = {normalizar_slug_modulo(m) for m in permitidos_raw if str(m).strip()}
        raw_req_data = request.data if isinstance(request.data, dict) else {}
        if data.get("modulos_activos"):
            from apps.core.services_onboarding import OPT_IN_MICRO_APPS

            modulos_signup = list(data["modulos_activos"])
            verticales_no_autorizados = [
                m
                for m in modulos_signup
                if normalizar_slug_modulo(m) in OPT_IN_MICRO_APPS and normalizar_slug_modulo(m) not in permitidos
            ]
            if verticales_no_autorizados:
                return Response(
                    {
                        "modulos_activos": (
                            f"El módulo vertical '{', '.join(verticales_no_autorizados)}' es privado y no está "
                            "disponible en el auto-registro general."
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )
            if permitidos:
                no_cubiertos = [m for m in modulos_signup if normalizar_slug_modulo(m) not in permitidos]
                if no_cubiertos:
                    return Response(
                        {
                            "modulos_activos": (
                                f"El plan '{plan.nombre}' no cubre los módulos solicitados: "
                                f"{', '.join(no_cubiertos)}."
                            )
                        },
                        status=status.HTTP_400_BAD_REQUEST,
                    )
        else:
            if perfil in _PERFIL_MODULOS:
                modulos_base = list(_PERFIL_MODULOS[perfil])
            elif perfil == "MICROAPP_STANDALONE":
                modulos_base = list(_PERFIL_MODULOS["SOLO_VENTAS_POS"])
            else:
                modulos_base = list(_PERFIL_MODULOS["COMPLETA_VE"])

            if permitidos:
                no_cubiertos = [m for m in modulos_base if normalizar_slug_modulo(m) not in permitidos]
                pidio_plan_y_perfil = "plan_nivel" in raw_req_data and "perfil_operativo" in raw_req_data
                if no_cubiertos and pidio_plan_y_perfil:
                    return Response(
                        {
                            "perfil_operativo": (
                                f"El perfil '{perfil}' requiere módulos no cubiertos por el plan "
                                f"'{plan.nombre}': {', '.join(no_cubiertos)}."
                            )
                        },
                        status=status.HTTP_400_BAD_REQUEST,
                    )
                modulos_signup = [m for m in modulos_base if normalizar_slug_modulo(m) in permitidos]
                if not modulos_signup:
                    modulos_signup = [normalizar_slug_modulo(m) for m in permitidos_raw if str(m).strip()]
            else:
                modulos_signup = modulos_base

        es_perfil_standalone = perfil in (
            "MICROAPP_STANDALONE",
            "SOLO_COBRANZA",
            "SOLO_FLOTA",
            "SOLO_VENTAS_POS",
            "SOLO_NOMINA",
        ) or bool(modulos_signup and "contabilidad" not in {normalizar_slug_modulo(m) for m in modulos_signup})

        # localdate() (fecha en TIME_ZONE), NO now().date() (UTC con USE_TZ): si no,
        # cerca de medianoche UTC el trial nacería con fecha_inicio=mañana y
        # suscripcion_activa (que usa la fecha local) no lo vería como vigente.
        hoy = timezone.localdate()
        # UUID asignado en __init__ permite aplicar rls_tenant_context antes del INSERT
        # para que los signals post_save (catálogo financiero, suscripción, usuarios_empresas)
        # operen aislados bajo RLS_ENABLED=True.
        empresa = Empresa(
            nombre_legal=data["empresa_nombre_legal"],
            nombre_comercial=data.get("empresa_nombre_comercial") or "",
            identificador_fiscal=data.get("empresa_identificador_fiscal") or "",
            email_contacto=data.get("empresa_email") or "",
        )
        with rls.rls_tenant_context([empresa.pk]):
            with transaction.atomic():
                empresa.save()
                usuario = User(
                    username=data["username"],
                    email=data["email"],
                    first_name=data.get("first_name") or "",
                    last_name=data.get("last_name") or "",
                    is_active=True,
                    is_staff=False,
                    es_superusuario_omni=False,
                )
                usuario.set_password(data["password"])
                usuario.save()
                usuario.empresas.add(empresa)

                suscripcion = Suscripcion.objects.create(
                    id_empresa=empresa,
                    id_plan=plan,
                    estado="TRIAL",
                    periodo="MENSUAL",
                    fecha_inicio=hoy,
                    fecha_fin=hoy + datetime.timedelta(days=TRIAL_DIAS),
                )

                inicializar_empresa_operativa(
                    empresa,
                    pais_codigo_iso=pais_iso,
                    pais_nombre=pais_nombre,
                    moneda_base_iso=mon_base,
                    moneda_pais_iso=mon_pais,
                    moneda_referencia_iso=mon_ref,
                    modulos_activos=modulos_signup,
                    activar_contabilidad=False,
                    crear_plan_cuentas=not es_perfil_standalone,
                    marcar_completado=False,
                )

                sucursal = Sucursal.objects.filter(id_empresa=empresa, activo=True).order_by("fecha_creacion").first()
                if sucursal is not None:
                    usuario.sucursales.add(sucursal)
                    usuario.id_sucursal_predeterminada = sucursal
                    usuario.save(update_fields=["id_sucursal_predeterminada"])

                rol_admin, _ = Roles.objects.get_or_create(
                    id_empresa=empresa,
                    nombre_rol="Administrador",
                    defaults={"descripcion": "Administrador principal de la empresa"},
                )
                UsuarioRoles.objects.get_or_create(id_usuario=usuario, id_rol=rol_admin)

        return Response(
            {
                "empresa_id": str(empresa.id_empresa),
                "usuario_id": str(usuario.id),
                "username": usuario.username,
                "suscripcion_id": str(suscripcion.id_suscripcion),
                "plan": plan.nombre,
                "estado": suscripcion.estado,
                "trial_fin": suscripcion.fecha_fin.isoformat(),
                "codigo_pais": empresa.pais_codigo_iso,
                "perfil_operativo": perfil,
            },
            status=status.HTTP_201_CREATED,
        )

    @staticmethod
    def _resolver_plan(nivel):
        """Plan activo para el trial: el del nivel pedido (más económico de ese
        nivel) o, si no se pidió nivel, el plan activo más económico."""
        qs = Plan.objects.filter(activo=True)
        if nivel:
            qs = qs.filter(nivel=nivel)
        return qs.order_by("precio_mensual").first()
