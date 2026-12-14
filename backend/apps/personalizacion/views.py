import json
import logging

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import DataError, IntegrityError, transaction
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from drf_yasg.utils import swagger_auto_schema
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response

from apps.core.exceptions import domain_error_response, unexpected_error_response
from apps.core.throttling import EscrituraRateThrottle
from apps.core.viewsets import (
    ActiveFilterMixin,
    BaseModelViewSet,
    BaseReadOnlyViewSet,
    NulSafeFilterMixin,
    SoftDeleteModelMixin,
    get_empresas_visible,
    resolver_empresa_activa,
    validar_uuid_param,
)

from .models import EntidadInstancia, PersonalizacionConfig, PropuestaCambioERP, ReporteDinamico, SuscripcionReporte
from .reportes_engine import (
    PRESETS_FECHA_CANONICOS,
    ReporteAccesoDenegadoError,
    ReporteDefinicionInvalidaError,
    cargar_plantillas_reportes,
    ejecutar_reporte_declarativo,
    invalidar_cache_reporte,
    listar_catalogo_modelos_reporte,
)
from .reportes_exporters import (
    _safe_filename,
    exportar_definicion_portable,
    importar_definicion_portable,
    renderizar_reporte_binario,
)
from .serializers import (
    EjecutarReporteInputSerializer,
    EntidadInstanciaSerializer,
    ExportarReporteInputSerializer,
    GenerarPropuestaInputSerializer,
    ImportarDefinicionReporteInputSerializer,
    PersonalizacionConfigSerializer,
    PrevisualizarDefinicionInputSerializer,
    PropuestaCambioERPSerializer,
    ReporteDinamicoSerializer,
    SuscripcionReporteSerializer,
)
from .studio_ia import (
    StudioError,
    aplicar_propuesta,
    aprobar_propuesta,
    generar_propuesta_desde_prompt,
    rechazar_propuesta,
    revertir_propuesta,
)
from .tasks import calcular_proxima_ejecucion_suscripcion, ejecutar_envio_suscripcion

logger = logging.getLogger("omni.personalizacion")


def _empresas(request):
    return get_empresas_visible(request.user)


class PersonalizacionConfigViewSet(NulSafeFilterMixin, BaseModelViewSet):
    queryset = PersonalizacionConfig.objects.all()
    serializer_class = PersonalizacionConfigSerializer
    modulo_activo = "personalizacion"
    lookup_value_regex = r"[0-9a-fA-F-]{36}"
    filterset_fields = ["activo", "id_empresa"]
    search_fields = ["descripcion"]
    ordering_fields = ["version", "fecha_creacion"]
    ordering = ["-version"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return PersonalizacionConfig.objects.none()
        # R-CODE-1
        return PersonalizacionConfig.objects.filter(id_empresa__in=_empresas(self.request))

    def get_object(self):
        lookup_url_kwarg = self.lookup_url_kwarg or self.lookup_field
        if lookup_url_kwarg in self.kwargs:
            validar_uuid_param(self.kwargs[lookup_url_kwarg], self.lookup_field)
        return super().get_object()

    @action(detail=False, methods=["get"])
    def activa(self, request):
        """Obtiene la configuración activa de la empresa del usuario"""
        empresa_id = request.query_params.get("empresa_id")
        filters_q = {"activo": True}
        if empresa_id:
            filters_q["id_empresa"] = validar_uuid_param(empresa_id, "empresa_id")

        config = self.get_queryset().filter(**filters_q).first()
        if not config:
            return Response({"error": "No hay configuración activa"}, status=status.HTTP_404_NOT_FOUND)

        serializer = self.get_serializer(config)
        return Response(serializer.data)

    @action(detail=True, methods=["post"])
    def activar(self, request, pk=None):
        """Activa esta versión de configuración y desactiva las demás de la misma empresa"""
        config = self.get_object()

        PersonalizacionConfig.objects.filter(id_empresa=config.id_empresa, activo=True).exclude(pk=config.pk).update(
            activo=False
        )

        config.activo = True
        config.save()

        serializer = self.get_serializer(config)
        return Response(serializer.data)

    @action(detail=False, methods=["get"])
    def historial(self, request):
        """Obtiene el historial de versiones de configuración"""
        empresa_id = request.query_params.get("empresa_id")
        filters_q = {}
        if empresa_id:
            filters_q["id_empresa"] = validar_uuid_param(empresa_id, "empresa_id")

        configs = self.get_queryset().filter(**filters_q).order_by("-version")
        serializer = self.get_serializer(configs, many=True)
        return Response(serializer.data)


class EntidadInstanciaViewSet(NulSafeFilterMixin, ActiveFilterMixin, BaseModelViewSet):
    """CRUD multi-tenant para instancias de entidades personalizadas L1–L3."""

    queryset = EntidadInstancia.objects.all()
    serializer_class = EntidadInstanciaSerializer
    modulo_activo = "personalizacion"
    lookup_value_regex = r"[0-9a-fA-F-]{36}"
    filterset_fields = ["nombre_entidad", "activo"]
    search_fields = ["nombre_entidad"]
    ordering_fields = ["nombre_entidad", "fecha_creacion", "fecha_modificacion"]
    ordering = ["-fecha_creacion"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return EntidadInstancia.objects.none()
        qs = super().get_queryset()
        return qs.select_related("id_empresa").filter(id_empresa__in=_empresas(self.request))

    def get_object(self):
        lookup_url_kwarg = self.lookup_url_kwarg or self.lookup_field
        if lookup_url_kwarg in self.kwargs:
            validar_uuid_param(self.kwargs[lookup_url_kwarg], self.lookup_field)
        return super().get_object()

    def perform_create(self, serializer):
        empresa = resolver_empresa_activa(self.request)
        if empresa is None:
            raise PermissionDenied("Sin empresa asignada.")
        try:
            with transaction.atomic():
                serializer.save(id_empresa=empresa)
        except IntegrityError as exc:
            raise ValidationError({"detail": "No se pudo guardar el registro por restricción de integridad."}) from exc

    def perform_update(self, serializer):
        try:
            with transaction.atomic():
                serializer.save()
        except IntegrityError as exc:
            raise ValidationError(
                {"detail": "No se pudo actualizar el registro por restricción de integridad."}
            ) from exc

    @action(detail=True, methods=["post"], url_path="activar")
    def activar(self, request, pk=None):
        uid = validar_uuid_param(pk, self.lookup_field)
        inst = get_object_or_404(
            EntidadInstancia.objects.select_related("id_empresa").filter(id_empresa__in=_empresas(self.request)),
            pk=uid,
        )
        if not inst.activo:
            inst.activo = True
            inst.save(update_fields=["activo", "fecha_modificacion"])
        return Response(self.get_serializer(inst).data, status=status.HTTP_200_OK)

    @action(detail=True, methods=["post"], url_path="desactivar")
    def desactivar(self, request, pk=None):
        inst = self.get_object()
        if inst.activo:
            inst.activo = False
            inst.save(update_fields=["activo", "fecha_modificacion"])
        return Response(self.get_serializer(inst).data, status=status.HTTP_200_OK)


class PropuestaCambioERPViewSet(NulSafeFilterMixin, BaseReadOnlyViewSet):
    """
    Omni Studio IA: propuestas L0–L4 gobernadas (generar, aprobar, rechazar, aplicar, revertir).

    Restringe ``PUT``/``PATCH``/``DELETE`` crudos para asegurar trazabilidad, preview,
    aprobación explícita y rollback atómico en 1 clic.
    """

    queryset = PropuestaCambioERP.objects.all()
    serializer_class = PropuestaCambioERPSerializer
    modulo_activo = "personalizacion"
    http_method_names = ["get", "post", "head", "options"]
    lookup_value_regex = r"[0-9a-fA-F-]{36}"
    filter_backends = [*BaseReadOnlyViewSet.filter_backends]
    filterset_fields = ["nivel", "riesgo", "estado"]
    search_fields = ["titulo", "prompt_usuario", "resumen_preview"]
    ordering_fields = ["fecha_creacion", "nivel", "riesgo", "estado"]
    ordering = ["-fecha_creacion"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return PropuestaCambioERP.objects.none()
        return PropuestaCambioERP.objects.select_related("id_empresa", "solicitado_por", "aprobado_por").filter(
            id_empresa__in=_empresas(self.request)
        )

    def get_object(self):
        lookup_url_kwarg = self.lookup_url_kwarg or self.lookup_field
        if lookup_url_kwarg in self.kwargs:
            validar_uuid_param(self.kwargs[lookup_url_kwarg], self.lookup_field)
        return super().get_object()

    @swagger_auto_schema(
        request_body=GenerarPropuestaInputSerializer,
        responses={201: PropuestaCambioERPSerializer},
    )
    @action(
        detail=False,
        methods=["post"],
        url_path="generar",
        throttle_classes=[*BaseReadOnlyViewSet.throttle_classes, EscrituraRateThrottle],
    )
    def generar(self, request):
        ser = GenerarPropuestaInputSerializer(data=request.data or {})
        ser.is_valid(raise_exception=True)
        empresa = resolver_empresa_activa(request)
        if empresa is None:
            raise PermissionDenied("Sin empresa asignada.")
        try:
            prop = generar_propuesta_desde_prompt(
                empresa,
                ser.validated_data["prompt"],
                usuario=request.user,
            )
            return Response(PropuestaCambioERPSerializer(prop).data, status=status.HTTP_201_CREATED)
        except StudioError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST, key="detail")
        except Exception as exc:  # noqa: BLE001
            return unexpected_error_response(
                exc,
                logger=logger,
                context="personalizacion.PropuestaCambioERP.generar",
                public_message="No se pudo generar la propuesta de cambio.",
            )

    def _assert_permiso_gobierno_propuesta(self, request, prop: PropuestaCambioERP) -> None:
        from apps.core.models import PoliticaAccesoRol, UsuarioRoles
        from apps.core.permissions import tiene_permiso_admin_empresa

        user = request.user
        if tiene_permiso_admin_empresa(user, prop.id_empresa):
            return
        rol_ids = list(
            UsuarioRoles.objects.filter(id_usuario=user, id_rol__activo=True)
            .filter(id_rol__id_empresa=prop.id_empresa)
            .values_list("id_rol_id", flat=True)
        )
        if (
            rol_ids
            and PoliticaAccesoRol.objects.filter(
                id_empresa=prop.id_empresa,
                id_rol_id__in=rol_ids,
                modulo="core",
                accion="APROBAR",
                permitido=True,
                activo=True,
            ).exists()
        ):
            return
        raise PermissionDenied("Solo administradores o aprobadores autorizados pueden gobernar propuestas de cambio.")

    @action(
        detail=True,
        methods=["post"],
        url_path="aprobar",
        throttle_classes=[*BaseReadOnlyViewSet.throttle_classes, EscrituraRateThrottle],
    )
    def aprobar(self, request, pk=None):
        prop = self.get_object()
        self._assert_permiso_gobierno_propuesta(request, prop)
        try:
            actualizada = aprobar_propuesta(prop, usuario=request.user)
            return Response(PropuestaCambioERPSerializer(actualizada).data, status=status.HTTP_200_OK)
        except StudioError as exc:
            return domain_error_response(exc, status_code=status.HTTP_409_CONFLICT, key="detail")

    @action(
        detail=True,
        methods=["post"],
        url_path="rechazar",
        throttle_classes=[*BaseReadOnlyViewSet.throttle_classes, EscrituraRateThrottle],
    )
    def rechazar(self, request, pk=None):
        prop = self.get_object()
        self._assert_permiso_gobierno_propuesta(request, prop)
        try:
            actualizada = rechazar_propuesta(prop)
            return Response(PropuestaCambioERPSerializer(actualizada).data, status=status.HTTP_200_OK)
        except StudioError as exc:
            return domain_error_response(exc, status_code=status.HTTP_409_CONFLICT, key="detail")

    @action(
        detail=True,
        methods=["post"],
        url_path="aplicar",
        throttle_classes=[*BaseReadOnlyViewSet.throttle_classes, EscrituraRateThrottle],
    )
    def aplicar(self, request, pk=None):
        prop = self.get_object()
        self._assert_permiso_gobierno_propuesta(request, prop)
        try:
            actualizada = aplicar_propuesta(prop, usuario=request.user)
            return Response(PropuestaCambioERPSerializer(actualizada).data, status=status.HTTP_200_OK)
        except ReporteAccesoDenegadoError as exc:
            raise PermissionDenied(str(exc)) from exc
        except StudioError as exc:
            return domain_error_response(exc, status_code=status.HTTP_409_CONFLICT, key="detail")
        except Exception as exc:  # noqa: BLE001
            return unexpected_error_response(
                exc,
                logger=logger,
                context="personalizacion.PropuestaCambioERP.aplicar",
                public_message="No se pudo aplicar la propuesta de cambio.",
            )

    @action(
        detail=True,
        methods=["post"],
        url_path="revertir",
        throttle_classes=[*BaseReadOnlyViewSet.throttle_classes, EscrituraRateThrottle],
    )
    def revertir(self, request, pk=None):
        prop = self.get_object()
        self._assert_permiso_gobierno_propuesta(request, prop)
        try:
            actualizada = revertir_propuesta(prop)
            return Response(PropuestaCambioERPSerializer(actualizada).data, status=status.HTTP_200_OK)
        except StudioError as exc:
            return domain_error_response(exc, status_code=status.HTTP_409_CONFLICT, key="detail")


def _exigir_dict_payload(request) -> dict:
    if request.data is None:
        return {}
    if not isinstance(request.data, dict):
        raise ValidationError({"detail": "El cuerpo de la petición debe ser un objeto JSON."})
    return request.data


class ReporteDinamicoViewSet(NulSafeFilterMixin, SoftDeleteModelMixin, ActiveFilterMixin, BaseModelViewSet):
    """
    Motor Universal Declarativo de Reportes Dinámicos IA (Plan 12 Ola D).
    Soporta catálogo de modelos/presets, plantillas ejecutivas en 1 clic, vista previa JSON
    cacheada, exportación binaria (XLSX, PDF, CSV, XML) y portabilidad JSON.
    """

    queryset = ReporteDinamico.objects.all()
    serializer_class = ReporteDinamicoSerializer
    modulo_activo = "personalizacion"
    lookup_value_regex = r"[0-9a-fA-F-]{36}"
    filterset_fields = ["categoria", "modelo_base", "formato_defecto", "es_plantilla_sistema", "activo"]
    search_fields = ["codigo", "nombre", "descripcion", "modelo_base"]
    ordering_fields = ["nombre", "codigo", "categoria", "fecha_creacion", "fecha_actualizacion"]
    ordering = ["nombre"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return ReporteDinamico.objects.none()
        qs = super().get_queryset()
        return qs.select_related("id_empresa", "creado_por").filter(id_empresa__in=_empresas(self.request))

    def get_object(self):
        lookup_url_kwarg = self.lookup_url_kwarg or self.lookup_field
        if lookup_url_kwarg in self.kwargs:
            validar_uuid_param(self.kwargs[lookup_url_kwarg], self.lookup_field)
        return super().get_object()

    def perform_create(self, serializer):
        empresa = resolver_empresa_activa(self.request)
        if empresa is None:
            raise PermissionDenied("Sin empresa asignada.")
        try:
            with transaction.atomic():
                serializer.save(
                    id_empresa=empresa,
                    creado_por=self.request.user if getattr(self.request.user, "is_authenticated", False) else None,
                )
        except (DjangoValidationError, IntegrityError, DataError) as exc:
            raise ValidationError(
                {"detail": "No se pudo crear el reporte dinámico (código duplicado o datos inválidos)."}
            ) from exc

    def perform_update(self, serializer):
        try:
            with transaction.atomic():
                inst = serializer.save()
                invalidar_cache_reporte(inst)
        except (DjangoValidationError, IntegrityError, DataError) as exc:
            raise ValidationError(
                {"detail": "No se pudo actualizar el reporte dinámico por restricción de integridad."}
            ) from exc

    @action(detail=False, methods=["get"], url_path="catalogo-modelos")
    def catalogo_modelos(self, request):
        empresa = resolver_empresa_activa(request)
        modelos = listar_catalogo_modelos_reporte(empresa=empresa, usuario=request.user)
        return Response(
            {
                "modelos": modelos,
                "presets_fecha": list(PRESETS_FECHA_CANONICOS),
                "formatos": ["XLSX", "PDF", "CSV", "XML"],
            },
            status=status.HTTP_200_OK,
        )

    @action(
        detail=False,
        methods=["post"],
        url_path="cargar-plantillas",
        throttle_classes=[*BaseModelViewSet.throttle_classes, EscrituraRateThrottle],
    )
    def cargar_plantillas(self, request):
        _exigir_dict_payload(request)
        empresa = resolver_empresa_activa(request)
        if empresa is None:
            raise PermissionDenied("Sin empresa asignada.")
        try:
            res = cargar_plantillas_reportes(empresa, usuario=request.user)
        except (ReporteDefinicionInvalidaError, DjangoValidationError, IntegrityError, DataError) as exc:
            raise ValidationError({"detail": str(exc)}) from exc
        return Response(res, status=status.HTTP_200_OK)

    @swagger_auto_schema(request_body=PrevisualizarDefinicionInputSerializer)
    @action(detail=False, methods=["post"], url_path="previsualizar-definicion")
    def previsualizar_definicion(self, request):
        payload = _exigir_dict_payload(request)
        ser = PrevisualizarDefinicionInputSerializer(data=payload)
        ser.is_valid(raise_exception=True)
        empresa = resolver_empresa_activa(request)
        if empresa is None:
            raise PermissionDenied("Sin empresa asignada.")
        try:
            resultado = ejecutar_reporte_declarativo(
                empresa=empresa,
                modelo_base=ser.validated_data["modelo_base"],
                definicion=ser.validated_data["definicion_json"],
                parametros_valores=ser.validated_data.get("parametros_valores") or {},
                usuario=request.user,
                usar_cache=False,
            )
            return Response(resultado, status=status.HTTP_200_OK)
        except ReporteAccesoDenegadoError as exc:
            raise PermissionDenied(str(exc)) from exc
        except (ReporteDefinicionInvalidaError, DjangoValidationError, IntegrityError, DataError) as exc:
            raise ValidationError({"detail": str(exc)}) from exc

    @swagger_auto_schema(request_body=EjecutarReporteInputSerializer)
    @action(detail=True, methods=["post"], url_path="ejecutar")
    def ejecutar(self, request, pk=None):
        reporte = self.get_object()
        payload = _exigir_dict_payload(request)
        ser = EjecutarReporteInputSerializer(data=payload)
        ser.is_valid(raise_exception=True)
        try:
            resultado = ejecutar_reporte_declarativo(
                empresa=reporte.id_empresa,
                modelo_base=reporte.modelo_base,
                definicion=reporte.definicion_json or {},
                parametros_valores=ser.validated_data.get("parametros_valores") or {},
                usuario=request.user,
                reporte_obj=reporte,
                usar_cache=bool(ser.validated_data.get("usar_cache", True)),
            )
            return Response(resultado, status=status.HTTP_200_OK)
        except ReporteAccesoDenegadoError as exc:
            raise PermissionDenied(str(exc)) from exc
        except (ReporteDefinicionInvalidaError, DjangoValidationError, IntegrityError, DataError) as exc:
            raise ValidationError({"detail": str(exc)}) from exc

    @swagger_auto_schema(methods=["post"], request_body=ExportarReporteInputSerializer)
    @action(detail=True, methods=["get", "post"], url_path="exportar")
    def exportar(self, request, pk=None):
        reporte = self.get_object()
        if request.method == "POST":
            payload = _exigir_dict_payload(request)
            ser = ExportarReporteInputSerializer(data=payload)
            ser.is_valid(raise_exception=True)
            formato = ser.validated_data.get("formato") or reporte.formato_defecto
            params_val = ser.validated_data.get("parametros_valores") or {}
        else:
            raw_fmt = str(request.query_params.get("formato") or reporte.formato_defecto).strip().upper()
            if "\x00" in raw_fmt:
                raise ValidationError({"formato": "Formato inválido."})
            formato = raw_fmt
            params_val = {}
            raw_params = request.query_params.get("parametros_valores")
            if raw_params:
                if "\x00" in raw_params:
                    raise ValidationError({"parametros_valores": "Parámetros inválidos."})
                try:
                    parsed = json.loads(raw_params)
                except ValueError as exc:
                    raise ValidationError({"parametros_valores": "JSON inválido."}) from exc
                if not isinstance(parsed, dict):
                    raise ValidationError({"parametros_valores": "Debe ser un objeto JSON."})
                params_val = parsed

        try:
            resultado = ejecutar_reporte_declarativo(
                empresa=reporte.id_empresa,
                modelo_base=reporte.modelo_base,
                definicion=reporte.definicion_json or {},
                parametros_valores=params_val,
                usuario=request.user,
                reporte_obj=reporte,
                usar_cache=True,
            )
            binario, mimetype, filename = renderizar_reporte_binario(
                formato,
                resultado,
                empresa=reporte.id_empresa,
                reporte_obj=reporte,
            )
        except ReporteAccesoDenegadoError as exc:
            raise PermissionDenied(str(exc)) from exc
        except (ReporteDefinicionInvalidaError, DjangoValidationError, IntegrityError, DataError) as exc:
            raise ValidationError({"detail": str(exc)}) from exc

        resp = HttpResponse(binario, content_type=mimetype)
        resp["Content-Disposition"] = f'attachment; filename="{_safe_filename(filename, filename.rsplit(".", 1)[-1])}"'
        return resp

    @action(detail=True, methods=["get"], url_path="exportar-definicion")
    def exportar_definicion(self, request, pk=None):
        reporte = self.get_object()
        try:
            doc = exportar_definicion_portable(reporte)
        except ReporteDefinicionInvalidaError as exc:
            raise ValidationError({"detail": str(exc)}) from exc
        raw_bytes = json.dumps(doc, ensure_ascii=False, indent=2).encode("utf-8")
        fname = _safe_filename(f"reporte_{reporte.codigo}_definicion", "json")
        resp = HttpResponse(raw_bytes, content_type="application/json; charset=utf-8")
        resp["Content-Disposition"] = f'attachment; filename="{fname}"'
        return resp

    @swagger_auto_schema(
        request_body=ImportarDefinicionReporteInputSerializer,
        responses={201: ReporteDinamicoSerializer},
    )
    @action(
        detail=False,
        methods=["post"],
        url_path="importar-definicion",
        throttle_classes=[*BaseModelViewSet.throttle_classes, EscrituraRateThrottle],
    )
    def importar_definicion(self, request):
        payload = _exigir_dict_payload(request)
        if "definicion" in payload:
            ser = ImportarDefinicionReporteInputSerializer(data=payload)
            ser.is_valid(raise_exception=True)
            doc_importar = ser.validated_data["definicion"]
            sobrescribir = bool(ser.validated_data.get("sobrescribir", False))
        else:
            doc_importar = payload
            sobrescribir = bool(payload.get("sobrescribir", False))

        empresa = resolver_empresa_activa(request)
        if empresa is None:
            raise PermissionDenied("Sin empresa asignada.")
        try:
            with transaction.atomic():
                reporte = importar_definicion_portable(
                    empresa,
                    doc_importar,
                    usuario=request.user,
                    sobrescribir=sobrescribir,
                )
            return Response(self.get_serializer(reporte).data, status=status.HTTP_201_CREATED)
        except ReporteAccesoDenegadoError as exc:
            raise PermissionDenied(str(exc)) from exc
        except (ReporteDefinicionInvalidaError, DjangoValidationError, IntegrityError, DataError) as exc:
            raise ValidationError({"detail": str(exc)}) from exc


class SuscripcionReporteViewSet(NulSafeFilterMixin, SoftDeleteModelMixin, ActiveFilterMixin, BaseModelViewSet):
    """
    Programación automática y despacho inmediato de Reportes Dinámicos por correo (Plan 12 Ola D).
    """

    queryset = SuscripcionReporte.objects.all()
    serializer_class = SuscripcionReporteSerializer
    modulo_activo = "personalizacion"
    lookup_value_regex = r"[0-9a-fA-F-]{36}"
    filterset_fields = ["reporte", "frecuencia", "formato", "activo"]
    search_fields = ["nombre", "reporte__nombre", "reporte__codigo"]
    ordering_fields = ["proxima_ejecucion_en", "ultima_ejecucion_en", "fecha_creacion", "nombre"]
    ordering = ["proxima_ejecucion_en", "-fecha_creacion"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return SuscripcionReporte.objects.none()
        qs = super().get_queryset()
        return qs.select_related("id_empresa", "reporte", "creado_por").filter(id_empresa__in=_empresas(self.request))

    def get_object(self):
        lookup_url_kwarg = self.lookup_url_kwarg or self.lookup_field
        if lookup_url_kwarg in self.kwargs:
            validar_uuid_param(self.kwargs[lookup_url_kwarg], self.lookup_field)
        return super().get_object()

    def perform_create(self, serializer):
        empresa = resolver_empresa_activa(self.request)
        if empresa is None:
            raise PermissionDenied("Sin empresa asignada.")
        reporte = serializer.validated_data["reporte"]
        if reporte.id_empresa_id != empresa.pk:
            raise ValidationError({"reporte": "El reporte seleccionado no pertenece a la empresa activa."})
        proxima = calcular_proxima_ejecucion_suscripcion(
            frecuencia=serializer.validated_data.get("frecuencia", "SEMANAL"),
            hora_envio=serializer.validated_data.get("hora_envio", 8),
            minuto_envio=serializer.validated_data.get("minuto_envio", 0),
            dia_semana=serializer.validated_data.get("dia_semana"),
            dia_mes=serializer.validated_data.get("dia_mes"),
            empresa=empresa,
        )
        try:
            with transaction.atomic():
                serializer.save(
                    id_empresa=empresa,
                    proxima_ejecucion_en=proxima,
                    creado_por=self.request.user if getattr(self.request.user, "is_authenticated", False) else None,
                )
        except (DjangoValidationError, IntegrityError, DataError) as exc:
            raise ValidationError({"detail": "No se pudo guardar la suscripción de reporte."}) from exc

    def perform_update(self, serializer):
        inst = serializer.instance
        empresa = inst.id_empresa
        proxima = calcular_proxima_ejecucion_suscripcion(
            frecuencia=serializer.validated_data.get("frecuencia", inst.frecuencia),
            hora_envio=serializer.validated_data.get("hora_envio", inst.hora_envio),
            minuto_envio=serializer.validated_data.get("minuto_envio", inst.minuto_envio),
            dia_semana=serializer.validated_data.get("dia_semana", inst.dia_semana),
            dia_mes=serializer.validated_data.get("dia_mes", inst.dia_mes),
            empresa=empresa,
        )
        try:
            with transaction.atomic():
                serializer.save(proxima_ejecucion_en=proxima)
        except (DjangoValidationError, IntegrityError, DataError) as exc:
            raise ValidationError({"detail": "No se pudo actualizar la suscripción de reporte."}) from exc

    @action(
        detail=True,
        methods=["post"],
        url_path="enviar-ahora",
        throttle_classes=[*BaseModelViewSet.throttle_classes, EscrituraRateThrottle],
    )
    def enviar_ahora(self, request, pk=None):
        _exigir_dict_payload(request)
        suscripcion = self.get_object()
        try:
            res = ejecutar_envio_suscripcion(
                suscripcion,
                usuario=request.user,
                actualizar_proxima=False,
            )
            return Response(res, status=status.HTTP_200_OK)
        except ReporteAccesoDenegadoError as exc:
            raise PermissionDenied(str(exc)) from exc
        except ReporteDefinicionInvalidaError as exc:
            raise ValidationError({"detail": str(exc)}) from exc
        except Exception as exc:  # noqa: BLE001
            return unexpected_error_response(
                exc,
                logger=logger,
                context="personalizacion.SuscripcionReporte.enviar_ahora",
                public_message="No se pudo enviar el reporte por correo.",
            )
