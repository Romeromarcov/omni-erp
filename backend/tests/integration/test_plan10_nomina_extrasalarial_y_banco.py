"""Tests de integración Plan 10 PR-10.9: motor extrasalarial LOTTT real y datos bancarios de Empleado."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest
from django.utils import timezone

pytestmark = [pytest.mark.django_db]


class TestEmpleadoDatosBancariosYFallbackTxt:
    def test_crud_empleado_con_datos_bancarios_y_fallback_txt(self, client_a, empresa_a):
        from apps.nomina.exportadores_ve import generar_txt_bancario_nomina
        from apps.nomina.models import Nomina, PeriodoNomina, ProcesoNomina

        resp = client_a.post(
            "/api/rrhh/empleados/",
            {
                "empresa": str(empresa_a.pk),
                "nombre": "Mariana",
                "apellido": "González",
                "cedula": "V-15222333",
                "fecha_ingreso": "2022-02-01",
                "banco": "BANESCO",
                "numero_cuenta": "0134-0987-65-4321098765",
                "tipo_cuenta": "CORRIENTE",
                "telefono_pago_movil": "04141234567",
                "documento_json": {"salario_mensual": "6000.00"},
                "activo": True,
            },
            format="json",
        )
        assert resp.status_code == 201, resp.data
        assert resp.data["banco"] == "BANESCO"
        assert resp.data["numero_cuenta"] == "0134-0987-65-4321098765"
        assert resp.data["tipo_cuenta"] == "CORRIENTE"
        assert resp.data["telefono_pago_movil"] == "04141234567"

        emp_id = resp.data["id"]
        patch_resp = client_a.patch(
            f"/api/rrhh/empleados/{emp_id}/",
            {"tipo_cuenta": "AHORRO", "telefono_pago_movil": "04247654321"},
            format="json",
        )
        assert patch_resp.status_code == 200
        assert patch_resp.data["tipo_cuenta"] == "AHORRO"

        per = PeriodoNomina.objects.create(
            id_empresa=empresa_a,
            nombre_periodo="1ra Q Dic 2026",
            fecha_inicio=date(2026, 12, 1),
            fecha_fin=date(2026, 12, 15),
            fecha_pago=date(2026, 12, 15),
            tipo_periodo="QUINCENAL",
            estado="ABIERTO",
        )
        proc = ProcesoNomina.objects.create(
            id_empresa=empresa_a,
            id_periodo_nomina=per,
            numero_proceso="NP-FALLBACK-1",
            fecha_proceso=timezone.now(),
            total_neto=Decimal("2800.0000"),
            ambito="FISCAL",
        )
        Nomina.objects.create(
            id_proceso_nomina=proc,
            id_empleado_id=emp_id,
            sueldo_base=Decimal("3000.0000"),
            total_devengado=Decimal("3000.0000"),
            total_deducciones=Decimal("200.0000"),
            total_neto=Decimal("2800.0000"),
            fecha_calculo=timezone.now(),
        )
        for banco in ("BANESCO_TXT", "MERCANTIL_TXT", "BDV_TXT"):
            txt = generar_txt_bancario_nomina(proc, banco)
            assert "01340987654321098765" in txt
            assert "2800.00" in txt


class TestNominaExtrasalarialReal:
    def _setup_contabilidad(self, empresa_a):
        from apps.contabilidad.models import MapeoContable, PeriodoContable, PlanCuentas
        from tests.factories import MonedaFactory

        moneda_ves = MonedaFactory(codigo_iso="VES", nombre="Bolívar", simbolo="Bs")

        empresa_a.id_moneda_base = moneda_ves
        empresa_a.id_moneda_pais = moneda_ves
        empresa_a.contabilidad_activa = True
        empresa_a.save(update_fields=["id_moneda_base", "id_moneda_pais", "contabilidad_activa"])

        hoy = timezone.localdate()
        PeriodoContable.objects.get_or_create(
            id_empresa=empresa_a, anio=hoy.year, mes=hoy.month, defaults={"estado": "ABIERTO"}
        )
        cta_gasto = PlanCuentas.objects.create(
            id_empresa=empresa_a,
            codigo_cuenta="6.2.01.01",
            nombre_cuenta="Gasto Prestaciones y Utilidades",
            tipo_cuenta="GASTO",
            naturaleza="DEUDORA",
            nivel=4,
        )
        cta_pasivo = PlanCuentas.objects.create(
            id_empresa=empresa_a,
            codigo_cuenta="2.2.01.01",
            nombre_cuenta="Obligaciones Laborales",
            tipo_cuenta="PASIVO",
            naturaleza="ACREEDORA",
            nivel=4,
        )
        MapeoContable.objects.create(
            id_empresa=empresa_a, tipo_asiento="NOMINA", cuenta_debe=cta_gasto, cuenta_haber=cta_pasivo
        )
        return moneda_ves

    def test_procesar_todos_los_tipos_extrasalariales_y_atomicidad(self, client_a, empresa_a, moneda_usd):
        from apps.nomina.models import (
            FichaSalarialDual,
            NominaExtrasalarial,
            PrestamoEmpleado,
            ProcesoNominaExtrasalarial,
        )
        from apps.rrhh.models import Empleado

        moneda_ves = self._setup_contabilidad(empresa_a)
        emp = Empleado.objects.create(
            empresa=empresa_a,
            nombre="Pedro",
            apellido="Alvarez",
            cedula="V-16333444",
            fecha_ingreso=date(2023, 1, 15),
            documento_json={"salario_mensual": "3000.00"},
            activo=True,
        )
        FichaSalarialDual.objects.create(
            id_empresa=empresa_a,
            id_empleado=emp,
            salario_base_formal_ves=Decimal("6000.0000"),
            moneda_paquete=moneda_usd,
        )
        PrestamoEmpleado.objects.create(
            id_empresa=empresa_a,
            id_empleado=emp,
            ambito_descuento="FISCAL",
            moneda=moneda_ves,
            monto_principal=Decimal("500.0000"),
            cuotas_totales=5,
            monto_cuota=Decimal("100.0000"),
            saldo_pendiente=Decimal("500.0000"),
            fecha_otorgamiento=date(2026, 10, 1),
        )

        # 1. AGUINALDO (45 días)
        p_ag = ProcesoNominaExtrasalarial.objects.create(
            id_empresa=empresa_a,
            numero_proceso="EXT-AG-1",
            tipo_proceso="AGUINALDO",
            fecha_proceso=timezone.now(),
            fecha_corte=date(2026, 12, 1),
        )
        r_ag = client_a.post(
            f"/api/nomina/procesos-nomina-extrasalarial/{p_ag.pk}/procesar/",
            {"dias_utilidades": 45},
            format="json",
        )
        assert r_ag.status_code == 200, r_ag.data
        assert r_ag.data["estado"] == "COMPLETADO"
        assert r_ag.data["total_empleados"] == 1
        assert r_ag.data["asiento_contable"] is not None
        assert Decimal(r_ag.data["total_monto"]) > Decimal("0")

        # Re-proceso devuelve 400
        r_re = client_a.post(f"/api/nomina/procesos-nomina-extrasalarial/{p_ag.pk}/procesar/", {}, format="json")
        assert r_re.status_code == 400

        # 2. VACACIONES
        p_vac = ProcesoNominaExtrasalarial.objects.create(
            id_empresa=empresa_a,
            numero_proceso="EXT-VAC-1",
            tipo_proceso="VACACIONES",
            fecha_proceso=timezone.now(),
            fecha_corte=date(2026, 12, 1),
        )
        r_vac = client_a.post(f"/api/nomina/procesos-nomina-extrasalarial/{p_vac.pk}/procesar/", {}, format="json")
        assert r_vac.status_code == 200, r_vac.data
        assert Decimal(r_vac.data["total_monto"]) > Decimal("0")

        # 3. PRESTACIONES
        p_pr = ProcesoNominaExtrasalarial.objects.create(
            id_empresa=empresa_a,
            numero_proceso="EXT-PR-1",
            tipo_proceso="PRESTACIONES",
            fecha_proceso=timezone.now(),
            fecha_corte=date(2026, 12, 1),
        )
        r_pr = client_a.post(f"/api/nomina/procesos-nomina-extrasalarial/{p_pr.pk}/procesar/", {}, format="json")
        assert r_pr.status_code == 200, r_pr.data
        assert Decimal(r_pr.data["total_monto"]) > Decimal("0")

        # 4. LIQUIDACION (Art. 142 + Art. 92 + préstamo activo de 500)
        p_liq = ProcesoNominaExtrasalarial.objects.create(
            id_empresa=empresa_a,
            numero_proceso="EXT-LIQ-1",
            tipo_proceso="LIQUIDACION",
            fecha_proceso=timezone.now(),
            fecha_corte=date(2026, 12, 1),
        )
        r_liq = client_a.post(
            f"/api/nomina/procesos-nomina-extrasalarial/{p_liq.pk}/procesar/",
            {"despido_injustificado": True, "dias_vacaciones_pendientes": 5},
            format="json",
        )
        assert r_liq.status_code == 200, r_liq.data
        det_liq = NominaExtrasalarial.objects.get(id_proceso_extrasalarial=p_liq, id_empleado=emp)
        assert det_liq.deducciones == Decimal("500.0000")
        assert det_liq.monto_neto == det_liq.monto_calculado - Decimal("500.0000")

        # 5. BONO_ESPECIAL (monto explícito + fallback 15 días)
        p_bn = ProcesoNominaExtrasalarial.objects.create(
            id_empresa=empresa_a,
            numero_proceso="EXT-BN-1",
            tipo_proceso="BONO_ESPECIAL",
            fecha_proceso=timezone.now(),
            fecha_corte=date(2026, 12, 1),
        )
        r_bn = client_a.post(
            f"/api/nomina/procesos-nomina-extrasalarial/{p_bn.pk}/procesar/",
            {"monto_bono": "450.00"},
            format="json",
        )
        assert r_bn.status_code == 200, r_bn.data
        assert Decimal(r_bn.data["total_monto"]) == Decimal("450.0000")

        p_bn_fb = ProcesoNominaExtrasalarial.objects.create(
            id_empresa=empresa_a,
            numero_proceso="EXT-BN-FB",
            tipo_proceso="BONO_ESPECIAL",
            fecha_proceso=timezone.now(),
            fecha_corte=date(2026, 12, 1),
        )
        r_bn_fb = client_a.post(f"/api/nomina/procesos-nomina-extrasalarial/{p_bn_fb.pk}/procesar/", {}, format="json")
        assert r_bn_fb.status_code == 200
        assert Decimal(r_bn_fb.data["total_monto"]) == Decimal("3000.0000")

    def test_validaciones_y_rollback_por_mapeo_faltante(self, client_a, empresa_a):
        from apps.contabilidad.models import MapeoContable
        from apps.nomina.models import NominaExtrasalarial, ProcesoNominaExtrasalarial
        from apps.rrhh.models import Empleado

        # Sin empleados activos -> 400
        p_empty = ProcesoNominaExtrasalarial.objects.create(
            id_empresa=empresa_a,
            numero_proceso="EXT-ERR-1",
            tipo_proceso="AGUINALDO",
            fecha_proceso=timezone.now(),
            fecha_corte=date(2026, 12, 1),
        )
        assert client_a.post(f"/api/nomina/procesos-nomina-extrasalarial/{p_empty.pk}/procesar/").status_code == 400

        # Empleado sin salario -> 400
        emp = Empleado.objects.create(
            empresa=empresa_a,
            nombre="Luisa",
            apellido="Paz",
            cedula="V-19444555",
            fecha_ingreso=date(2024, 1, 1),
        )
        assert client_a.post(f"/api/nomina/procesos-nomina-extrasalarial/{p_empty.pk}/procesar/").status_code == 400

        # Con salario pero días inválidos o bono inválido -> 400
        emp.documento_json = {"salario_mensual": "3000.00"}
        emp.save(update_fields=["documento_json"])
        assert (
            client_a.post(
                f"/api/nomina/procesos-nomina-extrasalarial/{p_empty.pk}/procesar/",
                {"dias_utilidades": 5},
                format="json",
            ).status_code
            == 400
        )
        assert (
            client_a.post(
                f"/api/nomina/procesos-nomina-extrasalarial/{p_empty.pk}/procesar/",
                {"dias_utilidades": "abc"},
                format="json",
            ).status_code
            == 400
        )

        # Fecha ingreso posterior a fecha de corte -> 400
        p_futuro = ProcesoNominaExtrasalarial.objects.create(
            id_empresa=empresa_a,
            numero_proceso="EXT-FUT-1",
            tipo_proceso="AGUINALDO",
            fecha_proceso=timezone.now(),
            fecha_corte=date(2020, 1, 1),
        )
        assert client_a.post(f"/api/nomina/procesos-nomina-extrasalarial/{p_futuro.pk}/procesar/").status_code == 400

        # Validaciones por tipo: VACACIONES días<=0, LIQUIDACION vac<-1, BONO inválido/<=0, tipo inválido
        p_v0 = ProcesoNominaExtrasalarial.objects.create(
            id_empresa=empresa_a,
            numero_proceso="EXT-V0",
            tipo_proceso="VACACIONES",
            fecha_proceso=timezone.now(),
            fecha_corte=date(2026, 12, 1),
        )
        assert (
            client_a.post(
                f"/api/nomina/procesos-nomina-extrasalarial/{p_v0.pk}/procesar/",
                {"dias_vacaciones": 0},
                format="json",
            ).status_code
            == 400
        )
        p_l_neg = ProcesoNominaExtrasalarial.objects.create(
            id_empresa=empresa_a,
            numero_proceso="EXT-LNEG",
            tipo_proceso="LIQUIDACION",
            fecha_proceso=timezone.now(),
            fecha_corte=date(2026, 12, 1),
        )
        assert (
            client_a.post(
                f"/api/nomina/procesos-nomina-extrasalarial/{p_l_neg.pk}/procesar/",
                {"dias_vacaciones_pendientes": -1},
                format="json",
            ).status_code
            == 400
        )
        p_b_err = ProcesoNominaExtrasalarial.objects.create(
            id_empresa=empresa_a,
            numero_proceso="EXT-BERR",
            tipo_proceso="BONO_ESPECIAL",
            fecha_proceso=timezone.now(),
            fecha_corte=date(2026, 12, 1),
        )
        assert (
            client_a.post(
                f"/api/nomina/procesos-nomina-extrasalarial/{p_b_err.pk}/procesar/",
                {"monto_bono": "no-num"},
                format="json",
            ).status_code
            == 400
        )
        assert (
            client_a.post(
                f"/api/nomina/procesos-nomina-extrasalarial/{p_b_err.pk}/procesar/",
                {"monto_bono": "-10"},
                format="json",
            ).status_code
            == 400
        )
        p_tipo = ProcesoNominaExtrasalarial.objects.create(
            id_empresa=empresa_a,
            numero_proceso="EXT-TIPO",
            tipo_proceso="INVALIDO",
            fecha_proceso=timezone.now(),
            fecha_corte=date(2026, 12, 1),
        )
        assert client_a.post(f"/api/nomina/procesos-nomina-extrasalarial/{p_tipo.pk}/procesar/").status_code == 400

        # Rollback atómico (422) cuando contabilidad está activa sin mapeo NOMINA
        self._setup_contabilidad(empresa_a)
        MapeoContable.objects.filter(id_empresa=empresa_a, tipo_asiento="NOMINA").delete()
        r_422 = client_a.post(
            f"/api/nomina/procesos-nomina-extrasalarial/{p_empty.pk}/procesar/",
            {"dias_utilidades": 30},
            format="json",
        )
        assert r_422.status_code == 422
        p_empty.refresh_from_db()
        assert p_empty.estado == "EN_PROCESO"
        assert NominaExtrasalarial.objects.filter(id_proceso_extrasalarial=p_empty).count() == 0
