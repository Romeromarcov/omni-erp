"""Vistas API para Nómina Dual VE, Cuotas, Vacaciones Individuales y Liquidación LOTTT."""

from __future__ import annotations

from django.db import IntegrityError, transaction
from rest_framework import filters, permissions, status
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.exceptions import domain_error_response
from apps.core.permissions import HasActiveModulePermission, HasGranularAccess, IsMfaEnrolledIfRequired
from apps.core.throttling import EscrituraRateThrottle
from apps.core.viewsets import (
    ActiveFilterMixin,
    BaseModelViewSet,
    BaseReadOnlyViewSet,
    NulSafeFilterMixin,
    get_empresas_visible,
    validar_uuid_param,
)
from apps.rrhh.models import Empleado

from .models import (
    CuotaPrestamoNomina,
    DispersionPagoNomina,
    FichaSalarialDual,
    LiquidacionEmpleado,
    PrestamoEmpleado,
    VacacionIndividual,
)
from .serializers_dual import (
    CuotaPrestamoNominaSerializer,
    DispersionPagoNominaSerializer,
    FichaSalarialDualSerializer,
    LiquidacionEmpleadoCreateSerializer,
    LiquidacionEmpleadoSerializer,
    PagarNominaInputSerializer,
    PrestamoEmpleadoSerializer,
    SimularLiquidacionInputSerializer,
    VacacionIndividualCreateSerializer,
    VacacionIndividualSerializer,
)
from .services_dual import (
    NominaDualError,
    aprobar_liquidacion_empleado,
    aprobar_vacacion_individual,
    anular_liquidacion_empleado,
    anular_vacacion_individual,
    calcular_arqueo_efectivo_usd,
    crear_liquidacion_empleado,
    crear_vacacion_individual,
    pagar_liquidacion_empleado,
    pagar_vacacion_individual,
    simular_liquidacion_lottt,
)


def _no_nul(valor: str | None, campo: str) -> str | None:
    if valor is None or valor == "":
        return None
    if "\x00" in str(valor):
        raise ValidationError({campo: "Parámetro inválido."})
    return str(valor).strip()


def resolver_empresa_nomina(user, raw_empresa_id=None):
    empresas = get_empresas_visible(user)
    if raw_empresa_id:
        uid = validar_uuid_param(str(raw_empresa_id), "id_empresa")
        empresa = empresas.filter(pk=uid).first()
        if empresa is None:
            raise ValidationError({"id_empresa": "Empresa no encontrada o sin acceso."})
        return empresa
    empresa = empresas.first()
    if empresa is None:
        raise ValidationError({"id_empresa": "No tiene una empresa activa asignada."})
    return empresa


class FichaSalarialDualViewSet(NulSafeFilterMixin, ActiveFilterMixin, BaseModelViewSet):
    """CRUD multi-tenant de Fichas Salariales Duales (LOTTT formal Bs + Paquete Gerencial USD)."""

    queryset = FichaSalarialDual.objects.all()
    serializer_class = FichaSalarialDualSerializer
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["id_empleado__nombre", "id_empleado__apellido", "id_empleado__cedula", "canal_pago_gerencial"]
    ordering_fields = ["fecha_creacion", "paquete_objetivo_mensual", "salario_base_formal_ves"]
    ordering = ["-fecha_creacion"]

    def perform_create(self, serializer):
        try:
            with transaction.atomic():
                super().perform_create(serializer)
        except IntegrityError as exc:
            raise ValidationError(
                {"detail": "Ya existe una ficha salarial dual o los datos violan una restricción."}
            ) from exc

    def perform_update(self, serializer):
        try:
            with transaction.atomic():
                super().perform_update(serializer)
        except IntegrityError as exc:
            raise ValidationError({"detail": "Los datos actualizados violan una restricción de integridad."}) from exc

    def get_queryset(self):
        qs = super().get_queryset().select_related("id_empleado", "id_empresa", "moneda_paquete")
        qs = qs.filter(id_empresa__in=get_empresas_visible(self.request.user))
        canal = _no_nul(self.request.query_params.get("canal_pago_gerencial"), "canal_pago_gerencial")
        if canal:
            qs = qs.filter(canal_pago_gerencial=canal.upper())
        return qs


class PrestamoEmpleadoViewSet(NulSafeFilterMixin, ActiveFilterMixin, BaseModelViewSet):
    """Gestión de préstamos/adelantos y anticipos Art. 144 con amortización automática."""

    queryset = PrestamoEmpleado.objects.all()
    serializer_class = PrestamoEmpleadoSerializer
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["id_empleado__nombre", "id_empleado__apellido", "id_empleado__cedula", "estado"]
    ordering_fields = ["fecha_otorgamiento", "saldo_pendiente", "monto_principal"]
    ordering = ["-fecha_otorgamiento"]

    def perform_create(self, serializer):
        try:
            with transaction.atomic():
                super().perform_create(serializer)
        except IntegrityError as exc:
            raise ValidationError(
                {"detail": "Los datos del préstamo violan una restricción de integridad o unicidad."}
            ) from exc

    def perform_update(self, serializer):
        try:
            with transaction.atomic():
                super().perform_update(serializer)
        except IntegrityError as exc:
            raise ValidationError({"detail": "Los datos actualizados violan una restricción de integridad."}) from exc

    def get_queryset(self):
        qs = super().get_queryset().select_related("id_empleado", "id_empresa", "moneda")
        qs = qs.filter(id_empresa__in=get_empresas_visible(self.request.user))
        estado = _no_nul(self.request.query_params.get("estado"), "estado")
        if estado:
            qs = qs.filter(estado=estado.upper())
        ambito = _no_nul(self.request.query_params.get("ambito_descuento"), "ambito_descuento")
        if ambito:
            qs = qs.filter(ambito_descuento=ambito.upper())
        tipo_cred = _no_nul(self.request.query_params.get("tipo_credito"), "tipo_credito")
        if tipo_cred:
            qs = qs.filter(tipo_credito=tipo_cred.upper())
        return qs

    @action(detail=True, methods=["post"])
    def anular(self, request, pk=None):
        """Anula lógicamente un préstamo aún no saldado."""
        with transaction.atomic():
            prestamo = PrestamoEmpleado.objects.select_for_update().get(pk=self.get_object().pk)
            if prestamo.estado != "ACTIVO":
                return domain_error_response(
                    NominaDualError(f"No se puede anular un préstamo en estado {prestamo.estado}."),
                    status_code=status.HTTP_400_BAD_REQUEST,
                )
            prestamo.estado = "ANULADO"
            prestamo.save(update_fields=["estado", "fecha_actualizacion"])
        return Response(self.get_serializer(prestamo).data)


class CuotaPrestamoNominaViewSet(NulSafeFilterMixin, ActiveFilterMixin, BaseReadOnlyViewSet):
    """Consulta de solo lectura de cuotas descontadas de préstamos en nóminas/liquidaciones."""

    queryset = CuotaPrestamoNomina.objects.all()
    serializer_class = CuotaPrestamoNominaSerializer
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["id_prestamo__id_empleado__nombre", "id_prestamo__id_empleado__cedula", "estado"]
    ordering_fields = ["fecha_descuento", "numero_cuota", "monto_cuota"]
    ordering = ["-fecha_descuento", "numero_cuota"]

    def get_queryset(self):
        qs = super().get_queryset().select_related("id_prestamo__id_empleado", "id_empresa", "moneda")
        qs = qs.filter(id_empresa__in=get_empresas_visible(self.request.user))
        pres_id = _no_nul(self.request.query_params.get("id_prestamo"), "id_prestamo")
        if pres_id:
            qs = qs.filter(id_prestamo_id=validar_uuid_param(pres_id, "id_prestamo"))
        proc_id = _no_nul(self.request.query_params.get("id_proceso_nomina"), "id_proceso_nomina")
        if proc_id:
            qs = qs.filter(id_proceso_nomina_id=validar_uuid_param(proc_id, "id_proceso_nomina"))
        return qs


class DispersionPagoNominaViewSet(NulSafeFilterMixin, ActiveFilterMixin, BaseReadOnlyViewSet):
    """Consulta, confirmación y arqueo de efectivo USD ($100..$1) de dispersiones de nómina."""

    queryset = DispersionPagoNomina.objects.all()
    serializer_class = DispersionPagoNominaSerializer
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["id_empleado__nombre", "id_empleado__apellido", "id_empleado__cedula", "canal_pago"]
    ordering_fields = ["fecha_creacion", "monto", "canal_pago"]
    ordering = ["-fecha_creacion"]

    def get_queryset(self):
        qs = super().get_queryset().select_related("id_empleado", "id_empresa", "id_proceso_nomina", "moneda")
        qs = qs.filter(id_empresa__in=get_empresas_visible(self.request.user))
        proc_id = _no_nul(self.request.query_params.get("id_proceso_nomina"), "id_proceso_nomina")
        if proc_id:
            qs = qs.filter(id_proceso_nomina_id=validar_uuid_param(proc_id, "id_proceso_nomina"))
        canal = _no_nul(self.request.query_params.get("canal_pago"), "canal_pago")
        if canal:
            qs = qs.filter(canal_pago=canal.upper())
        estado = _no_nul(self.request.query_params.get("estado"), "estado")
        if estado:
            qs = qs.filter(estado=estado.upper())
        return qs

    @action(detail=True, methods=["post"], url_path="marcar-pagado")
    def marcar_pagado(self, request, pk=None):
        """Marca una orden de dispersión PENDIENTE como PAGADO."""
        with transaction.atomic():
            disp = DispersionPagoNomina.objects.select_for_update().get(pk=self.get_object().pk)
            if disp.estado != "PENDIENTE":
                return domain_error_response(
                    NominaDualError(f"La dispersión está en estado {disp.estado}; solo se confirman PENDIENTE."),
                    status_code=status.HTTP_400_BAD_REQUEST,
                )
            disp.estado = "PAGADO"
            disp.save(update_fields=["estado", "fecha_actualizacion"])
        return Response(self.get_serializer(disp).data)

    @action(detail=False, methods=["get"], url_path="arqueo-efectivo")
    def arqueo_efectivo(self, request):
        """Calcula el arqueo de billetes USD ($100/$50/$20/$10/$5/$1) para dispersiones EFECTIVO_USD."""
        qs = self.get_queryset().filter(canal_pago="EFECTIVO_USD", activo=True).exclude(estado="ANULADO")
        rows = [
            {
                "empleado_id": d.id_empleado_id,
                "empleado_nombre": f"{d.id_empleado.nombre} {d.id_empleado.apellido}",
                "monto": d.monto,
            }
            for d in qs
        ]
        try:
            data = calcular_arqueo_efectivo_usd(rows)
        except NominaDualError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST)
        return Response(data)


class VacacionIndividualViewSet(NulSafeFilterMixin, ActiveFilterMixin, BaseModelViewSet):
    """Gestión de vacaciones individuales LOTTT (cálculo Salario Normal, ledger, asiento y pago)."""

    http_method_names = ["get", "post", "head", "options"]
    queryset = VacacionIndividual.objects.all()
    serializer_class = VacacionIndividualSerializer
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["id_empleado__nombre", "id_empleado__apellido", "id_empleado__cedula", "estado"]
    ordering_fields = ["fecha_inicio", "monto_total", "estado"]
    ordering = ["-fecha_inicio"]

    def get_serializer_class(self):
        if getattr(self, "action", None) == "create":
            return VacacionIndividualCreateSerializer
        return VacacionIndividualSerializer

    def get_queryset(self):
        qs = super().get_queryset().select_related("id_empleado", "id_empresa", "moneda")
        qs = qs.filter(id_empresa__in=get_empresas_visible(self.request.user))
        estado = _no_nul(self.request.query_params.get("estado"), "estado")
        if estado:
            qs = qs.filter(estado=estado.upper())
        return qs

    def create(self, request, *args, **kwargs):
        inp = VacacionIndividualCreateSerializer(data=request.data)
        inp.is_valid(raise_exception=True)
        vd = inp.validated_data
        empresa = resolver_empresa_nomina(request.user, vd.get("id_empresa"))
        emp = Empleado.objects.filter(pk=vd["id_empleado"], empresa=empresa).first()
        if emp is None:
            return Response(
                {"error": "Empleado no encontrado en la empresa activa."}, status=status.HTTP_404_NOT_FOUND
            )
        try:
            vac = crear_vacacion_individual(
                empresa=empresa,
                empleado=emp,
                fecha_inicio=vd["fecha_inicio"],
                fecha_fin=vd["fecha_fin"],
                dias_disfrute=vd.get("dias_disfrute"),
                dias_bono_vacacional=vd.get("dias_bono_vacacional"),
                salario_normal_mensual=vd.get("salario_normal_mensual"),
                deducciones=vd.get("deducciones", 0),
                observaciones=vd.get("observaciones", ""),
            )
        except NominaDualError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST)
        return Response(VacacionIndividualSerializer(vac).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def aprobar(self, request, pk=None):
        from apps.contabilidad.services import AsientoError

        vac = self.get_object()
        try:
            vac, asiento, adv = aprobar_vacacion_individual(vac, usuario=request.user)
        except NominaDualError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST)
        except AsientoError as exc:
            return domain_error_response(exc, status_code=status.HTTP_422_UNPROCESSABLE_ENTITY)
        data = VacacionIndividualSerializer(vac).data
        data["asiento_contable"] = str(asiento.pk) if asiento else None
        if adv:
            data["advertencia_asiento"] = adv
        return Response(data)

    @action(
        detail=True,
        methods=["post"],
        throttle_classes=[*BaseModelViewSet.throttle_classes, EscrituraRateThrottle],
    )
    def pagar(self, request, pk=None):
        from apps.contabilidad.services import AsientoError
        from apps.finanzas.models import CuentaBancariaEmpresa

        vac = self.get_object()
        inp = PagarNominaInputSerializer(data=request.data)
        inp.is_valid(raise_exception=True)
        vd = inp.validated_data
        cuenta = None
        if vd.get("id_cuenta_bancaria"):
            cuenta = CuentaBancariaEmpresa.objects.filter(
                pk=vd["id_cuenta_bancaria"], id_empresa=vac.id_empresa, activo=True
            ).first()
            if cuenta is None:
                return Response(
                    {"error": "Cuenta bancaria no encontrada en la empresa."}, status=status.HTTP_404_NOT_FOUND
                )
        try:
            res = pagar_vacacion_individual(
                vac,
                cuenta_bancaria=cuenta,
                fecha_pago=vd.get("fecha_pago"),
                referencia=vd.get("referencia", ""),
                tasa_bcv=vd.get("tasa_bcv"),
                usuario=request.user,
            )
        except NominaDualError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST)
        except AsientoError as exc:
            return domain_error_response(exc, status_code=status.HTTP_422_UNPROCESSABLE_ENTITY)
        data = VacacionIndividualSerializer(res["vacacion"]).data
        data["movimiento_id"] = res["movimiento_id"]
        data["asiento_pago_id"] = res["asiento_pago_id"]
        return Response(data)

    @action(detail=True, methods=["post"])
    def anular(self, request, pk=None):
        vac = self.get_object()
        try:
            vac = anular_vacacion_individual(vac, usuario=request.user)
        except NominaDualError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST)
        return Response(VacacionIndividualSerializer(vac).data)


class LiquidacionEmpleadoViewSet(NulSafeFilterMixin, ActiveFilterMixin, BaseModelViewSet):
    """Gestión de liquidaciones/finiquitos LOTTT (Art. 142, 144, 196, 92) con egreso y asiento."""

    http_method_names = ["get", "post", "head", "options"]
    queryset = LiquidacionEmpleado.objects.all()
    serializer_class = LiquidacionEmpleadoSerializer
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["id_empleado__nombre", "id_empleado__apellido", "id_empleado__cedula", "estado"]
    ordering_fields = ["fecha_egreso", "neto_pagar", "estado"]
    ordering = ["-fecha_egreso"]

    def get_serializer_class(self):
        if getattr(self, "action", None) == "create":
            return LiquidacionEmpleadoCreateSerializer
        return LiquidacionEmpleadoSerializer

    def get_queryset(self):
        qs = super().get_queryset().select_related("id_empleado", "id_empresa", "moneda")
        qs = qs.filter(id_empresa__in=get_empresas_visible(self.request.user))
        estado = _no_nul(self.request.query_params.get("estado"), "estado")
        if estado:
            qs = qs.filter(estado=estado.upper())
        return qs

    def create(self, request, *args, **kwargs):
        inp = LiquidacionEmpleadoCreateSerializer(data=request.data)
        inp.is_valid(raise_exception=True)
        vd = inp.validated_data
        empresa = resolver_empresa_nomina(request.user, vd.get("id_empresa"))
        emp = Empleado.objects.filter(pk=vd["id_empleado"], empresa=empresa).first()
        if emp is None:
            return Response(
                {"error": "Empleado no encontrado en la empresa activa."}, status=status.HTTP_404_NOT_FOUND
            )
        try:
            liq = crear_liquidacion_empleado(
                empresa=empresa,
                empleado=emp,
                fecha_egreso=vd["fecha_egreso"],
                motivo_egreso=vd.get("motivo_egreso", "RENUNCIA"),
                salario_normal_mensual=vd.get("salario_normal_mensual"),
                salario_integral_mensual=vd.get("salario_integral_mensual"),
                dias_vacaciones_pendientes=vd.get("dias_vacaciones_pendientes"),
                despido_injustificado=vd.get("despido_injustificado"),
                tasa_interes_prestaciones=vd.get("tasa_interes_prestaciones"),
                otras_deducciones=vd.get("otras_deducciones", 0),
                tasa_bcv=vd.get("tasa_bcv"),
                observaciones=vd.get("observaciones", ""),
            )
        except NominaDualError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST)
        return Response(LiquidacionEmpleadoSerializer(liq).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def aprobar(self, request, pk=None):
        from apps.contabilidad.services import AsientoError

        liq = self.get_object()
        try:
            liq, asiento, adv = aprobar_liquidacion_empleado(liq, usuario=request.user)
        except NominaDualError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST)
        except AsientoError as exc:
            return domain_error_response(exc, status_code=status.HTTP_422_UNPROCESSABLE_ENTITY)
        data = LiquidacionEmpleadoSerializer(liq).data
        data["asiento_contable"] = str(asiento.pk) if asiento else None
        if adv:
            data["advertencia_asiento"] = adv
        return Response(data)

    @action(
        detail=True,
        methods=["post"],
        throttle_classes=[*BaseModelViewSet.throttle_classes, EscrituraRateThrottle],
    )
    def pagar(self, request, pk=None):
        from apps.contabilidad.services import AsientoError
        from apps.finanzas.models import CuentaBancariaEmpresa

        liq = self.get_object()
        inp = PagarNominaInputSerializer(data=request.data)
        inp.is_valid(raise_exception=True)
        vd = inp.validated_data
        cuenta = None
        if vd.get("id_cuenta_bancaria"):
            cuenta = CuentaBancariaEmpresa.objects.filter(
                pk=vd["id_cuenta_bancaria"], id_empresa=liq.id_empresa, activo=True
            ).first()
            if cuenta is None:
                return Response(
                    {"error": "Cuenta bancaria no encontrada en la empresa."}, status=status.HTTP_404_NOT_FOUND
                )
        try:
            res = pagar_liquidacion_empleado(
                liq,
                cuenta_bancaria=cuenta,
                fecha_pago=vd.get("fecha_pago"),
                referencia=vd.get("referencia", ""),
                tasa_bcv=vd.get("tasa_bcv"),
                usuario=request.user,
            )
        except NominaDualError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST)
        except AsientoError as exc:
            return domain_error_response(exc, status_code=status.HTTP_422_UNPROCESSABLE_ENTITY)
        data = LiquidacionEmpleadoSerializer(res["liquidacion"]).data
        data["movimiento_id"] = res["movimiento_id"]
        data["asiento_pago_id"] = res["asiento_pago_id"]
        return Response(data)

    @action(detail=True, methods=["post"])
    def anular(self, request, pk=None):
        liq = self.get_object()
        try:
            liq = anular_liquidacion_empleado(liq, usuario=request.user)
        except NominaDualError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST)
        return Response(LiquidacionEmpleadoSerializer(liq).data)


class SimuladorLiquidacionLOTTTView(APIView):
    """POST /api/nomina/simulador-liquidacion/ — calcula Art. 142 LOTTT, Art. 144, Art. 196 y Art. 92."""

    permission_classes = [
        permissions.IsAuthenticated,
        IsMfaEnrolledIfRequired,
        HasGranularAccess,
        HasActiveModulePermission,
    ]
    rbac_modulo = "nomina"
    rbac_accion = "VER"
    modulo_activo = "rrhh"
    throttle_classes = [*APIView.throttle_classes, EscrituraRateThrottle]

    def post(self, request):
        inp = SimularLiquidacionInputSerializer(data=request.data)
        inp.is_valid(raise_exception=True)
        vd = inp.validated_data
        empresa = resolver_empresa_nomina(request.user, vd.get("id_empresa"))
        empleado = Empleado.objects.filter(pk=vd["id_empleado"], empresa=empresa).first()
        if empleado is None:
            raise ValidationError({"id_empleado": "Empleado no encontrado en la empresa activa."})
        try:
            res = simular_liquidacion_lottt(
                empleado=empleado,
                salario_mensual_integral=vd["salario_mensual_integral"],
                salario_normal_mensual=vd.get("salario_normal_mensual"),
                fecha_egreso=vd["fecha_egreso"],
                dias_vacaciones_pendientes=vd["dias_vacaciones_pendientes"],
                despido_injustificado=vd["despido_injustificado"],
                tasa_interes_prestaciones=vd["tasa_interes_prestaciones"],
                empresa=empresa,
                tasa_bcv=vd.get("tasa_bcv"),
            )
        except NominaDualError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST)
        return Response(res)
