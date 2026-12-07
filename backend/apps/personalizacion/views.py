import logging

from django.db import IntegrityError, transaction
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
    get_empresas_visible,
    resolver_empresa_activa,
    validar_uuid_param,
)

from .models import EntidadInstancia, PersonalizacionConfig, PropuestaCambioERP
from .serializers import (
    EntidadInstanciaSerializer,
    GenerarPropuestaInputSerializer,
    PersonalizacionConfigSerializer,
    PropuestaCambioERPSerializer,
)
from .studio_ia import (
    StudioError,
    aplicar_propuesta,
    aprobar_propuesta,
    generar_propuesta_desde_prompt,
    rechazar_propuesta,
    revertir_propuesta,
)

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

    @action(
        detail=True,
        methods=["post"],
        url_path="aprobar",
        throttle_classes=[*BaseReadOnlyViewSet.throttle_classes, EscrituraRateThrottle],
    )
    def aprobar(self, request, pk=None):
        prop = self.get_object()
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
        try:
            actualizada = aplicar_propuesta(prop, usuario=request.user)
            return Response(PropuestaCambioERPSerializer(actualizada).data, status=status.HTTP_200_OK)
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
        try:
            actualizada = revertir_propuesta(prop)
            return Response(PropuestaCambioERPSerializer(actualizada).data, status=status.HTTP_200_OK)
        except StudioError as exc:
            return domain_error_response(exc, status_code=status.HTTP_409_CONFLICT, key="detail")
