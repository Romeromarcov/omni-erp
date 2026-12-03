"""Suite integral Ola 2B — Cierre R2R: Contabilidad, NIC 21, Activos Fijos, Tesorería y Fiscal/SENIAT."""

from __future__ import annotations

from datetime import date, datetime, timezone as dt_tz
from decimal import Decimal
import uuid

import pytest
from django.db.models import ProtectedError
from rest_framework.test import APIClient

from apps.compras.models import FacturaCompra
from apps.contabilidad.models import (
    AsientoContable,
    DepreciacionActivo,
    MapeoContable,
    PeriodoContable,
    PlanCuentas,
)
from apps.contabilidad.services import (
    AsientoError,
    AsientoValidacionError,
    crear_asiento_compuesto,
)
from apps.contabilidad.services_activos import ejecutar_depreciacion_mensual
from apps.contabilidad.services_reportes import (
    generar_balance_comprobacion,
    generar_balance_general,
    generar_estado_flujo_efectivo,
    generar_estado_resultados,
    generar_libro_diario_legal,
)
from apps.contabilidad.services_revaluacion import ejecutar_revaluacion_cambiaria_mensual
from apps.core.models import Contacto
from apps.crm.models import Cliente
from apps.cuentas_por_cobrar.models import AbonoCxC, CuentaPorCobrar
from apps.cuentas_por_pagar.models import CuentaPorPagar
from apps.finanzas.models import (
    Caja,
    CuentaBancariaEmpresa,
    MetodoPago,
    Moneda,
    MovimientoCajaBanco,
    Pago,
    TasaCambio,
    TipoTasaCambio,
)
from apps.fiscal.libros_seniat import generar_libro_ventas_txt
from apps.fiscal.models import (
    ConceptoRetencionISLR,
)
from apps.fiscal.services_declaracion_iva import calcular_declaracion_iva
from apps.fiscal.services_retenciones import (
    RetencionFiscalError,
    anular_retencion_islr,
    anular_retencion_iva,
    emitir_retencion_islr,
    emitir_retencion_iva,
    generar_pdf_comprobante_retencion_islr,
    generar_pdf_comprobante_retencion_iva,
    generar_txt_retenciones_iva_seniat,
    generar_xml_retenciones_islr_seniat,
)
from apps.proveedores.models import Proveedor
from apps.tesoreria.models import (
    ConciliacionBancaria,
    ExtractoBancarioArchivo,
    MovimientoBancario,
    PropuestaConciliacionBancaria,
)
from apps.tesoreria.preconciliacion.motor import TIPO_CUENTA
from apps.tesoreria.preconciliacion.servicio import decidir_propuesta_conciliacion
from apps.tesoreria.services import ConciliacionError, conciliar_movimientos
from apps.ventas.models import FacturaFiscal, NotaCreditoFiscal, NotaDebitoFiscal

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


@pytest.fixture
def client_a(user_a):
    c = APIClient()
    c.force_authenticate(user=user_a)
    return c


def _crear_cuenta(
    empresa,
    codigo: str,
    nombre: str,
    tipo: str,
    naturaleza: str,
    *,
    nivel: int = 2,
    padre: PlanCuentas | None = None,
    es_imputable: bool = True,
    moneda: Moneda | None = None,
) -> PlanCuentas:
    return PlanCuentas.objects.create(
        id_empresa=empresa,
        codigo_cuenta=codigo,
        nombre_cuenta=nombre,
        tipo_cuenta=tipo,
        naturaleza=naturaleza,
        id_cuenta_padre=padre,
        nivel=nivel,
        es_imputable=es_imputable,
        id_moneda=moneda,
    )


def _monedas_y_tasas(empresa):
    mon_usd = empresa.id_moneda_base or Moneda.objects.create(
        nombre="Dólar", codigo_iso="USD", simbolo="$", tipo_moneda="fiat", es_generica=True
    )
    mon_ves, _ = Moneda.objects.get_or_create(
        codigo_iso="VES",
        defaults={"nombre": "Bolívar", "simbolo": "Bs", "tipo_moneda": "fiat", "es_generica": True},
    )
    mon_eur, _ = Moneda.objects.get_or_create(
        codigo_iso="EUR",
        defaults={"nombre": "Euro", "simbolo": "€", "tipo_moneda": "fiat", "es_generica": True},
    )
    empresa.id_moneda_base = mon_usd
    empresa.id_moneda_pais = mon_ves
    empresa.save(update_fields=["id_moneda_base", "id_moneda_pais"])
    TipoTasaCambio.objects.get_or_create(
        id_empresa=empresa, codigo="BCV_USD", defaults={"nombre": "BCV USD", "es_oficial_fiscal": True}
    )
    TasaCambio.objects.create(
        id_moneda_origen=mon_usd,
        id_moneda_destino=mon_ves,
        tipo_tasa="BCV",
        valor_tasa=Decimal("40.000000"),
        fecha_tasa=date(2026, 6, 1),
    )
    return mon_usd, mon_ves, mon_eur


# ═══════════════════════════════════════════════════════════════════════════════
# 1. CONTABILIDAD GENERAL, INMUTABILIDAD, MOTOR COMPUESTO, REPORTES, NIC 21, AF
# ═══════════════════════════════════════════════════════════════════════════════


class TestContabilidadOla2B:
    def test_inmutabilidad_asientos_y_protect_y_es_imputable(self, client_a, empresa_a, user_a):
        cta_padre = _crear_cuenta(
            empresa_a, "1.1", "Activo Corriente", "ACTIVO", "DEUDORA", nivel=1, es_imputable=False
        )
        cta_caja = _crear_cuenta(empresa_a, "1.1.01", "Caja General", "ACTIVO", "DEUDORA", nivel=2, padre=cta_padre)
        cta_cap = _crear_cuenta(empresa_a, "3.1.01", "Capital Social", "PATRIMONIO", "ACREEDORA", nivel=2)

        # No permite imputar cuenta padre no imputable
        with pytest.raises((AsientoValidacionError, AsientoError)):
            crear_asiento_compuesto(
                empresa=empresa_a,
                descripcion="Intento en cuenta padre",
                fecha_asiento=date(2026, 6, 10),
                lineas=[
                    {"cuenta": cta_padre, "debe": Decimal("100.00"), "haber": Decimal("0.00")},
                    {"cuenta": cta_cap, "debe": Decimal("0.00"), "haber": Decimal("100.00")},
                ],
                usuario=user_a,
            )

        # Asiento aprobado válido con fecha real histórica
        asiento = crear_asiento_compuesto(
            empresa=empresa_a,
            descripcion="Aporte de capital",
            fecha_asiento=date(2026, 6, 5),
            lineas=[
                {"cuenta": cta_caja, "debe": Decimal("500.00"), "haber": Decimal("0.00")},
                {"cuenta": cta_cap, "debe": Decimal("0.00"), "haber": Decimal("500.00")},
            ],
            usuario=user_a,
            aprobar=True,
        )
        assert asiento.estado_asiento == "APROBADO"
        assert asiento.fecha_asiento == date(2026, 6, 5)

        # Bloqueo PUT/PATCH/DELETE sobre asiento APROBADO
        url_as = f"/api/contabilidad/asientos-contables/{asiento.pk}/"
        assert client_a.patch(url_as, {"descripcion": "Hack"}, format="json").status_code == 400
        assert client_a.delete(url_as).status_code == 400

        det = asiento.detalleasiento_set.first()
        url_det = f"/api/contabilidad/detalles-asiento/{det.pk}/"
        assert client_a.patch(url_det, {"debe": "999.00"}, format="json").status_code == 400
        assert client_a.delete(url_det).status_code == 400

        # Asiento ANULADO también es inmutable
        borr = crear_asiento_compuesto(
            empresa=empresa_a,
            descripcion="Borrador editable",
            fecha_asiento=date(2026, 6, 6),
            lineas=[
                {"cuenta": cta_caja, "debe": Decimal("50.00"), "haber": Decimal("0.00")},
                {"cuenta": cta_cap, "debe": Decimal("0.00"), "haber": Decimal("50.00")},
            ],
            usuario=user_a,
            aprobar=False,
        )
        assert (
            client_a.patch(
                f"/api/contabilidad/asientos-contables/{borr.pk}/", {"descripcion": "Editado"}, format="json"
            ).status_code
            == 200
        )
        borr.estado_asiento = "ANULADO"
        borr.save(update_fields=["estado_asiento"])
        assert (
            client_a.patch(
                f"/api/contabilidad/asientos-contables/{borr.pk}/", {"descripcion": "PostAnul"}, format="json"
            ).status_code
            == 400
        )
        assert client_a.delete(f"/api/contabilidad/asientos-contables/{borr.pk}/").status_code == 400

        # on_delete=PROTECT impide eliminar PlanCuentas con movimientos
        with pytest.raises(ProtectedError):
            cta_caja.delete()

    def test_crear_asiento_compuesto_redondeo_fx_trimonetario(self, empresa_a, user_a):
        _monedas_y_tasas(empresa_a)
        cta_bco = _crear_cuenta(empresa_a, "1.1.02", "Banco", "ACTIVO", "DEUDORA")
        cta_vta = _crear_cuenta(empresa_a, "4.1.01", "Ventas", "INGRESO", "ACREEDORA")
        cta_red = _crear_cuenta(empresa_a, "6.2.09", "Redondeo FX", "GASTO", "DEUDORA")

        # Desbalance residual 0.01 en debe_pais/haber_pais absorbido automáticamente
        asiento = crear_asiento_compuesto(
            empresa=empresa_a,
            descripcion="Redondeo FX trimonetario 0.01",
            fecha_asiento=date(2026, 6, 15),
            cuenta_redondeo=cta_red,
            lineas=[
                {
                    "cuenta": cta_bco,
                    "debe": Decimal("100.00"),
                    "haber": Decimal("0.00"),
                    "debe_pais": Decimal("4000.01"),
                    "haber_pais": Decimal("0.00"),
                },
                {
                    "cuenta": cta_vta,
                    "debe": Decimal("0.00"),
                    "haber": Decimal("100.00"),
                    "debe_pais": Decimal("0.00"),
                    "haber_pais": Decimal("4000.00"),
                },
            ],
            usuario=user_a,
        )
        dets = list(asiento.detalleasiento_set.all())
        assert sum(d.debe for d in dets) == sum(d.haber for d in dets)
        assert sum((d.debe_pais or Decimal("0")) for d in dets) == sum((d.haber_pais or Decimal("0")) for d in dets)

        # Desbalance > 0.02 lanza AsientoValidacionError
        with pytest.raises(AsientoValidacionError):
            crear_asiento_compuesto(
                empresa=empresa_a,
                descripcion="Desbalance > 0.02",
                fecha_asiento=date(2026, 6, 15),
                lineas=[
                    {
                        "cuenta": cta_bco,
                        "debe": Decimal("100.00"),
                        "haber": Decimal("0.00"),
                        "debe_pais": Decimal("4000.05"),
                        "haber_pais": Decimal("0.00"),
                    },
                    {
                        "cuenta": cta_vta,
                        "debe": Decimal("0.00"),
                        "haber": Decimal("100.00"),
                        "debe_pais": Decimal("0.00"),
                        "haber_pais": Decimal("4000.00"),
                    },
                ],
                usuario=user_a,
            )

    def test_reportes_rollup_libro_diario_y_flujo_efectivo(self, client_a, empresa_a, user_a):
        cta_ef_p = _crear_cuenta(
            empresa_a, "1.1", "Activo Corriente", "ACTIVO", "DEUDORA", nivel=1, es_imputable=False
        )
        cta_caja = _crear_cuenta(empresa_a, "1.1.01", "Caja Principal", "ACTIVO", "DEUDORA", nivel=2, padre=cta_ef_p)
        cta_cap = _crear_cuenta(empresa_a, "3.1.01", "Capital", "PATRIMONIO", "ACREEDORA", nivel=2)
        cta_ing = _crear_cuenta(empresa_a, "4.1.01", "Ingresos Ventas", "INGRESO", "ACREEDORA", nivel=2)
        cta_gas = _crear_cuenta(empresa_a, "6.1.01", "Gasto Alquiler", "GASTO", "DEUDORA", nivel=2)

        crear_asiento_compuesto(
            empresa=empresa_a,
            descripcion="Capital inicial",
            fecha_asiento=date(2026, 6, 1),
            lineas=[
                {"cuenta": cta_caja, "debe": Decimal("1000.00"), "haber": Decimal("0.00")},
                {"cuenta": cta_cap, "debe": Decimal("0.00"), "haber": Decimal("1000.00")},
            ],
            usuario=user_a,
            ambito="FISCAL",
            aprobar=True,
        )
        crear_asiento_compuesto(
            empresa=empresa_a,
            descripcion="Venta contado",
            fecha_asiento=date(2026, 6, 10),
            lineas=[
                {"cuenta": cta_caja, "debe": Decimal("400.00"), "haber": Decimal("0.00")},
                {"cuenta": cta_ing, "debe": Decimal("0.00"), "haber": Decimal("400.00")},
            ],
            usuario=user_a,
            ambito="FISCAL",
            aprobar=True,
        )
        crear_asiento_compuesto(
            empresa=empresa_a,
            descripcion="Pago alquiler",
            fecha_asiento=date(2026, 6, 12),
            lineas=[
                {"cuenta": cta_gas, "debe": Decimal("150.00"), "haber": Decimal("0.00")},
                {"cuenta": cta_caja, "debe": Decimal("0.00"), "haber": Decimal("150.00")},
            ],
            usuario=user_a,
            ambito="FISCAL",
            aprobar=True,
        )
        # Asiento de cierre que no debe distorsionar P&L con incluir_cierre=False
        as_cierre = crear_asiento_compuesto(
            empresa=empresa_a,
            descripcion="Asiento de cierre ejercicio",
            fecha_asiento=date(2026, 6, 30),
            lineas=[
                {"cuenta": cta_ing, "debe": Decimal("400.00"), "haber": Decimal("0.00")},
                {"cuenta": cta_gas, "debe": Decimal("0.00"), "haber": Decimal("150.00")},
                {"cuenta": cta_cap, "debe": Decimal("0.00"), "haber": Decimal("250.00")},
            ],
            usuario=user_a,
            ambito="FISCAL",
            aprobar=True,
        )
        as_cierre.es_cierre = True
        as_cierre.save(update_fields=["es_cierre"])

        # Rollup en Balance General sin doble conteo y default ambito="FISCAL"
        bg = generar_balance_general(empresa_a, fecha_corte=date(2026, 6, 29))
        assert bg["ambito"] == "FISCAL"
        assert bg["ecuacion_cuadrada"] is True
        assert bg["total_activos"] == Decimal("1250.00")
        row_padre = next(r for r in bg["activos"] if r["codigo_cuenta"] == "1.1")
        assert row_padre["saldo"] == Decimal("1250.00")

        # P&L sin cierre vs con cierre
        pnl = generar_estado_resultados(empresa_a, fecha_desde=date(2026, 6, 1), fecha_hasta=date(2026, 6, 30))
        assert pnl["total_ingresos"] == Decimal("400.00")
        assert pnl["total_gastos"] == Decimal("150.00")
        assert pnl["resultado_neto"] == Decimal("250.00")
        pnl_con = generar_estado_resultados(
            empresa_a, fecha_desde=date(2026, 6, 1), fecha_hasta=date(2026, 6, 30), incluir_cierre=True
        )
        assert pnl_con["resultado_neto"] == Decimal("0.00")

        # Balance de comprobación sin doble conteo en totales
        bc = generar_balance_comprobacion(empresa_a, fecha_desde=date(2026, 6, 1), fecha_hasta=date(2026, 6, 29))
        assert bc["cuadrado"] is True
        assert bc["total_debe"] == Decimal("1550.00")
        assert bc["total_haber"] == Decimal("1550.00")

        # Libro Diario Legal vía API y servicio
        diario = generar_libro_diario_legal(empresa_a, fecha_desde=date(2026, 6, 1), fecha_hasta=date(2026, 6, 30))
        assert diario["total_asientos"] == 3
        assert diario["cuadrado"] is True
        diario_con_cierre = generar_libro_diario_legal(
            empresa_a, fecha_desde=date(2026, 6, 1), fecha_hasta=date(2026, 6, 30), incluir_cierre=True
        )
        assert diario_con_cierre["total_asientos"] == 4
        resp_diario = client_a.get(
            f"/api/contabilidad/reportes/libro-diario/?empresa_id={empresa_a.pk}&fecha_desde=2026-06-01&fecha_hasta=2026-06-30"
        )
        assert resp_diario.status_code == 200
        assert resp_diario.json()["total_asientos"] == 3

        # Estado de Flujo de Efectivo vía API y servicio
        flujo = generar_estado_flujo_efectivo(empresa_a, fecha_desde=date(2026, 6, 1), fecha_hasta=date(2026, 6, 29))
        assert flujo["cuadrado"] is True
        assert flujo["efectivo_final"] == Decimal("1250.00")
        assert flujo["flujo_neto_efectivo"] == Decimal("1250.00")
        assert flujo["variacion_efectivo_directa"] == Decimal("1250.00")
        resp_flujo = client_a.get(
            f"/api/contabilidad/reportes/flujo-efectivo/?empresa_id={empresa_a.pk}&fecha_desde=2026-06-01&fecha_hasta=2026-06-29"
        )
        assert resp_flujo.status_code == 200
        assert resp_flujo.json()["cuadrado"] is True

    def test_revaluacion_nic21_mensual_idempotente(self, client_a, empresa_a, user_a):
        mon_usd, mon_ves, mon_eur = _monedas_y_tasas(empresa_a)
        cta_eur = _crear_cuenta(empresa_a, "1.1.02.EUR", "Banco EUR", "ACTIVO", "DEUDORA", moneda=mon_eur)
        cta_cap = _crear_cuenta(empresa_a, "3.1.01", "Capital", "PATRIMONIO", "ACREEDORA")
        cta_gan = _crear_cuenta(empresa_a, "4.2.01", "Ganancia Cambiaria", "INGRESO", "ACREEDORA")
        cta_per = _crear_cuenta(empresa_a, "6.2.01", "Pérdida Cambiaria", "GASTO", "DEUDORA")
        MapeoContable.objects.create(
            id_empresa=empresa_a, tipo_asiento="GANANCIA_CAMBIARIA", cuenta_debe=cta_eur, cuenta_haber=cta_gan
        )
        MapeoContable.objects.create(
            id_empresa=empresa_a, tipo_asiento="PERDIDA_CAMBIARIA", cuenta_debe=cta_per, cuenta_haber=cta_eur
        )

        # Tasa inicial EUR -> USD = 1.10 -> 100 EUR = 110 USD
        TasaCambio.objects.create(
            id_moneda_origen=mon_eur,
            id_moneda_destino=mon_usd,
            tipo_tasa="BCV",
            valor_tasa=Decimal("1.100000"),
            fecha_tasa=date(2026, 6, 1),
        )
        crear_asiento_compuesto(
            empresa=empresa_a,
            descripcion="Depósito EUR inicial",
            fecha_asiento=date(2026, 6, 2),
            lineas=[
                {"cuenta": cta_eur, "debe": Decimal("110.00"), "haber": Decimal("0.00")},
                {"cuenta": cta_cap, "debe": Decimal("0.00"), "haber": Decimal("110.00")},
            ],
            usuario=user_a,
            aprobar=True,
        )
        # Cierre junio: EUR sube a 1.25 USD -> 100 EUR = 125 USD (+15 ganancia)
        TasaCambio.objects.create(
            id_moneda_origen=mon_eur,
            id_moneda_destino=mon_usd,
            tipo_tasa="BCV",
            valor_tasa=Decimal("1.250000"),
            fecha_tasa=date(2026, 6, 30),
        )
        r1 = client_a.post(
            "/api/contabilidad/revaluacion-nic21/",
            {"id_empresa": str(empresa_a.pk), "anio": 2026, "mes": 6, "tasa_cierre": "1.25"},
            format="json",
        )
        assert r1.status_code == 200, r1.content
        d1 = r1.json()
        assert d1["ya_existia"] is False
        assert Decimal(str(d1["diferencia_neta"])) != Decimal("0.00")

        # Segunda ejecución en el mismo período es idempotente
        r2 = ejecutar_revaluacion_cambiaria_mensual(empresa_a, 2026, 6, tasa_cierre=Decimal("1.25"), usuario=user_a)
        assert r2["ya_existia"] is True

    def test_activos_fijos_depreciacion_idempotente_y_baja(self, client_a, empresa_a, user_a):
        cta_act = _crear_cuenta(empresa_a, "1.2.01", "Maquinaria", "ACTIVO", "DEUDORA")
        cta_dep = _crear_cuenta(empresa_a, "1.2.02", "Dep Acum Maquinaria", "ACTIVO", "ACREEDORA")
        cta_gas = _crear_cuenta(empresa_a, "6.1.05", "Gasto Depreciación", "GASTO", "DEUDORA")

        resp_create = client_a.post(
            "/api/contabilidad/activos-fijos/",
            {
                "id_empresa": str(empresa_a.pk),
                "codigo": "AF-100",
                "nombre": "Compresor Industrial",
                "fecha_adquisicion": "2026-06-01",
                "fecha_inicio_depreciacion": "2026-06-01",
                "costo_adquisicion": "1200.00",
                "valor_residual": "200.00",
                "vida_util_meses": 10,
                "cuenta_activo": str(cta_act.pk),
                "cuenta_depreciacion_acumulada": str(cta_dep.pk),
                "cuenta_gasto_depreciacion": str(cta_gas.pk),
            },
            format="json",
        )
        assert resp_create.status_code == 201, resp_create.content
        af_id = resp_create.json()["id_activo"]

        # Depreciación mensual vía endpoint: (1200 - 200) / 10 = 100.00
        resp_dep = client_a.post(
            "/api/contabilidad/activos-fijos/depreciar-mensual/",
            {"id_empresa": str(empresa_a.pk), "anio": 2026, "mes": 6},
            format="json",
        )
        assert resp_dep.status_code == 200, resp_dep.content
        assert resp_dep.json()["activos_depreciados"] == 1
        assert resp_dep.json()["monto_total"] == "100.00"

        # Idempotencia en mismo mes
        res_dup = ejecutar_depreciacion_mensual(empresa_a, 2026, 6, usuario=user_a)
        assert res_dup["activos_depreciados"] == 0
        assert DepreciacionActivo.objects.filter(id_activo_id=af_id).count() == 1

        # Baja del activo
        resp_baja = client_a.post(
            f"/api/contabilidad/activos-fijos/{af_id}/dar-de-baja/",
            {"motivo": "Obsolescencia"},
            format="json",
        )
        assert resp_baja.status_code == 200
        assert resp_baja.json()["estado"] == "BAJA"


# ═══════════════════════════════════════════════════════════════════════════════
# 2. TESORERÍA Y CONCILIACIÓN BANCARIA
# ═══════════════════════════════════════════════════════════════════════════════


class TestTesoreriaOla2B:
    def test_preconciliacion_tipo_cuenta_contabiliza_y_reabrir_revierte(self, empresa_a, user_a):
        mon_usd, _, _ = _monedas_y_tasas(empresa_a)
        empresa_a.contabilidad_activa = True
        empresa_a.save(update_fields=["contabilidad_activa"])

        cta_bco_cnt = _crear_cuenta(empresa_a, "1.1.02", "Banco USD", "ACTIVO", "DEUDORA")
        cta_com = _crear_cuenta(empresa_a, "6.2.01", "Comisiones Bancarias", "GASTO", "DEUDORA")

        cta_bco = CuentaBancariaEmpresa.objects.create(
            id_empresa=empresa_a,
            nombre_banco="Banesco",
            numero_cuenta="0134-0001-22",
            tipo_cuenta="CORRIENTE",
            id_moneda=mon_usd,
            saldo_actual=Decimal("1000.00"),
        )
        extracto = ExtractoBancarioArchivo.objects.create(
            id_empresa=empresa_a,
            id_cuenta_bancaria=cta_bco,
            nombre_archivo="banesco.csv",
            sha256="a" * 64,
            tamano_bytes=100,
            moneda="USD",
        )
        mov = MovimientoBancario.objects.create(
            id_empresa=empresa_a,
            id_cuenta_bancaria=cta_bco,
            id_archivo_extracto=extracto,
            fecha_mov=date(2026, 6, 15),
            tipo="DEBITO",
            monto=Decimal("25.00"),
            referencia="COM-01",
            descripcion="Comisión bancaria mensual",
            estado="PENDIENTE",
        )
        prop = PropuestaConciliacionBancaria.objects.create(
            id_empresa=empresa_a,
            id_movimiento_bancario=mov,
            tipo=TIPO_CUENTA,
            regla="R1",
            id_cuenta_contable=cta_com,
            cuenta_contable_codigo="6.2.01 Comisiones Bancarias",
            puntaje=95,
            estado="PENDIENTE",
        )

        # Aprobar TIPO_CUENTA crea MovimientoCajaBanco, rebaja saldo y genera AsientoContable
        aprobada = decidir_propuesta_conciliacion(
            empresa=empresa_a,
            propuesta_id=str(prop.pk),
            accion="APROBAR",
            usuario=user_a,
            comentario="Comisión validada",
        )
        cta_bco.refresh_from_db()
        assert cta_bco.saldo_actual == Decimal("975.00")
        assert aprobada.movimiento_caja_banco is not None
        assert aprobada.asiento_contable is not None
        assert aprobada.asiento_contable.estado_asiento == "APROBADO"

        # Reabrir revierte saldo_actual, MovimientoCajaBanco y genera contra-asiento
        reabierta = decidir_propuesta_conciliacion(
            empresa=empresa_a,
            propuesta_id=str(prop.pk),
            accion="REABRIR",
            usuario=user_a,
            comentario="Reclasificar comisión",
        )
        cta_bco.refresh_from_db()
        assert cta_bco.saldo_actual == Decimal("1000.00")
        assert reabierta.asiento_contable is None
        assert AsientoContable.objects.filter(asiento_revertido__isnull=False, id_empresa=empresa_a).count() == 1

    def test_conciliacion_1_a_n_n_a_1_y_cerrada_inmutable(self, client_a, empresa_a, user_a):
        mon_usd, _, _ = _monedas_y_tasas(empresa_a)
        cta_bco = CuentaBancariaEmpresa.objects.create(
            id_empresa=empresa_a,
            nombre_banco="Mercantil",
            numero_cuenta="0105-9999",
            tipo_cuenta="CORRIENTE",
            id_moneda=mon_usd,
            saldo_actual=Decimal("500.00"),
        )
        met = MetodoPago.objects.create(nombre_metodo="Transferencia Conc", tipo_metodo="TRANSFERENCIA")
        # 1 movimiento bancario de 300.00 vs 2 pagos de 100.00 + 200.00 (1:N)
        m1 = MovimientoBancario.objects.create(
            id_empresa=empresa_a,
            id_cuenta_bancaria=cta_bco,
            fecha_mov=date(2026, 6, 10),
            tipo="CREDITO",
            monto=Decimal("300.00"),
            referencia="DEP-300",
            descripcion="Depósito agrupado",
            estado="PENDIENTE",
        )
        p1 = Pago.objects.create(
            id_empresa=empresa_a,
            tipo_operacion="INGRESO",
            tipo_documento="FACTURA",
            id_documento=uuid.uuid4(),
            fecha_pago=datetime(2026, 6, 10, 10, 0, tzinfo=dt_tz.utc),
            monto=Decimal("100.00"),
            id_moneda=mon_usd,
            id_metodo_pago=met,
            id_cuenta_bancaria=cta_bco,
        )
        p2 = Pago.objects.create(
            id_empresa=empresa_a,
            tipo_operacion="INGRESO",
            tipo_documento="FACTURA",
            id_documento=uuid.uuid4(),
            fecha_pago=datetime(2026, 6, 10, 11, 0, tzinfo=dt_tz.utc),
            monto=Decimal("200.00"),
            id_moneda=mon_usd,
            id_metodo_pago=met,
            id_cuenta_bancaria=cta_bco,
        )
        conc = ConciliacionBancaria.objects.create(
            id_empresa=empresa_a,
            id_cuenta_bancaria=cta_bco,
            periodo_inicio=date(2026, 6, 1),
            periodo_fin=date(2026, 6, 30),
            saldo_banco=Decimal("300.00"),
            saldo_libro=Decimal("300.00"),
            estado="ABIERTA",
        )

        # Descuadre falla 400
        resp_bad = client_a.post(
            f"/api/tesoreria/conciliaciones-bancarias/{conc.pk}/conciliar/",
            {"movimiento_bancario_ids": [str(m1.pk)], "pago_ids": [str(p1.pk)]},
            format="json",
        )
        assert resp_bad.status_code == 400

        # 1:N exacto 201
        resp_1n = client_a.post(
            f"/api/tesoreria/conciliaciones-bancarias/{conc.pk}/conciliar/",
            {
                "movimiento_bancario_ids": [str(m1.pk)],
                "pago_ids": [str(p1.pk), str(p2.pk)],
                "observaciones": "Depósito agrupado 1:N",
            },
            format="json",
        )
        assert resp_1n.status_code == 201, resp_1n.content
        assert resp_1n.json()["tipo_relacion"] == "UNO_A_MUCHOS"
        m1.refresh_from_db()
        assert m1.estado == "CONCILIADO"

        # N:1 (2 extracto sumando 150 vs 1 pago de 150)
        m2 = MovimientoBancario.objects.create(
            id_empresa=empresa_a,
            id_cuenta_bancaria=cta_bco,
            fecha_mov=date(2026, 6, 11),
            tipo="CREDITO",
            monto=Decimal("70.00"),
            referencia="DEP-70",
            descripcion="Depósito 70",
            estado="PENDIENTE",
        )
        m3 = MovimientoBancario.objects.create(
            id_empresa=empresa_a,
            id_cuenta_bancaria=cta_bco,
            fecha_mov=date(2026, 6, 11),
            tipo="CREDITO",
            monto=Decimal("80.00"),
            referencia="DEP-80",
            descripcion="Depósito 80",
            estado="PENDIENTE",
        )
        p3 = Pago.objects.create(
            id_empresa=empresa_a,
            tipo_operacion="INGRESO",
            tipo_documento="FACTURA",
            id_documento=uuid.uuid4(),
            fecha_pago=datetime(2026, 6, 11, 11, 0, tzinfo=dt_tz.utc),
            monto=Decimal("150.00"),
            id_moneda=mon_usd,
            id_metodo_pago=met,
            id_cuenta_bancaria=cta_bco,
        )
        det_n1 = conciliar_movimientos(
            conciliacion=conc,
            movimiento_bancario_ids=[str(m2.pk), str(m3.pk)],
            pago_ids=[str(p3.pk)],
            usuario=user_a,
        )
        assert det_n1.tipo_relacion == "MUCHOS_A_UNO"

        # Cerrar conciliación -> inmutabilidad PUT/PATCH/DELETE = 400
        assert client_a.post(f"/api/tesoreria/conciliaciones-bancarias/{conc.pk}/cerrar/").status_code == 200
        assert (
            client_a.patch(
                f"/api/tesoreria/conciliaciones-bancarias/{conc.pk}/",
                {"observaciones": "Intento post cierre"},
                format="json",
            ).status_code
            == 400
        )
        assert client_a.delete(f"/api/tesoreria/conciliaciones-bancarias/{conc.pk}/").status_code == 400
        assert client_a.delete(f"/api/tesoreria/detalles-conciliacion/{det_n1.pk}/").status_code == 400

    def test_transferencia_interna_y_cambio_divisa_multimoneda(self, client_a, empresa_a, user_a):
        mon_usd, mon_ves, _ = _monedas_y_tasas(empresa_a)
        empresa_a.contabilidad_activa = True
        empresa_a.save(update_fields=["contabilidad_activa"])

        cta_caja = _crear_cuenta(empresa_a, "1.1.01", "Caja General", "ACTIVO", "DEUDORA")
        cta_bco = _crear_cuenta(empresa_a, "1.1.02", "Banco", "ACTIVO", "DEUDORA")
        cta_gas = _crear_cuenta(empresa_a, "6.2.01", "Comisiones", "GASTO", "DEUDORA")
        cta_gan = _crear_cuenta(empresa_a, "4.2.01", "Ganancia FX", "INGRESO", "ACREEDORA")
        MapeoContable.objects.create(
            id_empresa=empresa_a, tipo_asiento="CAMBIO_DIVISA", cuenta_debe=cta_bco, cuenta_haber=cta_caja
        )
        MapeoContable.objects.create(
            id_empresa=empresa_a, tipo_asiento="GASTO", cuenta_debe=cta_gas, cuenta_haber=cta_bco
        )
        MapeoContable.objects.create(
            id_empresa=empresa_a, tipo_asiento="GANANCIA_CAMBIARIA", cuenta_debe=cta_bco, cuenta_haber=cta_gan
        )

        caja_usd = Caja.objects.create(
            empresa=empresa_a,
            nombre="Caja USD R2R",
            moneda=mon_usd,
            tipo_caja="REGISTRADORA",
            saldo_actual=Decimal("500.00"),
        )
        caja_ves = Caja.objects.create(
            empresa=empresa_a,
            nombre="Caja VES R2R",
            moneda=mon_ves,
            tipo_caja="GERENCIA",
            saldo_actual=Decimal("1000.00"),
        )
        bco_usd = CuentaBancariaEmpresa.objects.create(
            id_empresa=empresa_a,
            nombre_banco="Banco USD",
            numero_cuenta="0102-USD",
            tipo_cuenta="CORRIENTE",
            id_moneda=mon_usd,
            saldo_actual=Decimal("200.00"),
        )
        bco_ves = CuentaBancariaEmpresa.objects.create(
            id_empresa=empresa_a,
            nombre_banco="Banco VES",
            numero_cuenta="0102-VES",
            tipo_cuenta="CORRIENTE",
            id_moneda=mon_ves,
            saldo_actual=Decimal("0.00"),
        )

        # Fondos insuficientes bloqueado
        resp_insuf = client_a.post(
            "/api/tesoreria/movimientos-internos-fondo/",
            {
                "caja_origen": caja_usd.id_caja,
                "caja_destino": caja_ves.id_caja,
                "id_banco_origen": str(bco_usd.pk),
                "id_banco_destino": str(bco_ves.pk),
                "id_moneda": str(mon_usd.pk),
                "monto": "900.00",
                "usuario": user_a.pk,
            },
            format="json",
        )
        assert resp_insuf.status_code == 400

        # Transferencia interna con comisión: 100.00 + 5.00 comisión desde caja_usd -> bco_usd
        resp_tr = client_a.post(
            "/api/tesoreria/movimientos-internos-fondo/",
            {
                "caja_origen": caja_usd.id_caja,
                "caja_destino": caja_usd.id_caja,
                "id_banco_destino": str(bco_usd.pk),
                "id_moneda": str(mon_usd.pk),
                "monto": "100.00",
                "comision": "5.00",
                "descripcion": "Depósito efectivo a banco",
                "usuario": user_a.pk,
            },
            format="json",
        )
        assert resp_tr.status_code == 201, resp_tr.content
        caja_usd.refresh_from_db()
        bco_usd.refresh_from_db()
        assert caja_usd.saldo_actual == Decimal("395.00")
        assert bco_usd.saldo_actual == Decimal("300.00")
        as_tr = AsientoContable.objects.get(pk=resp_tr.json()["asiento_contable"])
        assert sum(d.debe for d in as_tr.detalleasiento_set.all()) == Decimal("105.00")

        # Cambio de divisa USD -> VES con tasa negociada 38.00 vs BCV 40.00 (diferencial FX) y comisión 2.00 USD
        met = MetodoPago.objects.create(nombre_metodo="Efectivo R2R", tipo_metodo="EFECTIVO")
        resp_fx = client_a.post(
            "/api/tesoreria/operaciones-cambio-divisa/",
            {
                "empresa": str(empresa_a.pk),
                "numero_operacion": "OP-FX-R2R",
                "fecha_operacion": "2026-06-15T10:00:00Z",
                "tipo_operacion": "VENTA",
                "moneda_origen": str(mon_usd.pk),
                "moneda_destino": str(mon_ves.pk),
                "monto_origen": "100.0000",
                "tasa_cambio": "38.000000",
                "monto_destino": "3800.0000",
                "comision": "2.0000",
                "caja_origen": caja_usd.id_caja,
                "caja_destino": caja_ves.id_caja,
                "metodo_pago_origen": str(met.pk),
                "metodo_pago_destino": str(met.pk),
            },
            format="json",
        )
        assert resp_fx.status_code == 201, resp_fx.content
        caja_usd.refresh_from_db()
        caja_ves.refresh_from_db()
        # 395.00 - 100.00 - 2.00 = 293.00 USD ; 1000.00 + 3800.00 = 4800.00 VES
        assert caja_usd.saldo_actual == Decimal("293.00")
        assert caja_ves.saldo_actual == Decimal("4800.00")
        as_fx = AsientoContable.objects.get(nombre_modelo_origen="OperacionCambioDivisa")
        dets_fx = list(as_fx.detalleasiento_set.all())
        assert sum(d.debe for d in dets_fx) == sum(d.haber for d in dets_fx)
        assert sum(d.debe for d in dets_fx) == Decimal("102.00")


# ═══════════════════════════════════════════════════════════════════════════════
# 3. FISCAL, RETENCIONES COMPRA/VENTA IVA/ISLR, LIBROS SENIAT Y LIQUIDACIÓN IVA
# ═══════════════════════════════════════════════════════════════════════════════


class TestFiscalOla2B:
    def test_retenciones_compra_reducen_cxp_y_bloquean_duplicado(self, empresa_a, user_a):
        prov = Proveedor.objects.create(id_empresa=empresa_a, razon_social="Prov Fiscal CA", rif="J-30111222-1")
        cto_prov = Contacto.objects.create(
            id_empresa=empresa_a, nombre="Prov Fiscal CA", rif="J-30111222-1", es_proveedor=True
        )
        fc = FacturaCompra.objects.create(
            id_empresa=empresa_a,
            id_proveedor=prov,
            numero_factura="FC-R2R-001",
            fecha_emision=date(2026, 6, 10),
            monto_total=Decimal("1160.0000"),
            ambito="FISCAL",
        )
        cxp = CuentaPorPagar.objects.create(
            id_empresa=empresa_a,
            id_proveedor=prov,
            id_factura_compra=fc,
            monto_total=Decimal("1160.00"),
            monto_pendiente=Decimal("1160.00"),
            fecha_emision=date(2026, 6, 10),
            fecha_vencimiento=date(2026, 7, 10),
            estado="PENDIENTE",
        )
        conc = ConceptoRetencionISLR.objects.create(
            codigo="901",
            nombre="Honorarios PJDO R2R",
            tipo_persona_fiscal="PJDO",
            base_imponible_pct=Decimal("100.00"),
            porcentaje_retencion=Decimal("5.00"),
            aplica_sustraendo=False,
        )

        # IVA COMPRA 75% de 160 = 120.00 -> CxP pendiente baja a 1040.00
        ret_iva = emitir_retencion_iva(
            empresa=empresa_a,
            contacto=cto_prov,
            fecha_emision=date(2026, 6, 10),
            numero_documento="FC-R2R-001",
            base_imponible=Decimal("1000.00"),
            monto_iva=Decimal("160.00"),
            porcentaje_retencion=Decimal("75.00"),
            tipo_operacion="COMPRA",
            factura_compra=fc,
            usuario=user_a,
        )
        cxp.refresh_from_db()
        assert cxp.monto_pendiente == Decimal("1040.00")
        assert cxp.estado == "PARCIAL"

        # Doble retención IVA sobre la misma FacturaCompra bloqueada
        with pytest.raises(RetencionFiscalError, match="ya posee"):
            emitir_retencion_iva(
                empresa=empresa_a,
                contacto=cto_prov,
                fecha_emision=date(2026, 6, 10),
                numero_documento="FC-R2R-001",
                base_imponible=Decimal("1000.00"),
                factura_compra=fc,
                usuario=user_a,
            )

        # ISLR COMPRA 5% de 1000 = 50.00 -> CxP pendiente baja a 990.00
        ret_islr = emitir_retencion_islr(
            empresa=empresa_a,
            contacto=cto_prov,
            concepto=conc,
            fecha_emision=date(2026, 6, 10),
            numero_factura="FC-R2R-001",
            monto_operacion=Decimal("1000.00"),
            tipo_operacion="COMPRA",
            factura_compra=fc,
            usuario=user_a,
        )
        cxp.refresh_from_db()
        assert cxp.monto_pendiente == Decimal("990.00")

        # Doble ISLR bloqueado
        with pytest.raises(RetencionFiscalError, match="ya posee"):
            emitir_retencion_islr(
                empresa=empresa_a,
                contacto=cto_prov,
                concepto=conc,
                fecha_emision=date(2026, 6, 10),
                numero_factura="FC-R2R-001",
                monto_operacion=Decimal("1000.00"),
                tipo_operacion="COMPRA",
                factura_compra=fc,
                usuario=user_a,
            )

        # Anular ISLR y luego IVA restaura saldo CxP a 1160.00
        anular_retencion_islr(ret_islr, usuario=user_a)
        anular_retencion_iva(ret_iva, usuario=user_a)
        cxp.refresh_from_db()
        assert cxp.monto_pendiente == Decimal("1160.00")
        assert cxp.estado == "PENDIENTE"

    def test_retenciones_venta_iva_islr_cxc_pdf_txt_libros_y_declaracion_iva(self, client_a, empresa_a, user_a):
        mon_usd, mon_ves, _ = _monedas_y_tasas(empresa_a)
        empresa_a.nombre_legal = "Mi Empresa R2R C.A."
        empresa_a.identificador_fiscal = "J-11111111-1"
        empresa_a.contabilidad_activa = True
        empresa_a.save(update_fields=["nombre_legal", "identificador_fiscal", "contabilidad_activa"])

        cta_deb = _crear_cuenta(empresa_a, "2.1.02", "IVA Débito Fiscal", "PASIVO", "ACREEDORA")
        cta_cre = _crear_cuenta(empresa_a, "1.1.05", "IVA Crédito Fiscal", "ACTIVO", "DEUDORA")
        cta_ant = _crear_cuenta(empresa_a, "1.1.06", "Anticipo Retenciones", "ACTIVO", "DEUDORA")
        cta_cxc = _crear_cuenta(empresa_a, "1.1.03", "Cuentas por Cobrar", "ACTIVO", "DEUDORA")
        cta_pag = _crear_cuenta(empresa_a, "2.1.09", "IVA por Pagar SENIAT", "PASIVO", "ACREEDORA")
        MapeoContable.objects.create(
            id_empresa=empresa_a, tipo_asiento="VENTA_IVA", cuenta_debe=cta_cxc, cuenta_haber=cta_deb
        )
        MapeoContable.objects.create(
            id_empresa=empresa_a, tipo_asiento="GASTO_IVA", cuenta_debe=cta_cre, cuenta_haber=cta_pag
        )
        MapeoContable.objects.create(
            id_empresa=empresa_a, tipo_asiento="RETENCION_IVA_VENTA", cuenta_debe=cta_ant, cuenta_haber=cta_cxc
        )
        MapeoContable.objects.create(
            id_empresa=empresa_a, tipo_asiento="RETENCION_ISLR_VENTA", cuenta_debe=cta_ant, cuenta_haber=cta_cxc
        )

        cliente = Cliente.objects.create(
            id_empresa=empresa_a, razon_social="Cliente Especial S.A.", rif="J-40999888-7"
        )
        cto_cli = Contacto.objects.create(
            id_empresa=empresa_a, nombre="Cliente Especial S.A.", rif="J-40999888-7", es_cliente=True
        )
        # Factura en USD con tasa BCV histórica 40.00 -> base 100 USD = 4000 VES, IVA 16 USD = 640 VES, total 116 USD = 4640 VES
        fv = FacturaFiscal.objects.create(
            id_empresa=empresa_a,
            id_cliente=cliente,
            numero_control="00-0010",
            numero_factura="FV-R2R-001",
            fecha_emision=date(2026, 6, 12),
            id_moneda=mon_usd,
            tasa_cambio=Decimal("40.0000"),
            base_imponible=Decimal("100.0000"),
            monto_iva=Decimal("16.0000"),
            monto_total=Decimal("116.0000"),
            estado="EMITIDA",
        )
        # Factura ANULADA preservando correlativo con montos 0.00
        FacturaFiscal.objects.create(
            id_empresa=empresa_a,
            id_cliente=cliente,
            numero_control="00-0011",
            numero_factura="FV-R2R-002",
            fecha_emision=date(2026, 6, 13),
            id_moneda=mon_ves,
            base_imponible=Decimal("500.0000"),
            monto_iva=Decimal("80.0000"),
            monto_total=Decimal("580.0000"),
            estado="ANULADA",
        )
        # Nota de Crédito Fiscal en VES restando base 1000, IVA 160, total 1160
        NotaCreditoFiscal.objects.create(
            id_empresa=empresa_a,
            id_cliente=cliente,
            id_factura_origen=fv,
            numero_control="00-0010",
            numero_nota_credito="NC-R2R-001",
            fecha_emision=date(2026, 6, 14),
            id_moneda=mon_ves,
            base_imponible=Decimal("1000.0000"),
            monto_iva=Decimal("160.0000"),
            monto_total=Decimal("1160.0000"),
            motivo="DEVOLUCION",
            estado="APLICADA",
        )
        # Nota de Débito Fiscal en VES sumando base 500, IVA 80, total 580
        NotaDebitoFiscal.objects.create(
            id_empresa=empresa_a,
            id_cliente=cliente,
            id_factura_origen=fv,
            numero_control="00-0012",
            numero_nota_debito="ND-R2R-001",
            fecha_emision=date(2026, 6, 15),
            id_moneda=mon_ves,
            base_imponible=Decimal("500.0000"),
            monto_iva=Decimal("80.0000"),
            monto_total=Decimal("580.0000"),
            motivo="INTERES_MORA",
            estado="EMITIDA",
            ambito="FISCAL",
        )

        # Verificar Libro de Ventas SENIAT: USD convertido a VES (4000/640/4640), ANULADA en 0.00, NC negativa (-1000/-160/-1160), ND positiva
        txt_lv = generar_libro_ventas_txt(empresa_a, date(2026, 6, 1), date(2026, 6, 30))
        assert "FV-R2R-001|4000.00|640.00|4640.00" in txt_lv
        assert "FV-R2R-002|0.00|0.00|0.00" in txt_lv
        assert "NC-R2R-001|-1000.00|-160.00|-1160.00" in txt_lv
        assert "ND-R2R-001|500.00|80.00|580.00" in txt_lv

        # Retención IVA VENTA (comprobante emitido por el cliente) rebaja CxC y NO sale en TXT de agente
        cxc = CuentaPorCobrar.objects.create(
            empresa=empresa_a,
            cliente=cliente,
            monto=Decimal("500.00"),
            fecha_emision=date(2026, 6, 12),
            fecha_vencimiento=date(2026, 7, 12),
            estado="pendiente",
            documento_json={"id_factura": str(fv.id_factura)},
        )
        ret_iva_v = emitir_retencion_iva(
            empresa=empresa_a,
            contacto=cto_cli,
            fecha_emision=date(2026, 6, 16),
            numero_documento="FV-R2R-001",
            base_imponible=Decimal("100.00"),
            monto_iva=Decimal("16.00"),
            porcentaje_retencion=Decimal("75.00"),
            tipo_operacion="VENTA",
            factura_venta=fv,
            numero_comprobante="CLI-202606-0001",
            usuario=user_a,
        )
        assert ret_iva_v.numero_comprobante == "CLI-202606-0001"
        txt_ret = generar_txt_retenciones_iva_seniat(empresa_a, "202606")
        assert "CLI-202606-0001" not in txt_ret

        # Retención ISLR VENTA rebaja CxC y contabiliza Anticipo ISLR vs CxC
        conc_v = ConceptoRetencionISLR.objects.create(
            codigo="902",
            nombre="Servicio Técnico VENTA",
            tipo_persona_fiscal="PJDO",
            base_imponible_pct=Decimal("100.00"),
            porcentaje_retencion=Decimal("2.00"),
            aplica_sustraendo=False,
        )
        ret_islr_v = emitir_retencion_islr(
            empresa=empresa_a,
            contacto=cto_cli,
            concepto=conc_v,
            fecha_emision=date(2026, 6, 16),
            numero_factura="FV-R2R-001",
            monto_operacion=Decimal("100.00"),
            tipo_operacion="VENTA",
            factura_venta=fv,
            numero_comprobante="CLI-ISLR-0001",
            usuario=user_a,
        )
        assert ret_islr_v.tipo_operacion == "VENTA"
        assert ret_islr_v.asiento_contable is not None
        assert AbonoCxC.objects.filter(cuenta_por_cobrar=cxc).count() == 2
        cxc.refresh_from_db()
        assert cxc.estado == "parcial"

        # PDF roles correctos (VENTA no lanza error y comienza con %PDF-)
        assert generar_pdf_comprobante_retencion_iva(ret_iva_v).startswith(b"%PDF-")
        assert generar_pdf_comprobante_retencion_islr(ret_islr_v).startswith(b"%PDF-")
        assert "CLI-ISLR-0001" not in generar_xml_retenciones_islr_seniat(empresa_a, "202606")

        # Liquidación Mensual IVA + contabilización idempotente vía API
        # Débito fiscal neto libro ventas = 640 - 160 + 80 = 560.00 VES
        # Retenciones IVA clientes = 12.00 USD * 40.00 BCV = 480.00 VES
        # Neto IVA por pagar = 560.00 - 480.00 = 80.00 VES
        resp_calc = client_a.post(
            "/api/fiscal/declaraciones-iva/calcular/",
            {"id_empresa": str(empresa_a.pk), "anio": 2026, "mes": 6, "guardar": True},
            format="json",
        )
        assert resp_calc.status_code == 200, resp_calc.content
        decl_data = resp_calc.json()
        assert decl_data["debito_fiscal"] == "560.00"
        assert decl_data["retenciones_iva_clientes"] == "480.00"
        assert decl_data["iva_por_pagar"] == "80.00"
        decl_id = decl_data["declaracion_id"]

        resp_cont = client_a.post(f"/api/fiscal/declaraciones-iva/{decl_id}/contabilizar/")
        assert resp_cont.status_code == 200, resp_cont.content
        assert resp_cont.json()["estado"] == "CONTABILIZADA"
        as_iva = AsientoContable.objects.get(pk=resp_cont.json()["asiento_contable"])
        assert sum(d.debe for d in as_iva.detalleasiento_set.all()) == Decimal("560.00")
        assert sum(d.haber for d in as_iva.detalleasiento_set.all()) == Decimal("560.00")


class TestCoberturaRamasOla2B:
    def test_exportadores_csv_pdf_diario_flujo_y_ramas_contabilidad(self, client_a, empresa_a, empresa_b, user_a):
        _monedas_y_tasas(empresa_a)
        cta_padre = _crear_cuenta(empresa_a, "1", "Activo", "ACTIVO", "DEUDORA", nivel=1, es_imputable=False)
        cta_bco = _crear_cuenta(empresa_a, "1.1.02", "Banco USD", "ACTIVO", "DEUDORA", padre=cta_padre)
        cta_cxc = _crear_cuenta(empresa_a, "1.1.03", "CxC Clientes", "ACTIVO", "DEUDORA")
        cta_ppe = _crear_cuenta(empresa_a, "1.2.01", "Equipos", "ACTIVO", "DEUDORA")
        cta_dep = _crear_cuenta(empresa_a, "1.2.02", "Depreciación Acumulada Equipos", "ACTIVO", "ACREEDORA")
        cta_pas_op = _crear_cuenta(empresa_a, "2.1.01", "Proveedores Corto Plazo", "PASIVO", "ACREEDORA")
        cta_pas_fin = _crear_cuenta(empresa_a, "2.2.01", "Préstamo Largo Plazo", "PASIVO", "ACREEDORA")
        cta_cap = _crear_cuenta(empresa_a, "3.1.01", "Capital", "PATRIMONIO", "ACREEDORA")
        cta_vta = _crear_cuenta(empresa_a, "4.1.01", "Ventas", "INGRESO", "ACREEDORA")
        cta_gan = _crear_cuenta(empresa_a, "4.2.01", "Ganancia FX", "INGRESO", "ACREEDORA")
        cta_per = _crear_cuenta(empresa_a, "6.2.01", "Pérdida FX", "GASTO", "DEUDORA")
        cta_gdep = _crear_cuenta(empresa_a, "6.1.05", "Gasto Depreciación", "GASTO", "DEUDORA")
        MapeoContable.objects.create(
            id_empresa=empresa_a, tipo_asiento="GANANCIA_CAMBIARIA", cuenta_debe=cta_bco, cuenta_haber=cta_gan
        )
        MapeoContable.objects.create(
            id_empresa=empresa_a, tipo_asiento="PERDIDA_CAMBIARIA", cuenta_debe=cta_per, cuenta_haber=cta_bco
        )

        # Validaciones crear_asiento_compuesto
        with pytest.raises(AsientoValidacionError):
            crear_asiento_compuesto(empresa=empresa_a, descripcion="", lineas=[], usuario=user_a)
        with pytest.raises(AsientoValidacionError):
            crear_asiento_compuesto(
                empresa=empresa_a,
                descripcion="Una línea",
                lineas=[{"cuenta": cta_bco, "debe": Decimal("10"), "haber": Decimal("0")}],
                usuario=user_a,
            )
        with pytest.raises(AsientoValidacionError):
            crear_asiento_compuesto(
                empresa=empresa_a,
                descripcion="Monto negativo",
                lineas=[
                    {"cuenta": cta_bco, "debe": Decimal("-10"), "haber": Decimal("0")},
                    {"cuenta": cta_vta, "debe": Decimal("0"), "haber": Decimal("10")},
                ],
                usuario=user_a,
            )
        with pytest.raises(AsientoValidacionError):
            crear_asiento_compuesto(
                empresa=empresa_a,
                descripcion="Ambos ceros",
                lineas=[
                    {"cuenta": cta_bco, "debe": Decimal("0"), "haber": Decimal("0")},
                    {"cuenta": cta_vta, "debe": Decimal("0"), "haber": Decimal("10")},
                ],
                usuario=user_a,
            )
        with pytest.raises(AsientoValidacionError):
            crear_asiento_compuesto(
                empresa=empresa_a,
                descripcion="Redondeo padre inválido",
                cuenta_redondeo=cta_padre,
                lineas=[
                    {"cuenta": cta_bco, "debe": Decimal("10"), "haber": Decimal("0")},
                    {"cuenta": cta_vta, "debe": Decimal("0"), "haber": Decimal("10")},
                ],
                usuario=user_a,
            )

        # Redondeo FX con auto-lookup de PERDIDA_CAMBIARIA (diff < 0 en pais) y sin cuenta_redondeo
        as1 = crear_asiento_compuesto(
            empresa=empresa_a,
            descripcion="Aporte, compra activo, venta y depreciación",
            fecha_asiento=date(2026, 6, 10),
            numero_asiento="CMP-R2R-001",
            lineas=[
                {
                    "cuenta": cta_bco,
                    "debe": Decimal("1000.00"),
                    "haber": Decimal("0.00"),
                    "debe_pais": Decimal("39999.99"),
                    "haber_pais": Decimal("0.00"),
                },
                {
                    "cuenta": cta_cap,
                    "debe": Decimal("0.00"),
                    "haber": Decimal("1000.00"),
                    "debe_pais": Decimal("0.00"),
                    "haber_pais": Decimal("40000.00"),
                },
            ],
            usuario=user_a,
            aprobar=True,
        )
        assert as1.numero_asiento == "CMP-R2R-001"
        with pytest.raises(AsientoValidacionError):
            crear_asiento_compuesto(
                empresa=empresa_a,
                descripcion="Numero duplicado",
                numero_asiento="CMP-R2R-001",
                lineas=[
                    {"cuenta": cta_bco, "debe": Decimal("10"), "haber": Decimal("0")},
                    {"cuenta": cta_cap, "debe": Decimal("0"), "haber": Decimal("10")},
                ],
                usuario=user_a,
            )

        # Operaciones para ejercitar flujo de efectivo completo (operación, inversión, financiamiento, depreciación, CxC)
        crear_asiento_compuesto(
            empresa=empresa_a,
            descripcion="Compra equipo e ingresos crédito y dep",
            fecha_asiento=date(2026, 6, 15),
            lineas=[
                {"cuenta": cta_ppe, "debe": Decimal("300.00"), "haber": Decimal("0.00")},
                {"cuenta": cta_bco, "debe": Decimal("0.00"), "haber": Decimal("300.00")},
                {"cuenta": cta_cxc, "debe": Decimal("200.00"), "haber": Decimal("0.00")},
                {"cuenta": cta_vta, "debe": Decimal("0.00"), "haber": Decimal("200.00")},
                {"cuenta": cta_gdep, "debe": Decimal("50.00"), "haber": Decimal("0.00")},
                {"cuenta": cta_dep, "debe": Decimal("0.00"), "haber": Decimal("50.00")},
            ],
            usuario=user_a,
            aprobar=True,
        )

        # Libro Diario y Flujo de Efectivo en CSV, PDF, moneda=PAIS, USD y errores 400
        for ep in ("libro-diario", "flujo-efectivo"):
            r_json = client_a.get(
                f"/api/contabilidad/reportes/{ep}/?empresa_id={empresa_a.pk}&fecha_desde=2026-06-01&fecha_hasta=2026-06-30&moneda=PAIS&incluir_equivalentes_usd=true&ambito=CONSOLIDADO"
            )
            assert r_json.status_code == 200
            r_csv = client_a.get(
                f"/api/contabilidad/reportes/{ep}/?empresa_id={empresa_a.pk}&fecha_desde=2026-06-01&fecha_hasta=2026-06-30&formato=csv"
            )
            assert r_csv.status_code == 200
            assert "text/csv" in r_csv["Content-Type"]
            r_pdf = client_a.get(
                f"/api/contabilidad/reportes/{ep}/?empresa_id={empresa_a.pk}&fecha_desde=2026-06-01&fecha_hasta=2026-06-30&formato=pdf"
            )
            assert r_pdf.status_code == 200
            assert r_pdf.content.startswith(b"%PDF-")
            assert (
                client_a.get(
                    f"/api/contabilidad/reportes/{ep}/?empresa_id={empresa_a.pk}&fecha_desde=fecha-mala"
                ).status_code
                == 400
            )

        # Endpoints ActivoFijo / Depreciaciones / Revaluación NIC 21 (validaciones + filtros + período cerrado)
        assert (
            client_a.post(
                "/api/contabilidad/activos-fijos/",
                {
                    "id_empresa": str(empresa_a.pk),
                    "codigo": "AF-BAD",
                    "nombre": "Malo",
                    "fecha_adquisicion": "2026-06-01",
                    "fecha_inicio_depreciacion": "2026-06-01",
                    "costo_adquisicion": "100.00",
                    "valor_residual": "150.00",
                    "vida_util_meses": 12,
                    "cuenta_activo": str(cta_ppe.pk),
                    "cuenta_depreciacion_acumulada": str(cta_dep.pk),
                    "cuenta_gasto_depreciacion": str(cta_gdep.pk),
                },
                format="json",
            ).status_code
            == 400
        )
        assert (
            client_a.post(
                "/api/contabilidad/activos-fijos/",
                {
                    "id_empresa": str(empresa_a.pk),
                    "codigo": "AF-BAD2",
                    "nombre": "Cuenta padre",
                    "fecha_adquisicion": "2026-06-01",
                    "fecha_inicio_depreciacion": "2026-06-01",
                    "costo_adquisicion": "100.00",
                    "valor_residual": "0.00",
                    "vida_util_meses": 12,
                    "cuenta_activo": str(cta_padre.pk),
                    "cuenta_depreciacion_acumulada": str(cta_dep.pk),
                    "cuenta_gasto_depreciacion": str(cta_gdep.pk),
                },
                format="json",
            ).status_code
            == 400
        )
        r_af = client_a.post(
            "/api/contabilidad/activos-fijos/",
            {
                "id_empresa": str(empresa_a.pk),
                "codigo": "AF-200",
                "nombre": "Impresora",
                "fecha_adquisicion": "2026-06-01",
                "fecha_inicio_depreciacion": "2026-06-01",
                "costo_adquisicion": "240.00",
                "valor_residual": "0.00",
                "vida_util_meses": 2,
                "cuenta_activo": str(cta_ppe.pk),
                "cuenta_depreciacion_acumulada": str(cta_dep.pk),
                "cuenta_gasto_depreciacion": str(cta_gdep.pk),
            },
            format="json",
        )
        assert r_af.status_code == 201
        af_id = r_af.json()["id_activo"]
        assert (
            client_a.post(
                "/api/contabilidad/activos-fijos/depreciar-mensual/",
                {"id_empresa": str(empresa_a.pk), "anio": 2026, "mes": 6},
                format="json",
            ).status_code
            == 200
        )
        assert client_a.get(f"/api/contabilidad/activos-fijos/?estado=ACTIVO").status_code == 200
        assert (
            client_a.get(f"/api/contabilidad/depreciaciones-activos/?id_activo={af_id}&anio=2026&mes=6").status_code
            == 200
        )
        assert (
            client_a.post(
                f"/api/contabilidad/activos-fijos/{af_id}/dar-de-baja/", {"motivo": "Baja 1"}, format="json"
            ).status_code
            == 200
        )
        assert (
            client_a.post(
                f"/api/contabilidad/activos-fijos/{af_id}/dar-de-baja/", {"motivo": "Baja 2"}, format="json"
            ).status_code
            == 400
        )
        assert (
            client_a.post(
                "/api/contabilidad/activos-fijos/depreciar-mensual/", {"anio": 2026, "mes": 13}, format="json"
            ).status_code
            == 400
        )
        assert (
            client_a.post("/api/contabilidad/revaluacion-nic21/", {"anio": 2026, "mes": 13}, format="json").status_code
            == 400
        )

        PeriodoContable.objects.create(id_empresa=empresa_a, anio=2026, mes=7, estado="CERRADO")
        assert (
            client_a.post(
                "/api/contabilidad/activos-fijos/depreciar-mensual/",
                {"id_empresa": str(empresa_a.pk), "anio": 2026, "mes": 7},
                format="json",
            ).status_code
            == 400
        )
        assert (
            client_a.post(
                "/api/contabilidad/revaluacion-nic21/",
                {"id_empresa": str(empresa_a.pk), "anio": 2026, "mes": 7},
                format="json",
            ).status_code
            == 400
        )

        # Cross-tenant / missing empresa / invalid DetalleAsiento / FX rounding sin mapeo
        assert (
            client_a.get(
                f"/api/contabilidad/reportes/libro-diario/?empresa_id={empresa_a.pk}&folio_inicial=abc"
            ).status_code
            == 400
        )
        assert (
            client_a.get(
                f"/api/contabilidad/reportes/libro-diario/?empresa_id={empresa_a.pk}&fecha_desde=2026-06-30&fecha_hasta=2026-06-01"
            ).status_code
            == 400
        )
        assert (
            client_a.get(
                f"/api/contabilidad/reportes/flujo-efectivo/?empresa_id={empresa_a.pk}&fecha_desde=2026-06-30&fecha_hasta=2026-06-01"
            ).status_code
            == 400
        )
        from apps.contabilidad.models import CentroCosto

        cc_b = CentroCosto.objects.create(id_empresa=empresa_b, codigo="CC-B", nombre="Centro B")
        assert (
            client_a.get(
                f"/api/contabilidad/reportes/libro-diario/?empresa_id={empresa_a.pk}&id_centro_costo={cc_b.pk}"
            ).status_code
            == 404
        )
        assert (
            client_a.get(
                f"/api/contabilidad/reportes/flujo-efectivo/?empresa_id={empresa_a.pk}&id_centro_costo={cc_b.pk}"
            ).status_code
            == 404
        )
        assert client_a.get("/api/contabilidad/reportes/libro-diario/").status_code == 400
        assert client_a.get(f"/api/contabilidad/reportes/libro-diario/?empresa_id={empresa_b.pk}").status_code == 404
        assert client_a.get("/api/contabilidad/reportes/flujo-efectivo/").status_code == 400
        assert client_a.get(f"/api/contabilidad/reportes/flujo-efectivo/?empresa_id={empresa_b.pk}").status_code == 404
        assert (
            client_a.post(
                "/api/contabilidad/revaluacion-nic21/",
                {"id_empresa": str(empresa_b.pk), "anio": 2026, "mes": 6},
                format="json",
            ).status_code
            == 404
        )
        assert client_a.post(
            "/api/contabilidad/revaluacion-nic21/", {"anio": 2026, "mes": 6}, format="json"
        ).status_code in (200, 400)
        assert client_a.post(
            "/api/contabilidad/activos-fijos/depreciar-mensual/", {"anio": 2026, "mes": 6}, format="json"
        ).status_code in (200, 400)
        assert (
            client_a.post(
                "/api/contabilidad/detalles-asiento/",
                {"id_asiento": str(as1.pk), "id_cuenta_contable": str(cta_bco.pk), "debe": "10.00", "haber": "0.00"},
                format="json",
            ).status_code
            == 400
        )
        as_borr = crear_asiento_compuesto(
            empresa=empresa_a,
            descripcion="Borrador para detalle inválido",
            fecha_asiento=date(2026, 6, 15),
            lineas=[
                {"cuenta": cta_bco, "debe": Decimal("10.00"), "haber": Decimal("0.00")},
                {"cuenta": cta_cap, "debe": Decimal("0.00"), "haber": Decimal("10.00")},
            ],
            usuario=user_a,
            aprobar=False,
        )
        assert (
            client_a.post(
                "/api/contabilidad/detalles-asiento/",
                {
                    "id_asiento": str(as_borr.pk),
                    "id_cuenta_contable": str(cta_padre.pk),
                    "debe": "10.00",
                    "haber": "0.00",
                },
                format="json",
            ).status_code
            == 400
        )
        det_aprob = as1.detalleasiento_set.first()
        assert det_aprob is not None
        assert (
            client_a.patch(
                f"/api/contabilidad/detalles-asiento/{det_aprob.pk}/",
                {"debe": "11.00"},
                format="json",
            ).status_code
            == 400
        )
        assert client_a.delete(f"/api/contabilidad/detalles-asiento/{det_aprob.pk}/").status_code == 400
        assert client_a.delete(f"/api/contabilidad/asientos-contables/{as1.pk}/").status_code == 400
        assert (
            client_a.post(
                "/api/contabilidad/activos-fijos/depreciar-mensual/",
                {"id_empresa": str(empresa_b.pk), "anio": 2026, "mes": 6},
                format="json",
            ).status_code
            == 404
        )
        from apps.core.models import Usuarios

        u_sin = Usuarios.objects.create_user(
            username=f"sin_emp_{uuid.uuid4().hex[:6]}", email="sinemp@example.com", password="Pass123!()"
        )
        c_sin = APIClient()
        c_sin.force_authenticate(user=u_sin)
        assert (
            c_sin.post(
                "/api/contabilidad/activos-fijos/depreciar-mensual/", {"anio": 2026, "mes": 6}, format="json"
            ).status_code
            == 400
        )
        from apps.contabilidad.models import DiarioContable

        diario_b = DiarioContable.objects.create(id_empresa=empresa_b, codigo="DB", nombre="Diario B", tipo="VENTAS")
        cta_b_otra = _crear_cuenta(empresa_b, "1.1.99", "Otra B", "ACTIVO", "DEUDORA")
        for bad_kwargs in [
            {
                "descripcion": "   ",
                "lineas": [
                    {"cuenta": cta_bco, "debe": Decimal("1"), "haber": Decimal("0")},
                    {"cuenta": cta_cap, "debe": Decimal("0"), "haber": Decimal("1")},
                ],
            },
            {"descripcion": "1 linea", "lineas": [{"cuenta": cta_bco, "debe": Decimal("1"), "haber": Decimal("0")}]},
            {
                "descripcion": "Diario B",
                "diario": diario_b,
                "lineas": [
                    {"cuenta": cta_bco, "debe": Decimal("1"), "haber": Decimal("0")},
                    {"cuenta": cta_cap, "debe": Decimal("0"), "haber": Decimal("1")},
                ],
            },
            {
                "descripcion": "Redondeo B",
                "cuenta_redondeo": cta_b_otra,
                "lineas": [
                    {"cuenta": cta_bco, "debe": Decimal("1"), "haber": Decimal("0")},
                    {"cuenta": cta_cap, "debe": Decimal("0"), "haber": Decimal("1")},
                ],
            },
            {
                "descripcion": "Cuenta B",
                "lineas": [
                    {"cuenta": cta_b_otra, "debe": Decimal("1"), "haber": Decimal("0")},
                    {"cuenta": cta_cap, "debe": Decimal("0"), "haber": Decimal("1")},
                ],
            },
            {
                "descripcion": "Debe/Haber ambos",
                "lineas": [
                    {"cuenta": cta_bco, "debe": Decimal("1"), "haber": Decimal("1")},
                    {"cuenta": cta_cap, "debe": Decimal("0"), "haber": Decimal("1")},
                ],
            },
            {
                "descripcion": "Descuadre sin tolerancia",
                "lineas": [
                    {"cuenta": cta_bco, "debe": Decimal("10.01"), "haber": Decimal("0")},
                    {"cuenta": cta_cap, "debe": Decimal("0"), "haber": Decimal("10.00")},
                ],
            },
        ]:
            with pytest.raises(AsientoValidacionError):
                crear_asiento_compuesto(
                    empresa=empresa_a,
                    fecha_asiento=date(2026, 6, 15),
                    usuario=user_a,
                    **bad_kwargs,
                )
        as_red_tx = crear_asiento_compuesto(
            empresa=empresa_a,
            descripcion="Redondeo transaccional con ref explícita",
            fecha_asiento=date(2026, 6, 15),
            lineas=[
                {
                    "cuenta": cta_bco,
                    "debe": Decimal("10.01"),
                    "haber": Decimal("0.00"),
                    "debe_referencia": Decimal("10.01"),
                    "haber_referencia": Decimal("0.00"),
                },
                {
                    "cuenta": cta_cap,
                    "debe": Decimal("0.00"),
                    "haber": Decimal("10.00"),
                    "debe_referencia": Decimal("0.00"),
                    "haber_referencia": Decimal("10.01"),
                },
            ],
            permitir_redondeo_transaccional=True,
            usuario=user_a,
            aprobar=True,
        )
        assert as_red_tx.estado_asiento == "APROBADO"

        # Diario banco + asiento con pasivos operación/financiamiento para FlujoEfectivo + ProtectedError PlanCuentas + BORRADOR CRUD
        DiarioContable.objects.create(
            id_empresa=empresa_a,
            codigo="DB-A",
            nombre="Diario Banco A",
            tipo="BANCO",
            cuenta_defecto_debe=cta_bco,
            cuenta_defecto_haber=cta_bco,
        )
        crear_asiento_compuesto(
            empresa=empresa_a,
            descripcion="Pasivos operación y financiamiento",
            fecha_asiento=date(2026, 6, 16),
            lineas=[
                {"cuenta": cta_bco, "debe": Decimal("50.00"), "haber": Decimal("0.00")},
                {"cuenta": cta_pas_op, "debe": Decimal("0.00"), "haber": Decimal("20.00")},
                {"cuenta": cta_pas_fin, "debe": Decimal("0.00"), "haber": Decimal("30.00")},
            ],
            usuario=user_a,
            aprobar=True,
        )
        assert (
            client_a.get(
                f"/api/contabilidad/reportes/flujo-efectivo/?empresa_id={empresa_a.pk}&fecha_desde=2026-06-01&fecha_hasta=2026-06-30"
            ).status_code
            == 200
        )
        from apps.contabilidad.models import ActivoFijo

        assert "AF-" in str(ActivoFijo.objects.filter(id_empresa=empresa_a).first())
        assert "2026" in str(DepreciacionActivo.objects.filter(id_empresa=empresa_a).first())
        assert client_a.delete(f"/api/contabilidad/plan-cuentas/{cta_bco.pk}/").status_code == 400
        r_det_ok = client_a.post(
            "/api/contabilidad/detalles-asiento/",
            {
                "id_asiento": str(as_borr.pk),
                "id_cuenta_contable": str(cta_bco.pk),
                "debe": "5.00",
                "haber": "0.00",
            },
            format="json",
        )
        assert r_det_ok.status_code == 201
        det_b_id = r_det_ok.json()["id_detalle_asiento"]
        assert (
            client_a.patch(
                f"/api/contabilidad/detalles-asiento/{det_b_id}/",
                {"descripcion_detalle": "Editado borrador"},
                format="json",
            ).status_code
            == 200
        )
        assert client_a.delete(f"/api/contabilidad/detalles-asiento/{det_b_id}/").status_code == 204
        assert (
            client_a.patch(
                f"/api/contabilidad/asientos-contables/{as_borr.pk}/",
                {"descripcion": "Borrador editado"},
                format="json",
            ).status_code
            == 200
        )
        assert client_a.delete(f"/api/contabilidad/asientos-contables/{as_borr.pk}/").status_code == 204

        for af_bad in [
            {
                "costo_adquisicion": "-1.00",
                "valor_residual": "0.00",
                "vida_util_meses": 12,
                "cuenta_activo": str(cta_ppe.pk),
            },
            {
                "costo_adquisicion": "100.00",
                "valor_residual": "-1.00",
                "vida_util_meses": 12,
                "cuenta_activo": str(cta_ppe.pk),
            },
            {
                "costo_adquisicion": "100.00",
                "valor_residual": "0.00",
                "vida_util_meses": 0,
                "cuenta_activo": str(cta_ppe.pk),
            },
            {
                "costo_adquisicion": "100.00",
                "valor_residual": "0.00",
                "vida_util_meses": 12,
                "cuenta_activo": str(cta_b_otra.pk),
            },
            {
                "costo_adquisicion": "100.00",
                "valor_residual": "0.00",
                "vida_util_meses": 12,
                "cuenta_activo": str(cta_ppe.pk),
                "id_centro_costo": str(cc_b.pk),
            },
        ]:
            payload_af = {
                "id_empresa": str(empresa_a.pk),
                "codigo": f"AF-ERR-{uuid.uuid4().hex[:5]}",
                "nombre": "Activo Inválido",
                "fecha_adquisicion": "2026-06-01",
                "fecha_inicio_depreciacion": "2026-06-01",
                "cuenta_depreciacion_acumulada": str(cta_dep.pk),
                "cuenta_gasto_depreciacion": str(cta_gdep.pk),
                **af_bad,
            }
            assert client_a.post("/api/contabilidad/activos-fijos/", payload_af, format="json").status_code == 400

        # Redondeo FX sin mapeo ni cuenta_redondeo (ajusta línea mayor) + _extraer_fecha_documento
        MapeoContable.objects.filter(
            id_empresa=empresa_a, tipo_asiento__in=["GANANCIA_CAMBIARIA", "PERDIDA_CAMBIARIA"]
        ).delete()
        from types import SimpleNamespace

        doc_fecha = SimpleNamespace(pk=uuid.uuid4(), fecha_emision=date(2026, 6, 20), ambito="FISCAL")
        as_fx1 = crear_asiento_compuesto(
            empresa=empresa_a,
            descripcion="Redondeo sin mapeo diff > 0",
            documento=doc_fecha,
            lineas=[
                {
                    "cuenta": cta_bco,
                    "debe": Decimal("10.00"),
                    "haber": Decimal("0.00"),
                    "debe_pais": Decimal("400.01"),
                    "haber_pais": Decimal("0.00"),
                },
                {
                    "cuenta": cta_cap,
                    "debe": Decimal("0.00"),
                    "haber": Decimal("10.00"),
                    "debe_pais": Decimal("0.00"),
                    "haber_pais": Decimal("400.00"),
                },
            ],
            usuario=user_a,
            aprobar=True,
        )
        assert as_fx1.fecha_asiento == date(2026, 6, 20)
        as_fx2 = crear_asiento_compuesto(
            empresa=empresa_a,
            descripcion="Redondeo sin mapeo diff < 0",
            fecha_asiento=date(2026, 6, 21),
            lineas=[
                {
                    "cuenta": cta_bco,
                    "debe": Decimal("10.00"),
                    "haber": Decimal("0.00"),
                    "debe_pais": Decimal("399.99"),
                    "haber_pais": Decimal("0.00"),
                },
                {
                    "cuenta": cta_cap,
                    "debe": Decimal("0.00"),
                    "haber": Decimal("10.00"),
                    "debe_pais": Decimal("0.00"),
                    "haber_pais": Decimal("400.00"),
                },
            ],
            usuario=user_a,
            aprobar=True,
        )
        assert as_fx2.estado_asiento == "APROBADO"

    def test_tesoreria_y_fiscal_ramas_adicionales(self, client_a, empresa_a, empresa_b, user_a):
        mon_usd, mon_ves, _ = _monedas_y_tasas(empresa_a)
        cta_bco = _crear_cuenta(empresa_a, "1.1.02", "Banco", "ACTIVO", "DEUDORA")
        cta_ing = _crear_cuenta(empresa_a, "4.2.05", "Intereses Ganados", "INGRESO", "ACREEDORA")
        MapeoContable.objects.create(
            id_empresa=empresa_a, tipo_asiento="PAGO_CXC", cuenta_debe=cta_bco, cuenta_haber=cta_ing
        )

        bco = CuentaBancariaEmpresa.objects.create(
            id_empresa=empresa_a,
            nombre_banco="Provincial",
            numero_cuenta="0108-1111",
            tipo_cuenta="CORRIENTE",
            id_moneda=mon_usd,
            saldo_actual=Decimal("100.00"),
        )
        mov_cred = MovimientoBancario.objects.create(
            id_empresa=empresa_a,
            id_cuenta_bancaria=bco,
            fecha_mov=date(2026, 6, 15),
            tipo="CREDITO",
            monto=Decimal("50.00"),
            referencia="INT-50",
            descripcion="Intereses ganados",
            estado="PENDIENTE",
        )
        prop_c = PropuestaConciliacionBancaria.objects.create(
            id_empresa=empresa_a,
            id_movimiento_bancario=mov_cred,
            tipo=TIPO_CUENTA,
            regla="R2",
            puntaje=80,
            estado="PENDIENTE",
        )
        # CORREGIR con cuenta_contable_id (CREDITO) y luego REABRIR
        decidir_propuesta_conciliacion(
            empresa=empresa_a,
            propuesta_id=str(prop_c.pk),
            accion="CORREGIR",
            usuario=user_a,
            cuenta_contable_id=str(cta_ing.pk),
            comentario="Intereses bancarios",
        )
        bco.refresh_from_db()
        assert bco.saldo_actual == Decimal("150.00")
        decidir_propuesta_conciliacion(
            empresa=empresa_a,
            propuesta_id=str(prop_c.pk),
            accion="REABRIR",
            usuario=user_a,
            comentario="Reabrir crédito",
        )
        bco.refresh_from_db()
        assert bco.saldo_actual == Decimal("100.00")

        # Conciliación 1:1 con MovimientoCajaBanco y validaciones de error
        conc = ConciliacionBancaria.objects.create(
            id_empresa=empresa_a,
            id_cuenta_bancaria=bco,
            periodo_inicio=date(2026, 6, 1),
            periodo_fin=date(2026, 6, 30),
            saldo_banco=Decimal("100.00"),
            saldo_libro=Decimal("100.00"),
            estado="ABIERTA",
        )
        mcb = MovimientoCajaBanco.objects.create(
            id_empresa=empresa_a,
            fecha_movimiento=date(2026, 6, 15),
            hora_movimiento=datetime(2026, 6, 15, 10, 0).time(),
            tipo_movimiento="INGRESO",
            monto=Decimal("50.00"),
            id_moneda=mon_usd,
            concepto="Ingreso intereses",
            id_cuenta_bancaria=bco,
            saldo_anterior=Decimal("100.00"),
            saldo_nuevo=Decimal("150.00"),
            id_usuario_registro=user_a,
        )
        det = conciliar_movimientos(
            conciliacion=conc,
            movimiento_bancario_ids=[str(mov_cred.pk)],
            movimiento_caja_banco_ids=[str(mcb.pk)],
            usuario=user_a,
        )
        assert det.tipo_relacion == "UNO_A_UNO"
        with pytest.raises(ConciliacionError):
            conciliar_movimientos(
                conciliacion=conc, movimiento_bancario_ids=[str(mov_cred.pk)], pago_ids=[str(uuid.uuid4())]
            )
        with pytest.raises(ConciliacionError):
            conciliar_movimientos(conciliacion=conc, movimiento_bancario_ids=[])

        # Validaciones MovimientoInternoFondo
        c1 = Caja.objects.create(
            empresa=empresa_a, nombre="C1", moneda=mon_usd, tipo_caja="REGISTRADORA", saldo_actual=Decimal("100.00")
        )
        c2 = Caja.objects.create(empresa=empresa_b, nombre="C2", moneda=mon_usd, tipo_caja="REGISTRADORA")
        assert (
            client_a.post(
                "/api/tesoreria/movimientos-internos-fondo/",
                {"caja_origen": c1.id_caja, "caja_destino": c1.id_caja, "monto": "10.00"},
                format="json",
            ).status_code
            == 400
        )
        assert (
            client_a.post(
                "/api/tesoreria/movimientos-internos-fondo/",
                {"caja_origen": c1.id_caja, "caja_destino": c2.id_caja, "monto": "10.00"},
                format="json",
            ).status_code
            == 400
        )
        assert (
            client_a.post(
                "/api/tesoreria/movimientos-internos-fondo/",
                {"caja_origen": c1.id_caja, "caja_destino": c1.id_caja, "monto": "-5.00"},
                format="json",
            ).status_code
            == 400
        )

        # Fiscal VENTA via API + anulación VENTA + excedente trasladable IVA
        cliente = Cliente.objects.create(id_empresa=empresa_a, razon_social="Cli API R2R", rif="J-40123456-0")
        cto_cli = Contacto.objects.create(
            id_empresa=empresa_a, nombre="Cli API R2R", rif="J-40123456-0", es_cliente=True
        )
        fv = FacturaFiscal.objects.create(
            id_empresa=empresa_a,
            id_cliente=cliente,
            numero_control="00-0099",
            numero_factura="FV-API-001",
            fecha_emision=date(2026, 7, 10),
            id_moneda=mon_ves,
            base_imponible=Decimal("100.0000"),
            monto_iva=Decimal("16.0000"),
            monto_total=Decimal("116.0000"),
            estado="EMITIDA",
        )
        cxc = CuentaPorCobrar.objects.create(
            empresa=empresa_a,
            cliente=cliente,
            monto=Decimal("116.00"),
            fecha_emision=date(2026, 7, 10),
            fecha_vencimiento=date(2026, 8, 10),
            estado="pendiente",
            documento_json={"id_factura": str(fv.id_factura)},
        )
        conc_v = ConceptoRetencionISLR.objects.create(
            codigo="903",
            nombre="Servicio VENTA API",
            tipo_persona_fiscal="PJDO",
            base_imponible_pct=Decimal("100.00"),
            porcentaje_retencion=Decimal("2.00"),
            aplica_sustraendo=False,
        )
        r_islr = client_a.post(
            "/api/fiscal/retenciones-islr/emitir/",
            {
                "id_empresa": str(empresa_a.pk),
                "contacto": str(cto_cli.pk),
                "concepto": str(conc_v.pk),
                "fecha_emision": "2026-07-10",
                "numero_factura": "FV-API-001",
                "monto_operacion": "100.00",
                "tipo_operacion": "VENTA",
                "factura_venta": str(fv.pk),
                "numero_comprobante": "CLI-ISLR-API-1",
            },
            format="json",
            HTTP_IDEMPOTENCY_KEY="islr-venta-api-1",
        )
        assert r_islr.status_code == 201, r_islr.content
        comp_islr_id = r_islr.json()["id_comprobante"]
        assert client_a.get("/api/fiscal/retenciones-islr/?tipo_operacion=VENTA").json()["count"] >= 1
        # Duplicado VENTA ISLR bloqueado 400
        assert (
            client_a.post(
                "/api/fiscal/retenciones-islr/emitir/",
                {
                    "id_empresa": str(empresa_a.pk),
                    "contacto": str(cto_cli.pk),
                    "concepto": str(conc_v.pk),
                    "fecha_emision": "2026-07-10",
                    "numero_factura": "FV-API-001",
                    "monto_operacion": "100.00",
                    "tipo_operacion": "VENTA",
                    "factura_venta": str(fv.pk),
                    "numero_comprobante": "CLI-ISLR-API-2",
                },
                format="json",
                HTTP_IDEMPOTENCY_KEY="islr-venta-api-2",
            ).status_code
            == 400
        )
        # Anular VENTA ISLR restaura CxC a pendiente
        assert client_a.post(f"/api/fiscal/retenciones-islr/{comp_islr_id}/anular/").status_code == 200
        cxc.refresh_from_db()
        assert cxc.estado == "pendiente"

        # DeclaracionIVA queryset filtros + excedente trasladable (julio excedente por retención cliente 100%, pasa a agosto)
        ret_iva = emitir_retencion_iva(
            empresa=empresa_a,
            contacto=cto_cli,
            fecha_emision=date(2026, 7, 15),
            numero_documento="FV-API-001",
            base_imponible=Decimal("100.00"),
            monto_iva=Decimal("30.00"),
            porcentaje_retencion=Decimal("100.00"),
            tipo_operacion="VENTA",
            factura_venta=fv,
            numero_comprobante="CLI-IVA-EXCED-1",
            usuario=user_a,
        )
        assert ret_iva.monto_retenido == Decimal("30.0000")
        res_jul = calcular_declaracion_iva(empresa_a, 2026, 7)
        assert res_jul["excedente_trasladable"] == Decimal("14.00")
        res_ago = calcular_declaracion_iva(empresa_a, 2026, 8)
        assert res_ago["excedente_anterior"] == Decimal("14.00")
        assert client_a.get("/api/fiscal/declaraciones-iva/?anio=2026&mes=7").json()["count"] == 1
        assert client_a.get("/api/fiscal/declaraciones-iva/?anio=bad").status_code == 400
        assert client_a.get("/api/fiscal/declaraciones-iva/?mes=bad").status_code == 400

        # Retención IVA VENTA vía API + anular VENTA + error excede saldo CxC
        fv2 = FacturaFiscal.objects.create(
            id_empresa=empresa_a,
            id_cliente=cliente,
            numero_control="00-0100",
            numero_factura="FV-API-002",
            fecha_emision=date(2026, 7, 11),
            id_moneda=mon_ves,
            base_imponible=Decimal("100.0000"),
            monto_iva=Decimal("16.0000"),
            monto_total=Decimal("116.0000"),
            estado="EMITIDA",
        )
        cxc2 = CuentaPorCobrar.objects.create(
            empresa=empresa_a,
            cliente=cliente,
            monto=Decimal("10.00"),
            fecha_emision=date(2026, 7, 11),
            fecha_vencimiento=date(2026, 8, 11),
            estado="pendiente",
            documento_json={"id_factura": str(fv2.id_factura)},
        )
        with pytest.raises(RetencionFiscalError, match="excede"):
            emitir_retencion_iva(
                empresa=empresa_a,
                contacto=cto_cli,
                fecha_emision=date(2026, 7, 11),
                numero_documento="FV-API-002",
                base_imponible=Decimal("100.00"),
                monto_iva=Decimal("16.00"),
                porcentaje_retencion=Decimal("75.00"),
                tipo_operacion="VENTA",
                factura_venta=fv2,
                numero_comprobante="CLI-EXCEDE-1",
                usuario=user_a,
            )
        cxc2.monto = Decimal("116.00")
        cxc2.save(update_fields=["monto"])
        r_iva_v = client_a.post(
            "/api/fiscal/retenciones-iva/emitir/",
            {
                "id_empresa": str(empresa_a.pk),
                "contacto": str(cto_cli.pk),
                "fecha_emision": "2026-07-11",
                "numero_documento": "FV-API-002",
                "base_imponible": "100.00",
                "monto_iva": "16.00",
                "porcentaje_retencion": "75.00",
                "tipo_operacion": "VENTA",
                "factura_venta": str(fv2.pk),
                "numero_comprobante": "CLI-IVA-API-1",
            },
            format="json",
            HTTP_IDEMPOTENCY_KEY="iva-venta-api-1",
        )
        assert r_iva_v.status_code == 201
        assert (
            client_a.post(f"/api/fiscal/retenciones-iva/{r_iva_v.json()['id_comprobante']}/anular/").status_code == 200
        )
        cxc2.refresh_from_db()
        assert cxc2.estado == "pendiente"

        # Fallback contable RETENCION_ISLR_VENTA sin MapeoContable explícito (usa 1.1.06/1.1.03)
        empresa_a.contabilidad_activa = True
        empresa_a.save(update_fields=["contabilidad_activa"])
        _crear_cuenta(empresa_a, "1.1.06", "Anticipo ISLR", "ACTIVO", "DEUDORA")
        _crear_cuenta(empresa_a, "1.1.03", "CxC", "ACTIVO", "DEUDORA")
        comp_fb = emitir_retencion_islr(
            empresa=empresa_a,
            contacto=cto_cli,
            concepto=conc_v,
            fecha_emision=date(2026, 7, 12),
            numero_factura="FV-API-002",
            monto_operacion=Decimal("100.00"),
            tipo_operacion="VENTA",
            factura_venta=fv2,
            numero_comprobante="CLI-ISLR-FB-1",
            usuario=user_a,
        )
        assert comp_fb.asiento_contable is not None

        # Tesorería: pérdida cambiaria en OperacionCambioDivisa y errores MovimientoInternoFondo
        cta_per = _crear_cuenta(empresa_a, "6.2.01", "Pérdida FX", "GASTO", "DEUDORA")
        MapeoContable.objects.create(
            id_empresa=empresa_a, tipo_asiento="CAMBIO_DIVISA", cuenta_debe=cta_bco, cuenta_haber=cta_bco
        )
        MapeoContable.objects.create(
            id_empresa=empresa_a, tipo_asiento="GASTO", cuenta_debe=cta_per, cuenta_haber=cta_bco
        )
        MapeoContable.objects.create(
            id_empresa=empresa_a, tipo_asiento="PERDIDA_CAMBIARIA", cuenta_debe=cta_per, cuenta_haber=cta_bco
        )
        met = MetodoPago.objects.create(nombre_metodo="Transf R2R", tipo_metodo="TRANSFERENCIA")
        bco_ves = CuentaBancariaEmpresa.objects.create(
            id_empresa=empresa_a,
            nombre_banco="Bco VES FX",
            numero_cuenta="0108-VES-2",
            tipo_cuenta="CORRIENTE",
            id_moneda=mon_ves,
            saldo_actual=Decimal("0.00"),
        )
        # Tasa mercado BCV 40.00, pero negociada a 35.00 -> 3500 VES = 87.50 USD vs 100.00 USD = pérdida 12.50
        r_loss = client_a.post(
            "/api/tesoreria/operaciones-cambio-divisa/",
            {
                "empresa": str(empresa_a.pk),
                "numero_operacion": "OP-LOSS-1",
                "fecha_operacion": "2026-06-20T10:00:00Z",
                "tipo_operacion": "VENTA",
                "moneda_origen": str(mon_usd.pk),
                "moneda_destino": str(mon_ves.pk),
                "monto_origen": "100.0000",
                "tasa_cambio": "35.000000",
                "monto_destino": "3500.0000",
                "comision": "1.0000",
                "banco_origen": str(bco.pk),
                "banco_destino": str(bco_ves.pk),
                "metodo_pago_origen": str(met.pk),
                "metodo_pago_destino": str(met.pk),
            },
            format="json",
        )
        assert r_loss.status_code == 201, r_loss.content
        bco_ves.refresh_from_db()
        assert bco_ves.saldo_actual == Decimal("3500.00")

        # Conciliar sobre sesión CERRADA bloqueado + mismatch de signos bloqueado + DetalleConciliacion CERRADA 400
        mov_otro = MovimientoBancario.objects.create(
            id_empresa=empresa_a,
            id_cuenta_bancaria=bco,
            fecha_mov=date(2026, 6, 16),
            tipo="DEBITO",
            monto=Decimal("50.00"),
            referencia="DEB-50",
            descripcion="Cargo 50",
            estado="PENDIENTE",
        )
        with pytest.raises(ConciliacionError, match="signos"):
            conciliar_movimientos(
                conciliacion=conc,
                movimiento_bancario_ids=[str(mov_otro.pk)],
                movimiento_caja_banco_ids=[str(mcb.pk)],
            )
        with pytest.raises(ConciliacionError, match="conciliado"):
            conciliar_movimientos(
                conciliacion=conc,
                movimiento_bancario_ids=[str(mov_cred.pk)],
                movimiento_caja_banco_ids=[str(mcb.pk)],
            )
        with pytest.raises(ConciliacionError, match="movimientos de caja/banco"):
            conciliar_movimientos(
                conciliacion=conc,
                movimiento_bancario_ids=[str(mov_otro.pk)],
                movimiento_caja_banco_ids=[str(uuid.uuid4())],
            )
        client_a.post(f"/api/tesoreria/conciliaciones-bancarias/{conc.pk}/cerrar/")
        with pytest.raises(ConciliacionError, match="CERRADA"):
            conciliar_movimientos(conciliacion=conc, movimiento_bancario_ids=[str(mov_cred.pk)], pago_ids=[])
        assert (
            client_a.post(
                "/api/tesoreria/detalles-conciliacion/",
                {
                    "id_empresa": str(empresa_a.pk),
                    "id_conciliacion": str(conc.pk),
                    "tipo_relacion": "UNO_A_UNO",
                    "monto_extracto": "50.00",
                    "monto_contable": "50.00",
                },
                format="json",
            ).status_code
            == 400
        )

        # OperacionCambioDivisa con ganancia cambiaria y caja_destino USD recibiendo destino VES (conversión factor_unit)
        cta_gan = _crear_cuenta(empresa_a, "4.2.01", "Ganancia FX", "INGRESO", "ACREEDORA")
        MapeoContable.objects.create(
            id_empresa=empresa_a, tipo_asiento="GANANCIA_CAMBIARIA", cuenta_debe=cta_bco, cuenta_haber=cta_gan
        )
        c_dest_usd = Caja.objects.create(
            empresa=empresa_a,
            nombre="Caja Dest USD",
            moneda=mon_usd,
            tipo_caja="GERENCIA",
            saldo_actual=Decimal("0.00"),
        )
        r_gain = client_a.post(
            "/api/tesoreria/operaciones-cambio-divisa/",
            {
                "empresa": str(empresa_a.pk),
                "numero_operacion": "OP-GAIN-1",
                "fecha_operacion": "2026-06-21T10:00:00Z",
                "tipo_operacion": "VENTA",
                "moneda_origen": str(mon_usd.pk),
                "moneda_destino": str(mon_ves.pk),
                "monto_origen": "100.0000",
                "tasa_cambio": "44.000000",
                "monto_destino": "4400.0000",
                "comision": "0.0000",
                "banco_origen": str(bco.pk),
                "caja_destino": str(c_dest_usd.pk),
                "metodo_pago_origen": str(met.pk),
                "metodo_pago_destino": str(met.pk),
            },
            format="json",
        )
        assert r_gain.status_code == 201, r_gain.content
        c_dest_usd.refresh_from_db()
        assert c_dest_usd.saldo_actual == Decimal("100.00")

        # Validaciones adicionales MovimientoInternoFondo (comisión negativa, bancos iguales, banco ajeno)
        bco_b = CuentaBancariaEmpresa.objects.create(
            id_empresa=empresa_b,
            nombre_banco="Bco B",
            numero_cuenta="0108-B",
            tipo_cuenta="CORRIENTE",
            id_moneda=mon_usd,
        )
        for bad_payload in [
            {
                "caja_origen": c1.id_caja,
                "caja_destino": c_dest_usd.id_caja,
                "id_moneda": str(mon_usd.pk),
                "monto": "10.00",
                "comision": "-1.00",
            },
            {
                "caja_origen": c1.id_caja,
                "caja_destino": c_dest_usd.id_caja,
                "id_moneda": str(mon_usd.pk),
                "monto": "10.00",
                "id_banco_origen": str(bco.pk),
                "id_banco_destino": str(bco.pk),
            },
            {
                "caja_origen": c1.id_caja,
                "caja_destino": c_dest_usd.id_caja,
                "id_moneda": str(mon_usd.pk),
                "monto": "10.00",
                "id_banco_origen": str(bco_b.pk),
            },
            {
                "caja_origen": c1.id_caja,
                "caja_destino": c_dest_usd.id_caja,
                "id_moneda": str(mon_usd.pk),
                "monto": "10.00",
                "id_banco_destino": str(bco_b.pk),
            },
        ]:
            assert (
                client_a.post("/api/tesoreria/movimientos-internos-fondo/", bad_payload, format="json").status_code
                == 400
            )

        # Fiscal error branches: tipo_operacion inválido, CxP anulada/excede, CxC pagada, DeclaracionIVA view 400/422
        with pytest.raises(RetencionFiscalError):
            emitir_retencion_iva(
                empresa=empresa_a,
                contacto=cto_cli,
                fecha_emision=date(2026, 7, 15),
                numero_documento="X",
                base_imponible=Decimal("100.00"),
                monto_iva=Decimal("16.00"),
                tipo_operacion="INVALIDO",
            )
        with pytest.raises(RetencionFiscalError):
            emitir_retencion_islr(
                empresa=empresa_a,
                contacto=cto_cli,
                concepto=conc_v,
                fecha_emision=date(2026, 7, 15),
                numero_factura="X",
                monto_operacion=Decimal("100.00"),
                tipo_operacion="INVALIDO",
            )
        prov = Proveedor.objects.create(id_empresa=empresa_a, razon_social="Prov Err", rif="J-99999999-1")
        cto_prov = Contacto.objects.create(
            id_empresa=empresa_a, nombre="Prov Err", rif="J-99999999-1", es_proveedor=True
        )
        fc_err = FacturaCompra.objects.create(
            id_empresa=empresa_a,
            id_proveedor=prov,
            numero_factura="FC-ERR-1",
            fecha_emision=date(2026, 7, 15),
            monto_total=Decimal("116.00"),
        )
        cxp_err = CuentaPorPagar.objects.create(
            id_empresa=empresa_a,
            id_proveedor=prov,
            id_factura_compra=fc_err,
            monto_total=Decimal("116.00"),
            monto_pendiente=Decimal("116.00"),
            fecha_emision=date(2026, 7, 15),
            fecha_vencimiento=date(2026, 8, 15),
            estado="ANULADA",
        )
        with pytest.raises(RetencionFiscalError, match="anulada"):
            emitir_retencion_iva(
                empresa=empresa_a,
                contacto=cto_prov,
                fecha_emision=date(2026, 7, 15),
                numero_documento="FC-ERR-1",
                base_imponible=Decimal("100.00"),
                monto_iva=Decimal("16.00"),
                factura_compra=fc_err,
            )
        cxp_err.estado = "PENDIENTE"
        cxp_err.monto_pendiente = Decimal("1.00")
        cxp_err.save(update_fields=["estado", "monto_pendiente"])
        with pytest.raises(RetencionFiscalError, match="excede"):
            emitir_retencion_iva(
                empresa=empresa_a,
                contacto=cto_prov,
                fecha_emision=date(2026, 7, 15),
                numero_documento="FC-ERR-1",
                base_imponible=Decimal("100.00"),
                monto_iva=Decimal("16.00"),
                factura_compra=fc_err,
            )
        cxc2.estado = "pagada"
        cxc2.save(update_fields=["estado"])
        with pytest.raises(RetencionFiscalError, match="pagada"):
            emitir_retencion_iva(
                empresa=empresa_a,
                contacto=cto_cli,
                fecha_emision=date(2026, 7, 15),
                numero_documento="FV-API-002",
                base_imponible=Decimal("100.00"),
                monto_iva=Decimal("16.00"),
                tipo_operacion="VENTA",
                factura_venta=fv2,
                numero_comprobante="CLI-PAGADA-1",
            )
        assert (
            client_a.post(
                "/api/fiscal/declaraciones-iva/calcular/",
                {"id_empresa": str(empresa_a.pk), "anio": 2026, "mes": 13},
                format="json",
            ).status_code
            == 400
        )
        r_cero = client_a.post(
            "/api/fiscal/declaraciones-iva/calcular/",
            {"id_empresa": str(empresa_a.pk), "anio": 2025, "mes": 1, "guardar": True},
            format="json",
        )
        assert r_cero.status_code == 200
        decl_cero_id = r_cero.json()["declaracion"]["id_declaracion"]
        assert client_a.post(f"/api/fiscal/declaraciones-iva/{decl_cero_id}/contabilizar/").status_code == 200
        assert (
            client_a.post(
                "/api/fiscal/declaraciones-iva/calcular/",
                {"id_empresa": str(empresa_a.pk), "anio": 2025, "mes": 1, "guardar": True},
                format="json",
            ).status_code
            == 400
        )

        # Retenciones sin factura y sin CxP/CxC + anulación (contabilidad_activa=False para no exigir MapeoContable)
        empresa_a.contabilidad_activa = False
        empresa_a.save(update_fields=["contabilidad_activa"])
        r_sin_fc = emitir_retencion_iva(
            empresa=empresa_a,
            contacto=cto_prov,
            fecha_emision=date(2026, 7, 16),
            numero_documento="FC-NO-REF",
            base_imponible=Decimal("50.00"),
            monto_iva=Decimal("8.00"),
            usuario=user_a,
        )
        anular_retencion_iva(r_sin_fc)
        fc_sin_cxp = FacturaCompra.objects.create(
            id_empresa=empresa_a,
            id_proveedor=prov,
            numero_factura="FC-NOCXP-1",
            fecha_emision=date(2026, 7, 16),
            monto_total=Decimal("58.00"),
        )
        r_sin_cxp = emitir_retencion_iva(
            empresa=empresa_a,
            contacto=cto_prov,
            fecha_emision=date(2026, 7, 16),
            numero_documento="FC-NOCXP-1",
            base_imponible=Decimal("50.00"),
            monto_iva=Decimal("8.00"),
            factura_compra=fc_sin_cxp,
            usuario=user_a,
        )
        anular_retencion_iva(r_sin_cxp)
        r_islr_sin_fc = emitir_retencion_islr(
            empresa=empresa_a,
            contacto=cto_prov,
            concepto=conc_v,
            fecha_emision=date(2026, 7, 16),
            numero_factura="FC-ISLR-NONE",
            monto_operacion=Decimal("100.00"),
            usuario=user_a,
        )
        anular_retencion_islr(r_islr_sin_fc)
        r_v_sin_fv = emitir_retencion_iva(
            empresa=empresa_a,
            contacto=cto_cli,
            fecha_emision=date(2026, 7, 16),
            numero_documento="FV-NO-REF",
            base_imponible=Decimal("50.00"),
            monto_iva=Decimal("8.00"),
            tipo_operacion="VENTA",
            numero_comprobante="CLI-NOFV-1",
            usuario=user_a,
        )
        anular_retencion_iva(r_v_sin_fv)
        fv_sin_cxc = FacturaFiscal.objects.create(
            id_empresa=empresa_a,
            id_cliente=cliente,
            numero_control="00-0199",
            numero_factura="FV-NOCXC-1",
            fecha_emision=date(2026, 7, 16),
            id_moneda=mon_ves,
            base_imponible=Decimal("50.0000"),
            monto_iva=Decimal("8.0000"),
            monto_total=Decimal("58.0000"),
            estado="EMITIDA",
        )
        r_v_sin_cxc = emitir_retencion_iva(
            empresa=empresa_a,
            contacto=cto_cli,
            fecha_emision=date(2026, 7, 16),
            numero_documento="FV-NOCXC-1",
            base_imponible=Decimal("50.00"),
            monto_iva=Decimal("8.00"),
            tipo_operacion="VENTA",
            factura_venta=fv_sin_cxc,
            numero_comprobante="CLI-NOCXC-1",
            usuario=user_a,
        )
        anular_retencion_iva(r_v_sin_cxc)

        # Preconciliación branches: monto=0, usuario=None, cuenta_contable=None, cuenta padre no imputable
        from apps.tesoreria.preconciliacion.servicio import DecisionPreconciliacionInvalida
        from apps.tesoreria.serializers import MovimientoInternoFondoSerializer

        mov_cero = MovimientoBancario.objects.create(
            id_empresa=empresa_a,
            id_cuenta_bancaria=bco,
            fecha_mov=date(2026, 7, 17),
            tipo="DEBITO",
            monto=Decimal("0.00"),
            referencia="ZERO-1",
            descripcion="Cero",
            estado="PENDIENTE",
        )
        prop_zero = PropuestaConciliacionBancaria.objects.create(
            id_empresa=empresa_a,
            id_movimiento_bancario=mov_cero,
            tipo=TIPO_CUENTA,
            regla="R2",
            puntaje=70,
            estado="PENDIENTE",
        )
        decidir_propuesta_conciliacion(
            empresa=empresa_a,
            propuesta_id=str(prop_zero.pk),
            accion="APROBAR",
            usuario=None,
            cuenta_contable_id=str(cta_ing.pk),
        )
        mov_pos2 = MovimientoBancario.objects.create(
            id_empresa=empresa_a,
            id_cuenta_bancaria=bco,
            fecha_mov=date(2026, 7, 17),
            tipo="DEBITO",
            monto=Decimal("10.00"),
            referencia="POS-2",
            descripcion="Positivo",
            estado="PENDIENTE",
        )
        prop_none_cta = PropuestaConciliacionBancaria.objects.create(
            id_empresa=empresa_a,
            id_movimiento_bancario=mov_pos2,
            tipo=TIPO_CUENTA,
            regla="R2",
            puntaje=70,
            estado="PENDIENTE",
        )
        decidir_propuesta_conciliacion(
            empresa=empresa_a,
            propuesta_id=str(prop_none_cta.pk),
            accion="APROBAR",
            usuario=None,
        )
        cta_padre_t = _crear_cuenta(empresa_a, "5", "Costos Padre", "GASTO", "DEUDORA", nivel=1, es_imputable=False)
        mov_pos3 = MovimientoBancario.objects.create(
            id_empresa=empresa_a,
            id_cuenta_bancaria=bco,
            fecha_mov=date(2026, 7, 17),
            tipo="DEBITO",
            monto=Decimal("10.00"),
            referencia="POS-3",
            descripcion="Padre no imputable",
            estado="PENDIENTE",
        )
        prop_padre = PropuestaConciliacionBancaria.objects.create(
            id_empresa=empresa_a,
            id_movimiento_bancario=mov_pos3,
            tipo=TIPO_CUENTA,
            regla="R2",
            puntaje=70,
            estado="PENDIENTE",
        )
        with pytest.raises(DecisionPreconciliacionInvalida):
            decidir_propuesta_conciliacion(
                empresa=empresa_a,
                propuesta_id=str(prop_padre.pk),
                accion="CORREGIR",
                usuario=user_a,
                cuenta_contable_id=str(cta_padre_t.pk),
                comentario="Cuenta padre",
            )

        from apps.tesoreria.serializers import DetalleConciliacionBancariaSerializer

        assert str(det)
        assert str(res_jul["declaracion"])
        ser_det_c = DetalleConciliacionBancariaSerializer(
            data={
                "id_empresa": str(empresa_a.pk),
                "id_conciliacion": str(conc.pk),
                "tipo_relacion": "UNO_A_UNO",
                "monto_extracto": "50.00",
                "monto_contable": "50.00",
            }
        )
        assert not ser_det_c.is_valid()
        assert (
            client_a.post(
                f"/api/tesoreria/conciliaciones-bancarias/{conc.pk}/conciliar/",
                {"movimiento_bancario_ids": [str(mov_otro.pk)], "pago_ids": [str(uuid.uuid4())]},
                format="json",
            ).status_code
            == 400
        )

        # MovimientoInternoFondoSerializer validate cross-tenant checks
        for ser_bad in [
            {
                "caja_origen": c1.id_caja,
                "caja_destino": c2.id_caja,
                "id_moneda": str(mon_usd.pk),
                "monto": "10.00",
                "usuario": user_a.pk,
            },
            {
                "caja_origen": c1.id_caja,
                "caja_destino": c_dest_usd.id_caja,
                "id_moneda": str(mon_usd.pk),
                "monto": "10.00",
                "id_banco_origen": str(bco_b.pk),
                "usuario": user_a.pk,
            },
            {
                "caja_origen": c1.id_caja,
                "caja_destino": c_dest_usd.id_caja,
                "id_moneda": str(mon_usd.pk),
                "monto": "10.00",
                "id_banco_destino": str(bco_b.pk),
                "usuario": user_a.pk,
            },
        ]:
            ser = MovimientoInternoFondoSerializer(data=ser_bad)
            assert not ser.is_valid()

        # OperacionCambioDivisa sin MapeoContable (contabilidad_activa=False) + 3ra moneda en caja_destino (factor_unit)
        empresa_a.contabilidad_activa = False
        empresa_a.save(update_fields=["contabilidad_activa"])
        MapeoContable.objects.filter(id_empresa=empresa_a, tipo_asiento="CAMBIO_DIVISA").delete()
        mon_eur = Moneda.objects.get(codigo_iso="EUR")
        TasaCambio.objects.create(
            id_moneda_origen=mon_eur,
            id_moneda_destino=mon_usd,
            tipo_tasa="BCV",
            fecha_tasa=date(2026, 6, 20),
            valor_tasa=Decimal("1.100000"),
        )
        c_dest_eur = Caja.objects.create(
            empresa=empresa_a,
            nombre="Caja Dest EUR",
            moneda=mon_eur,
            tipo_caja="GERENCIA",
            saldo_actual=Decimal("0.00"),
        )
        r_3ra = client_a.post(
            "/api/tesoreria/operaciones-cambio-divisa/",
            {
                "empresa": str(empresa_a.pk),
                "numero_operacion": "OP-3RA-1",
                "fecha_operacion": "2026-06-21T10:00:00Z",
                "tipo_operacion": "VENTA",
                "moneda_origen": str(mon_usd.pk),
                "moneda_destino": str(mon_ves.pk),
                "monto_origen": "110.0000",
                "tasa_cambio": "40.000000",
                "monto_destino": "4400.0000",
                "comision": "0.0000",
                "banco_origen": str(bco.pk),
                "caja_destino": str(c_dest_eur.pk),
                "metodo_pago_origen": str(met.pk),
                "metodo_pago_destino": str(met.pk),
            },
            format="json",
        )
        assert r_3ra.status_code == 201, r_3ra.content
        c_dest_eur.refresh_from_db()
        assert c_dest_eur.saldo_actual == Decimal("100.00")

        # MovimientoInternoFondo sin cuentas contables activas y contabilidad_activa=True -> 422
        # (y DeclaracionIVA contabilizar sin cuentas -> 422)
        empresa_a.contabilidad_activa = True
        empresa_a.save(update_fields=["contabilidad_activa"])
        MapeoContable.objects.filter(id_empresa=empresa_a).update(activo=False)
        PlanCuentas.objects.filter(id_empresa=empresa_a).update(activo=False)
        assert (
            client_a.post(
                f"/api/fiscal/declaraciones-iva/{res_jul['declaracion'].pk}/contabilizar/",
                HTTP_IDEMPOTENCY_KEY="decl-422",
            ).status_code
            == 422
        )
        c_extra = Caja.objects.create(
            empresa=empresa_a,
            nombre="Caja Extra",
            moneda=mon_usd,
            tipo_caja="GERENCIA",
            saldo_actual=Decimal("100.00"),
        )
        assert (
            client_a.post(
                "/api/tesoreria/movimientos-internos-fondo/",
                {
                    "caja_origen": c1.id_caja,
                    "caja_destino": c_extra.id_caja,
                    "id_moneda": str(mon_usd.pk),
                    "monto": "10.00",
                    "usuario": user_a.pk,
                },
                format="json",
            ).status_code
            == 422
        )

    def test_remediacion_qa_seguridad_ola2b(self, client_a, empresa_a, empresa_b, user_a):
        from apps.contabilidad.services import revertir_asiento
        from apps.core.models import PoliticaAccesoRol, Roles, UsuarioRoles, Usuarios
        from apps.finanzas.models import MonedaEmpresaActiva
        from apps.fiscal.libros_seniat import _factor_conversion_ves
        from apps.tesoreria.models import DetalleConciliacionBancaria
        from apps.tesoreria.serializers import DetalleConciliacionBancariaSerializer, MovimientoInternoFondoSerializer

        mon_usd, mon_ves, _ = _monedas_y_tasas(empresa_a)
        met = MetodoPago.objects.create(nombre_metodo="Transf QA", tipo_metodo="TRANSFERENCIA")

        # ── Hallazgo 1: DetalleConciliacionBancaria inmutabilidad CERRADA + coherencia empresa/cuenta ──
        bco1 = CuentaBancariaEmpresa.objects.create(
            id_empresa=empresa_a,
            nombre_banco="Bco 1",
            numero_cuenta="0108-QA-1",
            tipo_cuenta="CORRIENTE",
            id_moneda=mon_usd,
            saldo_actual=Decimal("200.00"),
        )
        bco2 = CuentaBancariaEmpresa.objects.create(
            id_empresa=empresa_a,
            nombre_banco="Bco 2",
            numero_cuenta="0108-QA-2",
            tipo_cuenta="CORRIENTE",
            id_moneda=mon_usd,
            saldo_actual=Decimal("200.00"),
        )
        bco_b = CuentaBancariaEmpresa.objects.create(
            id_empresa=empresa_b,
            nombre_banco="Bco B",
            numero_cuenta="0108-QA-B",
            tipo_cuenta="CORRIENTE",
            id_moneda=mon_usd,
            saldo_actual=Decimal("200.00"),
        )
        conc_ab1 = ConciliacionBancaria.objects.create(
            id_empresa=empresa_a,
            id_cuenta_bancaria=bco1,
            periodo_inicio=date(2026, 8, 1),
            periodo_fin=date(2026, 8, 31),
            saldo_banco=Decimal("100.00"),
            saldo_libro=Decimal("100.00"),
            estado="ABIERTA",
        )
        conc_ab2 = ConciliacionBancaria.objects.create(
            id_empresa=empresa_a,
            id_cuenta_bancaria=bco1,
            periodo_inicio=date(2026, 9, 1),
            periodo_fin=date(2026, 9, 30),
            saldo_banco=Decimal("100.00"),
            saldo_libro=Decimal("100.00"),
            estado="ABIERTA",
        )
        conc_cer = ConciliacionBancaria.objects.create(
            id_empresa=empresa_a,
            id_cuenta_bancaria=bco1,
            periodo_inicio=date(2026, 7, 1),
            periodo_fin=date(2026, 7, 31),
            saldo_banco=Decimal("100.00"),
            saldo_libro=Decimal("100.00"),
            estado="CERRADA",
        )
        conc_b = ConciliacionBancaria.objects.create(
            id_empresa=empresa_b,
            id_cuenta_bancaria=bco_b,
            periodo_inicio=date(2026, 8, 1),
            periodo_fin=date(2026, 8, 31),
            saldo_banco=Decimal("100.00"),
            saldo_libro=Decimal("100.00"),
            estado="ABIERTA",
        )
        mov1 = MovimientoBancario.objects.create(
            id_empresa=empresa_a,
            id_cuenta_bancaria=bco1,
            fecha_mov=date(2026, 8, 5),
            tipo="CREDITO",
            monto=Decimal("50.00"),
            referencia="QA-1",
            estado="PENDIENTE",
        )
        mov_conc_ya = MovimientoBancario.objects.create(
            id_empresa=empresa_a,
            id_cuenta_bancaria=bco1,
            fecha_mov=date(2026, 8, 6),
            tipo="CREDITO",
            monto=Decimal("50.00"),
            referencia="QA-CONC",
            estado="CONCILIADO",
        )
        mov_otro_bco = MovimientoBancario.objects.create(
            id_empresa=empresa_a,
            id_cuenta_bancaria=bco2,
            fecha_mov=date(2026, 8, 6),
            tipo="CREDITO",
            monto=Decimal("50.00"),
            referencia="QA-OTRO-BCO",
            estado="PENDIENTE",
        )
        mov_b = MovimientoBancario.objects.create(
            id_empresa=empresa_b,
            id_cuenta_bancaria=bco_b,
            fecha_mov=date(2026, 8, 6),
            tipo="CREDITO",
            monto=Decimal("50.00"),
            referencia="QA-B",
            estado="PENDIENTE",
        )
        pago_a = Pago.objects.create(
            id_empresa=empresa_a,
            fecha_pago=date(2026, 8, 5),
            monto=Decimal("50.00"),
            id_moneda=mon_usd,
            id_metodo_pago=met,
            tipo_operacion="INGRESO",
        )
        pago_b = Pago.objects.create(
            id_empresa=empresa_b,
            fecha_pago=date(2026, 8, 5),
            monto=Decimal("50.00"),
            id_moneda=mon_usd,
            id_metodo_pago=met,
            tipo_operacion="INGRESO",
        )
        mcb_a = MovimientoCajaBanco.objects.create(
            id_empresa=empresa_a,
            fecha_movimiento=date(2026, 8, 5),
            hora_movimiento=datetime(2026, 8, 5, 10, 0).time(),
            tipo_movimiento="INGRESO",
            monto=Decimal("50.00"),
            id_moneda=mon_usd,
            concepto="QA",
            id_cuenta_bancaria=bco1,
            saldo_anterior=Decimal("0.00"),
            saldo_nuevo=Decimal("50.00"),
            id_usuario_registro=user_a,
        )
        mcb_bco2 = MovimientoCajaBanco.objects.create(
            id_empresa=empresa_a,
            fecha_movimiento=date(2026, 8, 5),
            hora_movimiento=datetime(2026, 8, 5, 10, 0).time(),
            tipo_movimiento="INGRESO",
            monto=Decimal("50.00"),
            id_moneda=mon_usd,
            concepto="QA Bco2",
            id_cuenta_bancaria=bco2,
            saldo_anterior=Decimal("0.00"),
            saldo_nuevo=Decimal("50.00"),
            id_usuario_registro=user_a,
        )
        mcb_b = MovimientoCajaBanco.objects.create(
            id_empresa=empresa_b,
            fecha_movimiento=date(2026, 8, 5),
            hora_movimiento=datetime(2026, 8, 5, 10, 0).time(),
            tipo_movimiento="INGRESO",
            monto=Decimal("50.00"),
            id_moneda=mon_usd,
            concepto="QA B",
            id_cuenta_bancaria=bco_b,
            saldo_anterior=Decimal("0.00"),
            saldo_nuevo=Decimal("50.00"),
            id_usuario_registro=user_a,
        )

        # Happy create + PATCH en ABIERTA, luego cerrar y bloquear bypass hacia conc_ab2
        r_det_ok = client_a.post(
            "/api/tesoreria/detalles-conciliacion/",
            {
                "id_empresa": str(empresa_a.pk),
                "id_conciliacion": str(conc_ab1.pk),
                "movimientos_bancarios": [str(mov1.pk)],
                "pagos": [str(pago_a.pk)],
                "movimientos_caja_banco": [str(mcb_a.pk)],
                "tipo_relacion": "UNO_A_UNO",
                "monto_extracto": "50.00",
                "monto_contable": "50.00",
            },
            format="json",
        )
        assert r_det_ok.status_code == 201, r_det_ok.content
        det_id = r_det_ok.json()["id"]
        assert (
            client_a.patch(
                f"/api/tesoreria/detalles-conciliacion/{det_id}/",
                {"observaciones": "Actualizado abierta"},
                format="json",
            ).status_code
            == 200
        )
        # Intentar mover detalle abierto a conciliación CERRADA -> 400
        assert (
            client_a.patch(
                f"/api/tesoreria/detalles-conciliacion/{det_id}/",
                {"id_conciliacion": str(conc_cer.pk)},
                format="json",
            ).status_code
            == 400
        )
        # Cerrar conc_ab1 e intentar PATCH {"id_conciliacion": conc_ab2} (bypass) -> 400
        conc_ab1.estado = "CERRADA"
        conc_ab1.save(update_fields=["estado"])
        assert (
            client_a.patch(
                f"/api/tesoreria/detalles-conciliacion/{det_id}/",
                {"id_conciliacion": str(conc_ab2.pk)},
                format="json",
            ).status_code
            == 400
        )
        assert (
            client_a.patch(
                f"/api/tesoreria/detalles-conciliacion/{det_id}/",
                {"observaciones": "En cerrada"},
                format="json",
            ).status_code
            == 400
        )
        # Serializer + cross-tenant/wrong-account/already-conciliado checks
        assert (
            client_a.post(
                "/api/tesoreria/detalles-conciliacion/",
                {
                    "id_empresa": str(empresa_a.pk),
                    "id_conciliacion": str(conc_cer.pk),
                    "movimientos_bancarios": [str(mov1.pk)],
                    "tipo_relacion": "UNO_A_UNO",
                    "monto_extracto": "50.00",
                    "monto_contable": "50.00",
                },
                format="json",
            ).status_code
            == 400
        )
        for bad_det in [
            {
                "id_empresa": str(empresa_a.pk),
                "id_conciliacion": str(conc_b.pk),
                "movimientos_bancarios": [str(mov1.pk)],
                "tipo_relacion": "UNO_A_UNO",
                "monto_extracto": "50.00",
                "monto_contable": "50.00",
            },
            {
                "id_empresa": str(empresa_a.pk),
                "id_conciliacion": str(conc_ab2.pk),
                "movimientos_bancarios": [str(mov_b.pk)],
                "tipo_relacion": "UNO_A_UNO",
                "monto_extracto": "50.00",
                "monto_contable": "50.00",
            },
            {
                "id_empresa": str(empresa_a.pk),
                "id_conciliacion": str(conc_ab2.pk),
                "movimientos_bancarios": [str(mov_otro_bco.pk)],
                "tipo_relacion": "UNO_A_UNO",
                "monto_extracto": "50.00",
                "monto_contable": "50.00",
            },
            {
                "id_empresa": str(empresa_a.pk),
                "id_conciliacion": str(conc_ab2.pk),
                "movimientos_bancarios": [str(mov_conc_ya.pk)],
                "tipo_relacion": "UNO_A_UNO",
                "monto_extracto": "50.00",
                "monto_contable": "50.00",
            },
            {
                "id_empresa": str(empresa_a.pk),
                "id_conciliacion": str(conc_ab2.pk),
                "movimientos_bancarios": [str(mov1.pk)],
                "tipo_relacion": "UNO_A_UNO",
                "monto_extracto": "50.00",
                "monto_contable": "50.00",
            },
            {
                "id_empresa": str(empresa_a.pk),
                "id_conciliacion": str(conc_ab2.pk),
                "movimientos_bancarios": [],
                "pagos": [str(pago_b.pk)],
                "tipo_relacion": "UNO_A_UNO",
                "monto_extracto": "50.00",
                "monto_contable": "50.00",
            },
            {
                "id_empresa": str(empresa_a.pk),
                "id_conciliacion": str(conc_ab2.pk),
                "movimientos_bancarios": [],
                "movimientos_caja_banco": [str(mcb_b.pk)],
                "tipo_relacion": "UNO_A_UNO",
                "monto_extracto": "50.00",
                "monto_contable": "50.00",
            },
            {
                "id_empresa": str(empresa_a.pk),
                "id_conciliacion": str(conc_ab2.pk),
                "movimientos_bancarios": [],
                "movimientos_caja_banco": [str(mcb_bco2.pk)],
                "tipo_relacion": "UNO_A_UNO",
                "monto_extracto": "50.00",
                "monto_contable": "50.00",
            },
        ]:
            ser_bad = DetalleConciliacionBancariaSerializer(data=bad_det)
            assert not ser_bad.is_valid(), bad_det
        # También validar que DetalleConciliacionBancariaSerializer sobre instancia en CERRADA falla validate
        det_obj = DetalleConciliacionBancaria.objects.get(pk=det_id)
        ser_inst = DetalleConciliacionBancariaSerializer(
            instance=det_obj, data={"id_conciliacion": str(conc_ab2.pk)}, partial=True
        )
        assert not ser_inst.is_valid()

        # ── Hallazgo 2: Moneda igual en transferencia, cross-tenant en cambio divisa, TasaCambio por empresa ──
        caja_usd = Caja.objects.create(
            empresa=empresa_a,
            nombre="Caja USD QA",
            moneda=mon_usd,
            tipo_caja="REGISTRADORA",
            saldo_actual=Decimal("200.00"),
        )
        caja_usd_2 = Caja.objects.create(
            empresa=empresa_a,
            nombre="Caja USD QA2",
            moneda=mon_usd,
            tipo_caja="GERENCIA",
            saldo_actual=Decimal("0.00"),
        )
        caja_ves = Caja.objects.create(
            empresa=empresa_a,
            nombre="Caja VES QA",
            moneda=mon_ves,
            tipo_caja="REGISTRADORA",
            saldo_actual=Decimal("1000.00"),
        )
        caja_b = Caja.objects.create(
            empresa=empresa_b,
            nombre="Caja B QA",
            moneda=mon_usd,
            tipo_caja="REGISTRADORA",
            saldo_actual=Decimal("100.00"),
        )
        assert (
            client_a.post(
                "/api/tesoreria/movimientos-internos-fondo/",
                {
                    "caja_origen": caja_usd.id_caja,
                    "caja_destino": caja_ves.id_caja,
                    "id_moneda": str(mon_usd.pk),
                    "monto": "10.00",
                    "usuario": user_a.pk,
                },
                format="json",
            ).status_code
            == 400
        )
        assert (
            client_a.post(
                "/api/tesoreria/movimientos-internos-fondo/",
                {
                    "caja_origen": caja_usd.id_caja,
                    "caja_destino": caja_usd_2.id_caja,
                    "id_moneda": str(mon_ves.pk),
                    "monto": "10.00",
                    "usuario": user_a.pk,
                },
                format="json",
            ).status_code
            == 400
        )
        r_mif_ok = client_a.post(
            "/api/tesoreria/movimientos-internos-fondo/",
            {
                "caja_origen": caja_usd.id_caja,
                "caja_destino": caja_usd_2.id_caja,
                "id_moneda": str(mon_usd.pk),
                "monto": "10.00",
                "usuario": user_a.pk,
            },
            format="json",
        )
        assert r_mif_ok.status_code == 201
        from apps.tesoreria.models import MovimientoInternoFondo

        mif_obj = MovimientoInternoFondo.objects.get(pk=r_mif_ok.json()["id"])
        assert not MovimientoInternoFondoSerializer(
            instance=mif_obj, data={"comision": "-2.00"}, partial=True
        ).is_valid()
        assert not MovimientoInternoFondoSerializer(
            instance=mif_obj, data={"id_moneda": str(mon_ves.pk)}, partial=True
        ).is_valid()

        prov_b = Proveedor.objects.create(id_empresa=empresa_b, razon_social="Casa B", rif="J-88888888-1")
        base_cambio = {
            "empresa": str(empresa_a.pk),
            "numero_operacion": f"OP-QA-{uuid.uuid4().hex[:6]}",
            "fecha_operacion": "2026-08-05T10:00:00Z",
            "tipo_operacion": "VENTA",
            "moneda_origen": str(mon_usd.pk),
            "moneda_destino": str(mon_ves.pk),
            "monto_origen": "10.0000",
            "tasa_cambio": "40.000000",
            "monto_destino": "400.0000",
            "comision": "0.0000",
            "metodo_pago_origen": str(met.pk),
            "metodo_pago_destino": str(met.pk),
        }
        for bad_cambio in [
            {**base_cambio, "moneda_destino": str(mon_usd.pk)},
            {**base_cambio, "monto_origen": "0.0000"},
            {**base_cambio, "monto_destino": "0.0000"},
            {**base_cambio, "tasa_cambio": "0.000000"},
            {**base_cambio, "comision": "-1.0000"},
            {**base_cambio, "caja_origen": str(caja_b.pk)},
            {**base_cambio, "banco_destino": str(bco_b.pk)},
            {**base_cambio, "casa_de_cambio": str(prov_b.pk)},
        ]:
            assert (
                client_a.post("/api/tesoreria/operaciones-cambio-divisa/", bad_cambio, format="json").status_code
                == 400
            )

        # TasaCambio tenant isolation + company override priority in _factor_conversion_ves y OperacionCambioDivisa
        TasaCambio.objects.create(
            id_empresa=empresa_b,
            id_moneda_origen=mon_usd,
            id_moneda_destino=mon_ves,
            tipo_tasa="OFICIAL_BCV",
            valor_tasa=Decimal("99.000000"),
            fecha_tasa=date(2026, 8, 10),
        )
        assert _factor_conversion_ves(empresa_a, mon_usd, None, date(2026, 8, 10)) == Decimal("40.000000")
        TasaCambio.objects.create(
            id_empresa=empresa_a,
            id_moneda_origen=mon_usd,
            id_moneda_destino=mon_ves,
            tipo_tasa="OFICIAL_BCV",
            valor_tasa=Decimal("52.000000"),
            fecha_tasa=date(2026, 8, 10),
        )
        assert _factor_conversion_ves(empresa_a, mon_usd, None, date(2026, 8, 10)) == Decimal("52.000000")

        # ── Hallazgo 3: RBAC HasGranularAccess en DepreciacionActivo, RevaluacionNIC21 y DeclaracionIVA ──
        u_ro = Usuarios.objects.create_user(
            username=f"ro_{uuid.uuid4().hex[:6]}", email="ro@alpha.test", password="Pass123!()"
        )
        u_ro.empresas.add(empresa_a)
        rol_ro = Roles.objects.create(id_empresa=empresa_a, nombre_rol="SoloVerContabilidadFiscal")
        UsuarioRoles.objects.create(id_usuario=u_ro, id_rol=rol_ro)
        PoliticaAccesoRol.objects.create(
            id_empresa=empresa_a, id_rol=rol_ro, modulo="contabilidad", accion="VER", permitido=True
        )
        PoliticaAccesoRol.objects.create(
            id_empresa=empresa_a, id_rol=rol_ro, modulo="fiscal", accion="VER", permitido=True
        )
        PoliticaAccesoRol.objects.create(
            id_empresa=empresa_a, id_rol=rol_ro, modulo="fiscal", accion="CREAR", permitido=True
        )
        PoliticaAccesoRol.objects.create(
            id_empresa=empresa_a, id_rol=rol_ro, modulo="fiscal", accion="APROBAR", permitido=False
        )
        c_ro = APIClient()
        c_ro.force_authenticate(user=u_ro)
        assert c_ro.get("/api/contabilidad/depreciaciones-activos/").status_code == 200
        assert (
            c_ro.post(
                "/api/contabilidad/revaluacion-nic21/",
                {"id_empresa": str(empresa_a.pk), "anio": 2026, "mes": 8},
                format="json",
            ).status_code
            == 403
        )
        assert c_ro.get("/api/fiscal/declaraciones-iva/").status_code == 200
        r_calc_ro = c_ro.post(
            "/api/fiscal/declaraciones-iva/calcular/",
            {"id_empresa": str(empresa_a.pk), "anio": 2026, "mes": 8, "guardar": True},
            format="json",
        )
        assert r_calc_ro.status_code == 200
        decl_ro_id = r_calc_ro.json()["declaracion"]["id_declaracion"]
        assert c_ro.post(f"/api/fiscal/declaraciones-iva/{decl_ro_id}/contabilizar/").status_code == 403

        # ── Hallazgo 4: NIC 21 sobre moneda_referencia (debe/haber_referencia=0 en contrapartida) + re-ejecución post-reversión ──
        empresa_a.id_moneda_base = mon_ves
        empresa_a.id_moneda_pais = mon_ves
        empresa_a.save(update_fields=["id_moneda_base", "id_moneda_pais"])
        MonedaEmpresaActiva.objects.update_or_create(
            empresa=empresa_a,
            moneda=mon_usd,
            defaults={"activa": True, "es_moneda_referencia": True, "es_moneda_pais": False},
        )
        cta_bco_ref = _crear_cuenta(empresa_a, "1.1.02.REF", "Banco USD Ref", "ACTIVO", "DEUDORA", moneda=mon_usd)
        cta_cap_ves = _crear_cuenta(empresa_a, "3.1.01.VES", "Capital VES", "PATRIMONIO", "ACREEDORA")
        cta_gan_ves = _crear_cuenta(empresa_a, "4.2.01.VES", "Ganancia FX VES", "INGRESO", "ACREEDORA")
        MapeoContable.objects.create(
            id_empresa=empresa_a, tipo_asiento="GANANCIA_CAMBIARIA", cuenta_debe=cta_bco_ref, cuenta_haber=cta_gan_ves
        )
        crear_asiento_compuesto(
            empresa=empresa_a,
            descripcion="Depósito en moneda_referencia",
            fecha_asiento=date(2026, 8, 5),
            lineas=[
                {
                    "cuenta": cta_bco_ref,
                    "debe": Decimal("4000.00"),
                    "haber": Decimal("0.00"),
                    "debe_referencia": Decimal("100.00"),
                    "haber_referencia": Decimal("0.00"),
                },
                {
                    "cuenta": cta_cap_ves,
                    "debe": Decimal("0.00"),
                    "haber": Decimal("4000.00"),
                    "debe_referencia": Decimal("0.00"),
                    "haber_referencia": Decimal("100.00"),
                },
            ],
            usuario=user_a,
            aprobar=True,
        )
        res_nic_ref = ejecutar_revaluacion_cambiaria_mensual(
            empresa_a, 2026, 8, tasa_cierre=Decimal("45.00"), usuario=user_a, ambito="FISCAL"
        )
        assert res_nic_ref["asiento"] is not None
        assert res_nic_ref["diferencia_neta"] == Decimal("500.00")
        assert res_nic_ref["numero_asiento"] == "REV-NIC21-202608-FIS"
        # Revertir y re-ejecutar el mismo mes -> no colisiona con número existente
        revertir_asiento(
            res_nic_ref["asiento"],
            fecha_reversion=date(2026, 8, 31),
            motivo="Reverso prueba NIC 21",
            usuario=user_a,
        )
        res_nic_ref_2 = ejecutar_revaluacion_cambiaria_mensual(
            empresa_a, 2026, 8, tasa_cierre=Decimal("46.00"), usuario=user_a, ambito="FISCAL"
        )
        assert res_nic_ref_2["asiento"] is not None
        assert res_nic_ref_2["numero_asiento"] == "REV-NIC21-202608-FIS-2"
