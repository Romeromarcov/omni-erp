"""Vistas API para Logística TMS Inteligente, PDFs de Galpón, Cumplimiento Vial, QR/PIN, Devoluciones en Puerta y Mapa (Plan 12 Ola C)."""

from __future__ import annotations

from django.core.exceptions import ValidationError as DjangoValidationError
from django.http import HttpResponse
from drf_yasg.utils import no_body, swagger_auto_schema
from rest_framework import filters, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView

from apps.almacenes.models import Almacen
from apps.core.exceptions import domain_error_response
from apps.core.idempotency import idempotent
from apps.core.permissions import HasActiveModulePermission, HasGranularAccess
from apps.core.rls import rls_bypass
from apps.core.serializer_mixins import TenantFKScopeMixin
from apps.core.throttling import EscrituraRateThrottle
from apps.core.viewsets import (
    ActiveFilterMixin,
    BaseModelViewSet,
    EmpresaInjectMixin,
    NulSafeFilterMixin,
    get_empresa_primaria,
    get_empresas_visible,
    validar_uuid_param,
)
from apps.crm.models import Cliente
from apps.ventas.models import FacturaFiscal

from .delivery_externo import DeliveryExternoError, obtener_proveedor_delivery
from .models import (
    CausalNovedadDespacho,
    Conductor,
    Despacho,
    DevolucionPuertaRuta,
    ParadaEntrega,
    RutaDespacho,
    TarifaFlete,
    Vehiculo,
    ZonaLogistica,
)
from .pdf_ruta import _safe_filename, generar_pdf_consolidado_carga, generar_pdf_manifiesto_ruta
from .serializers_tms import (
    ActualizarGPSVehiculoInputSerializer,
    CausalNovedadDespachoSerializer,
    CerrarRutaInputSerializer,
    ConductorSerializer,
    ConfigurarPinConductorInputSerializer,
    ConfirmarRecepcionDevolucionInputSerializer,
    CotizarDeliveryInputSerializer,
    DevolucionPuertaRutaSerializer,
    EmitirGuiaSeniatInputSerializer,
    GenerarAccesoQrRutaInputSerializer,
    IniciarRutaTMSInputSerializer,
    OptimizarVRPInputSerializer,
    ParadaEntregaSerializer,
    RegistrarDevolucionPuertaInputSerializer,
    RegistrarEPODInputSerializer,
    RutaDespachoSerializer,
    SolicitarDeliveryRutaInputSerializer,
    TarifaFleteSerializer,
    VehiculoSerializer,
    ZonaLogisticaSerializer,
)
from .services_tms import (
    CumplimientoVialError,
    TMSError,
    actualizar_gps_vehiculo,
    cancelar_ruta_despacho,
    cargar_catalogo_causales_despacho,
    cerrar_ruta_despacho,
    configurar_pin_conductor,
    confirmar_recepcion_devolucion_puerta,
    consolidar_paradas_mismo_cliente,
    consultar_tracking_delivery_ruta,
    emitir_guia_despacho_seniat,
    generar_acceso_qr_ruta,
    generar_payload_tracking_whatsapp,
    iniciar_ruta_despacho,
    listar_facturas_retornables_cliente,
    obtener_geometria_mapa_ruta,
    registrar_devolucion_puerta_ruta,
    registrar_epod_parada,
    solicitar_delivery_externo_ruta,
    torre_control_tms,
    validar_cumplimiento_vial_ruta,
)
from .services_vrp import VRPError, optimizar_rutas_vrp


def _no_nul(valor: str | None, campo: str) -> str | None:
    if valor is None or valor == "":
        return None
    if "\x00" in str(valor):
        raise ValidationError({campo: "Parámetro inválido."})
    return str(valor).strip()


def _resolver_empresa(request):
    visibles = get_empresas_visible(request.user)
    raw_emp = request.data.get("id_empresa") if isinstance(request.data, dict) else None
    raw_emp = raw_emp or request.query_params.get("empresa")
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


class _SoftDeleteTMSMixin:
    def perform_destroy(self, instance):
        instance.activo = False
        instance.save(update_fields=["activo", "fecha_actualizacion"])


class ZonaLogisticaViewSet(
    NulSafeFilterMixin,
    ActiveFilterMixin,
    EmpresaInjectMixin,
    _SoftDeleteTMSMixin,
    BaseModelViewSet,
):
    queryset = ZonaLogistica.objects.all()
    serializer_class = ZonaLogisticaSerializer
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["codigo", "nombre", "ciudad", "estado_provincia"]
    ordering_fields = ["codigo", "nombre", "tarifa_base_usd", "fecha_creacion"]
    ordering = ["nombre"]

    def get_queryset(self):
        return super().get_queryset().filter(id_empresa__in=get_empresas_visible(self.request.user))


class TarifaFleteViewSet(
    NulSafeFilterMixin,
    ActiveFilterMixin,
    EmpresaInjectMixin,
    _SoftDeleteTMSMixin,
    BaseModelViewSet,
):
    queryset = TarifaFlete.objects.all()
    serializer_class = TarifaFleteSerializer
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["id_zona__nombre", "tipo_calculo"]
    ordering_fields = ["tipo_calculo", "monto_base_usd", "fecha_creacion"]
    ordering = ["-fecha_creacion"]

    def get_queryset(self):
        qs = (
            super()
            .get_queryset()
            .filter(id_empresa__in=get_empresas_visible(self.request.user))
            .select_related("id_zona")
        )
        zona_id = self.request.query_params.get("zona")
        if zona_id:
            qs = qs.filter(id_zona_id=validar_uuid_param(zona_id, "zona"))
        return qs


class VehiculoViewSet(
    NulSafeFilterMixin,
    ActiveFilterMixin,
    EmpresaInjectMixin,
    _SoftDeleteTMSMixin,
    BaseModelViewSet,
):
    queryset = Vehiculo.objects.all()
    serializer_class = VehiculoSerializer
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["placa", "marca_modelo", "tipo_vehiculo"]
    ordering_fields = ["placa", "estado", "capacidad_kg", "fecha_creacion"]
    ordering = ["placa"]

    def get_queryset(self):
        qs = super().get_queryset().filter(id_empresa__in=get_empresas_visible(self.request.user))
        estado = _no_nul(self.request.query_params.get("estado"), "estado")
        if estado:
            qs = qs.filter(estado=estado.upper())
        return qs

    @swagger_auto_schema(request_body=ActualizarGPSVehiculoInputSerializer)
    @idempotent(scope="despacho:actualizar_gps")
    @action(
        detail=True,
        methods=["post"],
        url_path="actualizar-gps",
        throttle_classes=[*BaseModelViewSet.throttle_classes, EscrituraRateThrottle],
    )
    def actualizar_gps(self, request, pk=None):
        """Actualiza las coordenadas GPS actuales del vehículo."""
        veh = self.get_object()
        ser = ActualizarGPSVehiculoInputSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        vd = ser.validated_data
        try:
            upd = actualizar_gps_vehiculo(veh, latitud=vd["latitud"], longitud=vd["longitud"])
        except TMSError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST, key="detail")
        return Response(VehiculoSerializer(upd, context={"request": request}).data)


class ConductorViewSet(
    NulSafeFilterMixin,
    ActiveFilterMixin,
    EmpresaInjectMixin,
    _SoftDeleteTMSMixin,
    BaseModelViewSet,
):
    queryset = Conductor.objects.all()
    serializer_class = ConductorSerializer
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["nombre_completo", "cedula", "telefono"]
    ordering_fields = ["nombre_completo", "disponible", "fecha_creacion"]
    ordering = ["nombre_completo"]

    def get_queryset(self):
        return (
            super()
            .get_queryset()
            .filter(id_empresa__in=get_empresas_visible(self.request.user))
            .select_related("id_vehiculo_asignado")
        )

    @swagger_auto_schema(request_body=ConfigurarPinConductorInputSerializer)
    @idempotent(scope="despacho:configurar_pin_conductor")
    @action(
        detail=True,
        methods=["post"],
        url_path="configurar-pin",
        throttle_classes=[*BaseModelViewSet.throttle_classes, EscrituraRateThrottle],
    )
    def configurar_pin(self, request, pk=None):
        """Asigna o rota el PIN numérico de 6 dígitos del conductor para acceso ligero por QR."""
        conductor = self.get_object()
        ser = ConfigurarPinConductorInputSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        try:
            upd = configurar_pin_conductor(conductor, pin=ser.validated_data["pin"])
        except TMSError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST, key="detail")
        return Response(
            {
                "id_conductor": str(upd.pk),
                "nombre_completo": upd.nombre_completo,
                "pin_configurado": upd.pin_configurado,
                "intentos_fallidos_pin": upd.intentos_fallidos_pin,
                "bloqueado_pin_hasta": upd.bloqueado_pin_hasta,
            },
            status=status.HTTP_200_OK,
        )


class RutaDespachoViewSet(NulSafeFilterMixin, ActiveFilterMixin, EmpresaInjectMixin, BaseModelViewSet):
    queryset = RutaDespacho.objects.all()
    serializer_class = RutaDespachoSerializer
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["codigo", "referencia_delivery_externo", "guia_numero_control", "numeros_precinto"]
    ordering_fields = ["fecha_ruta", "codigo", "estado", "distancia_estimada_km", "fecha_creacion"]
    ordering = ["-fecha_ruta", "-fecha_creacion"]

    def get_queryset(self):
        qs = (
            super()
            .get_queryset()
            .filter(id_empresa__in=get_empresas_visible(self.request.user))
            .select_related("id_almacen_origen", "id_vehiculo", "id_conductor", "id_zona", "id_empresa")
            .prefetch_related("paradas__id_despacho__detalles__id_producto")
        )
        estado = _no_nul(self.request.query_params.get("estado"), "estado")
        if estado:
            qs = qs.filter(estado=estado.upper())
        return qs

    def perform_update(self, serializer):
        if serializer.instance.estado != "PLANIFICADA":
            raise ValidationError({"estado": f"No se puede editar una ruta en estado {serializer.instance.estado}."})
        super().perform_update(serializer)

    def perform_destroy(self, instance):
        if instance.estado != "PLANIFICADA":
            raise ValidationError({"estado": f"No se puede eliminar una ruta en estado {instance.estado}."})
        instance.activo = False
        instance.save(update_fields=["activo", "fecha_actualizacion"])

    @swagger_auto_schema(request_body=OptimizarVRPInputSerializer)
    @idempotent(scope="despacho:optimizar_vrp")
    @action(
        detail=False,
        methods=["post"],
        url_path="optimizar-vrp",
        throttle_classes=[*BaseModelViewSet.throttle_classes, EscrituraRateThrottle],
    )
    def optimizar_vrp(self, request):
        """Optimiza rutas multi-vehículo por capacidad y distancia geodésica (NN + 2-opt)."""
        ser = OptimizarVRPInputSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        vd = ser.validated_data
        empresa = _resolver_empresa(request)

        alm = Almacen.objects.filter(pk=vd["id_almacen_origen"], id_empresa=empresa, activo=True).first()
        if alm is None:
            return Response({"id_almacen_origen": "Almacén no encontrado."}, status=status.HTTP_404_NOT_FOUND)

        zona = None
        if vd.get("id_zona"):
            zona = ZonaLogistica.objects.filter(pk=vd["id_zona"], id_empresa=empresa, activo=True).first()
            if zona is None:
                return Response({"id_zona": "Zona logística no encontrada."}, status=status.HTTP_404_NOT_FOUND)

        despachos = list(Despacho.objects.filter(id_empresa=empresa, pk__in=vd["despachos"], activo=True))
        if len(despachos) != len(set(vd["despachos"])):
            return Response(
                {"despachos": "Uno o más despachos no existen en la empresa."}, status=status.HTTP_404_NOT_FOUND
            )

        vehiculos = list(Vehiculo.objects.filter(id_empresa=empresa, pk__in=vd["vehiculos"], activo=True))
        if len(vehiculos) != len(set(vd["vehiculos"])):
            return Response(
                {"vehiculos": "Uno o más vehículos no existen en la empresa."}, status=status.HTTP_404_NOT_FOUND
            )

        try:
            res = optimizar_rutas_vrp(
                empresa=empresa,
                almacen_origen=alm,
                despachos=despachos,
                vehiculos=vehiculos,
                origen_lat=vd["origen_lat"],
                origen_lng=vd["origen_lng"],
                fecha_ruta=vd.get("fecha_ruta"),
                factor_trafico=vd["factor_trafico"],
                zona=zona,
            )
        except VRPError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST, key="detail")

        return Response(
            {
                "rutas_creadas": res["rutas_creadas"],
                "despachos_asignados": res["despachos_asignados"],
                "despachos_no_asignados": res["despachos_no_asignados"],
                "rutas": RutaDespachoSerializer(res["rutas"], many=True, context={"request": request}).data,
            },
            status=status.HTTP_201_CREATED,
        )

    @swagger_auto_schema(request_body=IniciarRutaTMSInputSerializer)
    @idempotent(scope="despacho:iniciar_ruta")
    @action(
        detail=True,
        methods=["post"],
        url_path="iniciar",
        throttle_classes=[*BaseModelViewSet.throttle_classes, EscrituraRateThrottle],
    )
    def iniciar(self, request, pk=None):
        """Inicia una ruta PLANIFICADA pasando sus despachos a EN_RUTA y verificando cumplimiento vial."""
        ruta = self.get_object()
        ser = IniciarRutaTMSInputSerializer(data=request.data or {})
        ser.is_valid(raise_exception=True)
        try:
            upd = iniciar_ruta_despacho(
                ruta,
                request.user,
                bloquear_si_vencido=ser.validated_data.get("bloquear_si_vencido", False),
            )
        except (CumplimientoVialError, TMSError, DjangoValidationError) as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST, key="detail")
        return Response(RutaDespachoSerializer(upd, context={"request": request}).data)

    @action(detail=True, methods=["get"], url_path="verificar-cumplimiento")
    def verificar_cumplimiento(self, request, pk=None):
        """Verifica vigencias de licencia, certificado médico, RCV, SADA e INTT antes de salir."""
        ruta = self.get_object()
        res = validar_cumplimiento_vial_ruta(ruta, persistir=True)
        return Response(res, status=status.HTTP_200_OK)

    @swagger_auto_schema(request_body=no_body)
    @idempotent(scope="despacho:consolidar_paradas")
    @action(
        detail=True,
        methods=["post"],
        url_path="consolidar-paradas-cliente",
        throttle_classes=[*BaseModelViewSet.throttle_classes, EscrituraRateThrottle],
    )
    def consolidar_paradas_cliente(self, request, pk=None):
        """Reagrupa consecutivamente paradas del mismo cliente/dirección en la ruta."""
        ruta = self.get_object()
        try:
            upd = consolidar_paradas_mismo_cliente(ruta)
        except TMSError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST, key="detail")
        return Response(RutaDespachoSerializer(upd, context={"request": request}).data)

    @swagger_auto_schema(request_body=GenerarAccesoQrRutaInputSerializer)
    @idempotent(scope="despacho:generar_acceso_qr")
    @action(
        detail=True,
        methods=["post"],
        url_path="generar-acceso-qr",
        throttle_classes=[*BaseModelViewSet.throttle_classes, EscrituraRateThrottle],
    )
    def generar_acceso_qr(self, request, pk=None):
        """Genera un token criptográfico efímero de acceso QR al portal ligero del chofer."""
        ruta = self.get_object()
        ser = GenerarAccesoQrRutaInputSerializer(data=request.data or {})
        ser.is_valid(raise_exception=True)
        vd = ser.validated_data
        try:
            res = generar_acceso_qr_ruta(
                ruta,
                ttl_horas=vd["ttl_horas"],
                base_url=vd["base_url"],
            )
        except TMSError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST, key="detail")
        return Response(res, status=status.HTTP_200_OK)

    @action(detail=True, methods=["get"], url_path="manifiesto-pdf")
    def manifiesto_pdf(self, request, pk=None):
        """Descarga PDF de Guía / Manifiesto Consolidado de Ruta con QR, precintos y triple firma."""
        ruta = self.get_object()
        base_url = _no_nul(request.query_params.get("base_url"), "base_url") or ""
        if base_url and not base_url.startswith(("https://", "http://")):
            raise ValidationError({"base_url": "La 'base_url' debe iniciar con http:// o https://."})
        pdf_bytes = generar_pdf_manifiesto_ruta(ruta, base_url=base_url)
        fname = _safe_filename(f"manifiesto_ruta_{ruta.codigo}.pdf")
        resp = HttpResponse(pdf_bytes, content_type="application/pdf")
        resp["Content-Disposition"] = f'inline; filename="{fname}"'
        return resp

    @action(detail=True, methods=["get"], url_path="consolidado-carga-pdf")
    def consolidado_carga_pdf(self, request, pk=None):
        """Descarga PDF de Resumen Consolidado de Carga del Camión (Picking por SKU + Code128)."""
        ruta = self.get_object()
        pdf_bytes = generar_pdf_consolidado_carga(ruta)
        fname = _safe_filename(f"consolidado_carga_{ruta.codigo}.pdf")
        resp = HttpResponse(pdf_bytes, content_type="application/pdf")
        resp["Content-Disposition"] = f'inline; filename="{fname}"'
        return resp

    @action(detail=True, methods=["get"], url_path="mapa-ruta")
    def mapa_ruta(self, request, pk=None):
        """Retorna geometría de ruta (OSRM con caché + anti-SSRF o fallback Haversine) y marcadores."""
        ruta = self.get_object()
        usar_osrm = (_no_nul(request.query_params.get("usar_osrm"), "usar_osrm") or "").lower() in {
            "1",
            "true",
            "si",
        }
        forzar = (_no_nul(request.query_params.get("forzar_recalculo"), "forzar_recalculo") or "").lower() in {
            "1",
            "true",
        }
        osrm_url = _no_nul(request.query_params.get("osrm_url"), "osrm_url")
        try:
            payload = obtener_geometria_mapa_ruta(
                ruta,
                usar_osrm=usar_osrm,
                osrm_base_url=osrm_url,
                forzar_recalculo=forzar,
            )
        except TMSError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST, key="detail")
        return Response(payload, status=status.HTTP_200_OK)

    @swagger_auto_schema(request_body=no_body)
    @idempotent(scope="despacho:cancelar_ruta")
    @action(
        detail=True,
        methods=["post"],
        url_path="cancelar",
        throttle_classes=[*BaseModelViewSet.throttle_classes, EscrituraRateThrottle],
    )
    def cancelar(self, request, pk=None):
        """Cancela una ruta en estado PLANIFICADA."""
        ruta = self.get_object()
        try:
            upd = cancelar_ruta_despacho(ruta)
        except TMSError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST, key="detail")
        return Response(RutaDespachoSerializer(upd, context={"request": request}).data)

    @swagger_auto_schema(request_body=CerrarRutaInputSerializer)
    @idempotent(scope="despacho:cerrar_ruta")
    @action(
        detail=True,
        methods=["post"],
        url_path="cerrar",
        throttle_classes=[*BaseModelViewSet.throttle_classes, EscrituraRateThrottle],
    )
    def cerrar(self, request, pk=None):
        """Cierra la ruta TMS, libera el vehículo y actualiza kilometraje/odómetro en Flota."""
        ruta = self.get_object()
        ser = CerrarRutaInputSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        vd = ser.validated_data
        try:
            upd = cerrar_ruta_despacho(
                ruta,
                request.user,
                kilometraje_final=vd.get("kilometraje_final"),
                observaciones=vd.get("observaciones", ""),
            )
        except TMSError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST, key="detail")
        return Response(RutaDespachoSerializer(upd, context={"request": request}).data)

    @swagger_auto_schema(request_body=CotizarDeliveryInputSerializer)
    @action(
        detail=False,
        methods=["post"],
        url_path="cotizar-delivery",
        throttle_classes=[*BaseModelViewSet.throttle_classes, EscrituraRateThrottle],
    )
    def cotizar_delivery(self, request):
        """Cotiza tarifa y ETA con proveedor externo (Uber Direct / Ridery / Yummy / Simulado)."""
        ser = CotizarDeliveryInputSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        vd = ser.validated_data
        try:
            adapter = obtener_proveedor_delivery(vd["proveedor"])
            res = adapter.cotizar(
                origen_lat=vd["origen_lat"],
                origen_lng=vd["origen_lng"],
                destino_lat=vd["destino_lat"],
                destino_lng=vd["destino_lng"],
                peso_kg=vd["peso_kg"],
            )
        except DeliveryExternoError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST, key="detail")
        return Response(res, status=status.HTTP_200_OK)

    @swagger_auto_schema(request_body=SolicitarDeliveryRutaInputSerializer)
    @idempotent(scope="despacho:solicitar_delivery")
    @action(
        detail=True,
        methods=["post"],
        url_path="solicitar-delivery",
        throttle_classes=[*BaseModelViewSet.throttle_classes, EscrituraRateThrottle],
    )
    def solicitar_delivery(self, request, pk=None):
        """Asigna un envío en vivo con proveedor de delivery externo a la ruta."""
        ruta = self.get_object()
        ser = SolicitarDeliveryRutaInputSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        vd = ser.validated_data
        try:
            res = solicitar_delivery_externo_ruta(
                ruta,
                proveedor_codigo=vd["proveedor"],
                destino_lat=vd["destino_lat"],
                destino_lng=vd["destino_lng"],
                direccion_destino=vd["direccion_destino"],
            )
        except TMSError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST, key="detail")
        return Response(res, status=status.HTTP_200_OK)

    @action(detail=True, methods=["get"], url_path="tracking-delivery")
    def tracking_delivery(self, request, pk=None):
        """Consulta el estado del tracking en el proveedor de delivery externo."""
        ruta = self.get_object()
        try:
            res = consultar_tracking_delivery_ruta(ruta)
        except TMSError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST, key="detail")
        return Response(res, status=status.HTTP_200_OK)

    @swagger_auto_schema(request_body=EmitirGuiaSeniatInputSerializer)
    @idempotent(scope="despacho:emitir_guia_seniat")
    @action(
        detail=True,
        methods=["post"],
        url_path="emitir-guia-seniat",
        throttle_classes=[*BaseModelViewSet.throttle_classes, EscrituraRateThrottle],
    )
    def emitir_guia_seniat(self, request, pk=None):
        """Emite Guía de Despacho Digital SENIAT desde la ruta vía Imprenta Digital."""
        ruta = self.get_object()
        ser = EmitirGuiaSeniatInputSerializer(data=request.data or {})
        ser.is_valid(raise_exception=True)
        try:
            res = emitir_guia_despacho_seniat(ruta, proveedor=ser.validated_data["proveedor"])
        except TMSError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST, key="detail")
        return Response(res, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=["get"], url_path="torre-control")
    def torre_control(self, request):
        """Snapshot de torre de control logística en vivo para mapa GPS y KPIs."""
        empresa = _resolver_empresa(request)
        return Response(torre_control_tms(empresa), status=status.HTTP_200_OK)


class ParadaEntregaViewSet(TenantFKScopeMixin, NulSafeFilterMixin, ActiveFilterMixin, viewsets.ReadOnlyModelViewSet):
    permission_classes = [permissions.IsAuthenticated, HasGranularAccess, HasActiveModulePermission]
    modulo_activo = "despacho"
    queryset = ParadaEntrega.objects.all()
    serializer_class = ParadaEntregaSerializer
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["id_despacho__numero_despacho", "direccion_texto", "epod_receptor_nombre"]
    ordering_fields = ["secuencia", "estado", "eta_estimada", "fecha_creacion"]
    ordering = ["secuencia"]

    def get_queryset(self):
        qs = (
            super()
            .get_queryset()
            .filter(id_empresa__in=get_empresas_visible(self.request.user))
            .select_related("id_ruta", "id_despacho")
            .prefetch_related("id_despacho__detalles__id_producto")
        )
        ruta_id = self.request.query_params.get("ruta")
        if ruta_id:
            qs = qs.filter(id_ruta_id=validar_uuid_param(ruta_id, "ruta"))
        return qs

    @swagger_auto_schema(request_body=RegistrarEPODInputSerializer)
    @idempotent(scope="despacho:registrar_epod")
    @action(
        detail=True,
        methods=["post"],
        url_path="registrar-epod",
        throttle_classes=[*viewsets.ReadOnlyModelViewSet.throttle_classes, EscrituraRateThrottle],
    )
    def registrar_epod(self, request, pk=None):
        """Registra Prueba de Entrega Digital (foto, firma, GPS, auto-aprendizaje GPS) y cobro contra entrega."""
        parada = self.get_object()
        ser = RegistrarEPODInputSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        vd = ser.validated_data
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
        return Response(
            {
                "parada": ParadaEntregaSerializer(parada, context={"request": request}).data,
                "despacho_estado": res["despacho_estado"],
                "pago_id": res["pago_id"],
                "asignaciones_cxc": res.get("asignaciones_cxc", []),
                "movimientos_devolucion": res.get("movimientos_devolucion", []),
                "ruta_completada": res["ruta_completada"],
                "gps_cliente_aprendido": res.get("gps_cliente_aprendido", False),
                "alerta_desviacion_gps_metros": res.get("alerta_desviacion_gps_metros"),
            },
            status=status.HTTP_200_OK,
        )

    @action(detail=True, methods=["get"], url_path="whatsapp-tracking")
    def whatsapp_tracking(self, request, pk=None):
        """Genera el enlace público de tracking y deeplink listo para WhatsApp."""
        parada = self.get_object()
        base_url = _no_nul(request.query_params.get("base_url"), "base_url") or ""
        try:
            payload = generar_payload_tracking_whatsapp(parada, base_url=base_url)
        except TMSError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST, key="detail")
        return Response(payload, status=status.HTTP_200_OK)


class CausalNovedadDespachoViewSet(
    NulSafeFilterMixin,
    ActiveFilterMixin,
    EmpresaInjectMixin,
    _SoftDeleteTMSMixin,
    BaseModelViewSet,
):
    """CRUD de causales tipificadas de novedad en entregas/devoluciones + siembra idempotente."""

    queryset = CausalNovedadDespacho.objects.all()
    serializer_class = CausalNovedadDespachoSerializer
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["codigo", "nombre"]
    ordering_fields = ["tipo", "codigo", "nombre", "fecha_creacion"]
    ordering = ["tipo", "codigo"]

    def get_queryset(self):
        qs = super().get_queryset().filter(id_empresa__in=get_empresas_visible(self.request.user))
        tipo = _no_nul(self.request.query_params.get("tipo"), "tipo")
        if tipo:
            qs = qs.filter(tipo=tipo.upper())
        return qs

    @swagger_auto_schema(request_body=no_body)
    @idempotent(scope="despacho:cargar_catalogo_causales")
    @action(
        detail=False,
        methods=["post"],
        url_path="cargar-catalogo",
        throttle_classes=[*BaseModelViewSet.throttle_classes, EscrituraRateThrottle],
    )
    def cargar_catalogo(self, request):
        """Siembra de forma idempotente el catálogo estándar de causales de calle."""
        empresa = _resolver_empresa(request)
        res = cargar_catalogo_causales_despacho(empresa)
        return Response(
            {
                "creadas": res["creadas"],
                "actualizadas": res["actualizadas"],
                "total": res["total"],
                "causales": CausalNovedadDespachoSerializer(
                    res["causales"], many=True, context={"request": request}
                ).data,
            },
            status=status.HTTP_200_OK,
        )


class DevolucionPuertaRutaViewSet(
    NulSafeFilterMixin,
    ActiveFilterMixin,
    EmpresaInjectMixin,
    _SoftDeleteTMSMixin,
    BaseModelViewSet,
):
    """Gestión y confirmación en galpón de devoluciones en puerta de facturas históricas (180 días)."""

    queryset = DevolucionPuertaRuta.objects.all()
    serializer_class = DevolucionPuertaRutaSerializer
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["id_ruta__codigo", "id_cliente__razon_social", "id_cliente__rif", "observaciones"]
    ordering_fields = ["fecha_creacion", "estado", "fecha_confirmacion"]
    ordering = ["-fecha_creacion"]

    def get_queryset(self):
        qs = (
            super()
            .get_queryset()
            .filter(id_empresa__in=get_empresas_visible(self.request.user))
            .select_related("id_ruta", "id_parada", "id_cliente", "id_factura_historica", "causal", "confirmada_por")
        )
        ruta_id = self.request.query_params.get("ruta")
        if ruta_id:
            qs = qs.filter(id_ruta_id=validar_uuid_param(ruta_id, "ruta"))
        estado = _no_nul(self.request.query_params.get("estado"), "estado")
        if estado:
            qs = qs.filter(estado=estado.upper())
        return qs

    def perform_update(self, serializer):
        if serializer.instance.estado != "REGISTRADA_CHOFER":
            raise ValidationError(
                {"estado": f"No se puede modificar una devolución ya auditada ({serializer.instance.estado})."}
            )
        super().perform_update(serializer)

    def perform_destroy(self, instance):
        if instance.estado != "REGISTRADA_CHOFER":
            raise ValidationError({"estado": f"No se puede eliminar una devolución ya auditada ({instance.estado})."})
        super().perform_destroy(instance)

    @swagger_auto_schema(request_body=RegistrarDevolucionPuertaInputSerializer)
    def create(self, request, *args, **kwargs):
        empresa = _resolver_empresa(request)
        ser = RegistrarDevolucionPuertaInputSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        vd = ser.validated_data
        if not vd.get("id_ruta"):
            raise ValidationError({"id_ruta": "Debe indicar 'id_ruta'."})

        ruta = RutaDespacho.objects.filter(pk=vd["id_ruta"], id_empresa=empresa, activo=True).first()
        if ruta is None:
            raise ValidationError({"id_ruta": "La ruta no existe en la empresa."})
        cliente = Cliente.objects.filter(pk=vd["id_cliente"], id_empresa=empresa, activo=True).first()
        if cliente is None:
            raise ValidationError({"id_cliente": "El cliente no existe en la empresa."})

        parada = None
        if vd.get("id_parada"):
            parada = ParadaEntrega.objects.filter(
                pk=vd["id_parada"], id_empresa=empresa, id_ruta=ruta, activo=True
            ).first()
            if parada is None:
                raise ValidationError({"id_parada": "La parada no pertenece a la ruta indicada."})

        fac = None
        if vd.get("id_factura_historica"):
            fac = FacturaFiscal.objects.filter(pk=vd["id_factura_historica"], id_empresa=empresa).first()
            if fac is None:
                raise ValidationError({"id_factura_historica": "La factura histórica no pertenece a la empresa."})

        causal = None
        if vd.get("causal"):
            causal = CausalNovedadDespacho.objects.filter(pk=vd["causal"], id_empresa=empresa, activo=True).first()
            if causal is None:
                raise ValidationError({"causal": "La causal no existe en la empresa."})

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
        return Response(
            DevolucionPuertaRutaSerializer(dev, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )

    @action(detail=False, methods=["get"], url_path="facturas-retornables")
    def facturas_retornables(self, request):
        """Lista facturas históricas del cliente emitidas en los últimos 180 días."""
        empresa = _resolver_empresa(request)
        raw_cli = request.query_params.get("cliente")
        if not raw_cli:
            raise ValidationError({"cliente": "Debe indicar el parámetro 'cliente'."})
        cid = validar_uuid_param(raw_cli, "cliente")
        cliente = Cliente.objects.filter(pk=cid, id_empresa=empresa, activo=True).first()
        if cliente is None:
            return Response({"cliente": "Cliente no encontrado."}, status=status.HTTP_404_NOT_FOUND)
        try:
            facturas = listar_facturas_retornables_cliente(empresa=empresa, cliente=cliente)
        except TMSError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST, key="detail")
        return Response({"id_cliente": str(cliente.pk), "facturas": facturas}, status=status.HTTP_200_OK)

    @swagger_auto_schema(request_body=ConfirmarRecepcionDevolucionInputSerializer)
    @idempotent(scope="despacho:confirmar_devolucion_puerta")
    @action(
        detail=True,
        methods=["post"],
        url_path="confirmar-recepcion",
        throttle_classes=[*BaseModelViewSet.throttle_classes, EscrituraRateThrottle],
    )
    def confirmar_recepcion(self, request, pk=None):
        """Confirma o rechaza en galpón la recepción física de una devolución en puerta."""
        dev = self.get_object()
        ser = ConfirmarRecepcionDevolucionInputSerializer(data=request.data or {})
        ser.is_valid(raise_exception=True)
        vd = ser.validated_data

        alm_dest = None
        if vd.get("id_almacen_destino"):
            alm_dest = Almacen.objects.filter(
                pk=vd["id_almacen_destino"],
                id_empresa_id=dev.id_empresa_id,
                activo=True,
            ).first()
            if alm_dest is None:
                raise ValidationError({"id_almacen_destino": "El almacén destino no pertenece a la empresa."})

        try:
            res = confirmar_recepcion_devolucion_puerta(
                dev,
                request.user,
                decision=vd["decision"],
                ingresar_inventario=vd["ingresar_inventario"],
                almacen_destino=alm_dest,
                observaciones=vd.get("observaciones", ""),
            )
        except TMSError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST, key="detail")

        data = dict(DevolucionPuertaRutaSerializer(res["devolucion"], context={"request": request}).data)
        data["movimientos_inventario"] = res["movimientos_inventario"]
        return Response(data, status=status.HTTP_200_OK)


class TrackingPublicoParadaView(APIView):
    """Endpoint público mínimo (sin PII sensible) para tracking del cliente vía token UUID."""

    permission_classes = [permissions.AllowAny]
    throttle_classes = [AnonRateThrottle]

    def get(self, request, token):
        uid = validar_uuid_param(str(token), "token")
        with rls_bypass():
            parada = (
                ParadaEntrega.objects.select_related("id_ruta", "id_ruta__id_vehiculo", "id_despacho")
                .filter(
                    token_tracking=uid,
                    activo=True,
                    id_ruta__activo=True,
                    id_empresa__activo=True,
                )
                .first()
            )
            if parada is None:
                return Response({"detail": "Tracking no encontrado."}, status=status.HTTP_404_NOT_FOUND)
            veh = parada.id_ruta.id_vehiculo
            estado_final = parada.estado in ("ENTREGADO", "ENTREGADA", "RECHAZADA", "FALLIDO", "CANCELADO")
            payload = {
                "numero_despacho": parada.id_despacho.numero_despacho,
                "ruta_codigo": parada.id_ruta.codigo,
                "secuencia": parada.secuencia,
                "estado": parada.estado,
                "estado_display": parada.get_estado_display(),
                "eta_estimada": parada.eta_estimada.isoformat() if parada.eta_estimada else None,
                "fecha_llegada_real": parada.fecha_llegada_real.isoformat() if parada.fecha_llegada_real else None,
                "vehiculo_lat": (
                    str(veh.latitud_actual) if not estado_final and veh and veh.latitud_actual is not None else None
                ),
                "vehiculo_lng": (
                    str(veh.longitud_actual) if not estado_final and veh and veh.longitud_actual is not None else None
                ),
                "proveedor_delivery_externo": parada.id_ruta.proveedor_delivery_externo,
                "tracking_url_externo": parada.id_ruta.tracking_url_externo,
            }
        return Response(payload, status=status.HTTP_200_OK)
