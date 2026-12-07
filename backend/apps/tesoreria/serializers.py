import logging
from decimal import ROUND_HALF_UP, Decimal

from django.db import transaction
from rest_framework import serializers

from .models import (
    Caja,
    ConciliacionBancaria,
    ConfiguracionConciliacionCuenta,
    DecisionPreconciliacionBancaria,
    DetalleConciliacionBancaria,
    ExtractoBancarioArchivo,
    MovimientoBancario,
    MovimientoInternoFondo,
    OperacionCambioDivisa,
    PropuestaConciliacionBancaria,
)

logger = logging.getLogger(__name__)


class CajaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Caja
        # CTF-005 (fase 3): whitelist explícita (defensa en profundidad CWE-915).
        fields = [
            "id_caja",
            "nombre",
            "tipo_caja",
            "descripcion",
            "activa",
            "referencia_externa",
            "documento_json",
            "fecha_creacion",
            "saldo_actual",
            "empresa",
            "sucursal",
            "moneda",
            "caja_fisica",
            "plantilla_maestro",
            "metodos_pago",
        ]
        ref_name = "CajaTesoreria"  # evita colisión OpenAPI con finanzas.CajaSerializer


class MovimientoInternoFondoSerializer(serializers.ModelSerializer):
    validar_fondos = serializers.BooleanField(write_only=True, required=False, default=False)

    class Meta:
        model = MovimientoInternoFondo
        # CTF-005 (fase 3): whitelist explícita (defensa en profundidad CWE-915).
        fields = [
            "id",
            "referencia_externa",
            "documento_json",
            "monto",
            "comision",
            "asiento_contable",
            "fecha",
            "descripcion",
            "caja_origen",
            "caja_destino",
            "id_moneda",
            "id_banco_origen",
            "id_banco_destino",
            "usuario",
            "validar_fondos",
        ]
        read_only_fields = ["id", "fecha", "asiento_contable"]

    def validate(self, attrs):
        caja_origen = attrs["caja_origen"] if "caja_origen" in attrs else getattr(self.instance, "caja_origen", None)
        caja_destino = (
            attrs["caja_destino"] if "caja_destino" in attrs else getattr(self.instance, "caja_destino", None)
        )
        banco_origen = (
            attrs["id_banco_origen"] if "id_banco_origen" in attrs else getattr(self.instance, "id_banco_origen", None)
        )
        banco_destino = (
            attrs["id_banco_destino"]
            if "id_banco_destino" in attrs
            else getattr(self.instance, "id_banco_destino", None)
        )
        id_moneda = attrs["id_moneda"] if "id_moneda" in attrs else getattr(self.instance, "id_moneda", None)
        monto_raw = attrs["monto"] if "monto" in attrs else getattr(self.instance, "monto", 0)
        comision_raw = attrs["comision"] if "comision" in attrs else getattr(self.instance, "comision", 0)
        monto = Decimal(str(monto_raw or 0))
        comision = Decimal(str(comision_raw or 0))

        if monto <= Decimal("0.00"):
            raise serializers.ValidationError({"monto": "El monto de la transferencia debe ser mayor a cero."})
        if comision < Decimal("0.00"):
            raise serializers.ValidationError({"comision": "La comisión no puede ser negativa."})
        if caja_origen and caja_destino:
            if caja_origen.empresa_id != caja_destino.empresa_id:
                raise serializers.ValidationError({"caja_destino": "Las cuentas deben pertenecer a la misma empresa."})
            if caja_origen.pk == caja_destino.pk and (banco_origen is None and banco_destino is None):
                raise serializers.ValidationError({"caja_destino": "El origen y destino no pueden ser la misma caja."})
            if banco_origen and banco_destino and banco_origen.pk == banco_destino.pk:
                raise serializers.ValidationError(
                    {"id_banco_destino": "El banco de origen y destino no pueden ser iguales."}
                )
        if banco_origen and caja_origen and banco_origen.id_empresa_id != caja_origen.empresa_id:
            raise serializers.ValidationError({"id_banco_origen": "El banco de origen no pertenece a la empresa."})
        if banco_destino and caja_destino and banco_destino.id_empresa_id != caja_destino.empresa_id:
            raise serializers.ValidationError({"id_banco_destino": "El banco de destino no pertenece a la empresa."})

        moneda_orig = getattr(banco_origen, "id_moneda", None) or getattr(caja_origen, "moneda", None)
        moneda_dest = getattr(banco_destino, "id_moneda", None) or getattr(caja_destino, "moneda", None)
        if moneda_orig is not None and moneda_dest is not None and moneda_orig.pk != moneda_dest.pk:
            raise serializers.ValidationError(
                {"caja_destino": "La cuenta origen y destino deben manejar la misma moneda."}
            )
        if id_moneda is not None:
            if moneda_orig is not None and id_moneda.pk != moneda_orig.pk:
                raise serializers.ValidationError(
                    {"id_moneda": "La moneda de la transferencia debe coincidir con la cuenta de origen."}
                )
            if moneda_dest is not None and id_moneda.pk != moneda_dest.pk:
                raise serializers.ValidationError(
                    {"id_moneda": "La moneda de la transferencia debe coincidir con la cuenta de destino."}
                )
        return attrs

    def create(self, validated_data):
        from apps.contabilidad.models import MapeoContable, PlanCuentas
        from apps.contabilidad.services import AsientoError, crear_asiento_compuesto
        from apps.finanzas.models import CuentaBancariaEmpresa, MovimientoCajaBanco

        validar_fondos = bool(validated_data.pop("validar_fondos", False))

        with transaction.atomic():
            caja_ids = sorted({str(validated_data["caja_origen"].pk), str(validated_data["caja_destino"].pk)})
            cajas_locked = {
                str(c.pk): c for c in Caja.objects.select_for_update().filter(pk__in=caja_ids).order_by("pk")
            }
            caja_orig = cajas_locked[str(validated_data["caja_origen"].pk)]
            caja_dest = cajas_locked[str(validated_data["caja_destino"].pk)]

            bancos_ids = sorted(
                {
                    str(b.pk)
                    for b in (validated_data.get("id_banco_origen"), validated_data.get("id_banco_destino"))
                    if b is not None
                }
            )
            bancos_locked = (
                {
                    str(b.pk): b
                    for b in CuentaBancariaEmpresa.objects.select_for_update().filter(pk__in=bancos_ids).order_by("pk")
                }
                if bancos_ids
                else {}
            )
            banco_orig = (
                bancos_locked[str(validated_data["id_banco_origen"].pk)]
                if validated_data.get("id_banco_origen")
                else None
            )
            banco_dest = (
                bancos_locked[str(validated_data["id_banco_destino"].pk)]
                if validated_data.get("id_banco_destino")
                else None
            )

            monto = Decimal(str(validated_data["monto"])).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            comision = Decimal(str(validated_data.get("comision") or "0.00")).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP
            )
            total_salida = monto + comision

            fuente_orig = banco_orig if banco_orig is not None else caja_orig
            fuente_dest = banco_dest if banco_dest is not None else caja_dest
            saldo_orig_ant = Decimal(str(fuente_orig.saldo_actual or 0))
            saldo_dest_ant = Decimal(str(fuente_dest.saldo_actual or 0))

            if validar_fondos or banco_orig is not None or saldo_orig_ant > Decimal("0.00"):
                if saldo_orig_ant < total_salida:
                    raise serializers.ValidationError(
                        {
                            "monto": (
                                f"Fondos insuficientes en origen (disponible: {saldo_orig_ant}, requerido: {total_salida})."
                            )
                        }
                    )

            movimiento = super().create(validated_data)
            empresa = movimiento.caja_origen.empresa
            moneda_mov = (
                movimiento.id_moneda or getattr(fuente_orig, "id_moneda", None) or getattr(fuente_orig, "moneda", None)
            )
            request = self.context.get("request")
            usuario_mov = movimiento.usuario or (
                request.user if request is not None and getattr(request.user, "is_authenticated", False) else None
            )

            saldo_orig_desp = saldo_orig_ant - monto
            fuente_orig.saldo_actual = saldo_orig_desp - comision
            fuente_orig.save(update_fields=["saldo_actual"])

            saldo_dest_nuevo = saldo_dest_ant + monto
            fuente_dest.saldo_actual = saldo_dest_nuevo
            fuente_dest.save(update_fields=["saldo_actual"])

            # Crear transferencia salida en caja/banco origen
            if usuario_mov is not None:
                MovimientoCajaBanco.objects.create(
                    id_empresa=empresa,
                    fecha_movimiento=movimiento.fecha.date(),
                    hora_movimiento=movimiento.fecha.time(),
                    tipo_movimiento="TRANSFERENCIA_SALIDA",
                    monto=monto,
                    id_moneda=moneda_mov,
                    concepto=(movimiento.descripcion or "Transferencia interna salida")[:255],
                    referencia=(movimiento.referencia_externa or "")[:100],
                    id_caja=movimiento.caja_origen,
                    id_cuenta_bancaria=movimiento.id_banco_origen,
                    id_transaccion_financiera=None,
                    saldo_anterior=saldo_orig_ant,
                    saldo_nuevo=saldo_orig_desp,
                    id_usuario_registro=usuario_mov,
                )
                if comision > Decimal("0.00"):
                    MovimientoCajaBanco.objects.create(
                        id_empresa=empresa,
                        fecha_movimiento=movimiento.fecha.date(),
                        hora_movimiento=movimiento.fecha.time(),
                        tipo_movimiento="EGRESO",
                        monto=comision,
                        id_moneda=moneda_mov,
                        concepto=f"Comisión transferencia interna: {movimiento.descripcion or ''}"[:255],
                        referencia=(movimiento.referencia_externa or "")[:100],
                        id_caja=movimiento.caja_origen,
                        id_cuenta_bancaria=movimiento.id_banco_origen,
                        id_transaccion_financiera=None,
                        saldo_anterior=saldo_orig_desp,
                        saldo_nuevo=fuente_orig.saldo_actual,
                        id_usuario_registro=usuario_mov,
                    )
                # Crear transferencia entrada en caja/banco destino
                MovimientoCajaBanco.objects.create(
                    id_empresa=empresa,
                    fecha_movimiento=movimiento.fecha.date(),
                    hora_movimiento=movimiento.fecha.time(),
                    tipo_movimiento="TRANSFERENCIA_ENTRADA",
                    monto=monto,
                    id_moneda=moneda_mov,
                    concepto=(movimiento.descripcion or "Transferencia interna entrada")[:255],
                    referencia=(movimiento.referencia_externa or "")[:100],
                    id_caja=movimiento.caja_destino,
                    id_cuenta_bancaria=movimiento.id_banco_destino,
                    id_transaccion_financiera=None,
                    saldo_anterior=saldo_dest_ant,
                    saldo_nuevo=saldo_dest_nuevo,
                    id_usuario_registro=usuario_mov,
                )

            # Contabilizar transferencia interna si hay mapeo/plan de cuentas
            mapeo_cambio = (
                MapeoContable.objects.filter(id_empresa=empresa, tipo_asiento="CAMBIO_DIVISA", activo=True)
                .select_related("cuenta_debe", "cuenta_haber")
                .first()
            )
            cta_banco = PlanCuentas.objects.filter(
                id_empresa=empresa, codigo_cuenta__in=["1.1.02", "1.1.1.02"], activo=True, es_imputable=True
            ).first() or (mapeo_cambio.cuenta_debe if mapeo_cambio else None)
            cta_caja = PlanCuentas.objects.filter(
                id_empresa=empresa, codigo_cuenta__in=["1.1.01", "1.1.1.01"], activo=True, es_imputable=True
            ).first() or (mapeo_cambio.cuenta_haber if mapeo_cambio else None)
            cta_orig_cont = cta_banco if banco_orig is not None else (cta_caja or cta_banco)
            cta_dest_cont = cta_banco if banco_dest is not None else (cta_caja or cta_banco)
            cta_comision = None
            if comision > Decimal("0.00"):
                mapeo_gasto = (
                    MapeoContable.objects.filter(id_empresa=empresa, tipo_asiento="GASTO", activo=True)
                    .select_related("cuenta_debe")
                    .first()
                )
                cta_comision = (mapeo_gasto.cuenta_debe if mapeo_gasto else None) or PlanCuentas.objects.filter(
                    id_empresa=empresa,
                    codigo_cuenta__in=["6.2.01", "6.1.01"],
                    activo=True,
                    es_imputable=True,
                ).first()

            if cta_orig_cont is not None and cta_dest_cont is not None and (comision == 0 or cta_comision is not None):
                lineas = [
                    {
                        "cuenta": cta_dest_cont,
                        "debe": monto,
                        "haber": Decimal("0.00"),
                        "descripcion_detalle": f"Entrada transferencia interna {fuente_dest}",
                    },
                    {
                        "cuenta": cta_orig_cont,
                        "debe": Decimal("0.00"),
                        "haber": total_salida,
                        "descripcion_detalle": f"Salida transferencia interna {fuente_orig}",
                    },
                ]
                if comision > Decimal("0.00") and cta_comision is not None:
                    lineas.append(
                        {
                            "cuenta": cta_comision,
                            "debe": comision,
                            "haber": Decimal("0.00"),
                            "descripcion_detalle": "Comisión transferencia interna",
                        }
                    )
                try:
                    asiento = crear_asiento_compuesto(
                        empresa=empresa,
                        descripcion=(movimiento.descripcion or "Transferencia interna de fondos")[:255],
                        lineas=lineas,
                        fecha_asiento=movimiento.fecha.date(),
                        documento=movimiento,
                        tipo="BANCO",
                        usuario=usuario_mov,
                        ambito="FISCAL",
                        aprobar=True,
                    )
                    movimiento.asiento_contable = asiento
                    movimiento.save(update_fields=["asiento_contable"])
                except AsientoError:
                    from apps.contabilidad.services import contabilidad_habilitada

                    if contabilidad_habilitada(empresa):
                        raise
            else:
                from apps.contabilidad.services import contabilidad_habilitada

                if contabilidad_habilitada(empresa):
                    raise AsientoError(
                        "Contabilidad activa requiere cuentas contables (1.1.01/1.1.02) configuradas para transferencias internas."
                    )

        return movimiento


class OperacionCambioDivisaSerializer(serializers.ModelSerializer):
    """
    Registra una operación de cambio de divisa con su doble registro financiero
    (egreso en moneda origen + comisión opcional + ingreso en moneda destino),
    los MovimientoCajaBanco asociados, el Gasto por la comisión y el asiento
    contable CAMBIO_DIVISA — todo dentro de UNA transacción (R-CODE-11, CTF-013).
    """

    class Meta:
        model = OperacionCambioDivisa
        # CTF-005 (fase 3): whitelist explícita (defensa en profundidad CWE-915).
        fields = [
            "id",
            "referencia_externa",
            "documento_json",
            "numero_operacion",
            "fecha_operacion",
            "tipo_operacion",
            "monto_origen",
            "tasa_cambio",
            "monto_destino",
            "comision",
            "referencia_transaccion_origen",
            "referencia_transaccion_destino",
            "tipo_documento_gasto",
            "numero_documento_gasto",
            "observaciones",
            "activo",
            "fecha_creacion",
            "empresa",
            "moneda_origen",
            "moneda_destino",
            "caja_origen",
            "caja_destino",
            "banco_origen",
            "banco_destino",
            "metodo_pago_origen",
            "metodo_pago_destino",
            "casa_de_cambio",
        ]

    _DOS_DECIMALES = Decimal("0.01")
    _CUATRO_DECIMALES = Decimal("0.0001")
    _SEIS_DECIMALES = Decimal("0.000001")

    def validate(self, attrs):
        if self.instance is not None:
            raise serializers.ValidationError(
                {"detail": "Las operaciones de cambio de divisa ejecutadas son inmutables y no pueden modificarse."}
            )
        # finanzas.TransaccionFinanciera exige id_metodo_pago (NOT NULL): sin
        # método de pago el doble registro es imposible — se rechaza con 400.
        if not attrs.get("metodo_pago_origen"):
            raise serializers.ValidationError(
                {"metodo_pago_origen": "Requerido: el egreso genera una TransaccionFinanciera."}
            )
        if not attrs.get("metodo_pago_destino"):
            raise serializers.ValidationError(
                {"metodo_pago_destino": "Requerido: el ingreso genera una TransaccionFinanciera."}
            )

        empresa = attrs.get("empresa")
        mon_orig = attrs.get("moneda_origen")
        mon_dest = attrs.get("moneda_destino")
        if mon_orig is not None and mon_dest is not None and mon_orig.pk == mon_dest.pk:
            raise serializers.ValidationError(
                {"moneda_destino": "La moneda de destino debe ser distinta a la moneda de origen."}
            )
        if Decimal(str(attrs.get("monto_origen") or 0)) <= Decimal("0.00"):
            raise serializers.ValidationError({"monto_origen": "El monto de origen debe ser mayor a cero."})
        if Decimal(str(attrs.get("monto_destino") or 0)) <= Decimal("0.00"):
            raise serializers.ValidationError({"monto_destino": "El monto de destino debe ser mayor a cero."})
        if Decimal(str(attrs.get("tasa_cambio") or 0)) <= Decimal("0.00"):
            raise serializers.ValidationError({"tasa_cambio": "La tasa de cambio debe ser mayor a cero."})
        if Decimal(str(attrs.get("comision") or 0)) < Decimal("0.00"):
            raise serializers.ValidationError({"comision": "La comisión no puede ser negativa."})

        if empresa is not None:
            for campo in ("caja_origen", "caja_destino"):
                caja = attrs.get(campo)
                if caja is not None and caja.empresa_id != empresa.pk:
                    raise serializers.ValidationError({campo: "La caja no pertenece a la empresa indicada."})
            for campo in ("banco_origen", "banco_destino"):
                banco = attrs.get(campo)
                if banco is not None and banco.id_empresa_id != empresa.pk:
                    raise serializers.ValidationError(
                        {campo: "La cuenta bancaria no pertenece a la empresa indicada."}
                    )
            casa = attrs.get("casa_de_cambio")
            if casa is not None and casa.id_empresa_id != empresa.pk:
                raise serializers.ValidationError(
                    {"casa_de_cambio": "La casa de cambio no pertenece a la empresa indicada."}
                )
        return attrs

    def update(self, instance, validated_data):
        raise serializers.ValidationError(
            {"detail": "Las operaciones de cambio de divisa ejecutadas son inmutables y no pueden modificarse."}
        )

    def _monto_en_moneda_destino(self, operacion, monto, moneda_origen_val, moneda_destino_val):
        """Convierte `monto` desde `moneda_origen_val` hacia `moneda_destino_val` sin mezclar divisas."""
        if moneda_destino_val is None or moneda_origen_val is None or moneda_origen_val == moneda_destino_val:
            return Decimal(str(monto)).quantize(self._DOS_DECIMALES, rounding=ROUND_HALF_UP)

        val_base = self._monto_base_empresa(operacion, monto, moneda_origen_val)
        base = operacion.empresa.id_moneda_base
        if base is None or moneda_destino_val == base:
            return val_base

        # Convertir desde base hacia moneda_destino_val
        factor_unit = self._monto_base_empresa(operacion, Decimal("1.0000"), moneda_destino_val)
        if factor_unit and factor_unit > Decimal("0.00"):
            return (val_base / factor_unit).quantize(self._DOS_DECIMALES, rounding=ROUND_HALF_UP)
        return val_base

    def _monto_base_empresa(self, operacion, monto, moneda, *, preferir_tasa_mercado: bool = False):
        """Convierte `monto` (Decimal, en `moneda`) a la moneda base de la empresa."""
        from django.db.models import Case, IntegerField, Q, Value, When

        from apps.finanzas.models import TasaCambio

        monto = Decimal(str(monto))
        base = operacion.empresa.id_moneda_base
        if base is None or moneda == base:
            return monto.quantize(self._DOS_DECIMALES, rounding=ROUND_HALF_UP)

        fecha = operacion.fecha_operacion.date()
        tasa_op = Decimal(str(operacion.tasa_cambio))

        if not preferir_tasa_mercado:
            if moneda == operacion.moneda_origen and operacion.moneda_destino == base:
                return (monto * tasa_op).quantize(self._DOS_DECIMALES, rounding=ROUND_HALF_UP)
            if moneda == operacion.moneda_destino and operacion.moneda_origen == base and tasa_op:
                return (monto / tasa_op).quantize(self._DOS_DECIMALES, rounding=ROUND_HALF_UP)

        filtro_emp = Q(id_empresa=operacion.empresa) | Q(id_empresa__isnull=True)
        prio_emp = Case(
            When(id_empresa=operacion.empresa, then=Value(0)),
            default=Value(1),
            output_field=IntegerField(),
        )
        tasa = (
            TasaCambio.objects.filter(
                filtro_emp,
                id_moneda_origen=moneda,
                id_moneda_destino=base,
                fecha_tasa__lte=fecha,
            )
            .annotate(_emp_prio=prio_emp)
            .order_by("_emp_prio", "-fecha_tasa", "-hora_tasa")
            .first()
        )
        if tasa:
            return (monto * Decimal(str(tasa.valor_tasa))).quantize(self._DOS_DECIMALES, rounding=ROUND_HALF_UP)
        inversa = (
            TasaCambio.objects.filter(
                filtro_emp,
                id_moneda_origen=base,
                id_moneda_destino=moneda,
                fecha_tasa__lte=fecha,
            )
            .annotate(_emp_prio=prio_emp)
            .order_by("_emp_prio", "-fecha_tasa", "-hora_tasa")
            .first()
        )
        if inversa and Decimal(str(inversa.valor_tasa)):
            return (monto / Decimal(str(inversa.valor_tasa))).quantize(self._DOS_DECIMALES, rounding=ROUND_HALF_UP)

        if moneda == operacion.moneda_origen and operacion.moneda_destino == base:
            return (monto * tasa_op).quantize(self._DOS_DECIMALES, rounding=ROUND_HALF_UP)
        if moneda == operacion.moneda_destino and operacion.moneda_origen == base and tasa_op:
            return (monto / tasa_op).quantize(self._DOS_DECIMALES, rounding=ROUND_HALF_UP)

        raise serializers.ValidationError(
            {
                "tasa_cambio": (
                    f"No hay TasaCambio para convertir {moneda.codigo_iso} a la moneda "
                    f"base de la empresa ({base.codigo_iso}). Registre la tasa del día."
                )
            }
        )

    def _actualizar_saldo_y_crear_movimiento(
        self,
        *,
        operacion,
        usuario,
        tipo,
        monto,
        moneda,
        concepto,
        caja,
        banco,
        referencia,
        metodo,
        caja_locked=None,
        banco_locked=None,
    ):
        from apps.finanzas.models import MovimientoCajaBanco, TransaccionFinanciera

        empresa = operacion.empresa
        fecha = operacion.fecha_operacion
        monto_base = self._monto_base_empresa(operacion, monto, moneda, preferir_tasa_mercado=True)
        transaccion = TransaccionFinanciera.objects.create(
            id_empresa=empresa,
            fecha_hora_transaccion=fecha,
            tipo_transaccion=tipo,
            monto_transaccion=monto,
            id_moneda_transaccion=moneda,
            id_moneda_base=empresa.id_moneda_base,
            monto_base_empresa=monto_base,
            descripcion=concepto,
            id_caja=caja,
            id_cuenta_bancaria=banco,
            referencia_pago=referencia,
            id_metodo_pago=metodo,
            id_usuario_registro=usuario,
        )

        destino_saldo = banco_locked if banco_locked is not None else caja_locked
        saldo_ant = Decimal("0.00")
        saldo_nuevo = Decimal("0.00")
        monto_cta = Decimal(str(monto)).quantize(self._DOS_DECIMALES, rounding=ROUND_HALF_UP)
        if destino_saldo is not None:
            moneda_cta = getattr(destino_saldo, "id_moneda", None) or getattr(destino_saldo, "moneda", None)
            if moneda_cta is not None and moneda_cta != moneda:
                monto_cta = self._monto_en_moneda_destino(operacion, monto, moneda, moneda_cta)
            saldo_ant = Decimal(str(destino_saldo.saldo_actual or 0))
            saldo_nuevo = saldo_ant - monto_cta if tipo == "EGRESO" else saldo_ant + monto_cta
            destino_saldo.saldo_actual = saldo_nuevo
            destino_saldo.save(update_fields=["saldo_actual"])

        MovimientoCajaBanco.objects.create(
            id_empresa=empresa,
            fecha_movimiento=fecha.date(),
            hora_movimiento=fecha.time(),
            tipo_movimiento=tipo,
            monto=monto,
            id_moneda=moneda,
            concepto=concepto,
            referencia=referencia or "",
            id_caja=caja,
            id_cuenta_bancaria=banco,
            id_transaccion_financiera=transaccion,
            saldo_anterior=saldo_ant,
            saldo_nuevo=saldo_nuevo,
            id_usuario_registro=usuario,
        )
        return transaccion

    def _crear_transaccion_y_movimiento(
        self, *, operacion, usuario, tipo, monto, moneda, concepto, caja, banco, referencia, metodo
    ):
        return self._actualizar_saldo_y_crear_movimiento(
            operacion=operacion,
            usuario=usuario,
            tipo=tipo,
            monto=monto,
            moneda=moneda,
            concepto=concepto,
            caja=caja,
            banco=banco,
            referencia=referencia,
            metodo=metodo,
        )

    def create(self, validated_data):
        import uuid

        from apps.contabilidad.services import generar_asiento_o_fallar
        from apps.gastos.models import CategoriaGasto, Gasto
        from apps.gestion_aprobaciones.services import crear_solicitud, esta_aprobada, requiere_aprobacion

        # CTF-013: el usuario sale del request (OperacionCambioDivisa no tiene
        # campo `usuario`; antes se leía de validated_data y quedaba None).
        request = self.context.get("request")
        usuario = getattr(request, "user", None)
        if usuario is None or not usuario.is_authenticated:
            raise serializers.ValidationError({"usuario": "Se requiere un usuario autenticado."})

        # Conector opt-in a gestion_aprobaciones (T03): si existe regla activa
        # OPERACION_CAMBIO_DIVISA para la empresa y el monto_origen entra en rango,
        # exige solicitud aprobada antes de abrir la atomicidad contable/financiera.
        empresa = validated_data["empresa"]
        monto_origen = Decimal(str(validated_data["monto_origen"]))
        numero_operacion = validated_data["numero_operacion"]
        if requiere_aprobacion(empresa, "OPERACION_CAMBIO_DIVISA", monto_origen):

            class _OperacionCambioRef:
                nombre_modelo_aprobacion = "OperacionCambioDivisa"

                def __init__(self, ref_pk: uuid.UUID) -> None:
                    self.pk = ref_pk

            comision_dec = Decimal(str(validated_data.get("comision") or "0")).quantize(
                self._CUATRO_DECIMALES, rounding=ROUND_HALF_UP
            )
            tasa_dec = Decimal(str(validated_data["tasa_cambio"])).quantize(
                self._SEIS_DECIMALES, rounding=ROUND_HALF_UP
            )
            monto_dest_dec = Decimal(str(validated_data["monto_destino"])).quantize(
                self._CUATRO_DECIMALES, rounding=ROUND_HALF_UP
            )
            monto_orig_dec = monto_origen.quantize(self._CUATRO_DECIMALES, rounding=ROUND_HALF_UP)
            firma_op = "|".join(
                [
                    "omni:OperacionCambioDivisa",
                    str(empresa.pk),
                    str(numero_operacion),
                    str(validated_data["tipo_operacion"]),
                    str(validated_data["moneda_origen"].pk),
                    str(validated_data["moneda_destino"].pk),
                    str(monto_orig_dec),
                    str(tasa_dec),
                    str(monto_dest_dec),
                    str(comision_dec),
                ]
            )
            ref_pk = uuid.uuid5(uuid.NAMESPACE_URL, firma_op)
            doc_ref = _OperacionCambioRef(ref_pk)
            monto_verif = monto_origen.quantize(self._DOS_DECIMALES, rounding=ROUND_HALF_UP)
            if not esta_aprobada(doc_ref, monto_minimo_aprobado=monto_verif):
                crear_solicitud(doc_ref, empresa, usuario, "OPERACION_CAMBIO_DIVISA", monto_origen)
                raise serializers.ValidationError(
                    {
                        "detail": (
                            "La operación de cambio de divisa supera el umbral y requiere aprobación. "
                            "Se registró la solicitud; un aprobador debe resolverla antes de ejecutar la operación."
                        )
                    }
                )

        # R-CODE-11: doble registro + gasto + asiento — todo o nada.
        with transaction.atomic():
            from apps.contabilidad.models import MapeoContable, PlanCuentas
            from apps.contabilidad.services import crear_asiento_compuesto
            from apps.finanzas.models import CuentaBancariaEmpresa

            operacion = super().create(validated_data)
            empresa = operacion.empresa
            descripcion = operacion.observaciones or ""

            caja_ids = sorted({str(c.pk) for c in (operacion.caja_origen, operacion.caja_destino) if c is not None})
            cajas_locked = (
                {str(c.pk): c for c in Caja.objects.select_for_update().filter(pk__in=caja_ids).order_by("pk")}
                if caja_ids
                else {}
            )
            banco_ids = sorted({str(b.pk) for b in (operacion.banco_origen, operacion.banco_destino) if b is not None})
            bancos_locked = (
                {
                    str(b.pk): b
                    for b in CuentaBancariaEmpresa.objects.select_for_update().filter(pk__in=banco_ids).order_by("pk")
                }
                if banco_ids
                else {}
            )

            caja_orig_l = cajas_locked.get(str(operacion.caja_origen_id)) if operacion.caja_origen_id else None
            caja_dest_l = cajas_locked.get(str(operacion.caja_destino_id)) if operacion.caja_destino_id else None
            banco_orig_l = bancos_locked.get(str(operacion.banco_origen_id)) if operacion.banco_origen_id else None
            banco_dest_l = bancos_locked.get(str(operacion.banco_destino_id)) if operacion.banco_destino_id else None

            # Egreso por monto_origen
            self._actualizar_saldo_y_crear_movimiento(
                operacion=operacion,
                usuario=usuario,
                tipo="EGRESO",
                monto=operacion.monto_origen,
                moneda=operacion.moneda_origen,
                concepto=f"Cambio de divisas: {descripcion}",
                caja=operacion.caja_origen,
                banco=operacion.banco_origen,
                referencia=operacion.referencia_transaccion_origen,
                metodo=operacion.metodo_pago_origen,
                caja_locked=caja_orig_l,
                banco_locked=banco_orig_l,
            )

            # Egreso por comisión (si aplica) + Gasto asociado
            if operacion.comision and operacion.comision > 0:
                self._actualizar_saldo_y_crear_movimiento(
                    operacion=operacion,
                    usuario=usuario,
                    tipo="EGRESO",
                    monto=operacion.comision,
                    moneda=operacion.moneda_origen,
                    concepto=f"Comisión cambio divisas: {descripcion}",
                    caja=operacion.caja_origen,
                    banco=operacion.banco_origen,
                    referencia=operacion.referencia_transaccion_origen,
                    metodo=operacion.metodo_pago_origen,
                    caja_locked=caja_orig_l,
                    banco_locked=banco_orig_l,
                )
                # CTF-013: el código anterior importaba `apps.gastos.models.DocumentoGasto`,
                # que NO existe (ImportError seguro). El modelo real es `Gasto`.
                categoria, _ = CategoriaGasto.objects.get_or_create(
                    id_empresa=empresa,
                    nombre_categoria="Comisiones cambio de divisa",
                    defaults={"descripcion": "Comisiones de operaciones de cambio de divisa"},
                )
                Gasto.objects.create(
                    id_empresa=empresa,
                    fecha_gasto=operacion.fecha_operacion.date(),
                    descripcion=(f"Comisión cambio divisas {operacion.numero_operacion}: {descripcion}"),
                    monto=Decimal(str(operacion.comision)).quantize(self._DOS_DECIMALES, rounding=ROUND_HALF_UP),
                    id_moneda=operacion.moneda_origen,
                    id_categoria_gasto=categoria,
                    estado_gasto="APROBADO",
                )

            # Ingreso por monto_destino
            self._actualizar_saldo_y_crear_movimiento(
                operacion=operacion,
                usuario=usuario,
                tipo="INGRESO",
                monto=operacion.monto_destino,
                moneda=operacion.moneda_destino,
                concepto=f"Cambio de divisas: {descripcion}",
                caja=operacion.caja_destino,
                banco=operacion.banco_destino,
                referencia=operacion.referencia_transaccion_destino,
                metodo=operacion.metodo_pago_destino,
                caja_locked=caja_dest_l,
                banco_locked=banco_dest_l,
            )

            # Conversión real multimoneda hacia moneda base/funcional + diferencial cambiario + comisión
            val_orig_base = self._monto_base_empresa(
                operacion, operacion.monto_origen, operacion.moneda_origen, preferir_tasa_mercado=True
            )
            val_dest_base = self._monto_base_empresa(
                operacion, operacion.monto_destino, operacion.moneda_destino, preferir_tasa_mercado=True
            )
            dif_cambiario = (val_dest_base - val_orig_base).quantize(self._DOS_DECIMALES, rounding=ROUND_HALF_UP)
            comision_base = (
                self._monto_base_empresa(
                    operacion, operacion.comision, operacion.moneda_origen, preferir_tasa_mercado=True
                )
                if (operacion.comision and operacion.comision > 0)
                else Decimal("0.00")
            )

            mapeo_cambio = (
                MapeoContable.objects.filter(id_empresa=empresa, tipo_asiento="CAMBIO_DIVISA", activo=True)
                .select_related("cuenta_debe", "cuenta_haber")
                .first()
            )
            mapeo_gasto = (
                MapeoContable.objects.filter(id_empresa=empresa, tipo_asiento="GASTO", activo=True)
                .select_related("cuenta_debe")
                .first()
            )
            if dif_cambiario == Decimal("0.00") and (comision_base == Decimal("0.00") or mapeo_gasto is None):
                # Camino compatible cuando tasa op == mercado y no hay cuenta de gasto configurada para comisión
                generar_asiento_o_fallar("CAMBIO_DIVISA", operacion, empresa, monto=val_orig_base, usuario=usuario)
            elif mapeo_cambio is not None:
                lineas_fx = [
                    {
                        "cuenta": mapeo_cambio.cuenta_debe,
                        "debe": val_dest_base,
                        "haber": Decimal("0.00"),
                        "descripcion_detalle": f"Ingreso cambio divisas {operacion.numero_operacion}",
                    },
                    {
                        "cuenta": mapeo_cambio.cuenta_haber,
                        "debe": Decimal("0.00"),
                        "haber": val_orig_base + (comision_base if mapeo_gasto is not None else Decimal("0.00")),
                        "descripcion_detalle": f"Salida cambio divisas {operacion.numero_operacion}",
                    },
                ]
                if comision_base > Decimal("0.00") and mapeo_gasto is not None:
                    lineas_fx.append(
                        {
                            "cuenta": mapeo_gasto.cuenta_debe,
                            "debe": comision_base,
                            "haber": Decimal("0.00"),
                            "descripcion_detalle": f"Comisión cambio divisas {operacion.numero_operacion}",
                        }
                    )
                if dif_cambiario > Decimal("0.00"):
                    mapeo_gan = (
                        MapeoContable.objects.filter(
                            id_empresa=empresa, tipo_asiento="GANANCIA_CAMBIARIA", activo=True
                        )
                        .select_related("cuenta_haber")
                        .first()
                    )
                    cta_gan = (
                        (mapeo_gan.cuenta_haber if mapeo_gan else None)
                        or PlanCuentas.objects.filter(
                            id_empresa=empresa, codigo_cuenta="4.2.01", activo=True, es_imputable=True
                        ).first()
                        or mapeo_cambio.cuenta_haber
                    )
                    lineas_fx.append(
                        {
                            "cuenta": cta_gan,
                            "debe": Decimal("0.00"),
                            "haber": dif_cambiario,
                            "descripcion_detalle": f"Diferencial cambiario positivo {operacion.numero_operacion}",
                        }
                    )
                elif dif_cambiario < Decimal("0.00"):
                    mapeo_per = (
                        MapeoContable.objects.filter(id_empresa=empresa, tipo_asiento="PERDIDA_CAMBIARIA", activo=True)
                        .select_related("cuenta_debe")
                        .first()
                    )
                    cta_per = (
                        (mapeo_per.cuenta_debe if mapeo_per else None)
                        or PlanCuentas.objects.filter(
                            id_empresa=empresa, codigo_cuenta="6.2.01", activo=True, es_imputable=True
                        ).first()
                        or mapeo_cambio.cuenta_debe
                    )
                    lineas_fx.append(
                        {
                            "cuenta": cta_per,
                            "debe": abs(dif_cambiario),
                            "haber": Decimal("0.00"),
                            "descripcion_detalle": f"Diferencial cambiario negativo {operacion.numero_operacion}",
                        }
                    )
                crear_asiento_compuesto(
                    empresa=empresa,
                    descripcion=f"Cambio de divisa {operacion.numero_operacion}",
                    lineas=lineas_fx,
                    fecha_asiento=operacion.fecha_operacion.date(),
                    documento=operacion,
                    tipo="CAMBIO_DIVISA",
                    usuario=usuario,
                    ambito="FISCAL",
                    aprobar=True,
                )
            else:
                # Delega para respetar la política contabilidad_activa -> AsientoError (422) vs warning best-effort
                generar_asiento_o_fallar("CAMBIO_DIVISA", operacion, empresa, monto=val_orig_base, usuario=usuario)

        return operacion


class ExtractoBancarioArchivoSerializer(serializers.ModelSerializer):
    cuenta_nombre_banco = serializers.CharField(source="id_cuenta_bancaria.nombre_banco", read_only=True)
    cuenta_numero = serializers.CharField(source="id_cuenta_bancaria.numero_cuenta", read_only=True)

    class Meta:
        model = ExtractoBancarioArchivo
        fields = [
            "id",
            "id_empresa",
            "id_cuenta_bancaria",
            "cuenta_nombre_banco",
            "cuenta_numero",
            "formato_banco",
            "nombre_archivo",
            "sha256",
            "tamano_bytes",
            "moneda",
            "fecha_desde",
            "fecha_hasta",
            "saldo_inicial",
            "saldo_final",
            "total_debitos",
            "total_creditos",
            "total_lineas",
            "lineas_nuevas",
            "lineas_duplicadas",
            "cuadra",
            "observaciones",
            "subido_por",
            "activo",
            "fecha_creacion",
        ]
        read_only_fields = fields


class ImportarExtractoRequestSerializer(serializers.Serializer):
    empresa = serializers.UUIDField(required=False)
    cuenta_bancaria = serializers.UUIDField(required=True)
    formato_banco = serializers.CharField(required=False, allow_blank=True, max_length=30)
    archivo = serializers.FileField(required=True)


class ImportarExtractoResponseSerializer(serializers.Serializer):
    archivo = ExtractoBancarioArchivoSerializer(read_only=True)
    ya_existia_archivo = serializers.BooleanField(read_only=True)
    lineas_nuevas = serializers.IntegerField(read_only=True)
    lineas_duplicadas = serializers.IntegerField(read_only=True)
    cuadra = serializers.BooleanField(read_only=True)
    saltos = serializers.ListField(child=serializers.CharField(), read_only=True)
    avisos = serializers.ListField(child=serializers.CharField(), read_only=True)


class SaldoCuentaExtractoSerializer(serializers.Serializer):
    cuenta_id = serializers.UUIDField(read_only=True)
    nombre_banco = serializers.CharField(read_only=True)
    numero_cuenta = serializers.CharField(read_only=True)
    moneda = serializers.CharField(read_only=True)
    fecha_corte = serializers.DateField(allow_null=True, read_only=True)
    saldo = serializers.CharField(allow_null=True, read_only=True)
    tasa_usd_ves = serializers.CharField(allow_null=True, read_only=True)
    saldo_usd = serializers.CharField(allow_null=True, read_only=True)
    saldo_ves = serializers.CharField(allow_null=True, read_only=True)
    n_cortes = serializers.IntegerField(read_only=True)
    cortes_sin_cuadrar = serializers.IntegerField(read_only=True)
    alertas = serializers.ListField(child=serializers.CharField(), read_only=True)


class SaldosConsolidadosResponseSerializer(serializers.Serializer):
    total_usd = serializers.CharField(read_only=True)
    total_ves = serializers.CharField(read_only=True)
    fechas_de_corte = serializers.ListField(child=serializers.DateField(), read_only=True)
    cuentas_sin_tasa = serializers.ListField(child=serializers.CharField(), read_only=True)
    cuentas = SaldoCuentaExtractoSerializer(many=True, read_only=True)
    formatos_soportados = serializers.ListField(child=serializers.CharField(), read_only=True)


class MovimientoBancarioSerializer(serializers.ModelSerializer):
    pago_contacto_id = serializers.UUIDField(
        source="id_pago_conciliado.id_contacto_id",
        read_only=True,
        allow_null=True,
        default=None,
    )
    _CAMPOS_INMUTABLES_CONTABLE = (
        "id_empresa",
        "id_cuenta_bancaria",
        "fecha_mov",
        "tipo",
        "monto",
        "origen",
        "referencia",
    )

    class Meta:
        model = MovimientoBancario
        fields = [
            "id",
            "id_empresa",
            "id_cuenta_bancaria",
            "id_archivo_extracto",
            "fecha_mov",
            "descripcion",
            "tipo",
            "monto",
            "referencia",
            "estado",
            "id_pago_conciliado",
            "pago_contacto_id",
            "huella",
            "saldo_posterior",
            "orden_en_archivo",
            "codigo_operacion",
            "correlativo",
            "categoria_clasificacion",
            "regla_clasificacion",
            "activo",
            "origen",
            "fecha_creacion",
        ]
        read_only_fields = [
            "id",
            "id_archivo_extracto",
            "estado",
            "id_pago_conciliado",
            "pago_contacto_id",
            "huella",
            "saldo_posterior",
            "orden_en_archivo",
            "codigo_operacion",
            "correlativo",
            "categoria_clasificacion",
            "regla_clasificacion",
            "activo",
            "fecha_creacion",
        ]

    def validate_monto(self, value):
        if Decimal(str(value)) <= Decimal("0"):
            raise serializers.ValidationError("El monto del movimiento bancario debe ser mayor a cero.")
        return value

    def validate(self, attrs):
        empresa = attrs.get("id_empresa") or (self.instance.id_empresa if self.instance is not None else None)
        cuenta = attrs.get("id_cuenta_bancaria") or (
            self.instance.id_cuenta_bancaria if self.instance is not None else None
        )
        if empresa is not None and cuenta is not None and str(cuenta.id_empresa_id) != str(empresa.pk):
            raise serializers.ValidationError(
                {"id_cuenta_bancaria": "La cuenta bancaria no pertenece a la empresa indicada."}
            )

        fechas_revisar: list = []
        if "fecha_mov" in attrs and attrs["fecha_mov"] is not None:
            fechas_revisar.append(attrs["fecha_mov"])
        if self.instance is not None and self.instance.fecha_mov is not None:
            fechas_revisar.append(self.instance.fecha_mov)
        if empresa is not None and cuenta is not None and fechas_revisar:
            for f_mov in set(fechas_revisar):
                if ConciliacionBancaria.objects.filter(
                    id_empresa=empresa,
                    id_cuenta_bancaria=cuenta,
                    periodo_inicio__lte=f_mov,
                    periodo_fin__gte=f_mov,
                    estado="CERRADA",
                ).exists():
                    raise serializers.ValidationError(
                        {
                            "fecha_mov": (
                                "El período de conciliación bancaria para esta fecha " "ya se encuentra cerrado."
                            )
                        }
                    )

        if self.instance is not None:
            tiene_decision_humana = (
                PropuestaConciliacionBancaria.objects.filter(
                    id_empresa_id=self.instance.id_empresa_id,
                    id_movimiento_bancario=self.instance,
                    activo=True,
                )
                .exclude(estado="PENDIENTE")
                .exists()
            )
            if self.instance.estado == "CONCILIADO" or self.instance.origen == "EXTRACTO" or tiene_decision_humana:
                modificados = [
                    campo
                    for campo in self._CAMPOS_INMUTABLES_CONTABLE
                    if campo in attrs and attrs[campo] != getattr(self.instance, campo)
                ]
                if modificados:
                    if self.instance.estado == "CONCILIADO":
                        motivo = "conciliado"
                    elif tiene_decision_humana:
                        motivo = "con una decisión humana de pre-conciliación registrada"
                    else:
                        motivo = "importado desde un extracto bancario validado"
                    raise serializers.ValidationError(
                        {campo: f"No se puede modificar '{campo}' en un movimiento {motivo}." for campo in modificados}
                    )
        return attrs


class ConciliacionBancariaSerializer(serializers.ModelSerializer):
    class Meta:
        model = ConciliacionBancaria
        fields = [
            "id",
            "id_empresa",
            "id_cuenta_bancaria",
            "periodo_inicio",
            "periodo_fin",
            "saldo_banco",
            "saldo_libro",
            "diferencia",
            "estado",
            "movimientos_conciliados",
            "movimientos_pendientes",
            "realizada_por",
            "fecha_creacion",
            "fecha_cierre",
            "observaciones",
        ]
        read_only_fields = [
            "id",
            "diferencia",
            "estado",
            "movimientos_conciliados",
            "movimientos_pendientes",
            "fecha_creacion",
            "fecha_cierre",
        ]

    def validate(self, attrs):
        if isinstance(self.instance, ConciliacionBancaria) and self.instance.estado == "CERRADA":
            raise serializers.ValidationError(
                {"estado": "Una conciliación bancaria CERRADA es inmutable y no puede modificarse."}
            )
        return attrs


class DetalleConciliacionBancariaSerializer(serializers.ModelSerializer):
    class Meta:
        model = DetalleConciliacionBancaria
        fields = [
            "id",
            "id_empresa",
            "id_conciliacion",
            "movimientos_bancarios",
            "pagos",
            "movimientos_caja_banco",
            "tipo_relacion",
            "monto_extracto",
            "monto_contable",
            "diferencia",
            "observaciones",
            "realizado_por",
            "fecha_creacion",
        ]
        read_only_fields = ["id", "diferencia", "realizado_por", "fecha_creacion"]

    def validate(self, attrs):
        conc_actual = getattr(self.instance, "id_conciliacion", None)
        conc_nueva = attrs.get("id_conciliacion")
        if conc_actual is not None and conc_actual.estado == "CERRADA":
            raise serializers.ValidationError(
                {"id_conciliacion": "No se pueden modificar detalles de una conciliación bancaria CERRADA."}
            )
        if conc_nueva is not None and conc_nueva.estado == "CERRADA":
            raise serializers.ValidationError(
                {"id_conciliacion": "No se pueden asociar detalles a una conciliación bancaria CERRADA."}
            )

        conc = conc_nueva or conc_actual
        empresa = attrs["id_empresa"] if "id_empresa" in attrs else getattr(self.instance, "id_empresa", None)
        if conc is not None and empresa is not None and conc.id_empresa_id != empresa.pk:
            raise serializers.ValidationError(
                {"id_conciliacion": "La conciliación bancaria no pertenece a la empresa indicada."}
            )
        empresa_id_eff = empresa.pk if empresa is not None else (conc.id_empresa_id if conc is not None else None)

        movs = attrs.get("movimientos_bancarios")
        if movs is not None:
            existentes_ids = (
                set(self.instance.movimientos_bancarios.values_list("pk", flat=True))
                if self.instance is not None
                else set()
            )
            for mov in movs:
                if empresa_id_eff is not None and mov.id_empresa_id != empresa_id_eff:
                    raise serializers.ValidationError(
                        {
                            "movimientos_bancarios": "Todos los movimientos bancarios deben pertenecer a la misma empresa."
                        }
                    )
                if conc is not None and mov.id_cuenta_bancaria_id != conc.id_cuenta_bancaria_id:
                    raise serializers.ValidationError(
                        {
                            "movimientos_bancarios": (
                                "El movimiento bancario no corresponde a la cuenta de la conciliación."
                            )
                        }
                    )
                if mov.pk not in existentes_ids and mov.estado == "CONCILIADO":
                    raise serializers.ValidationError(
                        {"movimientos_bancarios": "El movimiento bancario ya se encuentra conciliado."}
                    )
                en_cerrada = mov.detalles_conciliacion.filter(id_conciliacion__estado="CERRADA")
                if self.instance is not None:
                    en_cerrada = en_cerrada.exclude(pk=self.instance.pk)
                if en_cerrada.exists():
                    raise serializers.ValidationError(
                        {"movimientos_bancarios": "El movimiento bancario pertenece a una conciliación CERRADA."}
                    )

        pagos = attrs.get("pagos")
        if pagos is not None and empresa_id_eff is not None:
            for pago in pagos:
                if pago.id_empresa_id != empresa_id_eff:
                    raise serializers.ValidationError(
                        {"pagos": "Todos los pagos deben pertenecer a la misma empresa."}
                    )

        mcbs = attrs.get("movimientos_caja_banco")
        if mcbs is not None:
            for mcb in mcbs:
                if empresa_id_eff is not None and mcb.id_empresa_id != empresa_id_eff:
                    raise serializers.ValidationError(
                        {
                            "movimientos_caja_banco": (
                                "Todos los movimientos contables deben pertenecer a la misma empresa."
                            )
                        }
                    )
                if (
                    conc is not None
                    and mcb.id_cuenta_bancaria_id
                    and mcb.id_cuenta_bancaria_id != conc.id_cuenta_bancaria_id
                ):
                    raise serializers.ValidationError(
                        {
                            "movimientos_caja_banco": "El movimiento de banco no corresponde a la cuenta de la conciliación."
                        }
                    )
        return attrs


class ConciliarMovimientosRequestSerializer(serializers.Serializer):
    movimiento_bancario_ids = serializers.ListField(child=serializers.UUIDField(), allow_empty=False)
    pago_ids = serializers.ListField(child=serializers.UUIDField(), required=False, default=list)
    movimiento_caja_banco_ids = serializers.ListField(child=serializers.UUIDField(), required=False, default=list)
    tolerancia = serializers.DecimalField(max_digits=10, decimal_places=2, required=False, default=Decimal("0.01"))
    observaciones = serializers.CharField(required=False, allow_blank=True, default="", max_length=1000)


class ConfiguracionConciliacionCuentaSerializer(serializers.ModelSerializer):
    cuenta_nombre_banco = serializers.CharField(source="id_cuenta_bancaria.nombre_banco", read_only=True)
    cuenta_numero = serializers.CharField(source="id_cuenta_bancaria.numero_cuenta", read_only=True)

    class Meta:
        model = ConfiguracionConciliacionCuenta
        fields = [
            "id",
            "id_empresa",
            "id_cuenta_bancaria",
            "cuenta_nombre_banco",
            "cuenta_numero",
            "id_cuenta_comisiones",
            "codigo_cuenta_comisiones",
            "id_cuenta_igtf",
            "codigo_cuenta_igtf",
            "id_cuenta_transito_pendientes",
            "codigo_cuenta_transito_pendientes",
            "id_conector_odoo",
            "odoo_journal_id",
            "ventana_dias",
            "incluir_pagos_nativos",
            "incluir_pagos_odoo",
            "activo",
            "fecha_creacion",
            "fecha_actualizacion",
        ]
        read_only_fields = [
            "id",
            "cuenta_nombre_banco",
            "cuenta_numero",
            "activo",
            "fecha_creacion",
            "fecha_actualizacion",
        ]

    def validate_ventana_dias(self, value: int) -> int:
        if value < 0 or value > 30:
            raise serializers.ValidationError("ventana_dias debe estar entre 0 y 30 días.")
        return value

    def validate(self, attrs):
        empresa = attrs.get("id_empresa") or (self.instance.id_empresa if self.instance is not None else None)
        cuenta = attrs.get("id_cuenta_bancaria") or (
            self.instance.id_cuenta_bancaria if self.instance is not None else None
        )
        if (
            self.instance is not None
            and "id_empresa" in attrs
            and str(attrs["id_empresa"].pk) != str(self.instance.id_empresa_id)
        ):
            raise serializers.ValidationError(
                {"id_empresa": "No se puede transferir una configuración a otra empresa."}
            )
        if empresa is not None and cuenta is not None and str(cuenta.id_empresa_id) != str(empresa.pk):
            raise serializers.ValidationError(
                {"id_cuenta_bancaria": "La cuenta bancaria no pertenece a la empresa indicada."}
            )

        for campo_cuenta in (
            "id_cuenta_comisiones",
            "id_cuenta_igtf",
            "id_cuenta_transito_pendientes",
        ):
            plan = attrs.get(
                campo_cuenta,
                getattr(self.instance, campo_cuenta, None) if self.instance is not None else None,
            )
            if plan is not None:
                if empresa is not None and str(plan.id_empresa_id) != str(empresa.pk):
                    raise serializers.ValidationError({campo_cuenta: "La cuenta contable pertenece a otra empresa."})
                if not plan.activo:
                    raise serializers.ValidationError(
                        {campo_cuenta: "La cuenta contable indicada se encuentra inactiva."}
                    )

        conector = attrs.get(
            "id_conector_odoo",
            self.instance.id_conector_odoo if self.instance is not None else None,
        )
        if conector is not None:
            if empresa is not None and str(conector.id_empresa_id) != str(empresa.pk):
                raise serializers.ValidationError({"id_conector_odoo": "El conector Odoo pertenece a otra empresa."})
            if conector.id_proveedor is None or conector.id_proveedor.codigo != "odoo":
                raise serializers.ValidationError(
                    {"id_conector_odoo": ("El conector seleccionado no corresponde al proveedor 'odoo'.")}
                )

        incluir_odoo = attrs.get(
            "incluir_pagos_odoo",
            self.instance.incluir_pagos_odoo if self.instance is not None else False,
        )
        journal_id = attrs.get(
            "odoo_journal_id",
            self.instance.odoo_journal_id if self.instance is not None else None,
        )
        if incluir_odoo and (conector is None or not journal_id):
            raise serializers.ValidationError(
                {
                    "incluir_pagos_odoo": (
                        "Para consultar pagos candidatos en Odoo debe indicar " "id_conector_odoo y odoo_journal_id."
                    )
                }
            )
        return attrs


class PropuestaConciliacionBancariaSerializer(serializers.ModelSerializer):
    movimiento_fecha = serializers.DateField(source="id_movimiento_bancario.fecha_mov", read_only=True)
    movimiento_tipo = serializers.CharField(source="id_movimiento_bancario.tipo", read_only=True)
    movimiento_monto = serializers.DecimalField(
        source="id_movimiento_bancario.monto",
        max_digits=18,
        decimal_places=2,
        read_only=True,
    )
    movimiento_referencia = serializers.CharField(source="id_movimiento_bancario.referencia", read_only=True)
    movimiento_descripcion = serializers.CharField(source="id_movimiento_bancario.descripcion", read_only=True)
    movimiento_categoria = serializers.CharField(
        source="id_movimiento_bancario.categoria_clasificacion", read_only=True
    )
    movimiento_huella = serializers.CharField(source="id_movimiento_bancario.huella", read_only=True)
    cuenta_bancaria_id = serializers.UUIDField(source="id_movimiento_bancario.id_cuenta_bancaria_id", read_only=True)
    cuenta_nombre_banco = serializers.CharField(
        source="id_movimiento_bancario.id_cuenta_bancaria.nombre_banco", read_only=True
    )
    cuenta_numero = serializers.CharField(
        source="id_movimiento_bancario.id_cuenta_bancaria.numero_cuenta", read_only=True
    )
    moneda = serializers.CharField(
        source="id_movimiento_bancario.id_cuenta_bancaria.id_moneda.codigo_iso",
        read_only=True,
    )
    decidida_por_username = serializers.CharField(source="decidida_por.username", read_only=True, default="")

    class Meta:
        model = PropuestaConciliacionBancaria
        fields = [
            "id",
            "id_empresa",
            "id_movimiento_bancario",
            "cuenta_bancaria_id",
            "cuenta_nombre_banco",
            "cuenta_numero",
            "moneda",
            "movimiento_fecha",
            "movimiento_tipo",
            "movimiento_monto",
            "movimiento_referencia",
            "movimiento_descripcion",
            "movimiento_categoria",
            "movimiento_huella",
            "tipo",
            "regla",
            "motivo",
            "fuente_pago",
            "id_pago_nativo",
            "pago_externo_id",
            "pago_nombre",
            "pago_socio",
            "id_cuenta_contable",
            "cuenta_contable_codigo",
            "puntaje",
            "candidatos_json",
            "estado",
            "ultimo_comentario",
            "decidida_por",
            "decidida_por_username",
            "decidida_en",
            "generada_en",
            "actualizada_en",
            "activo",
        ]
        read_only_fields = fields


class GenerarPropuestasRequestSerializer(serializers.Serializer):
    empresa = serializers.UUIDField(required=False)
    cuenta_bancaria = serializers.UUIDField(required=True)
    desde = serializers.DateField(required=False, allow_null=True)
    hasta = serializers.DateField(required=False, allow_null=True)
    incluir_odoo = serializers.BooleanField(required=False, allow_null=True, default=None)


class GenerarPropuestasResponseSerializer(serializers.Serializer):
    nuevas = serializers.IntegerField(read_only=True)
    actualizadas = serializers.IntegerField(read_only=True)
    ya_decididas = serializers.IntegerField(read_only=True)
    total_evaluados = serializers.IntegerField(read_only=True)


class DecidirPropuestaRequestSerializer(serializers.Serializer):
    accion = serializers.ChoiceField(
        choices=["APROBAR", "RECHAZAR", "CORREGIR", "REABRIR", "aprobar", "rechazar", "corregir", "reabrir"],
        required=True,
    )
    pago_nativo_id = serializers.UUIDField(required=False, allow_null=True)
    pago_externo_id = serializers.CharField(
        required=False, allow_blank=True, allow_null=True, default="", max_length=64
    )
    pago_nombre = serializers.CharField(required=False, allow_blank=True, allow_null=True, default="", max_length=200)
    cuenta_contable_id = serializers.UUIDField(required=False, allow_null=True)
    cuenta_contable_codigo = serializers.CharField(
        required=False, allow_blank=True, allow_null=True, default="", max_length=150
    )
    comentario = serializers.CharField(required=False, allow_blank=True, allow_null=True, default="", max_length=1000)


class DecisionPreconciliacionBancariaSerializer(serializers.ModelSerializer):
    movimiento_referencia = serializers.CharField(source="id_movimiento_bancario.referencia", read_only=True)
    movimiento_descripcion = serializers.CharField(source="id_movimiento_bancario.descripcion", read_only=True)

    class Meta:
        model = DecisionPreconciliacionBancaria
        fields = [
            "id",
            "id_empresa",
            "id_propuesta",
            "id_movimiento_bancario",
            "movimiento_referencia",
            "movimiento_descripcion",
            "accion",
            "estado_anterior_json",
            "estado_nuevo_json",
            "comentario",
            "id_usuario",
            "usuario_nombre",
            "fecha_decision",
            "activo",
        ]
        read_only_fields = fields
