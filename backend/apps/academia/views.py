"""Vistas REST de Academia Omni 360 con RBAC granular, anti-trampa y aislamiento RLS (Plan 12 · Ola E)."""

from __future__ import annotations

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import DataError, IntegrityError, transaction
from django.http import HttpResponse
from drf_yasg.utils import swagger_auto_schema
from rest_framework import permissions, status
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core import rls
from apps.core.permissions import HasActiveModulePermission, HasGranularAccess
from apps.core.throttling import EscrituraRateThrottle
from apps.core.viewsets import (
    ActiveFilterMixin,
    BaseModelViewSet,
    BaseReadOnlyViewSet,
    NulSafeFilterMixin,
    SoftDeleteModelMixin,
    get_empresa_primaria,
    get_empresas_visible,
    validar_uuid_param,
)

from .models import (
    CODIGOS_RUTAS_OFICIALES,
    ConfiguracionAcademiaEmpresa,
    MisionPracticaUsuario,
    ProgresoRutaAcademia,
    SesionExamenAcademia,
)
from .pdf_certificado import _safe_filename, generar_pdf_certificado_academia
from .serializers import (
    CompletarLeccionInputSerializer,
    CompletarSimuladorInputSerializer,
    ConfiguracionAcademiaEmpresaSerializer,
    IniciarExamenInputSerializer,
    MisionAccionInputSerializer,
    MisionPracticaUsuarioSerializer,
    ProgresoRutaAcademiaSerializer,
    ResponderExamenInputSerializer,
    SesionExamenAcademiaPublicSerializer,
    rechazar_bytes_nul,
)
from .services import (
    AcademiaError,
    completar_leccion_ruta,
    completar_simulador_ruta,
    iniciar_examen_ruta,
    iniciar_mision_real,
    obtener_catalogo_usuario,
    obtener_tablero_gerencial_equipo,
    responder_examen_ruta,
    tiene_permiso_gestion_academia,
    verificar_mision_real,
)


def _exigir_payload_dict(request) -> dict:
    if not isinstance(request.data, dict):
        raise ValidationError({"detail": "Se esperaba un objeto JSON en el cuerpo de la solicitud."})
    rechazar_bytes_nul(request.data, "payload")
    return request.data


def _resolver_empresa_academia(request):
    visibles = get_empresas_visible(request.user)
    raw_emp = (
        request.headers.get("X-Empresa-ID")
        or request.query_params.get("id_empresa")
        or request.query_params.get("empresa")
        or (request.data.get("id_empresa") if isinstance(request.data, dict) else None)
    )
    if raw_emp not in (None, ""):
        uid = validar_uuid_param(str(raw_emp), "id_empresa")
        emp = visibles.filter(pk=uid).first()
        if emp is None:
            raise ValidationError({"id_empresa": "Empresa fuera del alcance del usuario."})
        return emp
    emp = get_empresa_primaria(request.user) or visibles.first()
    if emp is None:
        raise ValidationError({"id_empresa": "El usuario no tiene ninguna empresa activa asignada."})
    return emp


class AcademiaCatalogoView(APIView):
    """GET /api/academia/catalogo/ — Catálogo de rutas por rol/modulos_activos + progreso del usuario."""

    permission_classes = [permissions.IsAuthenticated, HasGranularAccess, HasActiveModulePermission]
    rbac_modulo = "core"
    modulo_activo = "academia"

    def get(self, request):
        for k, vals in request.query_params.lists():
            rechazar_bytes_nul(k, "query")
            for v in vals:
                rechazar_bytes_nul(v, k)
        empresa = _resolver_empresa_academia(request)
        incluir_inactivas = str(request.query_params.get("incluir_inactivas", "")).strip().lower() in (
            "1",
            "true",
            "yes",
        )
        return Response(
            obtener_catalogo_usuario(empresa, request.user, incluir_inactivas=incluir_inactivas),
            status=status.HTTP_200_OK,
        )


class AcademiaTableroEquipoView(APIView):
    """GET /api/academia/equipo/tablero/ — KPIs de adopción, leaderboard XP y matriz de certificaciones."""

    permission_classes = [permissions.IsAuthenticated, HasGranularAccess, HasActiveModulePermission]
    rbac_modulo = "core"
    modulo_activo = "academia"

    def get(self, request):
        for k, vals in request.query_params.lists():
            rechazar_bytes_nul(k, "query")
            for v in vals:
                rechazar_bytes_nul(v, k)
        empresa = _resolver_empresa_academia(request)
        if not tiene_permiso_gestion_academia(request.user, empresa):
            raise PermissionDenied(
                "Solo administradores o supervisores autorizados de Academia pueden consultar el tablero del equipo."
            )
        return Response(obtener_tablero_gerencial_equipo(empresa), status=status.HTTP_200_OK)


class AcademiaCertificadoPdfView(APIView):
    """GET /api/academia/certificados/{codigo_ruta}/pdf/ — Diploma oficial PDF ReportLab del usuario autenticado."""

    permission_classes = [permissions.IsAuthenticated, HasGranularAccess, HasActiveModulePermission]
    rbac_modulo = "core"
    modulo_activo = "academia"

    def get(self, request, codigo_ruta: str):
        rechazar_bytes_nul(codigo_ruta, "codigo_ruta")
        cod = str(codigo_ruta or "").strip().upper()
        if cod not in CODIGOS_RUTAS_OFICIALES:
            raise ValidationError({"codigo_ruta": f"Ruta '{codigo_ruta}' no reconocida en Academia Omni 360."})

        empresa = _resolver_empresa_academia(request)
        with rls.rls_tenant_context([empresa.pk]):
            progreso = (
                ProgresoRutaAcademia.objects.select_related("id_empresa", "usuario")
                .filter(
                    id_empresa=empresa,
                    usuario=request.user,
                    codigo_ruta=cod,
                    certificado_emitido=True,
                    activo=True,
                )
                .first()
            )
            if progreso is None:
                raise NotFound("Aún no cuentas con un certificado emitido para esta ruta en la empresa seleccionada.")
            pdf_bytes = generar_pdf_certificado_academia(progreso)
            filename = _safe_filename(f"certificado_{cod.lower()}_{progreso.codigo_certificado or 'omni360'}.pdf")

        response = HttpResponse(pdf_bytes, content_type="application/pdf")
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        return response


class _UUIDLookupMixin:
    """Valida que el parámetro de ruta sea un UUID bien formado antes de consultar el ORM."""

    lookup_value_regex = r"[0-9a-fA-F-]{36}"

    def _validar_lookup_uuid(self):
        lookup_kw = self.lookup_url_kwarg or self.lookup_field
        raw_val = self.kwargs.get(lookup_kw)
        if raw_val is not None:
            return validar_uuid_param(str(raw_val), self.lookup_field)
        return None

    def get_object(self):
        self._validar_lookup_uuid()
        return super().get_object()


class ConfiguracionAcademiaEmpresaViewSet(
    _UUIDLookupMixin,
    SoftDeleteModelMixin,
    ActiveFilterMixin,
    NulSafeFilterMixin,
    BaseModelViewSet,
):
    """Política corporativa de Academia Omni 360 por empresa (lectura abierta al tenant; escritura gerencial)."""

    queryset = ConfiguracionAcademiaEmpresa.objects.all()
    serializer_class = ConfiguracionAcademiaEmpresaSerializer
    rbac_modulo = "core"
    modulo_activo = "academia"
    ordering_fields = ["fecha_creacion", "fecha_actualizacion", "umbral_aprobacion_examen"]
    ordering = ["-fecha_creacion"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return ConfiguracionAcademiaEmpresa.objects.none()
        return (
            super()
            .get_queryset()
            .filter(id_empresa__in=get_empresas_visible(self.request.user))
            .order_by("-fecha_creacion")
        )

    def _verificar_escritura_gerencial(self, empresa) -> None:
        if not tiene_permiso_gestion_academia(self.request.user, empresa):
            raise PermissionDenied(
                "Solo administradores o supervisores de Academia pueden modificar las políticas de certificación."
            )

    def _obtener_configuracion_para_estado(self, request, pk=None) -> ConfiguracionAcademiaEmpresa:
        raw_pk = pk if pk is not None else self.kwargs.get(self.lookup_url_kwarg or self.lookup_field, "")
        cfg_uuid = validar_uuid_param(str(raw_pk), self.lookup_field)
        instancia = (
            ConfiguracionAcademiaEmpresa.objects.filter(
                pk=cfg_uuid,
                id_empresa__in=get_empresas_visible(request.user),
            )
            .select_related("id_empresa")
            .first()
        )
        if instancia is None:
            raise NotFound()
        self._verificar_escritura_gerencial(instancia.id_empresa)
        return instancia

    @action(detail=True, methods=["post"], url_path="activar", throttle_classes=[EscrituraRateThrottle])
    def activar(self, request, pk=None):
        self._obtener_configuracion_para_estado(request, pk=pk)
        return super().activar(request, pk=pk)

    @action(detail=True, methods=["post"], url_path="desactivar", throttle_classes=[EscrituraRateThrottle])
    def desactivar(self, request, pk=None):
        self._obtener_configuracion_para_estado(request, pk=pk)
        return super().desactivar(request, pk=pk)

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        data = _exigir_payload_dict(request)
        empresa = _resolver_empresa_academia(request)
        self._verificar_escritura_gerencial(empresa)
        serializer = self.get_serializer(data=data)
        serializer.is_valid(raise_exception=True)
        vals = serializer.validated_data
        try:
            with rls.rls_tenant_context([empresa.pk]):
                instancia, created = ConfiguracionAcademiaEmpresa.objects.update_or_create(
                    id_empresa=empresa,
                    defaults={
                        "umbral_aprobacion_examen": vals.get("umbral_aprobacion_examen", 85),
                        "exigir_certificacion_pos": vals.get("exigir_certificacion_pos", False),
                        "habilitar_misiones_reales": vals.get("habilitar_misiones_reales", True),
                        "activo": vals.get("activo", True),
                    },
                )
                instancia.full_clean()
                instancia.save()
        except (DjangoValidationError, IntegrityError, DataError, ValueError) as exc:
            raise ValidationError({"detail": str(exc)}) from exc

        out = self.get_serializer(instancia).data
        return Response(out, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)

    @transaction.atomic
    def perform_update(self, serializer):
        _exigir_payload_dict(self.request)
        instancia = self.get_object()
        self._verificar_escritura_gerencial(instancia.id_empresa)
        try:
            actualizada = serializer.save()
            actualizada.full_clean()
            actualizada.save()
        except (DjangoValidationError, IntegrityError, DataError, ValueError) as exc:
            raise ValidationError({"detail": str(exc)}) from exc

    def destroy(self, request, *args, **kwargs):
        instancia = self.get_object()
        self._verificar_escritura_gerencial(instancia.id_empresa)
        return super().destroy(request, *args, **kwargs)


class ProgresoAcademiaViewSet(_UUIDLookupMixin, NulSafeFilterMixin, BaseReadOnlyViewSet):
    """Consulta del progreso propio del usuario y registro de lecciones / simuladores sandbox."""

    queryset = ProgresoRutaAcademia.objects.all()
    serializer_class = ProgresoRutaAcademiaSerializer
    rbac_modulo = "core"
    modulo_activo = "academia"
    ordering_fields = ["puntos_xp", "porcentaje_avance", "fecha_actualizacion"]
    ordering = ["-puntos_xp"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return ProgresoRutaAcademia.objects.none()
        return ProgresoRutaAcademia.objects.filter(
            id_empresa__in=get_empresas_visible(self.request.user),
            usuario=self.request.user,
            activo=True,
        ).order_by("-puntos_xp", "codigo_ruta")

    @swagger_auto_schema(request_body=CompletarLeccionInputSerializer)
    @action(
        detail=False,
        methods=["post"],
        url_path="completar-leccion",
        throttle_classes=[EscrituraRateThrottle],
    )
    def completar_leccion(self, request):
        data = _exigir_payload_dict(request)
        empresa = _resolver_empresa_academia(request)
        ser = CompletarLeccionInputSerializer(data=data)
        ser.is_valid(raise_exception=True)
        try:
            res = completar_leccion_ruta(
                empresa=empresa,
                usuario=request.user,
                codigo_ruta=ser.validated_data["codigo_ruta"],
                codigo_leccion=ser.validated_data["codigo_leccion"],
            )
        except (AcademiaError, DjangoValidationError, IntegrityError, DataError, ValueError) as exc:
            raise ValidationError({"detail": str(exc)}) from exc
        return Response(res, status=status.HTTP_200_OK)

    @swagger_auto_schema(request_body=CompletarSimuladorInputSerializer)
    @action(
        detail=False,
        methods=["post"],
        url_path="completar-simulador",
        throttle_classes=[EscrituraRateThrottle],
    )
    def completar_simulador(self, request):
        data = _exigir_payload_dict(request)
        empresa = _resolver_empresa_academia(request)
        ser = CompletarSimuladorInputSerializer(data=data)
        ser.is_valid(raise_exception=True)
        try:
            res = completar_simulador_ruta(
                empresa=empresa,
                usuario=request.user,
                codigo_ruta=ser.validated_data["codigo_ruta"],
                codigo_simulador=ser.validated_data["codigo_simulador"],
                puntaje_obtenido=ser.validated_data["puntaje_obtenido"],
                datos_ejercicio=ser.validated_data.get("datos_ejercicio"),
            )
        except (AcademiaError, DjangoValidationError, IntegrityError, DataError, ValueError) as exc:
            raise ValidationError({"detail": str(exc)}) from exc
        return Response(res, status=status.HTTP_200_OK)


class MisionAcademiaViewSet(_UUIDLookupMixin, NulSafeFilterMixin, BaseReadOnlyViewSet):
    """Misiones prácticas Día 1 iniciadas y verificadas en servidor contra el ORM."""

    queryset = MisionPracticaUsuario.objects.all()
    serializer_class = MisionPracticaUsuarioSerializer
    rbac_modulo = "core"
    modulo_activo = "academia"
    ordering_fields = ["iniciada_en", "completada_en", "estado"]
    ordering = ["-iniciada_en"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return MisionPracticaUsuario.objects.none()
        return MisionPracticaUsuario.objects.filter(
            id_empresa__in=get_empresas_visible(self.request.user),
            usuario=self.request.user,
            activo=True,
        ).order_by("-iniciada_en")

    @swagger_auto_schema(request_body=MisionAccionInputSerializer)
    @action(
        detail=False,
        methods=["post"],
        url_path="iniciar",
        throttle_classes=[EscrituraRateThrottle],
    )
    def iniciar(self, request):
        data = _exigir_payload_dict(request)
        empresa = _resolver_empresa_academia(request)
        ser = MisionAccionInputSerializer(data=data)
        ser.is_valid(raise_exception=True)
        try:
            res = iniciar_mision_real(
                empresa=empresa,
                usuario=request.user,
                codigo_mision=ser.validated_data["codigo_mision"],
            )
        except (AcademiaError, DjangoValidationError, IntegrityError, DataError, ValueError) as exc:
            raise ValidationError({"detail": str(exc)}) from exc
        return Response(res, status=status.HTTP_200_OK)

    @swagger_auto_schema(request_body=MisionAccionInputSerializer)
    @action(
        detail=False,
        methods=["post"],
        url_path="verificar",
        throttle_classes=[EscrituraRateThrottle],
    )
    def verificar(self, request):
        data = _exigir_payload_dict(request)
        empresa = _resolver_empresa_academia(request)
        ser = MisionAccionInputSerializer(data=data)
        ser.is_valid(raise_exception=True)
        try:
            res = verificar_mision_real(
                empresa=empresa,
                usuario=request.user,
                codigo_mision=ser.validated_data["codigo_mision"],
            )
        except (AcademiaError, DjangoValidationError, IntegrityError, DataError, ValueError) as exc:
            raise ValidationError({"detail": str(exc)}) from exc
        return Response(res, status=status.HTTP_200_OK)


class SesionExamenAcademiaViewSet(_UUIDLookupMixin, NulSafeFilterMixin, BaseReadOnlyViewSet):
    """Examen final anti-trampa: baraja preguntas sin clave y califica 100 % en servidor."""

    queryset = SesionExamenAcademia.objects.all()
    serializer_class = SesionExamenAcademiaPublicSerializer
    rbac_modulo = "core"
    modulo_activo = "academia"
    ordering_fields = ["iniciada_en", "puntaje_porcentaje", "estado"]
    ordering = ["-iniciada_en"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return SesionExamenAcademia.objects.none()
        return SesionExamenAcademia.objects.filter(
            id_empresa__in=get_empresas_visible(self.request.user),
            usuario=self.request.user,
            activo=True,
        ).order_by("-iniciada_en")

    @swagger_auto_schema(request_body=IniciarExamenInputSerializer)
    @action(
        detail=False,
        methods=["post"],
        url_path="iniciar",
        throttle_classes=[EscrituraRateThrottle],
    )
    def iniciar(self, request):
        data = _exigir_payload_dict(request)
        empresa = _resolver_empresa_academia(request)
        ser = IniciarExamenInputSerializer(data=data)
        ser.is_valid(raise_exception=True)
        try:
            res = iniciar_examen_ruta(
                empresa=empresa,
                usuario=request.user,
                codigo_ruta=ser.validated_data["codigo_ruta"],
            )
        except (AcademiaError, DjangoValidationError, IntegrityError, DataError, ValueError) as exc:
            raise ValidationError({"detail": str(exc)}) from exc
        return Response(res, status=status.HTTP_201_CREATED)

    def _procesar_respuesta(self, request, pk: str, *, forzar_finalizar: bool = False):
        sesion_uuid = validar_uuid_param(str(pk), "id_sesion_examen")
        data = _exigir_payload_dict(request)
        empresa = _resolver_empresa_academia(request)
        ser = ResponderExamenInputSerializer(
            data=data,
            context={"forzar_finalizar": forzar_finalizar},
        )
        ser.is_valid(raise_exception=True)
        vals = ser.validated_data
        try:
            res = responder_examen_ruta(
                empresa=empresa,
                usuario=request.user,
                id_sesion_examen=sesion_uuid,
                respuestas=vals.get("respuestas"),
                indice_pregunta=vals.get("indice_pregunta"),
                opcion_elegida=vals.get("opcion_elegida"),
                finalizar=bool(forzar_finalizar or vals.get("finalizar", False)),
            )
        except PermissionError as exc:
            raise PermissionDenied(str(exc)) from exc
        except LookupError as exc:
            raise NotFound(str(exc)) from exc
        except (AcademiaError, DjangoValidationError, IntegrityError, DataError, ValueError) as exc:
            raise ValidationError({"detail": str(exc)}) from exc
        return Response(res, status=status.HTTP_200_OK)

    @swagger_auto_schema(request_body=ResponderExamenInputSerializer)
    @action(
        detail=True,
        methods=["post"],
        url_path="responder",
        throttle_classes=[EscrituraRateThrottle],
    )
    def responder(self, request, pk=None):
        return self._procesar_respuesta(request, pk)

    @swagger_auto_schema(request_body=ResponderExamenInputSerializer)
    @action(
        detail=True,
        methods=["post"],
        url_path="finalizar",
        throttle_classes=[EscrituraRateThrottle],
    )
    def finalizar(self, request, pk=None):
        return self._procesar_respuesta(request, pk, forzar_finalizar=True)
