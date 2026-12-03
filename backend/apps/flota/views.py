"""Vistas API REST de Flota Patrimonial (Plan 10 · PR-10.11)."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from drf_yasg.utils import no_body, swagger_auto_schema
from rest_framework import filters, status
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from apps.core.exceptions import domain_error_response
from apps.core.idempotency import idempotent
from apps.core.throttling import EscrituraRateThrottle
from apps.core.viewsets import (
    ActiveFilterMixin,
    BaseModelViewSet,
    EmpresaInjectMixin,
    NulSafeFilterMixin,
    SoftDeleteModelMixin,
    get_empresa_primaria,
    get_empresas_visible,
    validar_uuid_param,
)

from .models import (
    CargaCombustible,
    DocumentoVehiculo,
    HistorialAsignacionConductor,
    LecturaOdometro,
    MantenimientoVehiculo,
    UnidadFlota,
)
from .serializers import (
    CargaCombustibleSerializer,
    DocumentoVehiculoSerializer,
    FlotaAsignarConductorInputSerializer,
    FlotaCompletarMantenimientoInputSerializer,
    FlotaConsumirRepuestosInputSerializer,
    FlotaEvaluarVencimientosInputSerializer,
    FlotaIniciarMantenimientoInputSerializer,
    FlotaRegistrarOdometroInputSerializer,
    HistorialAsignacionConductorSerializer,
    LecturaOdometroSerializer,
    MantenimientoVehiculoSerializer,
    UnidadFlotaSerializer,
)
from .services import (
    FlotaError,
    asignar_conductor,
    calcular_tco_unidad,
    cancelar_mantenimiento,
    completar_mantenimiento,
    consumir_repuestos_mantenimiento,
    evaluar_vencimientos_documentos,
    iniciar_mantenimiento,
    registrar_carga_combustible,
    registrar_lectura_odometro,
    resumen_tco_flota,
)


def _no_nul(valor: str | None, campo: str) -> str | None:
    if valor is None or valor == "":
        return None
    if "\x00" in str(valor):
        raise ValidationError({campo: "Parámetro inválido."})
    return str(valor).strip()


def _parse_fecha(valor: str | None, campo: str) -> date | None:
    limpio = _no_nul(valor, campo)
    if not limpio:
        return None
    try:
        return date.fromisoformat(limpio)
    except ValueError as exc:
        raise ValidationError({campo: "Formato de fecha inválido (use YYYY-MM-DD)."}) from exc


def _resolver_empresa(request):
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


class _FlotaBaseViewSet(
    SoftDeleteModelMixin,
    ActiveFilterMixin,
    NulSafeFilterMixin,
    EmpresaInjectMixin,
    BaseModelViewSet,
):
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]


class UnidadFlotaViewSet(_FlotaBaseViewSet):
    queryset = UnidadFlota.objects.all()
    serializer_class = UnidadFlotaSerializer
    search_fields = ["codigo", "placa", "marca", "modelo", "vin_serial_carroceria", "conductor_asignado_nombre"]
    ordering_fields = ["codigo", "placa", "estado", "odometro_actual_km", "fecha_creacion"]
    ordering = ["codigo", "placa"]

    def get_queryset(self):
        qs = (
            super()
            .get_queryset()
            .filter(id_empresa__in=get_empresas_visible(self.request.user))
            .select_related("id_vehiculo_tms", "id_centro_costo", "id_empleado_asignado")
        )
        estado = _no_nul(self.request.query_params.get("estado"), "estado")
        if estado:
            qs = qs.filter(estado=estado.upper())
        tipo = _no_nul(self.request.query_params.get("tipo_unidad"), "tipo_unidad")
        if tipo:
            qs = qs.filter(tipo_unidad=tipo.upper())
        return qs

    @action(detail=True, methods=["get"], url_path="tco")
    def tco(self, request, pk=None):
        """Calcula el Costo Total de Propiedad (TCO) de una unidad de flota."""
        unidad = self.get_object()
        f_desde = _parse_fecha(request.query_params.get("fecha_desde"), "fecha_desde")
        f_hasta = _parse_fecha(request.query_params.get("fecha_hasta"), "fecha_hasta")
        return Response(calcular_tco_unidad(unidad, fecha_desde=f_desde, fecha_hasta=f_hasta))

    @action(detail=False, methods=["get"], url_path="tco-resumen")
    def tco_resumen(self, request):
        """Consolida KPIs TCO y alertas de toda la flota de la empresa activa."""
        empresa = _resolver_empresa(request)
        f_desde = _parse_fecha(request.query_params.get("fecha_desde"), "fecha_desde")
        f_hasta = _parse_fecha(request.query_params.get("fecha_hasta"), "fecha_hasta")
        return Response(resumen_tco_flota(empresa, fecha_desde=f_desde, fecha_hasta=f_hasta))

    @swagger_auto_schema(request_body=FlotaRegistrarOdometroInputSerializer)
    @idempotent(scope="flota:registrar_odometro")
    @action(
        detail=True,
        methods=["post"],
        url_path="registrar-odometro",
        throttle_classes=[*BaseModelViewSet.throttle_classes, EscrituraRateThrottle],
    )
    def registrar_odometro(self, request, pk=None):
        """Registra una nueva lectura de odómetro en la unidad."""
        unidad = self.get_object()
        ser = FlotaRegistrarOdometroInputSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        vd = ser.validated_data
        try:
            lectura = registrar_lectura_odometro(
                unidad,
                odometro_km=vd["odometro_km"],
                fecha_lectura=vd.get("fecha_lectura"),
                origen=vd.get("origen", "MANUAL"),
                observaciones=vd.get("observaciones", ""),
                usuario=request.user,
            )
        except FlotaError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST, key="detail")
        return Response(
            LecturaOdometroSerializer(lectura, context={"request": request}).data, status=status.HTTP_201_CREATED
        )

    @swagger_auto_schema(request_body=FlotaAsignarConductorInputSerializer)
    @idempotent(scope="flota:asignar_conductor")
    @action(
        detail=True,
        methods=["post"],
        url_path="asignar-conductor",
        throttle_classes=[*BaseModelViewSet.throttle_classes, EscrituraRateThrottle],
    )
    def asignar_conductor_action(self, request, pk=None):
        """Asigna un conductor a la unidad cerrando cualquier asignación vigente previa."""
        unidad = self.get_object()
        ser = FlotaAsignarConductorInputSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        vd = ser.validated_data

        empl = None
        if vd.get("id_empleado"):
            from apps.rrhh.models import Empleado

            empl = Empleado.objects.filter(pk=vd["id_empleado"], empresa=unidad.id_empresa).first()
            if empl is None:
                raise ValidationError({"id_empleado": "El empleado no pertenece a la empresa."})

        cond = None
        if vd.get("id_conductor_tms"):
            from apps.despacho.models import Conductor

            cond = Conductor.objects.filter(pk=vd["id_conductor_tms"], id_empresa=unidad.id_empresa).first()
            if cond is None:
                raise ValidationError({"id_conductor_tms": "El conductor TMS no pertenece a la empresa."})

        try:
            asig = asignar_conductor(
                unidad,
                conductor_nombre=vd.get("conductor_nombre", ""),
                conductor_cedula=vd.get("conductor_cedula", ""),
                id_empleado=empl,
                id_conductor_tms=cond,
                fecha_inicio=vd.get("fecha_inicio"),
                odometro_inicio_km=vd.get("odometro_inicio_km"),
                observaciones=vd.get("observaciones", ""),
            )
        except FlotaError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST, key="detail")
        return Response(
            HistorialAsignacionConductorSerializer(asig, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )


class LecturaOdometroViewSet(_FlotaBaseViewSet):
    queryset = LecturaOdometro.objects.all()
    serializer_class = LecturaOdometroSerializer
    search_fields = ["id_unidad__placa", "id_unidad__codigo", "origen", "observaciones"]
    ordering_fields = ["fecha_lectura", "odometro_km", "fecha_creacion"]
    ordering = ["-fecha_lectura", "-fecha_creacion"]

    def get_queryset(self):
        qs = (
            super()
            .get_queryset()
            .filter(id_empresa__in=get_empresas_visible(self.request.user))
            .select_related("id_unidad", "registrado_por")
        )
        id_unidad = self.request.query_params.get("id_unidad")
        if id_unidad:
            qs = qs.filter(id_unidad_id=validar_uuid_param(id_unidad, "id_unidad"))
        return qs

    def create(self, request, *args, **kwargs):
        ser = self.get_serializer(data=request.data)
        ser.is_valid(raise_exception=True)
        vd = ser.validated_data
        try:
            lectura = registrar_lectura_odometro(
                vd["id_unidad"],
                odometro_km=vd["odometro_km"],
                fecha_lectura=vd.get("fecha_lectura"),
                origen=vd.get("origen", "MANUAL"),
                observaciones=vd.get("observaciones", ""),
                usuario=request.user,
            )
        except FlotaError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST, key="detail")
        out = self.get_serializer(lectura)
        return Response(out.data, status=status.HTTP_201_CREATED)


class CargaCombustibleViewSet(_FlotaBaseViewSet):
    queryset = CargaCombustible.objects.all()
    serializer_class = CargaCombustibleSerializer
    search_fields = ["id_unidad__placa", "id_unidad__codigo", "estacion_servicio", "numero_comprobante"]
    ordering_fields = ["fecha_carga", "litros", "monto_total_usd", "rendimiento_kml", "fecha_creacion"]
    ordering = ["-fecha_carga", "-fecha_creacion"]

    def get_queryset(self):
        qs = (
            super()
            .get_queryset()
            .filter(id_empresa__in=get_empresas_visible(self.request.user))
            .select_related("id_unidad", "id_moneda", "id_gasto")
        )
        id_unidad = self.request.query_params.get("id_unidad")
        if id_unidad:
            qs = qs.filter(id_unidad_id=validar_uuid_param(id_unidad, "id_unidad"))
        alerta = _no_nul(self.request.query_params.get("alerta_consumo"), "alerta_consumo")
        if alerta and alerta.lower() in ("true", "1", "yes"):
            qs = qs.filter(alerta_consumo=True)
        return qs

    def create(self, request, *args, **kwargs):
        ser = self.get_serializer(data=request.data)
        ser.is_valid(raise_exception=True)
        vd = ser.validated_data
        try:
            carga = registrar_carga_combustible(
                vd["id_unidad"],
                fecha_carga=vd["fecha_carga"],
                litros=vd["litros"],
                odometro_km=vd["odometro_km"],
                precio_unitario_usd=vd.get("precio_unitario_usd"),
                monto_total_usd=vd.get("monto_total_usd"),
                tipo_combustible=vd.get("tipo_combustible"),
                id_moneda=vd.get("id_moneda"),
                monto_moneda_original=vd.get("monto_moneda_original"),
                tasa_cambio=vd.get("tasa_cambio", Decimal("1.000000")),
                tanque_lleno=vd.get("tanque_lleno", True),
                estacion_servicio=vd.get("estacion_servicio", ""),
                numero_comprobante=vd.get("numero_comprobante", ""),
                ambito=vd.get("ambito", "FISCAL"),
                observaciones=vd.get("observaciones", ""),
                generar_gasto=vd.get("generar_gasto", False),
                aprobar_gasto_auto=vd.get("aprobar_gasto_auto", False),
                id_categoria_gasto=vd.get("id_categoria_gasto"),
                id_proveedor=vd.get("id_proveedor"),
                usuario=request.user,
            )
        except FlotaError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST, key="detail")
        out = self.get_serializer(carga)
        return Response(out.data, status=status.HTTP_201_CREATED)


class MantenimientoVehiculoViewSet(_FlotaBaseViewSet):
    queryset = MantenimientoVehiculo.objects.all()
    serializer_class = MantenimientoVehiculoSerializer
    search_fields = ["id_unidad__placa", "id_unidad__codigo", "titulo", "taller_externo", "numero_factura"]
    ordering_fields = ["fecha_programada", "estado", "costo_total_usd", "fecha_creacion"]
    ordering = ["-fecha_programada", "-fecha_creacion"]

    def get_queryset(self):
        qs = (
            super()
            .get_queryset()
            .filter(id_empresa__in=get_empresas_visible(self.request.user))
            .select_related("id_unidad", "id_proveedor", "id_gasto")
            .prefetch_related("repuestos__id_producto", "repuestos__id_almacen")
        )
        id_unidad = self.request.query_params.get("id_unidad")
        if id_unidad:
            qs = qs.filter(id_unidad_id=validar_uuid_param(id_unidad, "id_unidad"))
        estado = _no_nul(self.request.query_params.get("estado"), "estado")
        if estado:
            qs = qs.filter(estado=estado.upper())
        return qs

    def perform_create(self, serializer):
        mo = serializer.validated_data.get("costo_mano_obra_usd") or Decimal("0.00")
        rep = serializer.validated_data.get("costo_repuestos_usd") or Decimal("0.00")
        empresa = get_empresa_primaria(self.request.user)
        if empresa is None:
            from rest_framework.exceptions import PermissionDenied

            raise PermissionDenied("El usuario no tiene empresa asignada.")
        serializer.save(id_empresa=empresa, costo_total_usd=(mo + rep).quantize(Decimal("0.01")))

    @swagger_auto_schema(request_body=FlotaIniciarMantenimientoInputSerializer)
    @idempotent(scope="flota:iniciar_mantenimiento")
    @action(
        detail=True,
        methods=["post"],
        url_path="iniciar",
        throttle_classes=[*BaseModelViewSet.throttle_classes, EscrituraRateThrottle],
    )
    def iniciar(self, request, pk=None):
        """Pasa un mantenimiento PROGRAMADO a EN_TALLER."""
        mant = self.get_object()
        ser = FlotaIniciarMantenimientoInputSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        try:
            upd = iniciar_mantenimiento(mant, fecha_inicio=ser.validated_data.get("fecha_inicio"))
        except FlotaError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST, key="detail")
        return Response(MantenimientoVehiculoSerializer(upd, context={"request": request}).data)

    @swagger_auto_schema(request_body=FlotaCompletarMantenimientoInputSerializer)
    @idempotent(scope="flota:completar_mantenimiento")
    @action(
        detail=True,
        methods=["post"],
        url_path="completar",
        throttle_classes=[*BaseModelViewSet.throttle_classes, EscrituraRateThrottle],
    )
    def completar(self, request, pk=None):
        """Completa un mantenimiento y opcionalmente contabiliza su gasto."""
        mant = self.get_object()
        ser = FlotaCompletarMantenimientoInputSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        vd = ser.validated_data

        prov = None
        if vd.get("id_proveedor"):
            from apps.proveedores.models import Proveedor

            prov = Proveedor.objects.filter(pk=vd["id_proveedor"], id_empresa=mant.id_empresa).first()
            if prov is None:
                raise ValidationError({"id_proveedor": "El proveedor no pertenece a la empresa."})

        cat = None
        if vd.get("id_categoria_gasto"):
            from apps.gastos.models import CategoriaGasto

            cat = CategoriaGasto.objects.filter(pk=vd["id_categoria_gasto"], id_empresa=mant.id_empresa).first()
            if cat is None:
                raise ValidationError({"id_categoria_gasto": "La categoría no pertenece a la empresa."})

        mon = None
        if vd.get("id_moneda"):
            from apps.finanzas.models import Moneda

            mon = Moneda.objects.filter(pk=vd["id_moneda"]).first()
            if mon is None:
                raise ValidationError({"id_moneda": "Moneda no encontrada."})

        try:
            upd = completar_mantenimiento(
                mant,
                fecha_completado=vd.get("fecha_completado"),
                odometro_km=vd.get("odometro_km"),
                costo_mano_obra_usd=vd.get("costo_mano_obra_usd"),
                costo_repuestos_usd=vd.get("costo_repuestos_usd"),
                proximo_servicio_km=vd.get("proximo_servicio_km"),
                taller_externo=vd.get("taller_externo"),
                numero_factura=vd.get("numero_factura"),
                id_proveedor=prov,
                generar_gasto=vd.get("generar_gasto", False),
                aprobar_gasto_auto=vd.get("aprobar_gasto_auto", False),
                id_categoria_gasto=cat,
                id_moneda=mon,
                tasa_cambio=vd.get("tasa_cambio", Decimal("1.000000")),
                repuestos=vd.get("repuestos") or None,
                usuario=request.user,
            )
        except FlotaError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST, key="detail")
        return Response(MantenimientoVehiculoSerializer(upd, context={"request": request}).data)

    @swagger_auto_schema(request_body=FlotaConsumirRepuestosInputSerializer)
    @idempotent(scope="flota:consumir_repuestos")
    @action(
        detail=True,
        methods=["post"],
        url_path="consumir-repuestos",
        throttle_classes=[*BaseModelViewSet.throttle_classes, EscrituraRateThrottle],
    )
    def consumir_repuestos(self, request, pk=None):
        """Descuenta repuestos del inventario real y los suma al mantenimiento."""
        mant = self.get_object()
        ser = FlotaConsumirRepuestosInputSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        try:
            consumir_repuestos_mantenimiento(
                mant,
                repuestos=ser.validated_data["repuestos"],
                usuario=request.user,
            )
        except FlotaError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST, key="detail")
        mant.refresh_from_db()
        return Response(MantenimientoVehiculoSerializer(mant, context={"request": request}).data)

    @swagger_auto_schema(request_body=no_body)
    @idempotent(scope="flota:cancelar_mantenimiento")
    @action(
        detail=True,
        methods=["post"],
        url_path="cancelar",
        throttle_classes=[*BaseModelViewSet.throttle_classes, EscrituraRateThrottle],
    )
    def cancelar(self, request, pk=None):
        """Cancela un mantenimiento programado o en taller."""
        mant = self.get_object()
        try:
            upd = cancelar_mantenimiento(mant)
        except FlotaError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST, key="detail")
        return Response(MantenimientoVehiculoSerializer(upd, context={"request": request}).data)


class DocumentoVehiculoViewSet(_FlotaBaseViewSet):
    queryset = DocumentoVehiculo.objects.all()
    serializer_class = DocumentoVehiculoSerializer
    search_fields = ["id_unidad__placa", "id_unidad__codigo", "tipo_documento", "numero_documento", "entidad_emisora"]
    ordering_fields = ["fecha_vencimiento", "estado", "tipo_documento", "fecha_creacion"]
    ordering = ["fecha_vencimiento", "-fecha_creacion"]

    def get_queryset(self):
        qs = (
            super()
            .get_queryset()
            .filter(id_empresa__in=get_empresas_visible(self.request.user))
            .select_related("id_unidad")
        )
        id_unidad = self.request.query_params.get("id_unidad")
        if id_unidad:
            qs = qs.filter(id_unidad_id=validar_uuid_param(id_unidad, "id_unidad"))
        estado = _no_nul(self.request.query_params.get("estado"), "estado")
        if estado:
            qs = qs.filter(estado=estado.upper())
        return qs

    @swagger_auto_schema(request_body=FlotaEvaluarVencimientosInputSerializer)
    @idempotent(scope="flota:evaluar_vencimientos")
    @action(
        detail=False,
        methods=["post"],
        url_path="evaluar-vencimientos",
        throttle_classes=[*BaseModelViewSet.throttle_classes, EscrituraRateThrottle],
    )
    def evaluar_vencimientos(self, request):
        """Recalcula el semáforo de vencimiento de todos los documentos activos de la empresa."""
        ser = FlotaEvaluarVencimientosInputSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        empresa = _resolver_empresa(request)
        res = evaluar_vencimientos_documentos(empresa, fecha_referencia=ser.validated_data.get("fecha_referencia"))
        return Response(res)


class HistorialAsignacionConductorViewSet(_FlotaBaseViewSet):
    queryset = HistorialAsignacionConductor.objects.all()
    serializer_class = HistorialAsignacionConductorSerializer
    search_fields = ["id_unidad__placa", "id_unidad__codigo", "conductor_nombre", "conductor_cedula"]
    ordering_fields = ["fecha_inicio", "vigente", "fecha_creacion"]
    ordering = ["-fecha_inicio", "-fecha_creacion"]

    def get_queryset(self):
        qs = (
            super()
            .get_queryset()
            .filter(id_empresa__in=get_empresas_visible(self.request.user))
            .select_related("id_unidad", "id_empleado", "id_conductor_tms")
        )
        id_unidad = self.request.query_params.get("id_unidad")
        if id_unidad:
            qs = qs.filter(id_unidad_id=validar_uuid_param(id_unidad, "id_unidad"))
        vigente = _no_nul(self.request.query_params.get("vigente"), "vigente")
        if vigente and vigente.lower() in ("true", "1", "yes"):
            qs = qs.filter(vigente=True)
        return qs

    def create(self, request, *args, **kwargs):
        ser = self.get_serializer(data=request.data)
        ser.is_valid(raise_exception=True)
        vd = ser.validated_data
        try:
            asig = asignar_conductor(
                vd["id_unidad"],
                conductor_nombre=vd.get("conductor_nombre", ""),
                conductor_cedula=vd.get("conductor_cedula", ""),
                id_empleado=vd.get("id_empleado"),
                id_conductor_tms=vd.get("id_conductor_tms"),
                fecha_inicio=vd.get("fecha_inicio"),
                odometro_inicio_km=vd.get("odometro_inicio_km"),
                observaciones=vd.get("observaciones", ""),
            )
        except FlotaError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST, key="detail")
        return Response(self.get_serializer(asig).data, status=status.HTTP_201_CREATED)
