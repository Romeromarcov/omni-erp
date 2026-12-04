"""Tests integrales Plan 11 Ola 2E — Cierre Hire-to-Retire (Asistencia, RRHH, Nómina Dual, AST, Vacaciones, Liquidación, Contabilidad VES<->USD y Pagos)."""

from __future__ import annotations

import datetime
from datetime import date
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.db import connection, transaction
from django.utils import timezone

from apps.core import rls

pytestmark = [pytest.mark.django_db]


# ---------------------------------------------------------------------------
# 1. Evaluador AST seguro de fórmulas (Decimal, sin eval/exec)
# ---------------------------------------------------------------------------


class TestFormulaASTNomina:
    def test_evaluador_ast_valido_y_division_cero_y_nodos_prohibidos(self, client_a, empresa_a):
        from apps.nomina.formula_ast import FormulaInvalidaError, evaluar_formula_nomina
        from apps.nomina.models import ConceptoNomina

        res = evaluar_formula_nomina(
            "round(max(salario_base * 0.10, min(50, horas_extra_diurnas * 5)) if ausencias == 0 else 0, 2)",
            {"salario_base": Decimal("1000"), "horas_extra_diurnas": Decimal("4"), "ausencias": Decimal("0")},
        )
        assert res == Decimal("100.00")

        with pytest.raises(FormulaInvalidaError, match="cero"):
            evaluar_formula_nomina("salario_base / dias_trabajados", {"salario_base": 100, "dias_trabajados": 0})

        for peligrosa in (
            "__import__('os').system('id')",
            "eval('1+1')",
            "salario_base.__class__",
            "[x for x in [1, 2]]",
            "lambda x: x",
            "salario_base ** 100",
            "variable_inventada + 1",
        ):
            with pytest.raises(FormulaInvalidaError):
                evaluar_formula_nomina(peligrosa, {"salario_base": Decimal("100")})

        # Validación en serializer (HTTP 400) y clean() de modelo
        bad_resp = client_a.post(
            "/api/nomina/conceptos-nomina/",
            {
                "id_empresa": str(empresa_a.pk),
                "codigo_concepto": "BAD-AST",
                "nombre_concepto": "Malo",
                "tipo_concepto": "DEVENGADO",
                "categoria": "BONO",
                "formula_calculo": "__import__('os').system('echo')",
            },
            format="json",
        )
        assert bad_resp.status_code == 400
        assert "formula_calculo" in bad_resp.data

        conc_bad = ConceptoNomina(
            id_empresa=empresa_a,
            codigo_concepto="BAD-CLEAN",
            nombre_concepto="Malo",
            tipo_concepto="DEVENGADO",
            categoria="BONO",
            formula_calculo="eval('1')",
        )
        with pytest.raises(ValidationError):
            conc_bad.clean()

        # Concepto válido con fórmula AST ejecutado en procesar_proceso_nomina
        ok_resp = client_a.post(
            "/api/nomina/conceptos-nomina/",
            {
                "id_empresa": str(empresa_a.pk),
                "codigo_concepto": "BONO-AST",
                "nombre_concepto": "Bono Puntualidad",
                "tipo_concepto": "DEVENGADO",
                "categoria": "BONO",
                "formula_calculo": "round(salario_base * 0.05 if ausencias == 0 else 0, 2)",
            },
            format="json",
        )
        assert ok_resp.status_code == 201, ok_resp.data


# ---------------------------------------------------------------------------
# 2. Control de Asistencia Real: Horario, Feriado l10n/Tenant, Licencias, Tardanza, Nocturno
# ---------------------------------------------------------------------------


class TestControlAsistenciaReal:
    def test_resumen_diario_horario_tardanza_nocturna_feriado_y_licencia(self, client_a, empresa_a):
        from apps.control_asistencia.models import (
            AsignacionHorario,
            HorarioTrabajo,
            RegistroAsistencia,
            ResumenAsistenciaDiario,
        )
        from apps.rrhh.models import Empleado, LicenciaEmpleado, TipoLicencia

        empresa_a.pais_codigo_iso = "VE"
        empresa_a.localizacion_legal_activa = True
        empresa_a.save(update_fields=["pais_codigo_iso", "localizacion_legal_activa"])

        emp = Empleado.objects.create(
            empresa=empresa_a,
            nombre="Lucia",
            apellido="Ramos",
            cedula="V-17111222",
            fecha_ingreso=date(2023, 1, 10),
            salario_mensual=Decimal("3600.0000"),
        )
        horario = HorarioTrabajo.objects.create(
            id_empresa=empresa_a,
            nombre_horario="Oficina 8-17",
            total_horas_semanales=Decimal("40.00"),
            hora_entrada_default=datetime.time(8, 0),
            hora_salida_default=datetime.time(17, 0),
            minutos_descanso_default=60,
            tolerancia_tardanza_minutos=5,
            dias_descanso_json=[5, 6],
        )
        AsignacionHorario.objects.create(
            id_empleado=emp, id_horario=horario, fecha_inicio=date(2026, 1, 1), activo=True
        )

        # Día 1 (miércoles 2026-06-03): llega 08:20 (tardanza 20 min) y sale 20:20 (1h almuerzo -> 11h netas: 8h ord + 1.67/extra diurna + nocturna)
        d1 = date(2026, 6, 3)
        RegistroAsistencia.objects.create(
            id_empleado=emp,
            fecha_hora_marcado=timezone.make_aware(datetime.datetime(2026, 6, 3, 8, 20)),
            tipo_marcado="ENTRADA",
            metodo_marcado="BIOMETRICO",
        )
        RegistroAsistencia.objects.create(
            id_empleado=emp,
            fecha_hora_marcado=timezone.make_aware(datetime.datetime(2026, 6, 3, 20, 20)),
            tipo_marcado="SALIDA",
            metodo_marcado="BIOMETRICO",
        )

        # Día 2 (jueves 2026-06-04): licencia médica aprobada sin marcaje -> ausencia justificada
        d2 = date(2026, 6, 4)
        tipo_lic = TipoLicencia.objects.create(id_empresa=empresa_a, nombre_tipo="Reposo Médico", es_remunerada=True)
        LicenciaEmpleado.objects.create(
            id_empleado=emp,
            id_tipo_licencia=tipo_lic,
            fecha_inicio=d2,
            fecha_fin=d2,
            dias_solicitados=1,
            motivo="Reposo",
            estado="APROBADA",
        )

        # Día 3 (viernes 2026-06-05): ausencia injustificada (sin marcaje ni licencia)
        d3 = date(2026, 6, 5)

        # Día 4 (lunes 2026-06-08): feriado personalizado del tenant trabajado 4h
        d4 = date(2026, 6, 8)
        r_fer = client_a.post(
            "/api/control-asistencia/feriados/",
            {"id_empresa": str(empresa_a.pk), "fecha": d4.isoformat(), "nombre": "Aniversario Empresa"},
            format="json",
        )
        assert r_fer.status_code == 201
        RegistroAsistencia.objects.create(
            id_empleado=emp,
            fecha_hora_marcado=timezone.make_aware(datetime.datetime(2026, 6, 8, 9, 0)),
            tipo_marcado="ENTRADA",
            metodo_marcado="WEB",
        )
        RegistroAsistencia.objects.create(
            id_empleado=emp,
            fecha_hora_marcado=timezone.make_aware(datetime.datetime(2026, 6, 8, 13, 0)),
            tipo_marcado="SALIDA",
            metodo_marcado="WEB",
        )

        # Día 5 (2026-07-05): feriado nacional VE sin marcaje -> NO es ausencia
        d5 = date(2026, 7, 5)

        resp_gen = client_a.post(
            "/api/control-asistencia/resumenes-asistencia-diario/generar_resumen_diario/",
            {"fecha": d1.isoformat(), "fecha_fin": d4.isoformat(), "empleado_id": emp.pk},
            format="json",
        )
        assert resp_gen.status_code == 200, resp_gen.data
        assert (
            client_a.post(
                "/api/control-asistencia/resumenes-asistencia-diario/generar_resumen_diario/",
                {"fecha": d5.isoformat(), "empleado_id": emp.pk},
                format="json",
            ).status_code
            == 200
        )

        r1 = ResumenAsistenciaDiario.objects.get(id_empleado=emp, fecha=d1)
        assert r1.es_ausencia is False
        assert r1.minutos_tardanza == 20
        assert r1.horas_trabajadas_netas == Decimal("11.00")
        assert r1.horas_ordinarias == Decimal("8.00")
        assert r1.horas_extras_normal == Decimal("2.67")  # 16:20..19:00 = 2h40m
        assert r1.horas_extras_nocturnas == Decimal("0.33")  # 19:00..19:20 = 20m

        r2 = ResumenAsistenciaDiario.objects.get(id_empleado=emp, fecha=d2)
        assert r2.es_ausencia is True
        assert r2.ausencia_justificada is True
        assert r2.tipo_dia == "LICENCIA"

        r3 = ResumenAsistenciaDiario.objects.get(id_empleado=emp, fecha=d3)
        assert r3.es_ausencia is True
        assert r3.ausencia_justificada is False

        r4 = ResumenAsistenciaDiario.objects.get(id_empleado=emp, fecha=d4)
        assert r4.tipo_dia == "FERIADO"
        assert r4.horas_extras_feriado == Decimal("4.00")

        r5 = ResumenAsistenciaDiario.objects.get(id_empleado=emp, fecha=d5)
        assert r5.tipo_dia == "FERIADO"
        assert r5.es_ausencia is False

        rep = client_a.get(
            "/api/control-asistencia/resumenes-asistencia-diario/reporte_mensual/",
            {"empleado_id": emp.pk, "año": "2026", "mes": "6"},
        )
        assert rep.status_code == 200
        assert rep.data["ausencias"] == 2
        assert rep.data["ausencias_injustificadas"] == 1
        assert rep.data["tardanzas"] == 1


# ---------------------------------------------------------------------------
# 3. Salario Normal vs Integral, Corrida Dual, CuotaPrestamo, Contabilidad VES<->USD, TXT y Pago
# ---------------------------------------------------------------------------


class TestNominaDualContabilidadYPago:
    def _setup_empresa_completa(self, empresa_a, moneda_usd):
        from apps.contabilidad.models import MapeoContable, PeriodoContable, PlanCuentas
        from apps.finanzas.models import CuentaBancariaEmpresa
        from tests.factories import MonedaFactory

        moneda_ves = MonedaFactory(codigo_iso="VES", nombre="Bolívar", simbolo="Bs")
        empresa_a.id_moneda_base = moneda_usd
        empresa_a.id_moneda_pais = moneda_ves
        empresa_a.contabilidad_activa = True
        empresa_a.pais_codigo_iso = "VE"
        empresa_a.save(update_fields=["id_moneda_base", "id_moneda_pais", "contabilidad_activa", "pais_codigo_iso"])

        hoy = timezone.localdate()
        PeriodoContable.objects.get_or_create(
            id_empresa=empresa_a, anio=hoy.year, mes=hoy.month, defaults={"estado": "ABIERTO"}
        )

        cta_bco = PlanCuentas.objects.create(
            id_empresa=empresa_a,
            codigo_cuenta="1.1.02",
            nombre_cuenta="Bancos",
            tipo_cuenta="ACTIVO",
            naturaleza="DEUDORA",
            nivel=3,
        )
        cta_cxc_emp = PlanCuentas.objects.create(
            id_empresa=empresa_a,
            codigo_cuenta="1.1.09",
            nombre_cuenta="Préstamos Empleados",
            tipo_cuenta="ACTIVO",
            naturaleza="DEUDORA",
            nivel=3,
        )
        cta_nom_pagar = PlanCuentas.objects.create(
            id_empresa=empresa_a,
            codigo_cuenta="2.1.04",
            nombre_cuenta="Nóminas por Pagar",
            tipo_cuenta="PASIVO",
            naturaleza="ACREEDORA",
            nivel=3,
        )
        cta_paraf = PlanCuentas.objects.create(
            id_empresa=empresa_a,
            codigo_cuenta="2.1.05",
            nombre_cuenta="Parafiscales por Pagar",
            tipo_cuenta="PASIVO",
            naturaleza="ACREEDORA",
            nivel=3,
        )
        cta_prov = PlanCuentas.objects.create(
            id_empresa=empresa_a,
            codigo_cuenta="2.1.07",
            nombre_cuenta="Provisión Prestaciones",
            tipo_cuenta="PASIVO",
            naturaleza="ACREEDORA",
            nivel=3,
        )
        cta_gasto = PlanCuentas.objects.create(
            id_empresa=empresa_a,
            codigo_cuenta="6.1.03",
            nombre_cuenta="Sueldos y Salarios",
            tipo_cuenta="GASTO",
            naturaleza="DEUDORA",
            nivel=3,
        )
        cta_gasto_ger = PlanCuentas.objects.create(
            id_empresa=empresa_a,
            codigo_cuenta="6.1.04",
            nombre_cuenta="Paquete Gerencial",
            tipo_cuenta="GASTO",
            naturaleza="DEUDORA",
            nivel=3,
        )

        MapeoContable.objects.create(
            id_empresa=empresa_a, tipo_asiento="NOMINA", cuenta_debe=cta_gasto, cuenta_haber=cta_nom_pagar
        )
        MapeoContable.objects.create(
            id_empresa=empresa_a,
            tipo_asiento="NOMINA_GERENCIAL",
            cuenta_debe=cta_gasto_ger,
            cuenta_haber=cta_nom_pagar,
        )
        MapeoContable.objects.create(
            id_empresa=empresa_a, tipo_asiento="PROVISION_NOMINA", cuenta_debe=cta_gasto, cuenta_haber=cta_prov
        )
        MapeoContable.objects.create(
            id_empresa=empresa_a, tipo_asiento="PAGO_PARAFISCAL", cuenta_debe=cta_paraf, cuenta_haber=cta_bco
        )
        MapeoContable.objects.create(
            id_empresa=empresa_a, tipo_asiento="PAGO_CXP", cuenta_debe=cta_nom_pagar, cuenta_haber=cta_bco
        )

        cuenta_banco = CuentaBancariaEmpresa.objects.create(
            id_empresa=empresa_a,
            nombre_banco="Banesco",
            numero_cuenta="01340000112233445566",
            tipo_cuenta="CORRIENTE",
            id_moneda=moneda_ves,
            saldo_actual=Decimal("100000.00"),
            activo=True,
        )
        return moneda_ves, cuenta_banco, cta_bco, cta_nom_pagar, cta_paraf, cta_cxc_emp

    def test_flujo_completo_dual_cuotas_anulacion_aprobacion_txt_y_pago(self, client_a, empresa_a, moneda_usd):
        from apps.contabilidad.models import AsientoContable, DetalleAsiento
        from apps.control_asistencia.models import ResumenAsistenciaDiario
        from apps.finanzas.models import MovimientoCajaBanco
        from apps.nomina.calculo_lottt import calcular_salario_normal_e_integral
        from apps.nomina.models import (
            CuotaPrestamoNomina,
            FichaSalarialDual,
            PeriodoNomina,
            PrestamoEmpleado,
            ProcesoNomina,
        )
        from apps.rrhh.models import Empleado

        moneda_ves, cuenta_banco, cta_bco, cta_nom_pagar, cta_paraf, _cta_cxc = self._setup_empresa_completa(
            empresa_a, moneda_usd
        )

        # Salario Normal vs Integral (30d utilidades + 15d bono vacacional base)
        desg = calcular_salario_normal_e_integral(Decimal("3600.00"), antiguedad_anios=2)
        assert desg.salario_normal_diario == Decimal("120.0000")
        assert desg.salario_integral_diario > desg.salario_normal_diario

        # Empleado SIN cuenta bancaria -> rechazo limpio en TXT sin inventar 000000...
        emp_sin_cta = Empleado.objects.create(
            empresa=empresa_a,
            nombre="Pedro",
            apellido="Perez",
            cedula="V-21111222",
            fecha_ingreso=date(2024, 1, 1),
            salario_mensual=Decimal("4500.0000"),
        )
        FichaSalarialDual.objects.create(
            id_empresa=empresa_a,
            id_empleado=emp_sin_cta,
            salario_base_formal_ves=Decimal("4500.0000"),
            paquete_objetivo_mensual=Decimal("200.0000"),
            moneda_paquete=moneda_usd,
        )

        hoy = timezone.localdate()
        per = PeriodoNomina.objects.create(
            id_empresa=empresa_a,
            nombre_periodo="1ra Q Dic",
            fecha_inicio=date(hoy.year, hoy.month, 1),
            fecha_fin=date(hoy.year, hoy.month, 15),
            fecha_pago=date(hoy.year, hoy.month, 15),
            tipo_periodo="QUINCENAL",
            estado="ABIERTO",
        )
        # Novedades reales: 2h feriado + 60m tardanza + 1 ausencia justificada (no descuenta días)
        ResumenAsistenciaDiario.objects.create(
            id_empleado=emp_sin_cta,
            fecha=date(hoy.year, hoy.month, 2),
            horas_extras_feriado=Decimal("2.00"),
            minutos_tardanza=60,
        )
        ResumenAsistenciaDiario.objects.create(
            id_empleado=emp_sin_cta,
            fecha=date(hoy.year, hoy.month, 3),
            es_ausencia=True,
            ausencia_justificada=True,
            tipo_dia="LICENCIA",
        )

        # Préstamo regular (2 cuotas) + Anticipo Art. 144 (no se descuenta en corrida ordinaria)
        pres = PrestamoEmpleado.objects.create(
            id_empresa=empresa_a,
            id_empleado=emp_sin_cta,
            tipo_credito="PRESTAMO",
            ambito_descuento="FISCAL",
            moneda=moneda_ves,
            monto_principal=Decimal("200.0000"),
            cuotas_totales=2,
            monto_cuota=Decimal("100.0000"),
            saldo_pendiente=Decimal("200.0000"),
            fecha_otorgamiento=per.fecha_inicio,
        )
        ant_144 = PrestamoEmpleado.objects.create(
            id_empresa=empresa_a,
            id_empleado=emp_sin_cta,
            tipo_credito="ANTICIPO_PRESTACIONES",
            ambito_descuento="FISCAL",
            moneda=moneda_ves,
            monto_principal=Decimal("500.0000"),
            cuotas_totales=1,
            monto_cuota=Decimal("500.0000"),
            saldo_pendiente=Decimal("500.0000"),
            fecha_otorgamiento=per.fecha_inicio,
        )

        # 1) Corrida dual y anulación limpia antes de aprobar
        r1 = client_a.post(
            "/api/nomina/procesos-nomina/procesar-dual/",
            {"id_empresa": str(empresa_a.pk), "id_periodo_nomina": str(per.pk), "tasa_bcv": "45.00000000"},
            format="json",
        )
        assert r1.status_code == 201, r1.data
        proc_f_id = r1.data["proceso_fiscal"]["id_proceso_nomina"]

        pres.refresh_from_db()
        ant_144.refresh_from_db()
        assert pres.saldo_pendiente == Decimal("100.0000")
        assert pres.cuotas_pagadas == 1
        assert ant_144.saldo_pendiente == Decimal("500.0000")  # Art. 144 intacto
        assert CuotaPrestamoNomina.objects.filter(id_proceso_nomina_id=proc_f_id, estado="DESCONTADA").count() == 1

        # Verificar ausencia de cuenta en TXT -> 400 claro (sin 00000000000000000000)
        r_txt_err = client_a.get(f"/api/nomina/procesos-nomina/{proc_f_id}/exportar-banco/?banco=BANESCO_TXT")
        assert r_txt_err.status_code == 400
        assert "cuenta bancaria" in r_txt_err.json()["error"].lower()

        # Anular corrida fiscal -> revierte cuota y saldo del préstamo
        r_anu = client_a.post(f"/api/nomina/procesos-nomina/{proc_f_id}/anular/", {}, format="json")
        assert r_anu.status_code == 200, r_anu.data
        pres.refresh_from_db()
        assert pres.saldo_pendiente == Decimal("200.0000")
        assert pres.cuotas_pagadas == 0
        assert CuotaPrestamoNomina.objects.filter(id_proceso_nomina_id=proc_f_id, estado="ANULADA").count() == 1

        # 2) Asignar cuenta bancaria real al empleado, correr de nuevo, aprobar (asiento compuesto VES<->USD) y pagar
        r_upd_emp = client_a.patch(
            f"/api/rrhh/empleados/{emp_sin_cta.pk}/",
            {"numero_cuenta": "0134-0011-22-3344556677", "banco": "BANESCO"},
            format="json",
        )
        assert r_upd_emp.status_code == 200

        r2 = client_a.post(
            "/api/nomina/procesos-nomina/procesar-dual/",
            {"id_empresa": str(empresa_a.pk), "id_periodo_nomina": str(per.pk), "tasa_bcv": "45.00000000"},
            format="json",
        )
        assert r2.status_code == 201, r2.data
        proc_f2_id = r2.data["proceso_fiscal"]["id_proceso_nomina"]

        # TXT real con cuenta de Empleado.numero_cuenta
        r_txt_ok = client_a.get(f"/api/nomina/procesos-nomina/{proc_f2_id}/exportar-banco/?banco=BANESCO_TXT")
        assert r_txt_ok.status_code == 200
        assert "01340011223344556677" in r_txt_ok.content.decode("utf-8")

        # Aprobar -> Asiento compuesto APROBADO con VES <-> USD exacto
        r_apr = client_a.post(f"/api/nomina/procesos-nomina/{proc_f2_id}/aprobar/", {}, format="json")
        assert r_apr.status_code == 200, r_apr.data
        assert r_apr.data["estado"] == "APROBADO"
        asiento = AsientoContable.objects.get(pk=r_apr.data["asiento_contable"])
        assert asiento.estado_asiento == "APROBADO"
        dets = list(DetalleAsiento.objects.filter(id_asiento=asiento))
        assert len(dets) >= 4
        assert sum(d.debe for d in dets) == sum(d.haber for d in dets)
        assert sum(d.debe_pais or 0 for d in dets) == sum(d.haber_pais or 0 for d in dets)
        # Verificar que NO mezcló VES como USD (debe_pais ≈ 45 * debe_base)
        tot_base = sum(d.debe_base or 0 for d in dets)
        tot_pais = sum(d.debe_pais or 0 for d in dets)
        assert abs(tot_pais - tot_base * Decimal("45")) <= Decimal("1.00")

        # Pagar -> 2.1.04 -> Banco + MovimientoCajaBanco + bloqueo de doble pago
        saldo_antes = cuenta_banco.saldo_actual
        r_pag = client_a.post(
            f"/api/nomina/procesos-nomina/{proc_f2_id}/pagar/",
            {"id_cuenta_bancaria": str(cuenta_banco.pk), "referencia": "LOTE-NOM-01"},
            format="json",
        )
        assert r_pag.status_code == 200, r_pag.data
        assert r_pag.data["estado"] == "PAGADO"
        cuenta_banco.refresh_from_db()
        proc_f2 = ProcesoNomina.objects.get(pk=proc_f2_id)
        assert cuenta_banco.saldo_actual == saldo_antes - proc_f2.total_neto.quantize(Decimal("0.01"))
        assert MovimientoCajaBanco.objects.filter(pk=r_pag.data["movimiento_id"], tipo_movimiento="EGRESO").exists()

        # Segundo intento de pago -> 400 (bloqueo doble pago)
        r_doble = client_a.post(
            f"/api/nomina/procesos-nomina/{proc_f2_id}/pagar/",
            {"id_cuenta_bancaria": str(cuenta_banco.pk)},
            format="json",
        )
        assert r_doble.status_code == 400


# ---------------------------------------------------------------------------
# 4. Vacaciones Individuales y Liquidación LOTTT (Aniversario real, Art. 142/144/190/196)
# ---------------------------------------------------------------------------


class TestVacacionesYLiquidacionIndividual:
    def test_vacaciones_individuales_y_liquidacion_aniversario_real(self, client_a, empresa_a, moneda_usd):
        from apps.contabilidad.models import (
            AsientoContable,
            MapeoContable,
            PeriodoContable,
            PlanCuentas,
        )
        from apps.finanzas.models import CuentaBancariaEmpresa
        from apps.nomina.models import LiquidacionEmpleado, PrestamoEmpleado, VacacionIndividual
        from apps.nomina.services_dual import simular_liquidacion_lottt
        from apps.rrhh.models import Empleado
        from tests.factories import MonedaFactory

        moneda_ves = MonedaFactory(codigo_iso="VES", nombre="Bolívar", simbolo="Bs")
        empresa_a.id_moneda_base = moneda_usd
        empresa_a.id_moneda_pais = moneda_ves
        empresa_a.contabilidad_activa = True
        empresa_a.pais_codigo_iso = "VE"
        empresa_a.save(update_fields=["id_moneda_base", "id_moneda_pais", "contabilidad_activa", "pais_codigo_iso"])

        hoy = timezone.localdate()
        PeriodoContable.objects.get_or_create(
            id_empresa=empresa_a, anio=hoy.year, mes=hoy.month, defaults={"estado": "ABIERTO"}
        )
        cta_g = PlanCuentas.objects.create(
            id_empresa=empresa_a,
            codigo_cuenta="6.1.03",
            nombre_cuenta="Gasto Nómina",
            tipo_cuenta="GASTO",
            naturaleza="DEUDORA",
            nivel=3,
        )
        cta_p = PlanCuentas.objects.create(
            id_empresa=empresa_a,
            codigo_cuenta="2.1.04",
            nombre_cuenta="Nómina por Pagar",
            tipo_cuenta="PASIVO",
            naturaleza="ACREEDORA",
            nivel=3,
        )
        cta_prov = PlanCuentas.objects.create(
            id_empresa=empresa_a,
            codigo_cuenta="2.1.07",
            nombre_cuenta="Provisión Prestaciones",
            tipo_cuenta="PASIVO",
            naturaleza="ACREEDORA",
            nivel=3,
        )
        cta_b = PlanCuentas.objects.create(
            id_empresa=empresa_a,
            codigo_cuenta="1.1.02",
            nombre_cuenta="Banco",
            tipo_cuenta="ACTIVO",
            naturaleza="DEUDORA",
            nivel=3,
        )
        MapeoContable.objects.create(
            id_empresa=empresa_a, tipo_asiento="NOMINA", cuenta_debe=cta_g, cuenta_haber=cta_p
        )
        MapeoContable.objects.create(
            id_empresa=empresa_a, tipo_asiento="PROVISION_NOMINA", cuenta_debe=cta_g, cuenta_haber=cta_prov
        )
        MapeoContable.objects.create(
            id_empresa=empresa_a, tipo_asiento="PAGO_CXP", cuenta_debe=cta_p, cuenta_haber=cta_b
        )

        from apps.finanzas.models import TasaCambio

        TasaCambio.objects.create(
            id_empresa=empresa_a,
            id_moneda_origen=moneda_usd,
            id_moneda_destino=moneda_ves,
            tipo_tasa="OFICIAL_BCV",
            valor_tasa=Decimal("40.00000000"),
            fecha_tasa=hoy,
        )
        cuenta_bco = CuentaBancariaEmpresa.objects.create(
            id_empresa=empresa_a,
            nombre_banco="Mercantil",
            numero_cuenta="01050000112233445566",
            tipo_cuenta="CORRIENTE",
            id_moneda=moneda_ves,
            saldo_actual=Decimal("50000.00"),
        )

        emp = Empleado.objects.create(
            empresa=empresa_a,
            nombre="Sofia",
            apellido="Mendez",
            cedula="V-19444555",
            fecha_ingreso=date(2023, 3, 1),
            salario_mensual=Decimal("3000.0000"),
            dias_vacaciones_acumulados=Decimal("30.00"),
        )

        # 1) Fracción por aniversario real: egreso 15 días después del aniversario (2026-03-16) NO debe ser 0
        sim_aniv = simular_liquidacion_lottt(
            empleado=emp,
            salario_mensual_integral=Decimal("3375.00"),
            salario_normal_mensual=Decimal("3000.00"),
            fecha_egreso=date(2026, 3, 16),
            empresa=empresa_a,
        )
        assert sim_aniv["ultimo_aniversario"] == "2026-03-01"
        assert sim_aniv["dias_desde_aniversario"] == 15
        assert Decimal(sim_aniv["vacaciones_fraccionadas"]) > Decimal("0.00")

        # 2) Vacación individual: crear -> aprobar (actualiza ledger) -> pagar (actualiza banco)
        r_vac = client_a.post(
            "/api/nomina/vacaciones-individuales/",
            {
                "id_empresa": str(empresa_a.pk),
                "id_empleado": emp.pk,
                "fecha_inicio": hoy.isoformat(),
                "fecha_fin": (hoy + datetime.timedelta(days=5)).isoformat(),
                "dias_disfrute": "5.00",
            },
            format="json",
        )
        assert r_vac.status_code == 201, r_vac.data
        vac_id = r_vac.data["id_vacacion"]
        r_vac_apr = client_a.post(f"/api/nomina/vacaciones-individuales/{vac_id}/aprobar/", {}, format="json")
        assert r_vac_apr.status_code == 200, r_vac_apr.data
        emp.refresh_from_db()
        assert emp.dias_vacaciones_disfrutados == Decimal("5.00")
        assert emp.dias_vacaciones_disponibles == Decimal("25.00")

        r_vac_pag = client_a.post(
            f"/api/nomina/vacaciones-individuales/{vac_id}/pagar/",
            {"id_cuenta_bancaria": str(cuenta_bco.pk)},
            format="json",
        )
        assert r_vac_pag.status_code == 200, r_vac_pag.data
        assert r_vac_pag.data["estado"] == "PAGADA"
        assert VacacionIndividual.objects.get(pk=vac_id).id_asiento_contable is not None

        # 3) Liquidación individual: descuenta anticipo Art. 144 + préstamo, egresa empleado y paga
        ant_144 = PrestamoEmpleado.objects.create(
            id_empresa=empresa_a,
            id_empleado=emp,
            tipo_credito="ANTICIPO_PRESTACIONES",
            ambito_descuento="FISCAL",
            moneda=moneda_ves,
            monto_principal=Decimal("400.0000"),
            cuotas_totales=1,
            monto_cuota=Decimal("400.0000"),
            saldo_pendiente=Decimal("400.0000"),
            fecha_otorgamiento=hoy,
        )
        r_liq = client_a.post(
            "/api/nomina/liquidaciones-empleados/",
            {
                "id_empresa": str(empresa_a.pk),
                "id_empleado": emp.pk,
                "fecha_egreso": hoy.isoformat(),
                "motivo_egreso": "DESPIDO_INJUSTIFICADO",
            },
            format="json",
        )
        assert r_liq.status_code == 201, r_liq.data
        assert Decimal(r_liq.data["deduccion_anticipos_art144"]) == Decimal("400.0000")
        liq_id = r_liq.data["id_liquidacion"]

        r_liq_apr = client_a.post(f"/api/nomina/liquidaciones-empleados/{liq_id}/aprobar/", {}, format="json")
        assert r_liq_apr.status_code == 200, r_liq_apr.data
        emp.refresh_from_db()
        ant_144.refresh_from_db()
        assert emp.estado_laboral == "EGRESADO"
        assert emp.activo is False
        assert emp.fecha_egreso == hoy
        assert ant_144.estado == "PAGADO"
        assert ant_144.saldo_pendiente == Decimal("0.0000")
        assert AsientoContable.objects.get(pk=r_liq_apr.data["asiento_contable"]).estado_asiento == "APROBADO"

        r_liq_pag = client_a.post(
            f"/api/nomina/liquidaciones-empleados/{liq_id}/pagar/",
            {"id_cuenta_bancaria": str(cuenta_bco.pk)},
            format="json",
        )
        assert r_liq_pag.status_code == 200, r_liq_pag.data
        assert LiquidacionEmpleado.objects.get(pk=liq_id).estado == "PAGADA"


# ---------------------------------------------------------------------------
# 5. Aislamiento Cross-Tenant HTTP y RLS PostgreSQL en todas las tablas Ola 2E
# ---------------------------------------------------------------------------


class TestAislamientoYRlsOla2E:
    def test_cross_tenant_http_y_rls_postgres(self, rls_test_role, client_b, empresa_a, empresa_b, moneda_usd):
        from apps.control_asistencia.models import FeriadoLaboral
        from apps.nomina.models import (
            CuotaPrestamoNomina,
            LiquidacionEmpleado,
            PeriodoNomina,
            PrestamoEmpleado,
            ProcesoNomina,
            VacacionIndividual,
        )
        from apps.rrhh.models import Empleado

        emp_a = Empleado.objects.create(
            empresa=empresa_a,
            nombre="Hugo",
            apellido="Cruz",
            cedula="V-12345000",
            fecha_ingreso=date(2023, 1, 1),
            salario_mensual=Decimal("2000.00"),
        )
        fer_a = FeriadoLaboral.objects.create(id_empresa=empresa_a, fecha=date(2026, 9, 15), nombre="Feriado A")
        pres_a = PrestamoEmpleado.objects.create(
            id_empresa=empresa_a,
            id_empleado=emp_a,
            monto_principal=Decimal("100.00"),
            cuotas_totales=1,
            monto_cuota=Decimal("100.00"),
            saldo_pendiente=Decimal("0.00"),
            fecha_otorgamiento=date(2026, 9, 1),
            estado="PAGADO",
        )
        per_a = PeriodoNomina.objects.create(
            id_empresa=empresa_a,
            nombre_periodo="Sep A",
            fecha_inicio=date(2026, 9, 1),
            fecha_fin=date(2026, 9, 15),
            fecha_pago=date(2026, 9, 15),
            tipo_periodo="QUINCENAL",
        )
        proc_a = ProcesoNomina.objects.create(
            id_empresa=empresa_a,
            id_periodo_nomina=per_a,
            numero_proceso="PROC-TENANT-A",
            fecha_proceso=timezone.now(),
            estado="APROBADO",
        )
        cuota_a = CuotaPrestamoNomina.objects.create(
            id_empresa=empresa_a,
            id_prestamo=pres_a,
            id_proceso_nomina=proc_a,
            numero_cuota=1,
            ambito="GERENCIAL",
            moneda=moneda_usd,
            monto_cuota=Decimal("100.00"),
            fecha_descuento=date(2026, 9, 15),
        )
        vac_a = VacacionIndividual.objects.create(
            id_empresa=empresa_a,
            id_empleado=emp_a,
            periodo_correspondiente_anio=2026,
            fecha_inicio=date(2026, 10, 1),
            fecha_fin=date(2026, 10, 5),
            dias_disfrute=Decimal("5.00"),
            dias_bono_vacacional=Decimal("15.00"),
            salario_normal_mensual=Decimal("2000.00"),
            salario_normal_diario=Decimal("66.6667"),
            monto_vacaciones=Decimal("333.33"),
            monto_bono_vacacional=Decimal("1000.00"),
            monto_total=Decimal("1333.33"),
        )
        liq_a = LiquidacionEmpleado.objects.create(
            id_empresa=empresa_a,
            id_empleado=emp_a,
            fecha_ingreso=emp_a.fecha_ingreso,
            fecha_egreso=date(2026, 10, 15),
            salario_normal_mensual=Decimal("2000.00"),
            salario_integral_mensual=Decimal("2250.00"),
            salario_diario_normal=Decimal("66.6667"),
            salario_diario_integral=Decimal("75.0000"),
            total_bruto=Decimal("3000.00"),
            total_deducciones=Decimal("0.00"),
            neto_pagar=Decimal("3000.00"),
        )

        # HTTP cross-tenant isolation: client_b recibe list=0 y detail/action=404
        for url in (
            "/api/control-asistencia/feriados/",
            "/api/nomina/cuotas-prestamos-nomina/",
            "/api/nomina/vacaciones-individuales/",
            "/api/nomina/liquidaciones-empleados/",
        ):
            r_list = client_b.get(url)
            assert r_list.status_code == 200
            assert r_list.data["count"] == 0

        for detail_url in (
            f"/api/control-asistencia/feriados/{fer_a.pk}/",
            f"/api/nomina/cuotas-prestamos-nomina/{cuota_a.pk}/",
            f"/api/nomina/vacaciones-individuales/{vac_a.pk}/",
            f"/api/nomina/vacaciones-individuales/{vac_a.pk}/aprobar/",
            f"/api/nomina/vacaciones-individuales/{vac_a.pk}/pagar/",
            f"/api/nomina/vacaciones-individuales/{vac_a.pk}/anular/",
            f"/api/nomina/liquidaciones-empleados/{liq_a.pk}/",
            f"/api/nomina/liquidaciones-empleados/{liq_a.pk}/aprobar/",
            f"/api/nomina/liquidaciones-empleados/{liq_a.pk}/pagar/",
            f"/api/nomina/liquidaciones-empleados/{liq_a.pk}/anular/",
            f"/api/nomina/procesos-nomina/{proc_a.pk}/aprobar/",
            f"/api/nomina/procesos-nomina/{proc_a.pk}/pagar/",
            f"/api/nomina/procesos-nomina/{proc_a.pk}/ejecutar-pago/",
            f"/api/nomina/procesos-nomina/{proc_a.pk}/anular/",
        ):
            method = (
                client_b.post
                if detail_url.endswith(("aprobar/", "pagar/", "ejecutar-pago/", "anular/"))
                else client_b.get
            )
            assert method(detail_url).status_code == 404

        assert (
            client_b.post(
                "/api/control-asistencia/resumenes-asistencia-diario/generar_resumen_diario/",
                {"empleado_id": emp_a.pk},
                format="json",
            ).status_code
            == 404
        )
        assert (
            client_b.post(
                "/api/nomina/simulador-liquidacion/",
                {
                    "id_empresa": str(empresa_a.pk),
                    "id_empleado": emp_a.pk,
                    "salario_mensual_integral": "1000.00",
                    "fecha_egreso": "2026-10-15",
                },
                format="json",
            ).status_code
            == 400
        )
        assert (
            client_b.post(
                "/api/nomina/simulador-liquidacion/",
                {
                    "id_empleado": emp_a.pk,
                    "salario_mensual_integral": "1000.00",
                    "fecha_egreso": "2026-10-15",
                },
                format="json",
            ).status_code
            == 400
        )

        # PostgreSQL RLS directo
        if rls_test_role is not None:
            with transaction.atomic(), connection.cursor() as cur:
                cur.execute(f'SET LOCAL ROLE "{rls_test_role}"')
                cur.execute(f"SELECT set_config('{rls.GUC_BYPASS}', 'off', true)")
                cur.execute(f"SELECT set_config('{rls.GUC_EMPRESAS}', %s, true)", [str(empresa_b.pk)])
                assert FeriadoLaboral.objects.count() == 0
                assert CuotaPrestamoNomina.objects.count() == 0
                assert VacacionIndividual.objects.count() == 0
                assert LiquidacionEmpleado.objects.count() == 0


class TestCoberturaCompletaOla2E:
    """Cubre flujos complementarios, anulaciones, fórmulas AST en nómina y validaciones de error."""

    def test_empleado_validaciones_y_modelo_strs(self, client_a, empresa_a, empresa_b, moneda_usd):
        from django.core.exceptions import ValidationError as DjangoValidationError

        from apps.control_asistencia.models import FeriadoLaboral
        from apps.rrhh.models import Empleado

        # Validaciones vía serializer HTTP
        r_bad_cta = client_a.post(
            "/api/rrhh/empleados/",
            {
                "empresa": str(empresa_a.pk),
                "nombre": "Val",
                "apellido": "Cta",
                "cedula": "V-99111222",
                "fecha_ingreso": "2024-01-01",
                "numero_cuenta": "0000000000",
            },
            format="json",
        )
        assert r_bad_cta.status_code == 400

        r_bad_egr = client_a.post(
            "/api/rrhh/empleados/",
            {
                "empresa": str(empresa_a.pk),
                "nombre": "Val",
                "apellido": "Egr",
                "cedula": "V-99111223",
                "fecha_ingreso": "2024-05-01",
                "fecha_egreso": "2024-01-01",
            },
            format="json",
        )
        assert r_bad_egr.status_code == 400

        # Validación directa en Empleado.clean()
        emp_bad = Empleado(
            empresa=empresa_a,
            nombre="Test",
            apellido="Clean",
            cedula="V-99111224",
            fecha_ingreso=date(2024, 5, 1),
            fecha_egreso=date(2024, 1, 1),
        )
        with pytest.raises(DjangoValidationError):
            emp_bad.clean()

        emp_bad2 = Empleado(
            empresa=empresa_a,
            nombre="Test2",
            apellido="Clean2",
            cedula="V-99111225",
            fecha_ingreso=date(2024, 1, 1),
            numero_cuenta="123",
        )
        with pytest.raises(DjangoValidationError):
            emp_bad2.clean()

        emp_ok = Empleado.objects.create(
            empresa=empresa_a,
            nombre="Ok",
            apellido="Emp",
            cedula="V-99111226",
            fecha_ingreso=date(2024, 1, 1),
            dias_vacaciones_acumulados=Decimal("15.00"),
            dias_vacaciones_disfrutados=Decimal("5.00"),
        )
        assert emp_ok.dias_vacaciones_disponibles == Decimal("10.00")
        assert "V-99111226" in str(emp_ok)
        assert (
            client_a.patch(f"/api/rrhh/empleados/{emp_ok.pk}/", {"numero_cuenta": ""}, format="json").status_code
            == 200
        )

        fer = FeriadoLaboral.objects.create(id_empresa=empresa_a, fecha=date(2026, 12, 24), nombre="Nochebuena")
        assert "Nochebuena" in str(fer)
        assert client_a.get("/api/control-asistencia/feriados/?anio=2026").status_code == 200
        assert (
            client_a.get(
                "/api/control-asistencia/resumenes-asistencia-diario/reporte_mensual/",
                {"empleado_id": emp_ok.pk, "año": "abc", "mes": "6"},
            ).status_code
            == 400
        )
        assert (
            client_a.get(
                "/api/control-asistencia/resumenes-asistencia-diario/reporte_mensual/",
                {"empleado_id": emp_ok.pk, "año": "2026", "mes": "13"},
            ).status_code
            == 400
        )
        assert (
            client_a.post(
                "/api/control-asistencia/resumenes-asistencia-diario/generar_resumen_diario/",
                {"fecha": "no-fecha"},
                format="json",
            ).status_code
            == 400
        )

        # Validaciones clean() en modelos Ola 2E y serializer AsignacionHorario
        from apps.control_asistencia.models import HorarioTrabajo
        from apps.control_asistencia.serializers import AsignacionHorarioSerializer
        from apps.nomina.models import CuotaPrestamoNomina, LiquidacionEmpleado, PrestamoEmpleado, VacacionIndividual

        hor_otro = HorarioTrabajo.objects.create(
            id_empresa=empresa_b,
            nombre_horario="Otro",
            total_horas_semanales=Decimal("40.00"),
            hora_entrada_default=datetime.time(8, 0),
            hora_salida_default=datetime.time(17, 0),
        )
        assert str(hor_otro)
        ser_asig = AsignacionHorarioSerializer(
            data={"id_empleado": emp_ok.pk, "id_horario": str(hor_otro.pk), "fecha_inicio": "2026-01-01"}
        )
        assert not ser_asig.is_valid()

        pres_otro = PrestamoEmpleado(
            id_empresa=empresa_b,
            id_empleado=emp_ok,
            monto_principal=Decimal("100"),
            monto_cuota=Decimal("50"),
            saldo_pendiente=Decimal("100"),
            fecha_otorgamiento=date(2026, 1, 1),
        )
        cuota_bad = CuotaPrestamoNomina(
            id_empresa=empresa_a,
            id_prestamo=pres_otro,
            numero_cuota=1,
            monto_cuota=Decimal("50"),
            fecha_descuento=date(2026, 1, 15),
        )
        with pytest.raises(DjangoValidationError):
            cuota_bad.clean()

        vac_bad = VacacionIndividual(
            id_empresa=empresa_b,
            id_empleado=emp_ok,
            periodo_correspondiente_anio=2026,
            fecha_inicio=date(2026, 5, 10),
            fecha_fin=date(2026, 5, 1),
            dias_disfrute=Decimal("5"),
            dias_bono_vacacional=Decimal("15"),
            salario_normal_mensual=Decimal("100"),
            salario_normal_diario=Decimal("3.33"),
            monto_vacaciones=Decimal("16.65"),
            monto_bono_vacacional=Decimal("50"),
            monto_total=Decimal("66.65"),
        )
        with pytest.raises(DjangoValidationError):
            vac_bad.clean()
        vac_bad.id_empresa = empresa_a
        with pytest.raises(DjangoValidationError):
            vac_bad.clean()

        liq_bad = LiquidacionEmpleado(
            id_empresa=empresa_b,
            id_empleado=emp_ok,
            fecha_ingreso=date(2026, 5, 1),
            fecha_egreso=date(2026, 1, 1),
            salario_normal_mensual=Decimal("100"),
            salario_integral_mensual=Decimal("112"),
            salario_diario_normal=Decimal("3.33"),
            salario_diario_integral=Decimal("3.75"),
            total_bruto=Decimal("100"),
            total_deducciones=Decimal("0"),
            neto_pagar=Decimal("100"),
        )
        with pytest.raises(DjangoValidationError):
            liq_bad.clean()
        liq_bad.id_empresa = empresa_a
        with pytest.raises(DjangoValidationError):
            liq_bad.clean()

    def test_ast_formula_en_nomina_ordinaria_y_dual_y_pago_cruzado(self, client_a, empresa_a, moneda_usd):
        from apps.contabilidad.models import MapeoContable, PeriodoContable, PlanCuentas
        from apps.finanzas.models import CuentaBancariaEmpresa, MetodoPago, TasaCambio
        from apps.nomina.models import (
            ConceptoNomina,
            DetalleNomina,
            DispersionPagoNomina,
            FichaSalarialDual,
            PeriodoNomina,
            PrestamoEmpleado,
            ProcesoNomina,
        )
        from apps.nomina.services import (
            NominaProcesoError,
            anular_proceso_nomina,
            aprobar_proceso_nomina,
            ejecutar_pago_proceso_nomina,
            procesar_proceso_nomina,
        )
        from apps.rrhh.models import Empleado
        from tests.factories import MonedaFactory

        moneda_ves = MonedaFactory(codigo_iso="VES", nombre="Bolívar", simbolo="Bs")
        empresa_a.id_moneda_base = moneda_usd
        empresa_a.id_moneda_pais = moneda_ves
        empresa_a.contabilidad_activa = True
        empresa_a.pais_codigo_iso = "VE"
        empresa_a.save(update_fields=["id_moneda_base", "id_moneda_pais", "contabilidad_activa", "pais_codigo_iso"])

        hoy = timezone.localdate()
        PeriodoContable.objects.get_or_create(
            id_empresa=empresa_a, anio=hoy.year, mes=hoy.month, defaults={"estado": "ABIERTO"}
        )
        cta_g = PlanCuentas.objects.create(
            id_empresa=empresa_a,
            codigo_cuenta="6.1.03",
            nombre_cuenta="Gasto",
            tipo_cuenta="GASTO",
            naturaleza="DEUDORA",
            nivel=3,
        )
        cta_p = PlanCuentas.objects.create(
            id_empresa=empresa_a,
            codigo_cuenta="2.1.04",
            nombre_cuenta="Por Pagar",
            tipo_cuenta="PASIVO",
            naturaleza="ACREEDORA",
            nivel=3,
        )
        cta_par = PlanCuentas.objects.create(
            id_empresa=empresa_a,
            codigo_cuenta="2.1.05",
            nombre_cuenta="Paraf",
            tipo_cuenta="PASIVO",
            naturaleza="ACREEDORA",
            nivel=3,
        )
        cta_b = PlanCuentas.objects.create(
            id_empresa=empresa_a,
            codigo_cuenta="1.1.02",
            nombre_cuenta="Banco",
            tipo_cuenta="ACTIVO",
            naturaleza="DEUDORA",
            nivel=3,
        )
        MapeoContable.objects.create(
            id_empresa=empresa_a, tipo_asiento="NOMINA", cuenta_debe=cta_g, cuenta_haber=cta_p
        )
        MapeoContable.objects.create(
            id_empresa=empresa_a, tipo_asiento="PAGO_CXP", cuenta_debe=cta_p, cuenta_haber=cta_b
        )
        TasaCambio.objects.create(
            id_empresa=empresa_a,
            id_moneda_origen=moneda_usd,
            id_moneda_destino=moneda_ves,
            tipo_tasa="OFICIAL_BCV",
            valor_tasa=Decimal("40.00000000"),
            fecha_tasa=hoy,
        )
        MetodoPago.objects.get_or_create(
            nombre_metodo="Transferencia", tipo_metodo="ELECTRONICO", defaults={"activo": True}
        )
        cta_usd = CuentaBancariaEmpresa.objects.create(
            id_empresa=empresa_a,
            nombre_banco="Banesco Panama",
            numero_cuenta="1000222233334444",
            tipo_cuenta="CORRIENTE",
            id_moneda=moneda_usd,
            saldo_actual=Decimal("50000.00"),
        )
        cta_ves = CuentaBancariaEmpresa.objects.create(
            id_empresa=empresa_a,
            nombre_banco="Mercantil",
            numero_cuenta="01059988776655443322",
            tipo_cuenta="CORRIENTE",
            id_moneda=moneda_ves,
            saldo_actual=Decimal("900000.00"),
        )

        emp = Empleado.objects.create(
            empresa=empresa_a,
            nombre="Formula",
            apellido="Tester",
            cedula="V-30111222",
            fecha_ingreso=date(2022, 1, 1),
            salario_mensual=Decimal("4000.00"),
            numero_cuenta="01051122334455667788",
        )
        FichaSalarialDual.objects.create(
            id_empresa=empresa_a,
            id_empleado=emp,
            salario_base_formal_ves=Decimal("4000.0000"),
            paquete_objetivo_mensual=Decimal("300.0000"),
            moneda_paquete=moneda_usd,
            canal_pago_gerencial="EFECTIVO_USD",
        )
        ConceptoNomina.objects.create(
            id_empresa=empresa_a,
            codigo_concepto="BONO_AST",
            nombre_concepto="Bono AST",
            tipo_concepto="DEVENGADO",
            categoria="BONO",
            es_fijo=False,
            formula_calculo="round(salario_diario * 1 + max(horas_extra_diurnas, 0) * 5, 2)",
        )
        ConceptoNomina.objects.create(
            id_empresa=empresa_a,
            codigo_concepto="AHORRO_AST",
            nombre_concepto="Ahorro AST",
            tipo_concepto="DEDUCCION",
            categoria="OTRO_DESCUENTO",
            es_fijo=False,
            formula_calculo="min(total_devengado * 0.01, 50)",
        )

        # 1) Corrida ordinaria con fórmulas AST
        per1 = PeriodoNomina.objects.create(
            id_empresa=empresa_a,
            nombre_periodo="Ord AST",
            fecha_inicio=date(hoy.year, hoy.month, 1),
            fecha_fin=date(hoy.year, hoy.month, 15),
            fecha_pago=date(hoy.year, hoy.month, 15),
            tipo_periodo="QUINCENAL",
        )
        proc_ord = ProcesoNomina.objects.create(
            id_empresa=empresa_a,
            id_periodo_nomina=per1,
            numero_proceso="ORD-AST-01",
            fecha_proceso=timezone.now(),
            ambito="FISCAL",
        )
        procesar_proceso_nomina(proc_ord, datos_empleados={str(emp.pk): {"horas_extra_diurnas": "2"}})
        assert DetalleNomina.objects.filter(
            id_nomina__id_proceso_nomina=proc_ord, id_concepto_nomina__codigo_concepto="BONO_AST"
        ).exists()
        assert DetalleNomina.objects.filter(
            id_nomina__id_proceso_nomina=proc_ord, id_concepto_nomina__codigo_concepto="AHORRO_AST"
        ).exists()

        # Reintentar pagar proceso COMPLETADO -> 400; luego aprobar y validar pagar sin cuenta -> 400; luego pagar por alias ejecutar-pago con cuenta USD
        assert client_a.post(f"/api/nomina/procesos-nomina/{proc_ord.pk}/pagar/", {}, format="json").status_code == 400
        aprobar_proceso_nomina(proc_ord)
        with pytest.raises(NominaProcesoError):
            anular_proceso_nomina(proc_ord)
        assert client_a.post(f"/api/nomina/procesos-nomina/{proc_ord.pk}/pagar/", {}, format="json").status_code == 400
        r_bad_cta = client_a.post(
            f"/api/nomina/procesos-nomina/{proc_ord.pk}/ejecutar-pago/",
            {"id_cuenta_bancaria": "00000000-0000-0000-0000-000000000099"},
            format="json",
        )
        assert r_bad_cta.status_code == 404
        r_pago_alias = client_a.post(
            f"/api/nomina/procesos-nomina/{proc_ord.pk}/ejecutar-pago/",
            {"id_cuenta_bancaria": str(cta_usd.pk), "referencia": "PAGO-CRUZADO-USD"},
            format="json",
        )
        assert r_pago_alias.status_code == 200, r_pago_alias.data
        assert r_pago_alias.data["estado"] == "PAGADO"

        # 2) Corrida dual con fórmulas AST + filtros y acciones en PrestamoEmpleado, CuotaPrestamoNomina, DispersionPagoNomina
        per2 = PeriodoNomina.objects.create(
            id_empresa=empresa_a,
            nombre_periodo="Dual AST",
            fecha_inicio=date(hoy.year, hoy.month, 16),
            fecha_fin=date(hoy.year, hoy.month, 28),
            fecha_pago=date(hoy.year, hoy.month, 28),
            tipo_periodo="QUINCENAL",
        )
        pres = PrestamoEmpleado.objects.create(
            id_empresa=empresa_a,
            id_empleado=emp,
            tipo_credito="PRESTAMO",
            ambito_descuento="FISCAL",
            moneda=moneda_ves,
            monto_principal=Decimal("200.00"),
            cuotas_totales=2,
            monto_cuota=Decimal("100.00"),
            saldo_pendiente=Decimal("200.00"),
            fecha_otorgamiento=hoy,
        )
        r_dual = client_a.post(
            "/api/nomina/procesos-nomina/procesar-dual/",
            {"id_periodo_nomina": str(per2.pk), "tasa_bcv": "40.00000000"},
            format="json",
        )
        assert r_dual.status_code == 201, r_dual.data
        pf_id = r_dual.data["proceso_fiscal"]["id_proceso_nomina"]
        pg_id = r_dual.data["proceso_gerencial"]["id_proceso_nomina"]

        # Arqueo de efectivo + filtros de préstamos y cuotas
        assert client_a.get("/api/nomina/prestamos-empleados/?tipo_credito=PRESTAMO").status_code == 200
        assert (
            client_a.get(
                f"/api/nomina/cuotas-prestamos-nomina/?id_prestamo={pres.pk}&id_proceso_nomina={pf_id}"
            ).status_code
            == 200
        )
        r_arq = client_a.get(f"/api/nomina/dispersiones-nomina/arqueo-efectivo/?id_proceso_nomina={pg_id}")
        assert r_arq.status_code == 200

        # Marcar dispersión pagada -> bloquea anulación del proceso gerencial; luego aprobar + pagar gerencial en VES
        disp = DispersionPagoNomina.objects.filter(id_proceso_nomina_id=pg_id).first()
        assert disp is not None
        assert client_a.post(f"/api/nomina/dispersiones-nomina/{disp.pk}/marcar-pagado/").status_code == 200
        assert client_a.post(f"/api/nomina/dispersiones-nomina/{disp.pk}/marcar-pagado/").status_code == 400
        assert client_a.post(f"/api/nomina/procesos-nomina/{pg_id}/anular/").status_code == 400

        # Anular préstamo desde endpoint
        assert client_a.post(f"/api/nomina/prestamos-empleados/{pres.pk}/anular/").status_code == 200
        assert client_a.post(f"/api/nomina/prestamos-empleados/{pres.pk}/anular/").status_code == 400

        # Aprobar + pagar proceso gerencial (USD -> cuenta VES)
        assert client_a.post(f"/api/nomina/procesos-nomina/{pg_id}/aprobar/").status_code == 200
        r_pag_ger = client_a.post(
            f"/api/nomina/procesos-nomina/{pg_id}/pagar/",
            {"id_cuenta_bancaria": str(cta_ves.pk), "tasa_bcv": "40.00000000"},
            format="json",
        )
        assert r_pag_ger.status_code == 200
        with pytest.raises(NominaProcesoError):
            ejecutar_pago_proceso_nomina(ProcesoNomina.objects.get(pk=pg_id), cuenta_bancaria=cta_ves)

    def test_anulaciones_y_errores_vacaciones_y_liquidacion(self, client_a, empresa_a, moneda_usd):
        from apps.contabilidad.models import MapeoContable, PeriodoContable, PlanCuentas
        from apps.finanzas.models import CuentaBancariaEmpresa, MetodoPago, TasaCambio
        from apps.nomina.models import CuotaPrestamoNomina, LiquidacionEmpleado, PrestamoEmpleado, VacacionIndividual
        from apps.nomina.services_dual import simular_liquidacion_lottt
        from apps.rrhh.models import Empleado
        from tests.factories import MonedaFactory

        moneda_ves = MonedaFactory(codigo_iso="VES", nombre="Bolívar", simbolo="Bs")
        empresa_a.id_moneda_base = moneda_usd
        empresa_a.id_moneda_pais = moneda_ves
        empresa_a.contabilidad_activa = True
        empresa_a.pais_codigo_iso = "VE"
        empresa_a.save(update_fields=["id_moneda_base", "id_moneda_pais", "contabilidad_activa", "pais_codigo_iso"])

        hoy = timezone.localdate()
        PeriodoContable.objects.get_or_create(
            id_empresa=empresa_a, anio=hoy.year, mes=hoy.month, defaults={"estado": "ABIERTO"}
        )
        cta_g = PlanCuentas.objects.create(
            id_empresa=empresa_a,
            codigo_cuenta="6.1.03",
            nombre_cuenta="Gasto",
            tipo_cuenta="GASTO",
            naturaleza="DEUDORA",
            nivel=3,
        )
        cta_p = PlanCuentas.objects.create(
            id_empresa=empresa_a,
            codigo_cuenta="2.1.04",
            nombre_cuenta="Por Pagar",
            tipo_cuenta="PASIVO",
            naturaleza="ACREEDORA",
            nivel=3,
        )
        cta_b = PlanCuentas.objects.create(
            id_empresa=empresa_a,
            codigo_cuenta="1.1.02",
            nombre_cuenta="Banco",
            tipo_cuenta="ACTIVO",
            naturaleza="DEUDORA",
            nivel=3,
        )
        MapeoContable.objects.create(
            id_empresa=empresa_a, tipo_asiento="NOMINA", cuenta_debe=cta_g, cuenta_haber=cta_p
        )
        MapeoContable.objects.create(
            id_empresa=empresa_a, tipo_asiento="PAGO_CXP", cuenta_debe=cta_p, cuenta_haber=cta_b
        )
        TasaCambio.objects.create(
            id_empresa=empresa_a,
            id_moneda_origen=moneda_usd,
            id_moneda_destino=moneda_ves,
            tipo_tasa="OFICIAL_BCV",
            valor_tasa=Decimal("40.00000000"),
            fecha_tasa=hoy,
        )
        MetodoPago.objects.get_or_create(
            nombre_metodo="Transferencia", tipo_metodo="ELECTRONICO", defaults={"activo": True}
        )
        cta_bco = CuentaBancariaEmpresa.objects.create(
            id_empresa=empresa_a,
            nombre_banco="Mercantil",
            numero_cuenta="01050000112233445599",
            tipo_cuenta="CORRIENTE",
            id_moneda=moneda_ves,
            saldo_actual=Decimal("80000.00"),
        )

        # Ingreso en noviembre -> egreso en marzo del año siguiente cubre _ultimo_aniversario cuando aniv > fecha_egreso
        emp = Empleado.objects.create(
            empresa=empresa_a,
            nombre="Anul",
            apellido="Test",
            cedula="V-31555666",
            fecha_ingreso=date(2022, 11, 20),
            salario_mensual=Decimal("3000.00"),
            dias_vacaciones_acumulados=Decimal("20.00"),
        )
        sim = simular_liquidacion_lottt(
            empleado=emp,
            salario_mensual_integral=Decimal("3375.00"),
            fecha_egreso=date(2026, 3, 10),
        )
        assert sim["dias_desde_aniversario"] > 0

        # Vacación: validaciones de error + crear + aprobar + anular (revierte ledger y asiento)
        assert (
            client_a.post(
                "/api/nomina/vacaciones-individuales/",
                {
                    "id_empresa": str(empresa_a.pk),
                    "id_empleado": emp.pk,
                    "fecha_inicio": "2026-04-10",
                    "fecha_fin": "2026-04-01",
                },
                format="json",
            ).status_code
            == 400
        )
        r_vac = client_a.post(
            "/api/nomina/vacaciones-individuales/",
            {
                "id_empresa": str(empresa_a.pk),
                "id_empleado": emp.pk,
                "fecha_inicio": hoy.isoformat(),
                "fecha_fin": (hoy + datetime.timedelta(days=4)).isoformat(),
                "dias_disfrute": "5",
            },
            format="json",
        )
        assert r_vac.status_code == 201
        vac_id = r_vac.data["id_vacacion"]
        assert "V-31555666" in str(VacacionIndividual.objects.get(pk=vac_id))
        assert (
            client_a.post(
                f"/api/nomina/vacaciones-individuales/{vac_id}/pagar/",
                {"id_cuenta_bancaria": str(cta_bco.pk)},
                format="json",
            ).status_code
            == 400
        )
        assert client_a.post(f"/api/nomina/vacaciones-individuales/{vac_id}/aprobar/").status_code == 200
        assert client_a.post(f"/api/nomina/vacaciones-individuales/{vac_id}/aprobar/").status_code == 400
        assert (
            client_a.post(
                f"/api/nomina/vacaciones-individuales/{vac_id}/pagar/",
                {"id_cuenta_bancaria": "00000000-0000-0000-0000-000000000099"},
                format="json",
            ).status_code
            == 404
        )
        r_vac_an = client_a.post(f"/api/nomina/vacaciones-individuales/{vac_id}/anular/")
        assert r_vac_an.status_code == 200
        assert r_vac_an.data["estado"] == "ANULADA"
        emp.refresh_from_db()
        assert emp.dias_vacaciones_disfrutados == Decimal("0.00")
        assert emp.estado_laboral == "ACTIVO"
        assert client_a.post(f"/api/nomina/vacaciones-individuales/{vac_id}/anular/").status_code == 400

        # Liquidación: crear con préstamo activo + aprobar + anular (revierte préstamo, egreso y asiento)
        pres = PrestamoEmpleado.objects.create(
            id_empresa=empresa_a,
            id_empleado=emp,
            tipo_credito="PRESTAMO",
            ambito_descuento="FISCAL",
            moneda=moneda_ves,
            monto_principal=Decimal("400.00"),
            cuotas_totales=4,
            monto_cuota=Decimal("100.00"),
            saldo_pendiente=Decimal("400.00"),
            fecha_otorgamiento=hoy,
        )
        r_liq = client_a.post(
            "/api/nomina/liquidaciones-empleados/",
            {
                "id_empresa": str(empresa_a.pk),
                "id_empleado": emp.pk,
                "fecha_egreso": hoy.isoformat(),
                "motivo_egreso": "RENUNCIA",
            },
            format="json",
        )
        assert r_liq.status_code == 201
        liq_id = r_liq.data["id_liquidacion"]
        assert "V-31555666" in str(LiquidacionEmpleado.objects.get(pk=liq_id))
        assert client_a.post(f"/api/nomina/liquidaciones-empleados/{liq_id}/aprobar/").status_code == 200
        cuota = CuotaPrestamoNomina.objects.get(id_liquidacion_id=liq_id)
        assert "Cuota" in str(cuota)
        assert client_a.post(f"/api/nomina/liquidaciones-empleados/{liq_id}/aprobar/").status_code == 400
        assert (
            client_a.post(
                f"/api/nomina/liquidaciones-empleados/{liq_id}/pagar/",
                {"id_cuenta_bancaria": "00000000-0000-0000-0000-000000000099"},
                format="json",
            ).status_code
            == 404
        )
        r_liq_an = client_a.post(f"/api/nomina/liquidaciones-empleados/{liq_id}/anular/")
        assert r_liq_an.status_code == 200
        assert r_liq_an.data["estado"] == "ANULADA"
        pres.refresh_from_db()
        emp.refresh_from_db()
        assert pres.saldo_pendiente == Decimal("400.0000")
        assert pres.estado == "ACTIVO"
        assert emp.activo is True
        assert emp.fecha_egreso is None
        assert client_a.post(f"/api/nomina/liquidaciones-empleados/{liq_id}/anular/").status_code == 400

        # Consultas filtradas y 404 de empleado inexistente + validaciones adicionales
        assert client_a.get("/api/nomina/vacaciones-individuales/?estado=ANULADA").status_code == 200
        assert client_a.get("/api/nomina/liquidaciones-empleados/?estado=ANULADA").status_code == 200
        assert (
            client_a.post(
                "/api/nomina/vacaciones-individuales/",
                {
                    "id_empresa": str(empresa_a.pk),
                    "id_empleado": 999999,
                    "fecha_inicio": hoy.isoformat(),
                    "fecha_fin": hoy.isoformat(),
                },
                format="json",
            ).status_code
            == 404
        )
        assert (
            client_a.post(
                "/api/nomina/liquidaciones-empleados/",
                {
                    "id_empresa": str(empresa_a.pk),
                    "id_empleado": 999999,
                    "fecha_egreso": hoy.isoformat(),
                },
                format="json",
            ).status_code
            == 404
        )
        assert (
            client_a.post(
                "/api/nomina/vacaciones-individuales/",
                {
                    "id_empresa": str(empresa_a.pk),
                    "id_empleado": emp.pk,
                    "fecha_inicio": "2020-01-01",
                    "fecha_fin": "2020-01-05",
                },
                format="json",
            ).status_code
            == 400
        )
        assert (
            client_a.post(
                "/api/nomina/vacaciones-individuales/",
                {
                    "id_empresa": str(empresa_a.pk),
                    "id_empleado": emp.pk,
                    "fecha_inicio": hoy.isoformat(),
                    "fecha_fin": hoy.isoformat(),
                    "dias_disfrute": "0",
                },
                format="json",
            ).status_code
            == 400
        )
        assert (
            client_a.post(
                "/api/nomina/liquidaciones-empleados/",
                {
                    "id_empresa": str(empresa_a.pk),
                    "id_empleado": emp.pk,
                    "fecha_egreso": "2020-01-01",
                },
                format="json",
            ).status_code
            == 400
        )

        # Pago cruzado (documento VES pagado con cuenta USD) + doble pago bloqueado + error 422 si falta mapeo con contabilidad activa
        cta_usd_bco = CuentaBancariaEmpresa.objects.create(
            id_empresa=empresa_a,
            nombre_banco="Banesco USD",
            numero_cuenta="1000222233339999",
            tipo_cuenta="CORRIENTE",
            id_moneda=moneda_usd,
            saldo_actual=Decimal("50000.00"),
        )
        r_v2 = client_a.post(
            "/api/nomina/vacaciones-individuales/",
            {
                "id_empresa": str(empresa_a.pk),
                "id_empleado": emp.pk,
                "fecha_inicio": hoy.isoformat(),
                "fecha_fin": (hoy + datetime.timedelta(days=2)).isoformat(),
                "dias_disfrute": "3",
            },
            format="json",
        )
        assert r_v2.status_code == 201
        v2_id = r_v2.data["id_vacacion"]
        assert client_a.post(f"/api/nomina/vacaciones-individuales/{v2_id}/aprobar/").status_code == 200
        r_v2_p = client_a.post(
            f"/api/nomina/vacaciones-individuales/{v2_id}/pagar/",
            {"id_cuenta_bancaria": str(cta_usd_bco.pk), "tasa_bcv": "40.00000000"},
            format="json",
        )
        assert r_v2_p.status_code == 200
        assert (
            client_a.post(
                f"/api/nomina/vacaciones-individuales/{v2_id}/pagar/",
                {"id_cuenta_bancaria": str(cta_usd_bco.pk)},
                format="json",
            ).status_code
            == 400
        )

        r_l2 = client_a.post(
            "/api/nomina/liquidaciones-empleados/",
            {
                "id_empresa": str(empresa_a.pk),
                "id_empleado": emp.pk,
                "fecha_egreso": hoy.isoformat(),
                "motivo_egreso": "DESPIDO_INJUSTIFICADO",
                "despido_injustificado": True,
            },
            format="json",
        )
        assert r_l2.status_code == 201
        l2_id = r_l2.data["id_liquidacion"]
        assert client_a.post(f"/api/nomina/liquidaciones-empleados/{l2_id}/aprobar/").status_code == 200
        r_l2_p = client_a.post(
            f"/api/nomina/liquidaciones-empleados/{l2_id}/pagar/",
            {"id_cuenta_bancaria": str(cta_usd_bco.pk), "tasa_bcv": "40.00000000"},
            format="json",
        )
        assert r_l2_p.status_code == 200
        assert (
            client_a.post(
                f"/api/nomina/liquidaciones-empleados/{l2_id}/pagar/",
                {"id_cuenta_bancaria": str(cta_usd_bco.pk)},
                format="json",
            ).status_code
            == 400
        )

        # Sin MapeoContable con contabilidad_activa=True -> 422 AsientoError
        MapeoContable.objects.filter(id_empresa=empresa_a).delete()
        emp2 = Empleado.objects.create(
            empresa=empresa_a,
            nombre="Sin",
            apellido="Mapeo",
            cedula="V-32999888",
            fecha_ingreso=date(2023, 1, 1),
            salario_mensual=Decimal("2000.00"),
        )
        r_v3 = client_a.post(
            "/api/nomina/vacaciones-individuales/",
            {
                "id_empresa": str(empresa_a.pk),
                "id_empleado": emp2.pk,
                "fecha_inicio": hoy.isoformat(),
                "fecha_fin": hoy.isoformat(),
                "dias_disfrute": "1",
            },
            format="json",
        )
        assert r_v3.status_code == 201
        assert (
            client_a.post(f"/api/nomina/vacaciones-individuales/{r_v3.data['id_vacacion']}/aprobar/").status_code
            == 422
        )
        r_l3 = client_a.post(
            "/api/nomina/liquidaciones-empleados/",
            {"id_empresa": str(empresa_a.pk), "id_empleado": emp2.pk, "fecha_egreso": hoy.isoformat()},
            format="json",
        )
        assert r_l3.status_code == 201
        assert (
            client_a.post(f"/api/nomina/liquidaciones-empleados/{r_l3.data['id_liquidacion']}/aprobar/").status_code
            == 422
        )

        # Con contabilidad_activa=False y sin mapeo -> advertencia_asiento; con mapeo NOMINA pero sin PAGO_CXP y contabilidad_activa=True -> 422 al pagar
        empresa_a.contabilidad_activa = False
        empresa_a.save(update_fields=["contabilidad_activa"])
        v3_id = r_v3.data["id_vacacion"]
        l3_id = r_l3.data["id_liquidacion"]
        r_v3_ok = client_a.post(f"/api/nomina/vacaciones-individuales/{v3_id}/aprobar/")
        assert r_v3_ok.status_code == 200 and r_v3_ok.data.get("advertencia_asiento")
        r_l3_ok = client_a.post(f"/api/nomina/liquidaciones-empleados/{l3_id}/aprobar/")
        assert r_l3_ok.status_code == 200 and r_l3_ok.data.get("advertencia_asiento")

        # Falta cuenta_bancaria en pagar vacacion / liquidacion -> 400
        assert (
            client_a.post(f"/api/nomina/vacaciones-individuales/{v3_id}/pagar/", {}, format="json").status_code == 400
        )
        assert (
            client_a.post(f"/api/nomina/liquidaciones-empleados/{l3_id}/pagar/", {}, format="json").status_code == 400
        )

        # Reactivar contabilidad y desactivar cuenta 1.1.02 -> 422 al pagar vacación y liquidación
        PlanCuentas.objects.filter(id_empresa=empresa_a, codigo_cuenta="1.1.02").update(activo=False)
        empresa_a.contabilidad_activa = True
        empresa_a.save(update_fields=["contabilidad_activa"])
        assert (
            client_a.post(
                f"/api/nomina/vacaciones-individuales/{v3_id}/pagar/",
                {"id_cuenta_bancaria": str(cta_bco.pk)},
                format="json",
            ).status_code
            == 422
        )
        assert (
            client_a.post(
                f"/api/nomina/liquidaciones-empleados/{l3_id}/pagar/",
                {"id_cuenta_bancaria": str(cta_bco.pk)},
                format="json",
            ).status_code
            == 422
        )

        # ProcesoNomina: 422 sin mapeo al aprobar, luego aprobar con contabilidad_activa=False, 422 al pagar con contabilidad_activa=True sin 1.1.02, y éxito con advertencia
        from apps.nomina.models import PeriodoNomina, ProcesoNomina
        from apps.nomina.services import NominaProcesoError, procesar_proceso_nomina

        Empleado.objects.create(
            empresa=empresa_a,
            nombre="Activo",
            apellido="Nom",
            cedula="V-33111999",
            fecha_ingreso=date(2023, 1, 1),
            salario_mensual=Decimal("2000.00"),
            activo=True,
        )
        per_err = PeriodoNomina.objects.create(
            id_empresa=empresa_a,
            nombre_periodo="Err P",
            fecha_inicio=date(hoy.year, hoy.month, 1),
            fecha_fin=date(hoy.year, hoy.month, 15),
            fecha_pago=date(hoy.year, hoy.month, 15),
            tipo_periodo="QUINCENAL",
        )
        proc_err = ProcesoNomina.objects.create(
            id_empresa=empresa_a,
            id_periodo_nomina=per_err,
            numero_proceso="PROC-ERR-MAP",
            fecha_proceso=timezone.now(),
            ambito="FISCAL",
        )
        empresa_a.contabilidad_activa = False
        empresa_a.save(update_fields=["contabilidad_activa"])
        procesar_proceso_nomina(proc_err)
        empresa_a.contabilidad_activa = True
        empresa_a.save(update_fields=["contabilidad_activa"])
        assert client_a.post(f"/api/nomina/procesos-nomina/{proc_err.pk}/aprobar/").status_code == 422

        # También probar 422 si existe mapeo NOMINA pero falta TasaCambio bimonedaria
        MapeoContable.objects.create(
            id_empresa=empresa_a, tipo_asiento="NOMINA", cuenta_debe=cta_g, cuenta_haber=cta_p
        )
        TasaCambio.objects.filter(id_empresa=empresa_a).delete()
        assert client_a.post(f"/api/nomina/procesos-nomina/{proc_err.pk}/aprobar/").status_code == 422
        MapeoContable.objects.filter(id_empresa=empresa_a).delete()

        empresa_a.contabilidad_activa = False
        empresa_a.save(update_fields=["contabilidad_activa"])
        r_pa = client_a.post(f"/api/nomina/procesos-nomina/{proc_err.pk}/aprobar/")
        assert r_pa.status_code == 200 and r_pa.data.get("advertencia_asiento")

        empresa_a.contabilidad_activa = True
        empresa_a.save(update_fields=["contabilidad_activa"])
        assert (
            client_a.post(
                f"/api/nomina/procesos-nomina/{proc_err.pk}/pagar/",
                {"id_cuenta_bancaria": str(cta_bco.pk), "tasa_bcv": "40.00000000"},
                format="json",
            ).status_code
            == 422
        )

        empresa_a.contabilidad_activa = False
        empresa_a.save(update_fields=["contabilidad_activa"])
        r_pp = client_a.post(
            f"/api/nomina/procesos-nomina/{proc_err.pk}/pagar/",
            {"id_cuenta_bancaria": str(cta_bco.pk), "tasa_bcv": "40.00000000"},
            format="json",
        )
        assert r_pp.status_code == 200 and r_pp.data.get("advertencia_asiento")

        # Vacación USD pagada con cuenta VES (conversión inversa) + cuenta inactiva bloqueada
        from apps.nomina.services_dual import (
            NominaDualError,
            crear_vacacion_individual,
            aprobar_vacacion_individual,
            pagar_vacacion_individual,
        )

        cta_inactiva = CuentaBancariaEmpresa.objects.create(
            id_empresa=empresa_a,
            nombre_banco="Inactiva",
            numero_cuenta="01050000998877665500",
            tipo_cuenta="CORRIENTE",
            id_moneda=moneda_ves,
            saldo_actual=Decimal("1000.00"),
            activo=False,
        )
        v_usd = crear_vacacion_individual(
            empresa=empresa_a,
            empleado=emp2,
            fecha_inicio=hoy,
            fecha_fin=hoy + datetime.timedelta(days=1),
            dias_disfrute=Decimal("2"),
            salario_normal_mensual=Decimal("600.00"),
            moneda=moneda_usd,
        )
        aprobar_vacacion_individual(v_usd)
        with pytest.raises(NominaDualError):
            pagar_vacacion_individual(v_usd, cuenta_bancaria=cta_inactiva)
        res_vusd = pagar_vacacion_individual(v_usd, cuenta_bancaria=cta_bco, tasa_bcv=Decimal("40.00"))
        assert res_vusd["vacacion"].estado == "PAGADA"

        # Asiento compuesto con redondeo VES->USD impar (41.3333) y anular proceso con asiento BORRADOR
        from apps.nomina.services import anular_proceso_nomina, contabilizar_proceso_nomina_compuesto

        empresa_a.contabilidad_activa = True
        empresa_a.save(update_fields=["contabilidad_activa"])
        MapeoContable.objects.create(
            id_empresa=empresa_a, tipo_asiento="NOMINA", cuenta_debe=cta_g, cuenta_haber=cta_p
        )
        proc_red = ProcesoNomina.objects.create(
            id_empresa=empresa_a,
            id_periodo_nomina=per_err,
            numero_proceso="PROC-RED-BCV",
            fecha_proceso=timezone.now(),
            ambito="FISCAL",
        )
        procesar_proceso_nomina(proc_red)
        ast_red, _ = contabilizar_proceso_nomina_compuesto(
            proc_red, tasa_bcv_override=Decimal("41.3333"), aprobar=False
        )
        assert ast_red is not None and ast_red.estado_asiento == "BORRADOR"
        anular_proceso_nomina(proc_red)
        ast_red.refresh_from_db()
        assert ast_red.estado_asiento == "ANULADO"

        # Evaluador AST con resultado <=0 (omitido) y división entre cero controlada en corrida ordinaria
        from apps.nomina.models import ConceptoNomina

        ConceptoNomina.objects.create(
            id_empresa=empresa_a,
            codigo_concepto="CERO_AST",
            nombre_concepto="Cero AST",
            tipo_concepto="DEVENGADO",
            categoria="BONO",
            es_fijo=False,
            formula_calculo="min(0, 10)",
        )
        proc_cero = ProcesoNomina.objects.create(
            id_empresa=empresa_a,
            id_periodo_nomina=per_err,
            numero_proceso="PROC-AST-CERO",
            fecha_proceso=timezone.now(),
            ambito="FISCAL",
        )
        procesar_proceso_nomina(proc_cero)
        ConceptoNomina.objects.create(
            id_empresa=empresa_a,
            codigo_concepto="DIV0_AST",
            nombre_concepto="Div0 AST",
            tipo_concepto="DEVENGADO",
            categoria="BONO",
            es_fijo=False,
            formula_calculo="salario_diario / 0",
        )
        proc_div0 = ProcesoNomina.objects.create(
            id_empresa=empresa_a,
            id_periodo_nomina=per_err,
            numero_proceso="PROC-AST-DIV0",
            fecha_proceso=timezone.now(),
            ambito="FISCAL",
        )
        with pytest.raises(NominaProcesoError):
            procesar_proceso_nomina(proc_div0)

    def test_remediacion_qa_bloqueantes_http_fuzz_y_monedas(
        self, client_a, client_b, empresa_a, empresa_b, user_a, moneda_usd
    ):
        from types import SimpleNamespace

        from apps.contabilidad.models import (
            AsientoContable,
            DetalleAsiento,
            MapeoContable,
            PeriodoContable,
            PlanCuentas,
        )
        from apps.control_asistencia.serializers import RegistroAsistenciaSerializer, ResumenAsistenciaDiarioSerializer
        from apps.finanzas.models import Moneda, TasaCambio
        from apps.nomina.formula_ast import FormulaInvalidaError, evaluar_formula_nomina
        from apps.nomina.models import (
            ConceptoNomina,
            FichaSalarialDual,
            Nomina,
            PeriodoNomina,
            PrestamoEmpleado,
            ProcesoNomina,
        )
        from apps.nomina.serializers import DetalleNominaSerializer, NominaSerializer, ProcesoNominaSerializer
        from apps.nomina.serializers_dual import FichaSalarialDualSerializer, PrestamoEmpleadoSerializer
        from apps.nomina.services_dual import NominaDualError, procesar_nomina_dual
        from apps.rrhh.models import Empleado, LicenciaEmpleado, TipoLicencia
        from tests.factories import MonedaFactory

        moneda_ves = MonedaFactory(codigo_iso="VES", nombre="Bolívar", simbolo="Bs")
        empresa_a.id_moneda_base = moneda_usd
        empresa_a.id_moneda_pais = moneda_ves
        empresa_a.contabilidad_activa = True
        empresa_a.pais_codigo_iso = "VE"
        empresa_a.save(update_fields=["id_moneda_base", "id_moneda_pais", "contabilidad_activa", "pais_codigo_iso"])

        hoy = timezone.localdate()
        PeriodoContable.objects.get_or_create(
            id_empresa=empresa_a, anio=hoy.year, mes=hoy.month, defaults={"estado": "ABIERTO"}
        )
        emp_a = Empleado.objects.create(
            empresa=empresa_a,
            nombre="QATest",
            apellido="Alpha",
            cedula="V-40111222",
            fecha_ingreso=date(2023, 1, 1),
            salario_mensual=Decimal("3000.00"),
        )
        emp_b = Empleado.objects.create(
            empresa=empresa_b,
            nombre="QATest",
            apellido="Beta",
            cedula="V-40222333",
            fecha_ingreso=date(2023, 1, 1),
            salario_mensual=Decimal("3000.00"),
        )

        # Hallazgo 1: PUT/PATCH/DELETE bloqueados (405) en VacacionIndividualViewSet y LiquidacionEmpleadoViewSet
        r_v = client_a.post(
            "/api/nomina/vacaciones-individuales/",
            {
                "id_empresa": str(empresa_a.pk),
                "id_empleado": emp_a.pk,
                "fecha_inicio": hoy.isoformat(),
                "fecha_fin": (hoy + datetime.timedelta(days=2)).isoformat(),
                "dias_disfrute": "3",
            },
            format="json",
        )
        assert r_v.status_code == 201
        vac_id = r_v.data["id_vacacion"]
        for method in (client_a.put, client_a.patch, client_a.delete):
            assert method(f"/api/nomina/vacaciones-individuales/{vac_id}/", {}, format="json").status_code == 405

        r_l = client_a.post(
            "/api/nomina/liquidaciones-empleados/",
            {"id_empresa": str(empresa_a.pk), "id_empleado": emp_a.pk, "fecha_egreso": hoy.isoformat()},
            format="json",
        )
        assert r_l.status_code == 201
        liq_id = r_l.data["id_liquidacion"]
        for method in (client_a.put, client_a.patch, client_a.delete):
            assert method(f"/api/nomina/liquidaciones-empleados/{liq_id}/", {}, format="json").status_code == 405

        # Hallazgo 2a: AST quantize overflow -> FormulaInvalidaError -> 400 en procesar y procesar-dual
        with pytest.raises(FormulaInvalidaError):
            evaluar_formula_nomina("10**20 * 10**10", {})
        with pytest.raises(FormulaInvalidaError):
            evaluar_formula_nomina("round(10**20 * 10**10, 2)", {})

        ConceptoNomina.objects.create(
            id_empresa=empresa_a,
            codigo_concepto="OVF_AST",
            nombre_concepto="Overflow AST",
            tipo_concepto="DEVENGADO",
            categoria="BONO",
            es_fijo=False,
            formula_calculo="10**20 * 10**10",
        )
        per_qa = PeriodoNomina.objects.create(
            id_empresa=empresa_a,
            nombre_periodo="QA Per",
            fecha_inicio=date(hoy.year, hoy.month, 1),
            fecha_fin=date(hoy.year, hoy.month, 15),
            fecha_pago=date(hoy.year, hoy.month, 15),
            tipo_periodo="QUINCENAL",
        )
        proc_ovf = ProcesoNomina.objects.create(
            id_empresa=empresa_a,
            id_periodo_nomina=per_qa,
            numero_proceso="PROC-OVF-AST",
            fecha_proceso=timezone.now(),
            ambito="FISCAL",
        )
        r_ovf_ord = client_a.post(f"/api/nomina/procesos-nomina/{proc_ovf.pk}/procesar/", {}, format="json")
        assert r_ovf_ord.status_code == 400

        FichaSalarialDual.objects.create(
            id_empresa=empresa_a,
            id_empleado=emp_a,
            salario_base_formal_ves=Decimal("3000.00"),
            paquete_objetivo_mensual=Decimal("200.00"),
            moneda_paquete=moneda_usd,
        )
        r_ovf_dual = client_a.post(
            "/api/nomina/procesos-nomina/procesar-dual/",
            {"id_empresa": str(empresa_a.pk), "id_periodo_nomina": str(per_qa.pk), "tasa_bcv": "40.00"},
            format="json",
        )
        assert r_ovf_dual.status_code == 400
        ConceptoNomina.objects.filter(id_empresa=empresa_a, codigo_concepto="OVF_AST").delete()

        # Hallazgo 2b: procesar_dual overrides inválidos -> 400 en HTTP y NominaDualError en servicio
        for bad_empleados in (
            {str(emp_a.pk): {"dias_trabajados": True}},
            {str(emp_a.pk): {"dias_trabajados": None}},
            {str(emp_a.pk): {"dias_trabajados": 999}},
            {str(emp_a.pk): {"horas_extra_diurnas": "NaN"}},
            {str(emp_a.pk): {"horas_extra_diurnas": True}},
            {"no-entero": {"dias_trabajados": 15}},
            {"2147483648": {"dias_trabajados": 15}},
        ):
            r_bad_ovr = client_a.post(
                "/api/nomina/procesos-nomina/procesar-dual/",
                {
                    "id_empresa": str(empresa_a.pk),
                    "id_periodo_nomina": str(per_qa.pk),
                    "tasa_bcv": "40.00",
                    "empleados": bad_empleados,
                },
                format="json",
            )
            assert r_bad_ovr.status_code == 400

        with pytest.raises(NominaDualError):
            procesar_nomina_dual(
                empresa_a,
                per_qa,
                tasa_bcv=Decimal("40.00"),
                datos_empleados={str(emp_a.pk): {"horas_extra_diurnas": "Infinity"}},
            )
        with pytest.raises(NominaDualError):
            procesar_nomina_dual(
                empresa_a,
                per_qa,
                tasa_bcv=Decimal("40.00"),
                datos_empleados={str(emp_a.pk): {"dias_trabajados": 1.5}},
            )

        # Hallazgo 2c: FichaSalarialDual CheckConstraints & duplicado -> 400; PrestamoEmpleado CheckConstraints -> 400
        assert (
            client_a.post(
                "/api/nomina/fichas-salariales-dual/",
                {
                    "id_empresa": str(empresa_a.pk),
                    "id_empleado": emp_a.pk,
                    "salario_base_formal_ves": "100.00",
                },
                format="json",
            ).status_code
            == 400
        )
        assert (
            client_a.post(
                "/api/nomina/fichas-salariales-dual/",
                {
                    "id_empresa": str(empresa_a.pk),
                    "id_empleado": emp_a.pk,
                    "porcentaje_ari": "150.00",
                    "salario_base_formal_ves": "-1.00",
                },
                format="json",
            ).status_code
            == 400
        )
        assert (
            client_a.post(
                "/api/nomina/prestamos-empleados/",
                {
                    "id_empresa": str(empresa_a.pk),
                    "id_empleado": emp_a.pk,
                    "monto_principal": "0.00",
                    "monto_cuota": "0.00",
                    "saldo_pendiente": "-1.00",
                    "cuotas_totales": 0,
                    "fecha_otorgamiento": hoy.isoformat(),
                },
                format="json",
            ).status_code
            == 400
        )

        # Hallazgo 2d & 2e: Enteros int4 max, bool empleado_id, rango fechas >366d, y marcar_asistencia choices
        assert (
            client_a.post(
                "/api/nomina/vacaciones-individuales/",
                {
                    "id_empresa": str(empresa_a.pk),
                    "id_empleado": 2_147_483_648,
                    "fecha_inicio": hoy.isoformat(),
                    "fecha_fin": hoy.isoformat(),
                },
                format="json",
            ).status_code
            == 400
        )
        assert (
            client_a.post(
                "/api/nomina/liquidaciones-empleados/",
                {
                    "id_empresa": str(empresa_a.pk),
                    "id_empleado": 2_147_483_648,
                    "fecha_egreso": hoy.isoformat(),
                },
                format="json",
            ).status_code
            == 400
        )
        assert (
            client_a.post(
                "/api/nomina/simulador-liquidacion/",
                {
                    "id_empresa": str(empresa_a.pk),
                    "id_empleado": 2_147_483_648,
                    "salario_mensual_integral": "1000.00",
                    "fecha_egreso": hoy.isoformat(),
                    "dias_vacaciones_pendientes": 99999,
                },
                format="json",
            ).status_code
            == 400
        )
        assert (
            client_a.post(
                "/api/control-asistencia/resumenes-asistencia-diario/generar_resumen_diario/",
                {"empleado_id": 2_147_483_648},
                format="json",
            ).status_code
            == 404
        )
        assert (
            client_a.post(
                "/api/control-asistencia/resumenes-asistencia-diario/generar_resumen_diario/",
                {"empleado_id": True},
                format="json",
            ).status_code
            == 400
        )
        assert (
            client_a.post(
                "/api/control-asistencia/resumenes-asistencia-diario/generar_resumen_diario/",
                {"fecha": "2025-01-01", "fecha_fin": "2026-06-01", "empleado_id": emp_a.pk},
                format="json",
            ).status_code
            == 400
        )
        assert (
            client_a.post(
                "/api/control-asistencia/registros-asistencia/marcar_asistencia/",
                {"empleado_id": emp_a.pk, "tipo_marcado": "INVALIDO_MUY_LARGO_" * 3},
                format="json",
            ).status_code
            == 400
        )
        assert (
            client_a.post(
                "/api/control-asistencia/registros-asistencia/marcar_asistencia/",
                {"empleado_id": emp_a.pk, "tipo_marcado": "ENTRADA", "metodo_marcado": "OTRO_METODO_NO_VALIDO"},
                format="json",
            ).status_code
            == 400
        )
        assert (
            client_a.post(
                "/api/control-asistencia/registros-asistencia/marcar_asistencia/",
                {"empleado_id": True, "tipo_marcado": "ENTRADA"},
                format="json",
            ).status_code
            == 400
        )

        # Hallazgo 3: validar_fk_empresa en serializers de nomina, nomina_dual y control_asistencia
        per_b = PeriodoNomina.objects.create(
            id_empresa=empresa_b,
            nombre_periodo="Per B",
            fecha_inicio=date(hoy.year, hoy.month, 1),
            fecha_fin=date(hoy.year, hoy.month, 15),
            fecha_pago=date(hoy.year, hoy.month, 15),
            tipo_periodo="QUINCENAL",
        )
        assert not ProcesoNominaSerializer(
            data={
                "numero_proceso": "X-1",
                "fecha_proceso": timezone.now().isoformat(),
                "id_empresa": str(empresa_a.pk),
                "id_periodo_nomina": str(per_b.pk),
            }
        ).is_valid()
        assert not NominaSerializer(
            data={
                "sueldo_base": "1000.00",
                "total_devengado": "1000.00",
                "total_deducciones": "0.00",
                "total_neto": "1000.00",
                "dias_trabajados": 15,
                "id_proceso_nomina": str(proc_ovf.pk),
                "id_empleado": emp_b.pk,
            }
        ).is_valid()
        nom_a = Nomina.objects.create(
            id_proceso_nomina=proc_ovf,
            id_empleado=emp_a,
            sueldo_base=Decimal("1000.00"),
            total_devengado=Decimal("1000.00"),
            total_deducciones=Decimal("0.00"),
            total_neto=Decimal("1000.00"),
            dias_trabajados=15,
            fecha_calculo=timezone.now(),
        )
        conc_b = ConceptoNomina.objects.create(
            id_empresa=empresa_b,
            codigo_concepto="CONC_B",
            nombre_concepto="Conc B",
            tipo_concepto="DEVENGADO",
            categoria="BONO",
        )
        assert not DetalleNominaSerializer(
            data={
                "cantidad": "1.00",
                "valor_unitario": "10.00",
                "valor_total": "10.00",
                "id_nomina": str(nom_a.pk),
                "id_concepto_nomina": str(conc_b.pk),
            }
        ).is_valid()
        mon_b = Moneda.objects.create(
            codigo_iso="MNB", nombre="Moneda B", simbolo="B", empresa=empresa_b, es_generica=False, es_publica=False
        )
        emp_a2 = Empleado.objects.create(
            empresa=empresa_a,
            nombre="QATest2",
            apellido="Alpha2",
            cedula="V-40333444",
            fecha_ingreso=date(2023, 1, 1),
            salario_mensual=Decimal("3000.00"),
        )
        assert not FichaSalarialDualSerializer(
            data={
                "id_empresa": str(empresa_a.pk),
                "id_empleado": emp_a2.pk,
                "moneda_paquete": str(mon_b.pk),
            }
        ).is_valid()
        assert not PrestamoEmpleadoSerializer(
            data={
                "id_empresa": str(empresa_a.pk),
                "id_empleado": emp_a2.pk,
                "monto_principal": "100.00",
                "monto_cuota": "50.00",
                "saldo_pendiente": "100.00",
                "fecha_otorgamiento": hoy.isoformat(),
                "moneda": str(mon_b.pk),
            }
        ).is_valid()
        ctx_req = {"request": SimpleNamespace(user=user_a)}
        assert not RegistroAsistenciaSerializer(
            data={
                "fecha_hora_marcado": timezone.now().isoformat(),
                "tipo_marcado": "ENTRADA",
                "metodo_marcado": "WEB",
                "id_empleado": emp_b.pk,
            },
            context=ctx_req,
        ).is_valid()
        assert (
            client_a.post(
                "/api/control-asistencia/registros-asistencia/",
                {
                    "fecha_hora_marcado": timezone.now().isoformat(),
                    "tipo_marcado": "ENTRADA",
                    "metodo_marcado": "WEB",
                    "id_empleado": emp_b.pk,
                },
                format="json",
            ).status_code
            == 400
        )
        tipo_lic_b = TipoLicencia.objects.create(id_empresa=empresa_b, nombre_tipo="Permiso B")
        lic_b = LicenciaEmpleado.objects.create(
            id_empleado=emp_b,
            id_tipo_licencia=tipo_lic_b,
            fecha_inicio=hoy,
            fecha_fin=hoy,
            dias_solicitados=1,
            motivo="Lic B",
            estado="APROBADA",
        )
        assert not ResumenAsistenciaDiarioSerializer(
            data={
                "fecha": hoy.isoformat(),
                "id_empleado": emp_a.pk,
                "id_licencia_asociada": str(lic_b.pk),
            },
            context=ctx_req,
        ).is_valid()

        # Hallazgo 4: Conversión explícita de préstamo USD + anticipo Art. 144 USD en liquidación VES (sin mezcla VES<->USD)
        cta_g = PlanCuentas.objects.create(
            id_empresa=empresa_a,
            codigo_cuenta="6.1.03",
            nombre_cuenta="Gasto",
            tipo_cuenta="GASTO",
            naturaleza="DEUDORA",
            nivel=3,
        )
        cta_p = PlanCuentas.objects.create(
            id_empresa=empresa_a,
            codigo_cuenta="2.1.04",
            nombre_cuenta="Por Pagar",
            tipo_cuenta="PASIVO",
            naturaleza="ACREEDORA",
            nivel=3,
        )
        cta_cxc = PlanCuentas.objects.create(
            id_empresa=empresa_a,
            codigo_cuenta="1.1.09",
            nombre_cuenta="Prestamos Emp",
            tipo_cuenta="ACTIVO",
            naturaleza="DEUDORA",
            nivel=3,
        )
        assert cta_cxc is not None
        MapeoContable.objects.create(
            id_empresa=empresa_a, tipo_asiento="NOMINA", cuenta_debe=cta_g, cuenta_haber=cta_p
        )

        PrestamoEmpleado.objects.create(
            id_empresa=empresa_a,
            id_empleado=emp_a2,
            tipo_credito="PRESTAMO",
            ambito_descuento="GERENCIAL",
            moneda=moneda_usd,
            monto_principal=Decimal("50.00"),
            cuotas_totales=1,
            monto_cuota=Decimal("50.00"),
            saldo_pendiente=Decimal("50.00"),
            fecha_otorgamiento=hoy,
        )
        PrestamoEmpleado.objects.create(
            id_empresa=empresa_a,
            id_empleado=emp_a2,
            tipo_credito="ANTICIPO_PRESTACIONES",
            ambito_descuento="GERENCIAL",
            moneda=moneda_usd,
            monto_principal=Decimal("25.00"),
            cuotas_totales=1,
            monto_cuota=Decimal("25.00"),
            saldo_pendiente=Decimal("25.00"),
            fecha_otorgamiento=hoy,
        )
        # Sin tasa BCV al crear liquidación VES con préstamo USD -> 400 limpio (no mezcla USD con VES)
        r_liq_err = client_a.post(
            "/api/nomina/liquidaciones-empleados/",
            {
                "id_empresa": str(empresa_a.pk),
                "id_empleado": emp_a2.pk,
                "fecha_egreso": hoy.isoformat(),
            },
            format="json",
        )
        assert r_liq_err.status_code == 400

        # Con monedas mixtas (USD + VES) en simulador sin tasa_bcv -> 400 limpio
        p_mix_ves = PrestamoEmpleado.objects.create(
            id_empresa=empresa_a,
            id_empleado=emp_a2,
            tipo_credito="PRESTAMO",
            ambito_descuento="FISCAL",
            moneda=moneda_ves,
            monto_principal=Decimal("100.00"),
            cuotas_totales=1,
            monto_cuota=Decimal("100.00"),
            saldo_pendiente=Decimal("100.00"),
            fecha_otorgamiento=hoy,
        )
        r_sim_err = client_a.post(
            "/api/nomina/simulador-liquidacion/",
            {
                "id_empresa": str(empresa_a.pk),
                "id_empleado": emp_a2.pk,
                "salario_mensual_integral": "3375.00",
                "salario_normal_mensual": "3000.00",
                "fecha_egreso": hoy.isoformat(),
            },
            format="json",
        )
        assert r_sim_err.status_code == 400
        p_mix_ves.delete()

        # Con tasa_bcv=40.00 -> 50 USD = 2000.00 VES, 25 USD = 1000.00 VES
        r_sim_ok = client_a.post(
            "/api/nomina/simulador-liquidacion/",
            {
                "id_empresa": str(empresa_a.pk),
                "id_empleado": emp_a2.pk,
                "salario_mensual_integral": "3375.00",
                "salario_normal_mensual": "3000.00",
                "fecha_egreso": hoy.isoformat(),
                "tasa_bcv": "40.00000000",
            },
            format="json",
        )
        assert r_sim_ok.status_code == 200, r_sim_ok.data
        assert Decimal(r_sim_ok.data["deduccion_prestamos_pendientes"]) == Decimal("2000.00")
        assert Decimal(r_sim_ok.data["deduccion_anticipos_art144"]) == Decimal("1000.00")

        TasaCambio.objects.create(
            id_empresa=empresa_a,
            id_moneda_origen=moneda_usd,
            id_moneda_destino=moneda_ves,
            tipo_tasa="OFICIAL_BCV",
            valor_tasa=Decimal("40.00000000"),
            fecha_tasa=hoy,
        )
        r_liq_conv = client_a.post(
            "/api/nomina/liquidaciones-empleados/",
            {
                "id_empresa": str(empresa_a.pk),
                "id_empleado": emp_a2.pk,
                "fecha_egreso": hoy.isoformat(),
                "tasa_bcv": "40.00000000",
            },
            format="json",
        )
        assert r_liq_conv.status_code == 201, r_liq_conv.data
        assert Decimal(r_liq_conv.data["deduccion_prestamos"]) == Decimal("2000.0000")
        assert Decimal(r_liq_conv.data["deduccion_anticipos_art144"]) == Decimal("1000.0000")
        r_liq_apr = client_a.post(
            f"/api/nomina/liquidaciones-empleados/{r_liq_conv.data['id_liquidacion']}/aprobar/",
            {},
            format="json",
        )
        assert r_liq_apr.status_code == 200, r_liq_apr.data
        asiento_liq = AsientoContable.objects.get(pk=r_liq_apr.data["asiento_contable"])
        detalles_liq = list(DetalleAsiento.objects.filter(id_asiento=asiento_liq))
        tot_d = sum((d.debe for d in detalles_liq), Decimal("0.00"))
        tot_h = sum((d.haber for d in detalles_liq), Decimal("0.00"))
        assert tot_d == tot_h and tot_d > Decimal("0.00")

    def test_cobertura_extra_serializers_y_conversion_inversa(
        self, client_a, empresa_a, empresa_b, user_a, moneda_usd
    ):
        from types import SimpleNamespace
        from unittest.mock import patch

        from django.db import IntegrityError

        from apps.control_asistencia.serializers import RegistroAsistenciaSerializer, ResumenAsistenciaDiarioSerializer
        from apps.finanzas.models import Moneda, TasaCambio
        from apps.nomina.models import (
            ConceptoNomina,
            FichaSalarialDual,
            Nomina,
            PeriodoNomina,
            ProcesoNomina,
        )
        from apps.nomina.serializers import DetalleNominaSerializer, NominaSerializer, ProcesoNominaSerializer
        from apps.nomina.serializers_dual import (
            FichaSalarialDualSerializer,
            PrestamoEmpleadoSerializer,
            ProcesarNominaDualInputSerializer,
        )
        from apps.nomina.services_dual import (
            NominaDualError,
            _convertir_saldo_prestamo_a_moneda,
            _parse_override_dec,
            _parse_override_int,
            procesar_nomina_dual,
        )
        from apps.rrhh.models import Empleado, LicenciaEmpleado, TipoLicencia
        from tests.factories import MonedaFactory

        hoy = timezone.localdate()
        moneda_ves = MonedaFactory(codigo_iso="VES", nombre="Bolívar", simbolo="Bs")
        moneda_eur = Moneda.objects.create(
            codigo_iso="EUR", nombre="Euro", simbolo="€", empresa=empresa_a, es_generica=False, es_publica=False
        )
        empresa_a.id_moneda_base = moneda_usd
        empresa_a.id_moneda_pais = moneda_ves
        empresa_a.save(update_fields=["id_moneda_base", "id_moneda_pais"])

        emp_a = Empleado.objects.create(
            empresa=empresa_a,
            nombre="Cob",
            apellido="Alpha",
            cedula="V-41111222",
            fecha_ingreso=date(2023, 1, 1),
            salario_mensual=Decimal("3000.00"),
        )
        emp_b = Empleado.objects.create(
            empresa=empresa_b,
            nombre="Cob",
            apellido="Beta",
            cedula="V-41222333",
            fecha_ingreso=date(2023, 1, 1),
            salario_mensual=Decimal("3000.00"),
        )
        ctx = {"request": SimpleNamespace(user=user_a)}

        # Serializers válidos + actualización + cross-tenant id_nomina en DetalleNominaSerializer
        tipo_a = TipoLicencia.objects.create(id_empresa=empresa_a, nombre_tipo="Permiso A")
        lic_a = LicenciaEmpleado.objects.create(
            id_empleado=emp_a,
            id_tipo_licencia=tipo_a,
            fecha_inicio=hoy,
            fecha_fin=hoy,
            dias_solicitados=1,
            motivo="Lic A",
            estado="APROBADA",
        )
        ser_reg = RegistroAsistenciaSerializer(
            data={
                "fecha_hora_marcado": timezone.now().isoformat(),
                "tipo_marcado": "ENTRADA",
                "metodo_marcado": "WEB",
                "id_empleado": emp_a.pk,
            },
            context=ctx,
        )
        assert ser_reg.is_valid(), ser_reg.errors
        reg_a = ser_reg.save()
        assert RegistroAsistenciaSerializer(
            instance=reg_a, data={"observaciones": "ok"}, partial=True, context=ctx
        ).is_valid()
        assert RegistroAsistenciaSerializer(
            data={
                "fecha_hora_marcado": timezone.now().isoformat(),
                "tipo_marcado": "ENTRADA",
                "metodo_marcado": "WEB",
                "id_empleado": emp_a.pk,
            }
        ).is_valid()

        ser_res = ResumenAsistenciaDiarioSerializer(
            data={
                "fecha": hoy.isoformat(),
                "id_empleado": emp_a.pk,
                "id_licencia_asociada": str(lic_a.pk),
                "estado_revision": "PENDIENTE",
            },
            context=ctx,
        )
        assert ser_res.is_valid(), ser_res.errors

        per_a = PeriodoNomina.objects.create(
            id_empresa=empresa_a,
            nombre_periodo="Cob A",
            fecha_inicio=date(hoy.year, hoy.month, 1),
            fecha_fin=date(hoy.year, hoy.month, 15),
            fecha_pago=date(hoy.year, hoy.month, 15),
            tipo_periodo="QUINCENAL",
        )
        per_b = PeriodoNomina.objects.create(
            id_empresa=empresa_b,
            nombre_periodo="Cob B",
            fecha_inicio=date(hoy.year, hoy.month, 1),
            fecha_fin=date(hoy.year, hoy.month, 15),
            fecha_pago=date(hoy.year, hoy.month, 15),
            tipo_periodo="QUINCENAL",
        )
        assert ProcesoNominaSerializer(
            data={
                "numero_proceso": "PN-COB-1",
                "fecha_proceso": timezone.now().isoformat(),
                "id_empresa": str(empresa_a.pk),
                "id_periodo_nomina": str(per_a.pk),
            },
            context=ctx,
        ).is_valid()
        proc_a = ProcesoNomina.objects.create(
            id_empresa=empresa_a,
            id_periodo_nomina=per_a,
            numero_proceso="PN-COB-A",
            fecha_proceso=timezone.now(),
        )
        proc_b = ProcesoNomina.objects.create(
            id_empresa=empresa_b,
            id_periodo_nomina=per_b,
            numero_proceso="PN-COB-B",
            fecha_proceso=timezone.now(),
        )
        assert NominaSerializer(
            data={
                "sueldo_base": "1000.00",
                "total_devengado": "1000.00",
                "total_deducciones": "0.00",
                "total_neto": "1000.00",
                "dias_trabajados": 15,
                "fecha_calculo": timezone.now().isoformat(),
                "id_proceso_nomina": str(proc_a.pk),
                "id_empleado": emp_a.pk,
            },
            context=ctx,
        ).is_valid()
        nom_a = Nomina.objects.create(
            id_proceso_nomina=proc_a,
            id_empleado=emp_a,
            sueldo_base=Decimal("1000.00"),
            total_devengado=Decimal("1000.00"),
            total_deducciones=Decimal("0.00"),
            total_neto=Decimal("1000.00"),
            dias_trabajados=15,
            fecha_calculo=timezone.now(),
        )
        nom_b = Nomina.objects.create(
            id_proceso_nomina=proc_b,
            id_empleado=emp_b,
            sueldo_base=Decimal("1000.00"),
            total_devengado=Decimal("1000.00"),
            total_deducciones=Decimal("0.00"),
            total_neto=Decimal("1000.00"),
            dias_trabajados=15,
            fecha_calculo=timezone.now(),
        )
        conc_a = ConceptoNomina.objects.create(
            id_empresa=empresa_a,
            codigo_concepto="CONC_COB_A",
            nombre_concepto="Conc A",
            tipo_concepto="DEVENGADO",
            categoria="BONO",
        )
        assert DetalleNominaSerializer(
            data={
                "cantidad": "1.00",
                "valor_unitario": "10.00",
                "valor_total": "10.00",
                "id_nomina": str(nom_a.pk),
                "id_concepto_nomina": str(conc_a.pk),
            },
            context=ctx,
        ).is_valid()
        assert not DetalleNominaSerializer(
            data={
                "cantidad": "1.00",
                "valor_unitario": "10.00",
                "valor_total": "10.00",
                "id_nomina": str(nom_b.pk),
                "id_concepto_nomina": str(conc_a.pk),
            },
            context=ctx,
        ).is_valid()

        # FichaSalarialDualSerializer + actualización parcial sin id_empresa + moneda de empresa_a
        ser_ficha = FichaSalarialDualSerializer(
            data={
                "id_empresa": str(empresa_a.pk),
                "id_empleado": emp_a.pk,
                "salario_base_formal_ves": "3000.00",
                "moneda_paquete": str(moneda_eur.pk),
            },
            context=ctx,
        )
        assert ser_ficha.is_valid(), ser_ficha.errors
        ficha_a = FichaSalarialDual.objects.create(
            id_empresa=empresa_a,
            id_empleado=emp_a,
            salario_base_formal_ves=Decimal("3000.00"),
            paquete_objetivo_mensual=Decimal("200.00"),
            moneda_paquete=moneda_usd,
        )
        assert FichaSalarialDualSerializer(
            instance=ficha_a, data={"salario_base_formal_ves": "3200.00"}, partial=True, context=ctx
        ).is_valid()

        ser_pres = PrestamoEmpleadoSerializer(
            data={
                "id_empresa": str(empresa_a.pk),
                "id_empleado": emp_a.pk,
                "monto_principal": "100.00",
                "monto_cuota": "50.00",
                "saldo_pendiente": "100.00",
                "fecha_otorgamiento": hoy.isoformat(),
                "moneda": str(moneda_eur.pk),
            },
            context=ctx,
        )
        assert ser_pres.is_valid(), ser_pres.errors

        # ProcesarNominaDualInputSerializer edge cases
        for bad_emp in (
            {str(emp_a.pk): {"dias_trabajados": 1.5}},
            {str(emp_a.pk): {"dias_trabajados": "abc"}},
            {str(emp_a.pk): {"horas_extra_diurnas": "abc"}},
            {str(emp_a.pk): {"horas_extra_diurnas": "-1"}},
        ):
            assert not ProcesarNominaDualInputSerializer(
                data={"id_periodo_nomina": str(per_a.pk), "empleados": bad_emp}
            ).is_valid()

        # _parse_override_int / _parse_override_dec / procesar_nomina_dual amortizar_prestamos=False
        with pytest.raises(NominaDualError):
            _parse_override_int(True, "dias_trabajados")
        with pytest.raises(NominaDualError):
            _parse_override_int(-1, "dias_trabajados")
        with pytest.raises(NominaDualError):
            _parse_override_dec(None, "horas_extra_diurnas")
        with pytest.raises(NominaDualError):
            _parse_override_dec("no-num", "horas_extra_diurnas")
        with pytest.raises(NominaDualError):
            _parse_override_dec("-5", "horas_extra_diurnas")
        with pytest.raises(NominaDualError):
            procesar_nomina_dual(
                empresa_a,
                per_a,
                tasa_bcv=Decimal("40.00"),
                datos_empleados={str(emp_a.pk): "invalido"},  # type: ignore[dict-item]
            )
        res_no_amort = procesar_nomina_dual(empresa_a, per_a, tasa_bcv=Decimal("40.00"), amortizar_prestamos=False)
        assert res_no_amort["proceso_fiscal"].estado == "COMPLETADO"

        # Conversión inversa VES -> USD y monedas vía TasaCambio (EUR <-> VES)
        assert _convertir_saldo_prestamo_a_moneda(
            Decimal("400.00"), moneda_ves, moneda_usd, empresa=empresa_a, fecha_ref=hoy, tasa_bcv=Decimal("40.00")
        ) == Decimal("10.00")
        with pytest.raises(NominaDualError):
            _convertir_saldo_prestamo_a_moneda(
                Decimal("400.00"), moneda_ves, moneda_usd, empresa=empresa_a, fecha_ref=hoy, tasa_bcv=None
            )
        TasaCambio.objects.create(
            id_empresa=empresa_a,
            id_moneda_origen=moneda_eur,
            id_moneda_destino=moneda_ves,
            tipo_tasa="OFICIAL_BCV",
            valor_tasa=Decimal("44.00000000"),
            fecha_tasa=hoy,
        )
        assert _convertir_saldo_prestamo_a_moneda(
            Decimal("10.00"), moneda_eur, moneda_ves, empresa=empresa_a, fecha_ref=hoy, tasa_bcv=None
        ) == Decimal("440.00")
        assert _convertir_saldo_prestamo_a_moneda(
            Decimal("440.00"), moneda_ves, moneda_eur, empresa=empresa_a, fecha_ref=hoy, tasa_bcv=None
        ) == Decimal("10.00")

        # IntegrityError manejado como HTTP 400 en ViewSets
        emp_a_dup = Empleado.objects.create(
            empresa=empresa_a,
            nombre="Dup",
            apellido="Alpha",
            cedula="V-41999000",
            fecha_ingreso=date(2023, 1, 1),
            salario_mensual=Decimal("3000.00"),
        )
        with patch.object(FichaSalarialDualSerializer, "save", side_effect=IntegrityError("dup")):
            assert (
                client_a.post(
                    "/api/nomina/fichas-salariales-dual/",
                    {
                        "id_empresa": str(empresa_a.pk),
                        "id_empleado": emp_a_dup.pk,
                        "salario_base_formal_ves": "100.00",
                    },
                    format="json",
                ).status_code
                == 400
            )
        with patch.object(PrestamoEmpleadoSerializer, "save", side_effect=IntegrityError("ck")):
            assert (
                client_a.post(
                    "/api/nomina/prestamos-empleados/",
                    {
                        "id_empresa": str(empresa_a.pk),
                        "id_empleado": emp_a_dup.pk,
                        "monto_principal": "100.00",
                        "monto_cuota": "50.00",
                        "saldo_pendiente": "100.00",
                        "fecha_otorgamiento": hoy.isoformat(),
                    },
                    format="json",
                ).status_code
                == 400
            )

        # Cobertura adicional: perform_update IntegrityError, get_serializer_class, filtros y edge cases serializers/tasa
        from apps.finanzas.services_trimonetario import TasaCambioError
        from apps.nomina.models import PrestamoEmpleado
        from apps.nomina.serializers_dual import (
            LiquidacionEmpleadoCreateSerializer,
            VacacionIndividualCreateSerializer,
        )
        from apps.nomina.views_dual import LiquidacionEmpleadoViewSet, VacacionIndividualViewSet

        assert VacacionIndividualViewSet(action="create").get_serializer_class() is VacacionIndividualCreateSerializer
        assert (
            LiquidacionEmpleadoViewSet(action="create").get_serializer_class() is LiquidacionEmpleadoCreateSerializer
        )
        assert client_a.get("/api/nomina/vacaciones-individuales/?estado=BORRADOR").status_code == 200
        assert client_a.get("/api/nomina/liquidaciones-empleados/?estado=BORRADOR").status_code == 200

        with patch.object(FichaSalarialDualSerializer, "save", side_effect=IntegrityError("upd")):
            assert (
                client_a.patch(
                    f"/api/nomina/fichas-salariales-dual/{ficha_a.pk}/",
                    {"salario_base_formal_ves": "3300.00"},
                    format="json",
                ).status_code
                == 400
            )

        pres_a = PrestamoEmpleado.objects.create(
            id_empresa=empresa_a,
            id_empleado=emp_a,
            monto_principal=Decimal("100.00"),
            monto_cuota=Decimal("50.00"),
            cuotas_totales=2,
            saldo_pendiente=Decimal("100.00"),
            fecha_otorgamiento=hoy,
            moneda=moneda_usd,
        )
        with patch.object(PrestamoEmpleadoSerializer, "save", side_effect=IntegrityError("upd")):
            assert (
                client_a.patch(
                    f"/api/nomina/prestamos-empleados/{pres_a.pk}/",
                    {"observaciones": "upd"},
                    format="json",
                ).status_code
                == 400
            )

        # _validar_empresa_empleado sin id_empresa en attrs/instance (vía request context), moneda empresa_b y validaciones
        mon_b_iso = Moneda.objects.create(
            codigo_iso="CAD",
            nombre="Dólar Canadiense",
            simbolo="CA$",
            empresa=empresa_b,
            es_generica=False,
            es_publica=False,
        )
        assert not FichaSalarialDualSerializer(
            data={"id_empleado": emp_b.pk, "salario_base_formal_ves": "100.00"},
            context=ctx,
        ).is_valid()
        assert not FichaSalarialDualSerializer(
            data={
                "id_empresa": str(empresa_a.pk),
                "id_empleado": emp_a_dup.pk,
                "salario_base_formal_ves": "100.00",
                "moneda_paquete": str(mon_b_iso.pk),
            },
            context=ctx,
        ).is_valid()
        assert FichaSalarialDualSerializer(
            data={
                "id_empresa": str(empresa_a.pk),
                "id_empleado": emp_a_dup.pk,
                "salario_base_formal_ves": "100.00",
                "cuenta_bancaria_formal": "",
            },
            context=ctx,
        ).is_valid()
        assert not FichaSalarialDualSerializer(
            data={
                "id_empresa": str(empresa_a.pk),
                "id_empleado": emp_a_dup.pk,
                "salario_base_formal_ves": "100.00",
                "cuenta_bancaria_formal": "123",
            },
            context=ctx,
        ).is_valid()
        assert not FichaSalarialDualSerializer(
            data={
                "id_empresa": str(empresa_a.pk),
                "id_empleado": emp_a.pk,
                "salario_base_formal_ves": "3000.00",
            },
            context=ctx,
        ).is_valid()
        ser_dual_ok = ProcesarNominaDualInputSerializer(
            data={
                "id_periodo_nomina": str(per_a.pk),
                "empleados": {str(emp_a.pk): {"dias_trabajados": 15, "horas_extra_diurnas": "2.5"}},
            }
        )
        assert ser_dual_ok.is_valid(), ser_dual_ok.errors
        with pytest.raises(Exception):
            ProcesarNominaDualInputSerializer().validate_empleados([])  # type: ignore[arg-type]
        with pytest.raises(Exception):
            ProcesarNominaDualInputSerializer().validate_empleados({str(emp_a.pk): []})  # type: ignore[dict-item]

        # Fallback _convertir_saldo_prestamo_a_moneda cuando obtener_tasa_por_tipo falla con TasaCambioError
        with patch(
            "apps.finanzas.services_trimonetario.obtener_tasa_por_tipo", side_effect=TasaCambioError("sin tasa")
        ):
            assert _convertir_saldo_prestamo_a_moneda(
                Decimal("10.00"), mon_b_iso, moneda_ves, empresa=empresa_a, fecha_ref=hoy, tasa_bcv=Decimal("40.00")
            ) == Decimal("400.00")
            assert _convertir_saldo_prestamo_a_moneda(
                Decimal("400.00"), moneda_ves, mon_b_iso, empresa=empresa_a, fecha_ref=hoy, tasa_bcv=Decimal("40.00")
            ) == Decimal("10.00")
            with pytest.raises(NominaDualError):
                _convertir_saldo_prestamo_a_moneda(
                    Decimal("10.00"), mon_b_iso, moneda_ves, empresa=empresa_a, fecha_ref=hoy, tasa_bcv=None
                )
