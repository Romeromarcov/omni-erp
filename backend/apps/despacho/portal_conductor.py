"""Portal / App Independiente de Conductores y Acceso Ligero QR + PIN (Plan 09 Fase 7.4 + Plan 12 Ola C).

Provee:
- ``POST /api/despacho/portal-conductor/autenticar-pin/``: ingreso ligero por ``token_qr`` + ``cedula`` + ``pin``
  (6 dígitos PBKDF2, lockout de 15 min tras 5 intentos fallidos, token efímero firmado ``TimestampSigner``).
- ``GET /api/despacho/portal-conductor/mis-rutas/``: rutas activas con paradas ordenadas, empaque Cajas+Unidades,
  agrupación multi-factura por cliente y enlaces 1-tap Waze/Maps.
- ``POST /api/despacho/portal-conductor/paradas/<pk>/escanear-bulto/``: validación de código/SKU de bulto entregado.
- ``POST /api/despacho/portal-conductor/paradas/<pk>/epod/`` y ``registrar-epod/``: captura ePOD + auto-aprendizaje GPS.
- ``POST /api/despacho/portal-conductor/registrar-ubicacion/``: reporte GPS en ruta del vehículo asignado.
- ``POST /api/despacho/portal-conductor/registrar-devolucion-puerta/``: devolución en puerta de factura <= 180 días.
- ``GET /api/despacho/portal-conductor/facturas-retornables/`` y ``mapa-ruta/``.
"""

from __future__ import annotations

import hashlib
import hmac
import re
from datetime import timedelta
from decimal import Decimal
from typing import Any

from django.contrib.auth.hashers import check_password
from django.core import signing
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from drf_yasg.utils import swagger_auto_schema
from rest_framework import authentication, permissions, serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import AuthenticationFailed, PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.settings import api_settings
from rest_framework.throttling import AnonRateThrottle

from apps.core.exceptions import domain_error_response
from apps.core.idempotency import idempotent
from apps.core.permissions import HasActiveModulePermission, empresa_tiene_modulo_activo
from apps.core.rls import apply_context, rls_bypass, rls_tenant_context
from apps.core.throttling import EscrituraRateThrottle
from apps.core.viewsets import get_empresa_primaria, get_empresas_visible, validar_uuid_param
from apps.crm.models import Cliente
from apps.ventas.models import FacturaFiscal

from .models import CausalNovedadDespacho, Conductor, DetalleDespacho, ParadaEntrega, RutaDespacho
from .serializers_tms import (
    CausalNovedadDespachoSerializer,
    DevolucionPuertaRutaSerializer,
    ParadaEntregaSerializer,
    RegistrarDevolucionPuertaInputSerializer,
    RegistrarEPODInputSerializer,
)
from .services_tms import (
    TMSError,
    actualizar_gps_vehiculo,
    agrupar_paradas_por_cliente,
    listar_facturas_retornables_cliente,
    obtener_geometria_mapa_ruta,
    registrar_devolucion_puerta_ruta,
    registrar_epod_parada,
    resolver_cliente_y_documentos_parada,
    resumen_empaque_parada,
    resumen_empaque_ruta,
)

DRIVER_TOKEN_SALT = "driver_portal"
DRIVER_TOKEN_MAX_AGE_SECONDS = 86400  # 24 horas máx.
PIN_MAX_INTENTOS = 5
PIN_LOCKOUT_MINUTOS = 15
_CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def _normalizar_digitos_cedula(valor: str) -> str:
    """Extrae dígitos comparables de cédula/RIF venezolano sin colisionar longitudes."""
    limpio = (valor or "").strip().upper()
    m_rif = re.match(r"^[VEJPGC][-]?(\d{6,9})-\d$", re.sub(r"[\s.]+", "", limpio))
    if m_rif:
        return m_rif.group(1).lstrip("0")
    return re.sub(r"\D+", "", limpio).lstrip("0")


def _cedulas_coinciden(cedula_registrada: str, cedula_ingresada: str) -> bool:
    d_reg = _normalizar_digitos_cedula(cedula_registrada)
    d_ing = _normalizar_digitos_cedula(cedula_ingresada)
    if len(d_reg) < 4 or len(d_ing) < 4:
        return False
    return hmac.compare_digest(d_reg, d_ing)


def _qr_sig(token_qr: str) -> str:
    return hashlib.sha256((token_qr or "").encode("utf-8")).hexdigest()[:16]


class DriverPortalPrincipal:
    """Principal efímero acotado estrictamente a una única ``RutaDespacho`` y su ``Empresa``."""

    def __init__(self, *, conductor: Conductor, ruta: RutaDespacho, empresa) -> None:
        self.conductor = conductor
        self.ruta = ruta
        self.empresa = empresa
        self.pk = conductor.pk
        self.id = conductor.pk
        self.is_authenticated = True
        self.is_active = True
        self.is_staff = False
        self.is_superuser = False
        self.es_superusuario_omni = False
        self.username = f"driver_portal:{conductor.cedula}"


class DriverPortalTokenAuthentication(authentication.BaseAuthentication):
    """Autenticación exclusiva de ``PortalConductorViewSet`` mediante token firmado ``driver_portal``."""

    def authenticate_header(self, request) -> str:
        return "DriverPortal"

    def authenticate(self, request):
        explicit_hdr = request.headers.get("X-Driver-Portal-Token", "").strip()
        raw = explicit_hdr
        if not raw:
            auth_hdr = request.headers.get("Authorization", "").strip()
            if auth_hdr.startswith("DriverPortal "):
                raw = auth_hdr[len("DriverPortal ") :].strip()
            elif auth_hdr.startswith("Bearer "):
                candidate = auth_hdr[len("Bearer ") :].strip()
                # Un JWT estándar tiene 3 segmentos base64url (header JSON 'eyJ...'); déjalo a SimpleJWT.
                if candidate and not (candidate.startswith("eyJ") and candidate.count(".") == 2):
                    raw = candidate

        if not raw:
            return None
        if "\x00" in raw or len(raw) > 2048:
            raise AuthenticationFailed("Token de portal de conductor inválido.")

        try:
            payload = signing.loads(raw, salt=DRIVER_TOKEN_SALT, max_age=DRIVER_TOKEN_MAX_AGE_SECONDS)
        except signing.SignatureExpired as exc:
            raise AuthenticationFailed("La sesión del portal del conductor ha expirado.") from exc
        except signing.BadSignature as exc:
            raise AuthenticationFailed("Token de portal de conductor inválido.") from exc

        if not isinstance(payload, dict) or payload.get("scope") != "driver_portal":
            raise AuthenticationFailed("Alcance de token inválido.")

        ahora = timezone.now()
        exp_ts = int(payload.get("exp_ts") or 0)
        if exp_ts <= int(ahora.timestamp()):
            raise AuthenticationFailed("La sesión del portal del conductor ha expirado.")

        empresa_id = validar_uuid_param(str(payload.get("empresa_id") or ""), "empresa_id")
        ruta_id = validar_uuid_param(str(payload.get("ruta_id") or ""), "ruta_id")
        conductor_id = validar_uuid_param(str(payload.get("conductor_id") or ""), "conductor_id")

        # Fija contexto RLS estricto al tenant antes de consultar la ruta y el conductor (fail-closed).
        apply_context([empresa_id], bypass=False)
        ruta = (
            RutaDespacho.objects.select_related("id_empresa", "id_conductor", "id_vehiculo")
            .filter(
                pk=ruta_id,
                id_empresa_id=empresa_id,
                id_conductor_id=conductor_id,
                activo=True,
                id_empresa__activo=True,
                estado__in=("PLANIFICADA", "EN_CURSO"),
            )
            .first()
        )
        if ruta is None or ruta.id_conductor is None or not ruta.id_conductor.activo:
            raise AuthenticationFailed("Ruta o conductor no disponible para este token.")
        if (
            not ruta.token_acceso_qr
            or ruta.token_acceso_expira_en is None
            or ruta.token_acceso_expira_en <= ahora
            or not hmac.compare_digest(_qr_sig(ruta.token_acceso_qr), str(payload.get("qr_sig") or ""))
        ):
            raise AuthenticationFailed("El código QR de la ruta expiró o fue rotado.")

        return (DriverPortalPrincipal(conductor=ruta.id_conductor, ruta=ruta, empresa=ruta.id_empresa), payload)


class IsConductorOrDriverPortalAuthenticated(permissions.BasePermission):
    """Permite tanto usuarios ERP autenticados con módulo ``despacho`` como sesiones efímeras ``driver_portal``."""

    def has_permission(self, request, view) -> bool:
        user = getattr(request, "user", None)
        if isinstance(user, DriverPortalPrincipal):
            return empresa_tiene_modulo_activo(user.empresa, "despacho")
        if not bool(user and getattr(user, "is_authenticated", False)):
            return False
        return HasActiveModulePermission().has_permission(request, view)


class AutenticarPinConductorInputSerializer(serializers.Serializer):
    token_qr = serializers.CharField(min_length=16, max_length=128)
    cedula = serializers.CharField(min_length=4, max_length=30)
    pin = serializers.RegexField(
        regex=r"^\d{6}$",
        min_length=6,
        max_length=6,
        error_messages={"invalid": "El PIN debe contener exactamente 6 dígitos numéricos."},
    )

    def validate(self, attrs):
        for campo in ("token_qr", "cedula", "pin"):
            val = attrs.get(campo, "")
            if "\x00" in val or _CONTROL_RE.search(val):
                raise serializers.ValidationError({campo: "Caracteres inválidos."})
        return attrs


class EscanearBultoInputSerializer(serializers.Serializer):
    codigo_bulto = serializers.CharField(max_length=120)
    observacion = serializers.CharField(max_length=300, required=False, allow_blank=True, default="")

    def validate(self, attrs):
        for campo in ("codigo_bulto", "observacion"):
            val = attrs.get(campo, "")
            if "\x00" in val or _CONTROL_RE.search(val):
                raise serializers.ValidationError({campo: "Caracteres inválidos."})
        return attrs


class RegistrarUbicacionConductorInputSerializer(serializers.Serializer):
    id_ruta = serializers.UUIDField(required=False, allow_null=True)
    latitud = serializers.DecimalField(
        max_digits=9, decimal_places=6, min_value=Decimal("-90"), max_value=Decimal("90")
    )
    longitud = serializers.DecimalField(
        max_digits=9, decimal_places=6, min_value=Decimal("-180"), max_value=Decimal("180")
    )


class RegistrarEPODDirectoInputSerializer(RegistrarEPODInputSerializer):
    id_parada = serializers.UUIDField()


def _resolver_empresa_conductor(request):
    if isinstance(request.user, DriverPortalPrincipal):
        raw_emp = request.query_params.get("empresa") or (
            request.data.get("id_empresa") if isinstance(request.data, dict) else None
        )
        if raw_emp and validar_uuid_param(str(raw_emp), "id_empresa") != str(request.user.empresa.pk):
            raise PermissionDenied("Token efímero restringido exclusivamente a la empresa de su ruta.")
        return request.user.empresa

    visibles = get_empresas_visible(request.user)
    raw_emp = request.query_params.get("empresa") or (
        request.data.get("id_empresa") if isinstance(request.data, dict) else None
    )
    if raw_emp:
        uid = validar_uuid_param(str(raw_emp), "id_empresa")
        emp = visibles.filter(pk=uid).first()
        if emp is None:
            raise ValidationError({"id_empresa": "Empresa fuera de su alcance."})
        return emp
    emp = get_empresa_primaria(request.user) or visibles.first()
    if emp is None:
        raise ValidationError({"id_empresa": "Usuario sin empresa asignada."})
    return emp


def _links_navegacion(lat: Any, lng: Any) -> dict[str, str | None]:
    if lat is None or lng is None:
        return {"waze_url": None, "google_maps_url": None}
    return {
        "waze_url": f"https://waze.com/ul?ll={lat},{lng}&navigate=yes",
        "google_maps_url": f"https://www.google.com/maps/dir/?api=1&destination={lat},{lng}",
    }


def _cliente_pertenece_a_ruta(ruta: RutaDespacho, cliente_id: Any) -> bool:
    """Verifica que el cliente figure en al menos una parada activa de la ruta asignada al chofer."""
    return (
        ParadaEntrega.objects.filter(
            id_ruta=ruta,
            id_empresa_id=ruta.id_empresa_id,
            activo=True,
        )
        .filter(
            Q(id_despacho__id_nota_venta__id_cliente_id=cliente_id)
            | Q(id_despacho__id_pedido__id_cliente_id=cliente_id)
            | Q(id_direccion_cliente__id_cliente_id=cliente_id)
        )
        .exists()
    )


class PortalConductorViewSet(viewsets.ViewSet):
    """App operativa del Conductor: login ligero QR+PIN, rutas VRP, Waze/Maps, ePOD, GPS y devolución en puerta."""

    authentication_classes = [DriverPortalTokenAuthentication, *api_settings.DEFAULT_AUTHENTICATION_CLASSES]
    permission_classes = [IsConductorOrDriverPortalAuthenticated]
    modulo_activo = "despacho"

    def _ruta_del_conductor(self, request, ruta_id: str | None = None) -> RutaDespacho:
        if isinstance(request.user, DriverPortalPrincipal):
            if ruta_id and validar_uuid_param(str(ruta_id), "id_ruta") != str(request.user.ruta.pk):
                raise PermissionDenied("Su sesión QR solo tiene acceso a la ruta asignada.")
            return request.user.ruta

        empresa = _resolver_empresa_conductor(request)
        qs = RutaDespacho.objects.select_related("id_vehiculo", "id_conductor", "id_empresa").filter(
            id_empresa=empresa,
            activo=True,
            estado__in=("PLANIFICADA", "EN_CURSO"),
        )
        if ruta_id:
            qs = qs.filter(pk=validar_uuid_param(str(ruta_id), "id_ruta"))
        es_admin = bool(
            getattr(request.user, "es_superusuario_omni", False)
            or getattr(request.user, "is_superuser", False)
            or getattr(request.user, "is_staff", False)
        )
        if not es_admin:
            qs = qs.filter(id_conductor__id_usuario=request.user)
        ruta = qs.order_by("fecha_ruta", "-fecha_creacion").first()
        if ruta is None:
            raise ValidationError({"id_ruta": "Ruta activa no encontrada para este conductor."})
        return ruta

    def _parada_del_conductor(self, request, pk: str) -> ParadaEntrega:
        uid = validar_uuid_param(str(pk), "parada")
        if isinstance(request.user, DriverPortalPrincipal):
            with rls_tenant_context([request.user.empresa.pk]):
                parada = (
                    ParadaEntrega.objects.select_related(
                        "id_ruta", "id_ruta__id_conductor", "id_despacho", "id_empresa"
                    )
                    .filter(
                        pk=uid,
                        id_empresa=request.user.empresa,
                        activo=True,
                        id_ruta__activo=True,
                    )
                    .first()
                )
            if parada is None:
                raise PermissionDenied("Parada fuera del alcance de su ruta asignada.")
            if parada.id_ruta_id != request.user.ruta.pk:
                raise PermissionDenied("Su sesión QR está restringida exclusivamente a su ruta asignada.")
            return parada

        visibles = get_empresas_visible(request.user)
        parada = (
            ParadaEntrega.objects.select_related("id_ruta", "id_ruta__id_conductor", "id_despacho", "id_empresa")
            .filter(pk=uid, id_empresa__in=visibles, activo=True, id_ruta__activo=True)
            .first()
        )
        if parada is None:
            raise ValidationError({"detail": "Parada no encontrada."})
        cond = parada.id_ruta.id_conductor
        es_admin = bool(
            getattr(request.user, "es_superusuario_omni", False)
            or getattr(request.user, "is_superuser", False)
            or getattr(request.user, "is_staff", False)
        )
        if not es_admin and (cond is None or cond.id_usuario_id != request.user.pk):
            raise PermissionDenied("Solo el conductor asignado o un administrador puede operar esta parada.")
        return parada

    @swagger_auto_schema(request_body=AutenticarPinConductorInputSerializer)
    @action(
        detail=False,
        methods=["post"],
        url_path="autenticar-pin",
        authentication_classes=[],
        permission_classes=[permissions.AllowAny],
        throttle_classes=[AnonRateThrottle],
    )
    def autenticar_pin(self, request):
        """Autentica al chofer mediante ``token_qr`` + ``cedula`` + ``pin`` de 6 dígitos con lockout."""
        ser = AutenticarPinConductorInputSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        token_qr = ser.validated_data["token_qr"].strip()
        cedula_in = ser.validated_data["cedula"].strip()
        pin_in = ser.validated_data["pin"].strip()
        ahora = timezone.now()

        # Nota RLS: bypass mínimo y exclusivo para resolver (id_ruta, id_empresa_id) a partir del token QR.
        with rls_bypass():
            ruta_meta = (
                RutaDespacho.objects.filter(
                    token_acceso_qr=token_qr,
                    activo=True,
                    id_empresa__activo=True,
                )
                .values(
                    "id_ruta",
                    "id_empresa_id",
                    "token_acceso_qr",
                    "token_acceso_expira_en",
                    "estado",
                    "id_conductor_id",
                )
                .first()
            )

        if (
            ruta_meta is None
            or not hmac.compare_digest(str(ruta_meta["token_acceso_qr"] or ""), token_qr)
            or ruta_meta["token_acceso_expira_en"] is None
            or ruta_meta["token_acceso_expira_en"] <= ahora
            or ruta_meta["estado"] not in ("PLANIFICADA", "EN_CURSO")
            or ruta_meta["id_conductor_id"] is None
        ):
            return Response(
                {"detail": "Código QR, cédula o PIN inválidos."},
                status=status.HTTP_403_FORBIDDEN,
            )

        empresa_id = ruta_meta["id_empresa_id"]
        with rls_tenant_context([empresa_id]), transaction.atomic():
            ruta = (
                RutaDespacho.objects.select_related("id_empresa")
                .filter(pk=ruta_meta["id_ruta"], id_empresa_id=empresa_id, activo=True)
                .first()
            )
            conductor = (
                Conductor.objects.select_for_update()
                .filter(pk=ruta_meta["id_conductor_id"], id_empresa_id=empresa_id, activo=True)
                .first()
            )
            if ruta is None or conductor is None or not empresa_tiene_modulo_activo(ruta.id_empresa, "despacho"):
                return Response(
                    {"detail": "Código QR, cédula o PIN inválidos."},
                    status=status.HTTP_403_FORBIDDEN,
                )

            if conductor.bloqueado_pin_hasta is not None and conductor.bloqueado_pin_hasta > ahora:
                return Response(
                    {"detail": "Acceso bloqueado temporalmente por intentos fallidos. Intente en 15 minutos."},
                    status=status.HTTP_429_TOO_MANY_REQUESTS,
                )

            cedula_ok = _cedulas_coinciden(conductor.cedula, cedula_in)
            pin_ok = bool(conductor.pin_portal_hash) and check_password(pin_in, conductor.pin_portal_hash)
            if not (cedula_ok and pin_ok):
                nuevos_intentos = int(conductor.intentos_fallidos_pin or 0) + 1
                conductor.intentos_fallidos_pin = nuevos_intentos
                if nuevos_intentos >= PIN_MAX_INTENTOS:
                    conductor.bloqueado_pin_hasta = ahora + timedelta(minutes=PIN_LOCKOUT_MINUTOS)
                    conductor.save(
                        update_fields=["intentos_fallidos_pin", "bloqueado_pin_hasta", "fecha_actualizacion"]
                    )
                    return Response(
                        {"detail": "Acceso bloqueado por 15 minutos tras 5 intentos fallidos."},
                        status=status.HTTP_429_TOO_MANY_REQUESTS,
                    )
                conductor.save(update_fields=["intentos_fallidos_pin", "fecha_actualizacion"])
                return Response(
                    {"detail": "Código QR, cédula o PIN inválidos."},
                    status=status.HTTP_403_FORBIDDEN,
                )

            conductor.intentos_fallidos_pin = 0
            conductor.bloqueado_pin_hasta = None
            conductor.save(update_fields=["intentos_fallidos_pin", "bloqueado_pin_hasta", "fecha_actualizacion"])

            expira_sesion = min(ahora + timedelta(seconds=DRIVER_TOKEN_MAX_AGE_SECONDS), ruta.token_acceso_expira_en)
            token_payload = {
                "scope": "driver_portal",
                "ruta_id": str(ruta.pk),
                "conductor_id": str(conductor.pk),
                "empresa_id": str(empresa_id),
                "qr_sig": _qr_sig(ruta.token_acceso_qr),
                "exp_ts": int(expira_sesion.timestamp()),
            }
            driver_token = signing.dumps(token_payload, salt=DRIVER_TOKEN_SALT)

        return Response(
            {
                "driver_token": driver_token,
                "expira_en": expira_sesion.isoformat(),
                "ruta_id": str(ruta.pk),
                "ruta_codigo": ruta.codigo,
                "conductor_id": str(conductor.pk),
                "conductor_nombre": conductor.nombre_completo,
                "empresa_id": str(empresa_id),
            },
            status=status.HTTP_200_OK,
        )

    @action(detail=False, methods=["get"], url_path="mis-rutas")
    def mis_rutas(self, request):
        """Lista rutas PLANIFICADA/EN_CURSO asignadas al conductor (o la única ruta del token QR)."""
        empresa = _resolver_empresa_conductor(request)
        with rls_tenant_context([empresa.pk]):
            qs = (
                RutaDespacho.objects.filter(
                    id_empresa=empresa,
                    activo=True,
                    estado__in=("PLANIFICADA", "EN_CURSO"),
                )
                .select_related("id_vehiculo", "id_conductor")
                .prefetch_related(
                    "paradas__id_despacho__detalles__id_producto",
                    "paradas__id_despacho__detalles__id_unidad_medida",
                    "paradas__id_despacho__id_nota_venta__id_cliente",
                    "paradas__id_direccion_cliente__id_cliente",
                )
                .order_by("fecha_ruta", "-fecha_creacion")
            )

            if isinstance(request.user, DriverPortalPrincipal):
                conductor_param = request.query_params.get("conductor")
                if conductor_param and validar_uuid_param(conductor_param, "conductor") != str(
                    request.user.conductor.pk
                ):
                    raise PermissionDenied("No tiene permiso para consultar rutas de otro conductor.")
                qs = qs.filter(pk=request.user.ruta.pk)
            else:
                conductor_param = request.query_params.get("conductor")
                es_admin = bool(
                    getattr(request.user, "es_superusuario_omni", False)
                    or getattr(request.user, "is_superuser", False)
                    or getattr(request.user, "is_staff", False)
                )
                if conductor_param:
                    cid = validar_uuid_param(conductor_param, "conductor")
                    if (
                        not es_admin
                        and not Conductor.objects.filter(
                            pk=cid, id_empresa=empresa, id_usuario=request.user, activo=True
                        ).exists()
                    ):
                        raise PermissionDenied("No tiene permiso para consultar rutas de otro conductor.")
                    qs = qs.filter(id_conductor_id=cid)
                else:
                    cond = Conductor.objects.filter(id_empresa=empresa, id_usuario=request.user, activo=True).first()
                    if cond is not None:
                        qs = qs.filter(id_conductor=cond)
                    elif not es_admin:
                        qs = qs.none()

            causales = list(
                CausalNovedadDespacho.objects.filter(id_empresa=empresa, activo=True).order_by("tipo", "codigo")
            )
            causales_data = CausalNovedadDespachoSerializer(causales, many=True).data

            rutas_out = []
            for r in qs[:20]:
                emp_ruta = resumen_empaque_ruta(r)
                paradas_out = []
                for p in r.paradas.filter(activo=True).order_by("secuencia"):
                    nav = _links_navegacion(p.latitud, p.longitud)
                    emp_par = resumen_empaque_parada(p)
                    info_cli = resolver_cliente_y_documentos_parada(p)
                    paradas_out.append(
                        {
                            "id_parada": str(p.pk),
                            "secuencia": p.secuencia,
                            "estado": p.estado,
                            "despacho_numero": p.id_despacho.numero_despacho,
                            "cliente_id": info_cli["id_cliente"],
                            "cliente_nombre": info_cli["cliente_nombre"],
                            "cliente_rif": info_cli["cliente_rif"],
                            "documentos_fiscales": info_cli["documentos"],
                            "direccion_texto": p.direccion_texto,
                            "latitud": str(p.latitud) if p.latitud is not None else None,
                            "longitud": str(p.longitud) if p.longitud is not None else None,
                            "eta_estimada": p.eta_estimada.isoformat() if p.eta_estimada else None,
                            "waze_url": nav["waze_url"],
                            "google_maps_url": nav["google_maps_url"],
                            "total_cajas": emp_par["total_cajas"],
                            "total_unidades_sueltas": emp_par["total_unidades_sueltas"],
                            "etiqueta_empaque": emp_par["etiqueta_empaque"],
                            "items_parada": emp_par["items_parada"],
                        }
                    )
                veh = r.id_vehiculo
                rutas_out.append(
                    {
                        "id_ruta": str(r.pk),
                        "codigo": r.codigo,
                        "estado": r.estado,
                        "fecha_ruta": r.fecha_ruta.isoformat(),
                        "origen_lat": str(r.origen_lat) if r.origen_lat is not None else None,
                        "origen_lng": str(r.origen_lng) if r.origen_lng is not None else None,
                        "vehiculo_placa": veh.placa if veh else None,
                        "vehiculo_lat": str(veh.latitud_actual) if veh and veh.latitud_actual is not None else None,
                        "vehiculo_lng": str(veh.longitud_actual) if veh and veh.longitud_actual is not None else None,
                        "ayudante_nombre": r.ayudante_nombre,
                        "numeros_precinto": r.numeros_precinto,
                        "total_cajas": emp_ruta["total_cajas"],
                        "total_unidades_sueltas": emp_ruta["total_unidades_sueltas"],
                        "etiqueta_empaque": emp_ruta["etiqueta_empaque"],
                        "paradas": paradas_out,
                        "paradas_agrupadas_por_cliente": agrupar_paradas_por_cliente(r),
                    }
                )
        return Response({"empresa_id": str(empresa.pk), "causales": causales_data, "rutas": rutas_out})

    @swagger_auto_schema(request_body=EscanearBultoInputSerializer)
    @idempotent(scope="portal_conductor:escanear_bulto")
    @action(
        detail=False,
        methods=["post"],
        url_path=r"paradas/(?P<parada_id>[^/.]+)/escanear-bulto",
        throttle_classes=[*viewsets.ViewSet.throttle_classes, EscrituraRateThrottle],
    )
    def escanear_bulto(self, request, parada_id=None):
        """Valida el código de barras o SKU del bulto contra los productos del despacho."""
        parada = self._parada_del_conductor(request, parada_id)
        ser = EscanearBultoInputSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        codigo = ser.validated_data["codigo_bulto"].strip()

        with rls_tenant_context([parada.id_empresa_id]), transaction.atomic():
            parada_locked = ParadaEntrega.objects.select_for_update(of=("self",)).get(pk=parada.pk)
            detalles = list(
                DetalleDespacho.objects.filter(id_despacho=parada_locked.id_despacho).select_related("id_producto")
            )
            coincide = any(
                (det.id_producto.codigo_barras or "").strip().lower() == codigo.lower()
                or (det.id_producto.sku or "").strip().lower() == codigo.lower()
                for det in detalles
            )
            if not coincide:
                return Response(
                    {"detail": f"El código '{codigo}' no corresponde a ningún producto del despacho."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            sello = f"[SCAN {timezone.now().strftime('%Y-%m-%d %H:%M')} codigo={codigo}]"
            prev = (parada_locked.epod_observaciones or "").strip()
            parada_locked.epod_observaciones = f"{prev}\n{sello}".strip() if prev else sello
            parada_locked.save(update_fields=["epod_observaciones", "fecha_actualizacion"])

        return Response(
            {"id_parada": str(parada.pk), "codigo_bulto": codigo, "verificado": True},
            status=status.HTTP_200_OK,
        )

    def _ejecutar_epod(self, request, parada: ParadaEntrega, vd: dict[str, Any]) -> Response:
        with rls_tenant_context([parada.id_empresa_id]):
            try:
                res = registrar_epod_parada(
                    parada,
                    request.user,
                    resultado=vd["resultado"],
                    receptor_nombre=vd["receptor_nombre"],
                    receptor_cedula=vd["receptor_cedula"],
                    firma_base64=vd["firma_base64"],
                    foto_url=vd["foto_url"],
                    latitud=vd.get("latitud"),
                    longitud=vd.get("longitud"),
                    observaciones=vd["observaciones"],
                    motivo_rechazo=vd["motivo_rechazo"],
                    cobro=vd.get("cobro"),
                    detalles_entrega=vd.get("detalles_entrega"),
                    kilometraje_final=vd.get("kilometraje_final"),
                    actualizar_gps_cliente=vd.get("actualizar_gps_cliente", False),
                    causal_id=vd.get("causal"),
                )
            except TMSError as exc:
                return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST, key="detail")
            parada.refresh_from_db()
            parada_data = ParadaEntregaSerializer(parada, context={"request": request}).data
        return Response(
            {
                "parada": parada_data,
                "despacho_estado": res["despacho_estado"],
                "pago_id": res["pago_id"],
                "ruta_completada": res["ruta_completada"],
                "gps_cliente_aprendido": res.get("gps_cliente_aprendido", False),
                "alerta_desviacion_gps_metros": res.get("alerta_desviacion_gps_metros"),
            },
            status=status.HTTP_200_OK,
        )

    @swagger_auto_schema(request_body=RegistrarEPODInputSerializer)
    @idempotent(scope="portal_conductor:epod")
    @action(
        detail=False,
        methods=["post"],
        url_path=r"paradas/(?P<parada_id>[^/.]+)/epod",
        throttle_classes=[*viewsets.ViewSet.throttle_classes, EscrituraRateThrottle],
    )
    def registrar_epod(self, request, parada_id=None):
        """Registra ePOD (foto, firma, GPS, auto-aprendizaje GPS) y cobro en sitio tolerante a reintentos offline."""
        parada = self._parada_del_conductor(request, parada_id)
        ser = RegistrarEPODInputSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        return self._ejecutar_epod(request, parada, ser.validated_data)

    @swagger_auto_schema(request_body=RegistrarEPODDirectoInputSerializer)
    @idempotent(scope="portal_conductor:registrar_epod_directo")
    @action(
        detail=False,
        methods=["post"],
        url_path="registrar-epod",
        throttle_classes=[*viewsets.ViewSet.throttle_classes, EscrituraRateThrottle],
    )
    def registrar_epod_directo(self, request):
        """Alias de registro ePOD recibiendo ``id_parada`` en el cuerpo JSON."""
        ser = RegistrarEPODDirectoInputSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        parada = self._parada_del_conductor(request, str(ser.validated_data["id_parada"]))
        return self._ejecutar_epod(request, parada, ser.validated_data)

    @swagger_auto_schema(request_body=RegistrarUbicacionConductorInputSerializer)
    @idempotent(scope="portal_conductor:registrar_ubicacion")
    @action(
        detail=False,
        methods=["post"],
        url_path="registrar-ubicacion",
        throttle_classes=[*viewsets.ViewSet.throttle_classes, EscrituraRateThrottle],
    )
    def registrar_ubicacion(self, request):
        """Actualiza la posición GPS actual del vehículo asignado a la ruta activa del conductor."""
        ser = RegistrarUbicacionConductorInputSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        vd = ser.validated_data
        ruta = self._ruta_del_conductor(request, str(vd["id_ruta"]) if vd.get("id_ruta") else None)
        with rls_tenant_context([ruta.id_empresa_id]):
            if ruta.id_vehiculo is None:
                return Response(
                    {"detail": "La ruta no tiene un vehículo asignado para reportar GPS."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            try:
                veh = actualizar_gps_vehiculo(
                    ruta.id_vehiculo,
                    latitud=vd["latitud"],
                    longitud=vd["longitud"],
                )
            except TMSError as exc:
                return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST, key="detail")
        return Response(
            {
                "id_ruta": str(ruta.pk),
                "id_vehiculo": str(veh.pk),
                "placa": veh.placa,
                "latitud_actual": str(veh.latitud_actual),
                "longitud_actual": str(veh.longitud_actual),
                "gps_actualizado_en": veh.gps_actualizado_en.isoformat() if veh.gps_actualizado_en else None,
            },
            status=status.HTTP_200_OK,
        )

    @swagger_auto_schema(request_body=RegistrarDevolucionPuertaInputSerializer)
    @idempotent(scope="portal_conductor:registrar_devolucion_puerta")
    @action(
        detail=False,
        methods=["post"],
        url_path="registrar-devolucion-puerta",
        throttle_classes=[*viewsets.ViewSet.throttle_classes, EscrituraRateThrottle],
    )
    def registrar_devolucion_puerta(self, request):
        """Registra devolución en puerta de factura histórica (<= 180 días) en estado REGISTRADA_CHOFER."""
        ser = RegistrarDevolucionPuertaInputSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        vd = ser.validated_data
        ruta = self._ruta_del_conductor(request, str(vd["id_ruta"]) if vd.get("id_ruta") else None)
        empresa = ruta.id_empresa

        with rls_tenant_context([empresa.pk]):
            cliente = Cliente.objects.filter(pk=vd["id_cliente"], id_empresa=empresa, activo=True).first()
            if cliente is None:
                raise ValidationError({"id_cliente": "Cliente no encontrado en la empresa."})
            if isinstance(request.user, DriverPortalPrincipal) and not _cliente_pertenece_a_ruta(ruta, cliente.pk):
                raise PermissionDenied("El cliente indicado no pertenece a ninguna parada activa de su ruta asignada.")

            parada = None
            if vd.get("id_parada"):
                parada = ParadaEntrega.objects.filter(
                    pk=vd["id_parada"], id_empresa=empresa, id_ruta=ruta, activo=True
                ).first()
                if parada is None:
                    raise PermissionDenied("La parada indicada no pertenece a su ruta asignada.")

            fac = None
            if vd.get("id_factura_historica"):
                fac = FacturaFiscal.objects.filter(pk=vd["id_factura_historica"], id_empresa=empresa).first()
                if fac is None:
                    raise ValidationError({"id_factura_historica": "Factura histórica no encontrada."})

            causal = None
            if vd.get("causal"):
                causal = CausalNovedadDespacho.objects.filter(pk=vd["causal"], id_empresa=empresa, activo=True).first()
                if causal is None:
                    raise ValidationError({"causal": "Causal no encontrada."})

            try:
                dev = registrar_devolucion_puerta_ruta(
                    empresa=empresa,
                    ruta=ruta,
                    parada=parada,
                    cliente=cliente,
                    factura_historica=fac,
                    causal=causal,
                    items=vd["items"],
                    foto_evidencia=vd.get("foto_evidencia", ""),
                    latitud=vd.get("latitud"),
                    longitud=vd.get("longitud"),
                    observaciones=vd.get("observaciones", ""),
                )
            except (TMSError, DjangoValidationError) as exc:
                return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST, key="detail")
            out = DevolucionPuertaRutaSerializer(dev, context={"request": request}).data
        return Response(out, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=["get"], url_path="facturas-retornables")
    def facturas_retornables(self, request):
        """Lista facturas históricas retornables (<= 180 días) de un cliente de la ruta del chofer."""
        raw_cli = request.query_params.get("cliente")
        if not raw_cli:
            raise ValidationError({"cliente": "Debe indicar el parámetro 'cliente'."})
        cid = validar_uuid_param(raw_cli, "cliente")
        ruta = self._ruta_del_conductor(request, request.query_params.get("ruta"))
        empresa = ruta.id_empresa
        with rls_tenant_context([empresa.pk]):
            cliente = Cliente.objects.filter(pk=cid, id_empresa=empresa, activo=True).first()
            if cliente is None:
                return Response({"detail": "Cliente no encontrado."}, status=status.HTTP_404_NOT_FOUND)
            if isinstance(request.user, DriverPortalPrincipal) and not _cliente_pertenece_a_ruta(ruta, cliente.pk):
                raise PermissionDenied("El cliente indicado no pertenece a ninguna parada activa de su ruta asignada.")
            try:
                facturas = listar_facturas_retornables_cliente(empresa=empresa, cliente=cliente)
            except TMSError as exc:
                return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST, key="detail")
        return Response({"id_cliente": str(cliente.pk), "facturas": facturas}, status=status.HTTP_200_OK)

    @action(detail=False, methods=["get"], url_path="mapa-ruta")
    def mapa_ruta(self, request):
        """Geometría y marcadores del mapa interactivo para la ruta activa del conductor."""
        ruta = self._ruta_del_conductor(request, request.query_params.get("ruta"))
        with rls_tenant_context([ruta.id_empresa_id]):
            payload = obtener_geometria_mapa_ruta(ruta, usar_osrm=False)
        return Response(payload, status=status.HTTP_200_OK)
