"""Tests integrales para la micro-app desacoplada Flota Patrimonial (Plan 10 · PR-10.11)."""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal
import uuid

import pytest
from django.test import override_settings
from rest_framework.test import APIClient

from apps.contabilidad.models import AsientoContable, CentroCosto
from apps.core import rls
from apps.core.models import CapabilityToken
from apps.core.services_onboarding import inicializar_empresa_operativa
from apps.despacho.models import Conductor, Vehiculo
from apps.flota.mcp import (
    MCP_TOOLS,
    flota_get_alertas,
    flota_get_tco_resumen,
    flota_get_unidades,
    flota_registrar_odometro,
)
from apps.flota.models import (
    CargaCombustible,
    DocumentoVehiculo,
    HistorialAsignacionConductor,
    LecturaOdometro,
    UnidadFlota,
)
from apps.flota.tasks import verificar_vencimientos_documentos_todos
from apps.gastos.models import Gasto
from apps.rrhh.models import Empleado

pytestmark = pytest.mark.django_db


def _auth_client(user) -> APIClient:
    c = APIClient()
    c.force_authenticate(user=user)
    return c


def _headers() -> dict[str, str]:
    return {"HTTP_IDEMPOTENCY_KEY": str(uuid.uuid4())}


def test_crud_unidad_y_vinculo_tms_y_centro_costo(empresa_a, user_a, moneda_usd):
    cli = _auth_client(user_a)
    veh = Vehiculo.objects.create(id_empresa=empresa_a, placa="A12BC3D", marca_modelo="Iveco Daily")
    cc = CentroCosto.objects.create(id_empresa=empresa_a, codigo="CC-LOG", nombre="Logística Flota")

    resp = cli.post(
        "/api/flota/unidades/",
        {
            "codigo": "FL-001",
            "placa": "A12BC3D",
            "marca": "Iveco",
            "modelo": "Daily 70C17",
            "anio": 2023,
            "tipo_unidad": "CAMION_350",
            "tipo_combustible": "DIESEL",
            "odometro_actual_km": "10000.00",
            "capacidad_tanque_litros": "90.00",
            "rendimiento_esperado_kml": "6.50",
            "tolerancia_rendimiento_pct": "20.00",
            "costo_adquisicion_usd": "42000.00",
            "intervalo_mantenimiento_km": 5000,
            "id_vehiculo_tms": str(veh.pk),
            "id_centro_costo": str(cc.pk),
        },
        format="json",
    )
    assert resp.status_code == 201, resp.json()
    data = resp.json()
    assert data["vehiculo_tms_placa"] == "A12BC3D"
    assert data["centro_costo_nombre"] == "Logística Flota"

    # Filtro y validación NUL
    assert cli.get("/api/flota/unidades/?estado=ACTIVA&tipo_unidad=CAMION_350").status_code == 200
    assert cli.get("/api/flota/unidades/?estado=ACTIVA\x00").status_code == 400

    # Soft delete y reactivación
    uid = data["id_unidad"]
    assert cli.delete(f"/api/flota/unidades/{uid}/").status_code == 204
    assert cli.get(f"/api/flota/unidades/{uid}/").status_code == 404
    assert cli.post(f"/api/flota/unidades/{uid}/activar/", {}, format="json").status_code == 200


def test_lectura_odometro_y_carga_combustible_kml_alertas_y_gasto_contable(empresa_a, user_a, moneda_usd):
    empresa_a.contabilidad_activa = True
    empresa_a.save(update_fields=["contabilidad_activa"])

    cli = _auth_client(user_a)
    cc = CentroCosto.objects.create(id_empresa=empresa_a, codigo="CC-FL1", nombre="Flota Caracas")
    unidad = UnidadFlota.objects.create(
        id_empresa=empresa_a,
        codigo="FL-010",
        placa="AB123CD",
        marca="Toyota",
        modelo="Hilux",
        odometro_actual_km=Decimal("50000.00"),
        capacidad_tanque_litros=Decimal("80.00"),
        rendimiento_esperado_kml=Decimal("8.00"),
        tolerancia_rendimiento_pct=Decimal("20.00"),
        id_centro_costo=cc,
    )

    # 1. Odómetro monótono via @action: rechaza retroceso, acepta avance
    bad_odo = cli.post(
        f"/api/flota/unidades/{unidad.pk}/registrar-odometro/",
        {"odometro_km": "49900.00"},
        format="json",
        **_headers(),
    )
    assert bad_odo.status_code == 400

    ok_odo = cli.post(
        f"/api/flota/unidades/{unidad.pk}/registrar-odometro/",
        {"odometro_km": "50100.00", "origen": "MANUAL"},
        format="json",
        **_headers(),
    )
    assert ok_odo.status_code == 201
    unidad.refresh_from_db()
    assert unidad.odometro_actual_km == Decimal("50100.00")

    # 2. Carga con aprobar_gasto_auto=True SIN mapeos R-CODE-11 => rollback atómico total
    r_fail = cli.post(
        "/api/flota/cargas-combustible/",
        {
            "id_unidad": str(unidad.pk),
            "fecha_carga": date.today().isoformat(),
            "litros": "50.00",
            "monto_total_usd": "25.00",
            "odometro_km": "50500.00",
            "generar_gasto": True,
            "aprobar_gasto_auto": True,
            "ambito": "FISCAL",
        },
        format="json",
    )
    assert r_fail.status_code == 400
    assert CargaCombustible.objects.filter(id_unidad=unidad).count() == 0
    assert Gasto.objects.filter(id_empresa=empresa_a).count() == 0

    # 3. Sembrar onboarding Día 1 => carga normal km/L + gasto aprobado con asiento y centro de costo
    inicializar_empresa_operativa(empresa_a)
    r_ok = cli.post(
        "/api/flota/cargas-combustible/",
        {
            "id_unidad": str(unidad.pk),
            "fecha_carga": date.today().isoformat(),
            "litros": "50.00",
            "precio_unitario_usd": "0.5000",
            "odometro_km": "50500.00",  # +400 km / 50L = 8.0 km/L (normal)
            "estacion_servicio": "E/S Las Mercedes",
            "numero_comprobante": "FAC-991",
            "generar_gasto": True,
            "aprobar_gasto_auto": True,
            "ambito": "FISCAL",
        },
        format="json",
    )
    assert r_ok.status_code == 201, r_ok.json()
    d_ok = r_ok.json()
    assert Decimal(d_ok["km_recorridos"]) == Decimal("400.00")
    assert Decimal(d_ok["rendimiento_kml"]) == Decimal("8.0000")
    assert Decimal(d_ok["monto_total_usd"]) == Decimal("25.00")
    assert d_ok["alerta_consumo"] is False
    assert d_ok["id_gasto"] is not None
    gasto = Gasto.objects.get(pk=d_ok["id_gasto"])
    assert gasto.estado_gasto == "CONTABILIZADO"
    assert gasto.id_centro_costo_id == cc.pk
    assert AsientoContable.objects.filter(id_empresa=empresa_a).exists()

    # 4. Carga anómala: bajo rendimiento (100 km / 90L = 1.11 km/L) + exceso sobre capacidad tanque (80L * 1.05)
    r_alerta = cli.post(
        "/api/flota/cargas-combustible/",
        {
            "id_unidad": str(unidad.pk),
            "fecha_carga": date.today().isoformat(),
            "litros": "90.00",
            "monto_total_usd": "45.00",
            "odometro_km": "50600.00",
            "generar_gasto": False,
        },
        format="json",
    )
    assert r_alerta.status_code == 201
    assert r_alerta.json()["alerta_consumo"] is True
    assert "capacidad del tanque" in r_alerta.json()["motivo_alerta"]
    assert "Rendimiento bajo" in r_alerta.json()["motivo_alerta"]
    assert cli.get("/api/flota/cargas-combustible/?alerta_consumo=true").json()["count"] == 1


def test_mantenimiento_ciclo_completo_sync_tms_y_tco(empresa_a, user_a, moneda_usd):
    inicializar_empresa_operativa(empresa_a)
    cli = _auth_client(user_a)
    veh = Vehiculo.objects.create(id_empresa=empresa_a, placa="T111TT", marca_modelo="Ford Cargo", estado="DISPONIBLE")
    unidad = UnidadFlota.objects.create(
        id_empresa=empresa_a,
        codigo="FL-020",
        placa="T111TT",
        marca="Ford",
        modelo="Cargo 815",
        odometro_actual_km=Decimal("80000.00"),
        intervalo_mantenimiento_km=5000,
        id_vehiculo_tms=veh,
    )

    cr = cli.post(
        "/api/flota/mantenimientos/",
        {
            "id_unidad": str(unidad.pk),
            "tipo": "PREVENTIVO",
            "titulo": "Cambio de aceite y filtros",
            "fecha_programada": date.today().isoformat(),
            "taller_externo": "Taller Central CA",
            "ambito": "GERENCIAL",
        },
        format="json",
    )
    assert cr.status_code == 201, cr.json()
    mid = cr.json()["id_mantenimiento"]

    # Iniciar => unidad EN_MANTENIMIENTO y vehículo TMS MANTENIMIENTO
    ini = cli.post(f"/api/flota/mantenimientos/{mid}/iniciar/", {}, format="json", **_headers())
    assert ini.status_code == 200
    assert ini.json()["estado"] == "EN_TALLER"
    unidad.refresh_from_db()
    veh.refresh_from_db()
    assert unidad.estado == "EN_MANTENIMIENTO"
    assert veh.estado == "MANTENIMIENTO"

    # Completar con gasto GERENCIAL aprobado y odómetro nuevo
    comp = cli.post(
        f"/api/flota/mantenimientos/{mid}/completar/",
        {
            "odometro_km": "80150.00",
            "costo_mano_obra_usd": "60.00",
            "costo_repuestos_usd": "140.00",
            "numero_factura": "MNT-55",
            "generar_gasto": True,
            "aprobar_gasto_auto": True,
        },
        format="json",
        **_headers(),
    )
    assert comp.status_code == 200, comp.json()
    cd = comp.json()
    assert cd["estado"] == "COMPLETADO"
    assert Decimal(cd["costo_total_usd"]) == Decimal("200.00")
    assert cd["id_gasto"] is not None
    assert Gasto.objects.get(pk=cd["id_gasto"]).ambito == "GERENCIAL"

    unidad.refresh_from_db()
    veh.refresh_from_db()
    assert unidad.estado == "ACTIVA"
    assert veh.estado == "DISPONIBLE"
    assert unidad.proximo_mantenimiento_km == Decimal("85150.00")

    # Documento prima + TCO de unidad y resumen flota (división segura con km == 0)
    DocumentoVehiculo.objects.create(
        id_empresa=empresa_a,
        id_unidad=unidad,
        tipo_documento="RCV",
        numero_documento="RCV-2026-01",
        fecha_vencimiento=date.today() + timedelta(days=10),
        dias_alerta_previa=30,
        costo_prima_usd=Decimal("120.00"),
    )
    cli.post("/api/flota/documentos/evaluar-vencimientos/", {}, format="json", **_headers())

    tco = cli.get(f"/api/flota/unidades/{unidad.pk}/tco/").json()
    assert Decimal(tco["costo_mantenimiento_usd"]) == Decimal("200.00")
    assert Decimal(tco["costo_documentos_usd"]) == Decimal("120.00")
    assert Decimal(tco["costo_total_operativo_usd"]) == Decimal("320.00")
    assert Decimal(tco["costo_por_km_usd"]) == Decimal("0.0000")
    assert tco["alertas"]["documentos_por_vencer"] == 1

    res = cli.get("/api/flota/unidades/tco-resumen/").json()
    assert res["total_unidades"] == 1
    assert Decimal(res["costo_total_operativo_usd"]) == Decimal("320.00")
    assert res["alertas_totales"]["documentos_por_vencer"] == 1

    # Segundo mantenimiento y cancelar
    cr2 = cli.post(
        "/api/flota/mantenimientos/",
        {
            "id_unidad": str(unidad.pk),
            "tipo": "CORRECTIVO",
            "titulo": "Revisión frenos",
            "fecha_programada": date.today().isoformat(),
        },
        format="json",
    )
    mid2 = cr2.json()["id_mantenimiento"]
    cli.post(f"/api/flota/mantenimientos/{mid2}/iniciar/", {}, format="json", **_headers())
    can = cli.post(f"/api/flota/mantenimientos/{mid2}/cancelar/", {}, format="json", **_headers())
    assert can.status_code == 200
    assert can.json()["estado"] == "CANCELADO"
    veh.refresh_from_db()
    assert veh.estado == "DISPONIBLE"


def test_asignacion_conductor_y_sync_tms_y_cron_documentos_rls(empresa_a, empresa_b, user_a, user_b, rls_test_role):
    cli_a = _auth_client(user_a)
    cli_b = _auth_client(user_b)
    veh_a = Vehiculo.objects.create(id_empresa=empresa_a, placa="ASG-100", marca_modelo="Chevrolet NHR")
    emp_rrhh = Empleado.objects.create(
        empresa=empresa_a,
        nombre="Carlos",
        apellido="Mendoza",
        cedula="V-14555666",
        fecha_ingreso=date.today(),
    )
    cond_tms = Conductor.objects.create(
        id_empresa=empresa_a,
        id_empleado=emp_rrhh,
        nombre_completo="Carlos Mendoza",
        cedula="V-14555666",
    )
    unidad_a = UnidadFlota.objects.create(
        id_empresa=empresa_a,
        codigo="FL-030",
        placa="ASG-100",
        marca="Chevrolet",
        modelo="NHR",
        odometro_actual_km=Decimal("12000.00"),
        id_vehiculo_tms=veh_a,
    )

    a1 = cli_a.post(
        f"/api/flota/unidades/{unidad_a.pk}/asignar-conductor/",
        {"id_conductor_tms": str(cond_tms.pk)},
        format="json",
        **_headers(),
    )
    assert a1.status_code == 201, a1.json()
    assert a1.json()["vigente"] is True
    assert a1.json()["conductor_nombre"] == "Carlos Mendoza"
    cond_tms.refresh_from_db()
    assert cond_tms.id_vehiculo_asignado_id == veh_a.pk

    # Reasignar cierra la primera asignación
    a2 = cli_a.post(
        "/api/flota/asignaciones/",
        {
            "id_unidad": str(unidad_a.pk),
            "conductor_nombre": "Luis Pérez",
            "conductor_cedula": "V-18999000",
            "fecha_inicio": "2026-12-01T10:00:00Z",
        },
        format="json",
    )
    assert a2.status_code == 201
    assert HistorialAsignacionConductor.objects.filter(id_unidad=unidad_a, vigente=True).count() == 1
    assert HistorialAsignacionConductor.objects.filter(id_unidad=unidad_a, vigente=False).count() == 1

    # Aislamiento multi-tenant B no ve ni accede a A
    assert cli_b.get("/api/flota/unidades/").json()["count"] == 0
    assert cli_b.get(f"/api/flota/unidades/{unidad_a.pk}/").status_code == 404

    # Documentos + tarea Celery bajo RLS fail-closed
    doc_vencido = DocumentoVehiculo.objects.create(
        id_empresa=empresa_a,
        id_unidad=unidad_a,
        tipo_documento="PERMISO_SADA",
        numero_documento="SADA-88",
        fecha_vencimiento=date.today() - timedelta(days=2),
    )
    doc_alerta = DocumentoVehiculo.objects.create(
        id_empresa=empresa_a,
        id_unidad=unidad_a,
        tipo_documento="PERMISO_RACDA",
        numero_documento="RACDA-99",
        fecha_vencimiento=date.today() + timedelta(days=5),
        dias_alerta_previa=15,
    )

    from django.db import connection

    with override_settings(RLS_ENABLED=True):
        if rls_test_role:
            with connection.cursor() as cur:
                cur.execute(f'SET ROLE "{rls_test_role}"')
        try:
            rls.apply_system_default()
            assert rls._get_current_context() == ("off", "")
            resultados = verificar_vencimientos_documentos_todos()
            assert any(
                r["empresa_id"] == str(empresa_a.pk) and r["vencidos"] == 1 and r["por_vencer"] == 1
                for r in resultados
            )
            assert rls._get_current_context() == ("off", "")
        finally:
            if rls_test_role:
                with connection.cursor() as cur:
                    cur.execute("RESET ROLE")
    rls.apply_system_default()

    doc_vencido.refresh_from_db()
    doc_alerta.refresh_from_db()
    assert doc_vencido.estado == "VENCIDO"
    assert doc_alerta.estado == "POR_VENCER"


def test_mcp_tools_flota_bajo_rls_y_aislamiento(empresa_a, empresa_b, rls_test_role):
    from django.db import connection

    assert len(MCP_TOOLS) == 4
    tok_a = str(
        CapabilityToken.objects.create(
            empresa=empresa_a,
            nombre="MCP Flota A",
            scopes=["flota:read", "flota:write"],
        ).token
    )
    u_a = UnidadFlota.objects.create(
        id_empresa=empresa_a,
        codigo="FL-M1",
        placa="MCP-101",
        marca="Toyota",
        modelo="Fortuner",
        odometro_actual_km=Decimal("5000.00"),
        proximo_mantenimiento_km=Decimal("5000.00"),
    )
    UnidadFlota.objects.create(
        id_empresa=empresa_b,
        codigo="FL-M2",
        placa="MCP-202",
        marca="Ford",
        modelo="Ranger",
    )
    DocumentoVehiculo.objects.create(
        id_empresa=empresa_a,
        id_unidad=u_a,
        tipo_documento="INSPECCION_INTT",
        numero_documento="INTT-1",
        fecha_vencimiento=date.today() - timedelta(days=1),
        estado="VENCIDO",
    )

    with override_settings(RLS_ENABLED=True):
        if rls_test_role:
            with connection.cursor() as cur:
                cur.execute(f'SET ROLE "{rls_test_role}"')
        try:
            rls.apply_system_default()
            assert rls._get_current_context() == ("off", "")

            unidades = flota_get_unidades(tok_a, str(empresa_a.pk), estado="ACTIVA")
            assert [u["placa"] for u in unidades] == ["MCP-101"]

            tco = flota_get_tco_resumen(tok_a, str(empresa_a.pk))
            assert tco["total_unidades"] == 1

            alertas = flota_get_alertas(tok_a, str(empresa_a.pk))
            assert len(alertas["documentos"]) == 1
            assert len(alertas["mantenimiento_km"]) == 1

            odo_res = flota_registrar_odometro(tok_a, str(empresa_a.pk), str(u_a.pk), "5500.00", "GPS sync")
            assert odo_res["ok"] is True
            assert odo_res["odometro_km"] == "5500.00"
            if rls_test_role or not rls.current_role_bypasses_rls():
                assert LecturaOdometro.objects.filter(id_unidad=u_a).count() == 0  # fail-closed tras salir

            bad_uuid = flota_registrar_odometro(tok_a, str(empresa_a.pk), "not-a-uuid", "5600.00")
            assert bad_uuid["ok"] is False

            bad_odo = flota_registrar_odometro(tok_a, str(empresa_a.pk), str(u_a.pk), "1000.00")
            assert bad_odo["ok"] is False

            with pytest.raises(PermissionError):
                flota_get_unidades(tok_a, str(empresa_b.pk))
            assert rls._get_current_context() == ("off", "")
        finally:
            if rls_test_role:
                with connection.cursor() as cur:
                    cur.execute("RESET ROLE")
    rls.apply_system_default()


def test_flota_endpoints_adicionales_y_validaciones(empresa_a, empresa_b, user_a, moneda_usd):
    """Cubre ViewSets directos, filtros, validaciones clean() y TCO con rango de fechas."""
    from django.core.exceptions import ValidationError as DjangoValidationError

    inicializar_empresa_operativa(empresa_a)
    cli = _auth_client(user_a)
    u_a = UnidadFlota.objects.create(
        id_empresa=empresa_a,
        codigo="FL-X1",
        placa="X1-001",
        marca="Isuzu",
        modelo="NPR",
        odometro_actual_km=Decimal("2000.00"),
    )
    veh_b = Vehiculo.objects.create(id_empresa=empresa_b, placa="B-999", marca_modelo="Ajeno")

    # clean() cross-tenant en UnidadFlota
    u_bad = UnidadFlota(
        id_empresa=empresa_a,
        codigo="FL-BAD",
        placa="BAD-1",
        marca="X",
        modelo="Y",
        id_vehiculo_tms=veh_b,
    )
    with pytest.raises(DjangoValidationError):
        u_bad.full_clean()

    # POST directo /lecturas-odometro/ y rechazo retroceso + filtros UUID inválidos
    r_odo = cli.post(
        "/api/flota/lecturas-odometro/",
        {
            "id_unidad": str(u_a.pk),
            "fecha_lectura": "2026-12-01T12:00:00Z",
            "odometro_km": "2250.00",
            "origen": "MANUAL",
        },
        format="json",
    )
    assert r_odo.status_code == 201
    assert (
        cli.post(
            "/api/flota/lecturas-odometro/",
            {
                "id_unidad": str(u_a.pk),
                "fecha_lectura": "2026-12-01T12:00:00Z",
                "odometro_km": "1500.00",
            },
            format="json",
        ).status_code
        == 400
    )

    assert cli.get(f"/api/flota/lecturas-odometro/?id_unidad={u_a.pk}").json()["count"] == 1
    assert cli.get("/api/flota/lecturas-odometro/?id_unidad=bad").status_code == 400
    assert cli.get(f"/api/flota/documentos/?id_unidad={u_a.pk}&estado=VIGENTE").status_code == 200
    assert cli.get(f"/api/flota/asignaciones/?id_unidad={u_a.pk}&vigente=true").status_code == 200
    assert cli.get(f"/api/flota/mantenimientos/?id_unidad={u_a.pk}&estado=COMPLETADO").status_code == 200
    assert (
        cli.get(f"/api/flota/unidades/{u_a.pk}/tco/?fecha_desde=2026-01-01&fecha_hasta=2026-12-31").status_code == 200
    )
    assert cli.get("/api/flota/unidades/tco-resumen/?fecha_desde=bad-date").status_code == 400
    assert cli.get(f"/api/flota/unidades/tco-resumen/?empresa={empresa_a.pk}").status_code == 200
    assert cli.get(f"/api/flota/unidades/tco-resumen/?empresa={empresa_b.pk}").status_code == 400

    # TCO con combustible (km > 0 => costo_por_km > 0) y PATCH serializer _empresa_efectiva
    cli.post(
        "/api/flota/cargas-combustible/",
        {
            "id_unidad": str(u_a.pk),
            "fecha_carga": date.today().isoformat(),
            "litros": "25.00",
            "monto_total_usd": "20.00",
            "odometro_km": "2500.00",
            "estacion_servicio": "PDV Norte",
            "generar_gasto": True,
            "aprobar_gasto_auto": True,
        },
        format="json",
    )
    tco_km = cli.get(f"/api/flota/unidades/{u_a.pk}/tco/").json()
    assert Decimal(tco_km["km_recorridos"]) > 0
    assert Decimal(tco_km["costo_por_km_usd"]) > 0
    assert cli.patch(f"/api/flota/unidades/{u_a.pk}/", {"color": "Azul"}, format="json").status_code == 200


def test_cobertura_completa_flota_modelos_servicios_y_errores(empresa_a, empresa_b, user_a, moneda_usd):
    """Cubre clean()/str() de todos los modelos, validadores de serializer, errores de servicio y acciones."""
    from django.core.exceptions import ValidationError as DjangoValidationError

    from apps.compras.models import FacturaCompra
    from apps.cuentas_por_pagar.models import CuentaPorPagar
    from apps.finanzas.models import Moneda
    from apps.flota.models import DocumentoVehiculo as DocModel
    from apps.flota.models import MantenimientoVehiculo
    from apps.flota.serializers import (
        CargaCombustibleSerializer,
        DocumentoVehiculoSerializer,
        HistorialAsignacionConductorSerializer,
        LecturaOdometroSerializer,
        MantenimientoVehiculoSerializer,
        UnidadFlotaSerializer,
    )
    from apps.flota.services import (
        FlotaError,
        asignar_conductor,
        completar_mantenimiento,
        evaluar_vencimientos_documentos,
        iniciar_mantenimiento,
        registrar_carga_combustible,
        registrar_lectura_odometro,
    )
    from apps.gastos.models import CategoriaGasto
    from apps.proveedores.models import Proveedor

    inicializar_empresa_operativa(empresa_a)
    cli = _auth_client(user_a)

    ves = Moneda.objects.filter(codigo_iso="VES").first() or Moneda.objects.create(
        codigo_iso="VES", nombre="Bolívar", simbolo="Bs"
    )
    cc_a = CentroCosto.objects.create(id_empresa=empresa_a, codigo="CCA", nombre="CC A")
    cc_b = CentroCosto.objects.create(id_empresa=empresa_b, codigo="CCB", nombre="CC B")
    emp_a = Empleado.objects.create(
        empresa=empresa_a, nombre="Ana", apellido="López", cedula="V-10001", fecha_ingreso=date.today()
    )
    emp_b = Empleado.objects.create(
        empresa=empresa_b, nombre="Eva", apellido="Díaz", cedula="V-20002", fecha_ingreso=date.today()
    )
    prov_a = Proveedor.objects.create(id_empresa=empresa_a, razon_social="Taller A", rif="J-11111111-1")
    prov_b = Proveedor.objects.create(id_empresa=empresa_b, razon_social="Taller B", rif="J-22222222-2")
    cat_b = CategoriaGasto.objects.create(id_empresa=empresa_b, nombre_categoria="Cat Ajena")
    gasto_b = Gasto.objects.create(
        id_empresa=empresa_b,
        fecha_gasto=date.today(),
        descripcion="Ajeno",
        monto=Decimal("10.00"),
        id_moneda=moneda_usd,
        id_categoria_gasto=cat_b,
    )
    fc_b = FacturaCompra.objects.create(
        id_empresa=empresa_b,
        numero_factura="FCB-1",
        fecha_emision=date.today(),
        monto_total=Decimal("10.00"),
        id_proveedor=prov_b,
    )
    cxp_b = CuentaPorPagar.objects.create(
        id_empresa=empresa_b,
        id_proveedor=prov_b,
        fecha_emision=date.today(),
        fecha_vencimiento=date.today(),
        monto_total=Decimal("10.00"),
        monto_pendiente=Decimal("10.00"),
    )
    veh_b = Vehiculo.objects.create(id_empresa=empresa_b, placa="VB-1", marca_modelo="Veh B")
    cond_b = Conductor.objects.create(id_empresa=empresa_b, nombre_completo="Cond B", cedula="V-999")

    u_a = UnidadFlota.objects.create(
        id_empresa=empresa_a,
        codigo="FL-Z1",
        placa="Z1-111",
        marca="Toyota",
        modelo="Corolla",
        odometro_actual_km=Decimal("1000.00"),
        id_centro_costo=cc_a,
    )
    u_b = UnidadFlota.objects.create(
        id_empresa=empresa_b,
        codigo="FL-Z2",
        placa="Z2-222",
        marca="Ford",
        modelo="Fiesta",
        odometro_actual_km=Decimal("1000.00"),
    )

    # __str__ y clean() cross-tenant de todos los modelos
    assert "Z1-111" in str(u_a)
    for kw in ({"id_centro_costo": cc_b}, {"id_empleado_asignado": emp_b}):
        with pytest.raises(DjangoValidationError):
            UnidadFlota(id_empresa=empresa_a, codigo="ERR", placa="ERR", marca="X", modelo="Y", **kw).full_clean()

    lec = LecturaOdometro(
        id_empresa=empresa_a, id_unidad=u_a, fecha_lectura="2026-12-01T10:00:00Z", odometro_km=Decimal("1000.00")
    )
    assert "1000.00" in str(lec)
    with pytest.raises(DjangoValidationError):
        LecturaOdometro(
            id_empresa=empresa_a, id_unidad=u_b, fecha_lectura="2026-12-01T10:00:00Z", odometro_km=Decimal("10.00")
        ).full_clean()

    carg = CargaCombustible(
        id_empresa=empresa_a,
        id_unidad=u_a,
        fecha_carga=date.today(),
        litros=Decimal("10.00"),
        odometro_km=Decimal("1050.00"),
    )
    assert "10.00L" in str(carg)
    for kw in ({"id_unidad": u_b}, {"id_unidad": u_a, "id_gasto": gasto_b}):
        with pytest.raises(DjangoValidationError):
            CargaCombustible(
                id_empresa=empresa_a,
                fecha_carga=date.today(),
                litros=Decimal("10.00"),
                odometro_km=Decimal("10.00"),
                **kw,
            ).full_clean()

    mant_a = MantenimientoVehiculo.objects.create(
        id_empresa=empresa_a, id_unidad=u_a, titulo="Afinación", fecha_programada=date.today()
    )
    assert "Afinación" in str(mant_a)
    for kw in (
        {"id_unidad": u_b},
        {"id_unidad": u_a, "id_proveedor": prov_b},
        {"id_unidad": u_a, "id_gasto": gasto_b},
        {"id_unidad": u_a, "id_factura_compra": fc_b},
        {"id_unidad": u_a, "id_cuenta_por_pagar": cxp_b},
    ):
        with pytest.raises(DjangoValidationError):
            MantenimientoVehiculo(id_empresa=empresa_a, titulo="Bad", fecha_programada=date.today(), **kw).full_clean()

    doc_vig = DocModel.objects.create(
        id_empresa=empresa_a,
        id_unidad=u_a,
        tipo_documento="RCV",
        numero_documento="RCV-VIG",
        fecha_vencimiento=date.today() + timedelta(days=90),
        estado="POR_VENCER",
    )
    assert "RCV-VIG" not in "" and "RCV" in str(doc_vig)
    with pytest.raises(DjangoValidationError):
        DocModel(
            id_empresa=empresa_a,
            id_unidad=u_b,
            tipo_documento="RCV",
            numero_documento="X",
            fecha_vencimiento=date.today(),
        ).full_clean()
    res_ev = evaluar_vencimientos_documentos(empresa_a)
    assert res_ev["evaluados"] == 1
    doc_vig.refresh_from_db()
    assert doc_vig.estado == "VIGENTE"

    asig_ok = asignar_conductor(u_a, id_empleado=emp_a)
    assert "Vigente" in str(asig_ok)
    asig_ok.vigente = False
    assert "Cerrada" in str(asig_ok)
    for kw in (
        {"id_unidad": u_b},
        {"id_unidad": u_a, "id_empleado": emp_b},
        {"id_unidad": u_a, "id_conductor_tms": cond_b},
    ):
        with pytest.raises(DjangoValidationError):
            HistorialAsignacionConductor(
                id_empresa=empresa_a, conductor_nombre="Bad", fecha_inicio="2026-12-01T10:00:00Z", **kw
            ).full_clean()

    # Validación directa de serializers cross-tenant
    class _FakeReq:
        user = user_a

    ctx = {"request": _FakeReq()}
    with pytest.raises(Exception):
        UnidadFlotaSerializer(context=ctx).validate({"id_vehiculo_tms": veh_b})
    with pytest.raises(Exception):
        UnidadFlotaSerializer(context=ctx).validate({"id_centro_costo": cc_b})
    with pytest.raises(Exception):
        UnidadFlotaSerializer(context=ctx).validate({"id_empleado_asignado": emp_b})
    with pytest.raises(Exception):
        LecturaOdometroSerializer(context=ctx).validate({"id_unidad": u_b})
    with pytest.raises(Exception):
        CargaCombustibleSerializer(context=ctx).validate({"id_unidad": u_b})
    with pytest.raises(Exception):
        CargaCombustibleSerializer(context=ctx).validate({"id_unidad": u_a, "id_categoria_gasto": cat_b})
    with pytest.raises(Exception):
        CargaCombustibleSerializer(context=ctx).validate({"id_unidad": u_a, "id_proveedor": prov_b})
    with pytest.raises(Exception):
        MantenimientoVehiculoSerializer(context=ctx).validate({"id_unidad": u_b})
    with pytest.raises(Exception):
        MantenimientoVehiculoSerializer(context=ctx).validate({"id_unidad": u_a, "id_proveedor": prov_b})
    with pytest.raises(Exception):
        MantenimientoVehiculoSerializer(context=ctx).validate({"id_unidad": u_a, "id_factura_compra": fc_b})
    with pytest.raises(Exception):
        MantenimientoVehiculoSerializer(context=ctx).validate({"id_unidad": u_a, "id_cuenta_por_pagar": cxp_b})
    with pytest.raises(Exception):
        DocumentoVehiculoSerializer(context=ctx).validate({"id_unidad": u_b})
    with pytest.raises(Exception):
        HistorialAsignacionConductorSerializer(context=ctx).validate({"id_unidad": u_b})

    # Errores de servicio y rutas de acciones ViewSet
    with pytest.raises(FlotaError):
        registrar_lectura_odometro(u_a, odometro_km=Decimal("-1"))
    with pytest.raises(FlotaError):
        registrar_carga_combustible(u_a, fecha_carga=date.today(), litros=Decimal("0"), odometro_km=Decimal("1000"))
    with pytest.raises(FlotaError):
        registrar_carga_combustible(u_a, fecha_carga=date.today(), litros=Decimal("10"), odometro_km=Decimal("500"))
    with pytest.raises(FlotaError):
        registrar_carga_combustible(
            u_a,
            fecha_carga=date.today(),
            litros=Decimal("10"),
            odometro_km=Decimal("1100"),
            monto_total_usd=Decimal("-5"),
        )
    with pytest.raises(FlotaError):
        registrar_carga_combustible(
            u_a,
            fecha_carga=date.today(),
            litros=Decimal("10"),
            odometro_km=Decimal("1100"),
            monto_total_usd=Decimal("5"),
            tasa_cambio=Decimal("0"),
        )

    # Carga en VES (no USD)
    c_ves = registrar_carga_combustible(
        u_a,
        fecha_carga=date.today(),
        litros=Decimal("10.00"),
        odometro_km=Decimal("1080.00"),
        monto_total_usd=Decimal("10.00"),
        id_moneda=ves,
        tasa_cambio=Decimal("45.000000"),
        generar_gasto=True,
    )
    assert c_ves.id_gasto is not None

    # Acciones error / idempotencia / FKs en views.py
    assert (
        cli.post(
            f"/api/flota/unidades/{u_a.pk}/asignar-conductor/",
            {"id_empleado": str(emp_b.pk)},
            format="json",
            **_headers(),
        ).status_code
        == 400
    )
    assert (
        cli.post(
            f"/api/flota/unidades/{u_a.pk}/asignar-conductor/",
            {"id_conductor_tms": str(cond_b.pk)},
            format="json",
            **_headers(),
        ).status_code
        == 400
    )
    assert (
        cli.post(f"/api/flota/unidades/{u_a.pk}/asignar-conductor/", {}, format="json", **_headers()).status_code
        == 400
    )
    assert (
        cli.post(
            f"/api/flota/unidades/{u_a.pk}/asignar-conductor/", {"id_empleado": emp_a.pk}, format="json", **_headers()
        ).status_code
        == 201
    )
    assert (
        cli.post(
            "/api/flota/asignaciones/",
            {"id_unidad": str(u_a.pk), "conductor_nombre": "", "fecha_inicio": "2026-12-01T10:00:00Z"},
            format="json",
        ).status_code
        == 400
    )

    cat_a = CategoriaGasto.objects.create(id_empresa=empresa_a, nombre_categoria="Mant Externo A")
    iniciar_mantenimiento(mant_a)
    with pytest.raises(FlotaError):
        iniciar_mantenimiento(mant_a)  # ya EN_TALLER
    assert (
        cli.post(f"/api/flota/mantenimientos/{mant_a.pk}/iniciar/", {}, format="json", **_headers()).status_code == 400
    )
    assert (
        cli.post(
            f"/api/flota/mantenimientos/{mant_a.pk}/completar/",
            {"id_proveedor": str(prov_b.pk)},
            format="json",
            **_headers(),
        ).status_code
        == 400
    )
    assert (
        cli.post(
            f"/api/flota/mantenimientos/{mant_a.pk}/completar/",
            {"id_categoria_gasto": str(cat_b.pk)},
            format="json",
            **_headers(),
        ).status_code
        == 400
    )
    assert (
        cli.post(
            f"/api/flota/mantenimientos/{mant_a.pk}/completar/",
            {"id_moneda": str(uuid.uuid4())},
            format="json",
            **_headers(),
        ).status_code
        == 400
    )
    assert (
        cli.post(
            f"/api/flota/mantenimientos/{mant_a.pk}/completar/",
            {
                "odometro_km": "1120.00",
                "costo_mano_obra_usd": "30.00",
                "costo_repuestos_usd": "20.00",
                "id_proveedor": str(prov_a.pk),
                "id_categoria_gasto": str(cat_a.pk),
                "id_moneda": str(ves.pk),
                "tasa_cambio": "45.000000",
                "generar_gasto": True,
            },
            format="json",
            **_headers(),
        ).status_code
        == 200
    )
    with pytest.raises(FlotaError):
        completar_mantenimiento(mant_a)  # ya COMPLETADO
    assert (
        cli.post(f"/api/flota/mantenimientos/{mant_a.pk}/cancelar/", {}, format="json", **_headers()).status_code
        == 400
    )
