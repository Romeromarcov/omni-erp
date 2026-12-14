"""Tests integrales de Ola 2A: Día 1 autónomo, SoD/aprobaciones, search_fields, ACL documental y servicio_cliente."""

from datetime import timedelta
from decimal import Decimal

import pytest
from django.core.management import call_command
from django.utils import timezone
from rest_framework.test import APIClient

from apps.almacenes.models import Almacen
from apps.compras.models import DetalleOrdenCompra, OrdenCompra
from apps.contabilidad.models import AsientoContable, DiarioContable, PlanCuentas
from apps.core.models import (
    Contacto,
    Departamento,
    Empresa,
    Roles,
    Sucursal,
    UsuarioRoles,
    Usuarios,
)
from apps.core.permissions import tiene_permiso_admin_empresa
from apps.crm.models import Cliente
from apps.cuentas_por_cobrar.models import CuentaPorCobrar
from apps.cuentas_por_pagar.models import CuentaPorPagar
from apps.finanzas.models import Caja, MetodoPago, Moneda, MonedaEmpresaActiva
from apps.gastos.models import CategoriaGasto, DetalleGasto, Gasto
from apps.gestion_aprobaciones.models import (
    FlujoAprobacion,
    RegistroAprobacion,
    SolicitudAprobacion,
    TipoAprobacion,
)
from apps.gestion_documental.models import Carpeta, Documento, PermisoDocumento
from apps.inventario.models import CategoriaProducto, Producto, StockActual, UnidadMedida
from apps.proveedores.models import Proveedor
from apps.saas.models import Plan, Suscripcion
from apps.servicio_cliente.models import CategoriaTicket, TicketSoporte
from apps.ventas.models import DevolucionVenta, FacturaFiscal, Pedido


def _client_for(user):
    client = APIClient()
    client.force_authenticate(user=user)
    return client


def _results(data):
    return data["results"] if isinstance(data, dict) and "results" in data else data


def _crear_usuario_en_empresa(username: str, empresa: Empresa, *, rol_nombre: str | None = None):
    user = Usuarios.objects.create_user(
        username=username,
        email=f"{username}@test.local",
        password="TestPassword123!",
        is_active=True,
        is_staff=False,
        es_superusuario_omni=False,
    )
    user.empresas.add(empresa)
    if rol_nombre:
        rol, _ = Roles.objects.get_or_create(id_empresa=empresa, nombre_rol=rol_nombre)
        UsuarioRoles.objects.get_or_create(id_usuario=user, id_rol=rol)
    return user


# ─────────────────────────────────────────────────────────────────────────────
# 1. Go-Live Día 1 Autónomo
# ─────────────────────────────────────────────────────────────────────────────


@pytest.mark.django_db
class TestDia1Autonomo:
    def test_seed_planes_y_metodos_base_idempotente(self):
        Plan.objects.all().delete()
        MetodoPago.objects.filter(empresa__isnull=True).delete()

        call_command("seed_planes_y_metodos_base")
        assert Plan.objects.count() == 4
        assert MetodoPago.objects.filter(empresa__isnull=True, es_generico=True, es_publico=True).count() >= 8

        # Personalización en plan existente no se sobrescribe si ya tiene módulos;
        # si un plan tenía modulos_permitidos vacío, se completan.
        starter = Plan.objects.get(nombre="Starter")
        starter.precio_mensual = Decimal("39.00")
        starter.modulos_permitidos = []
        starter.save()

        call_command("seed_planes_y_metodos_base")
        starter.refresh_from_db()
        assert starter.precio_mensual == Decimal("39.00")
        assert "ventas" in starter.modulos_permitidos
        assert Plan.objects.count() == 4

    def test_signup_autosiembra_si_no_hay_planes_y_503_si_todos_inactivos(self):
        Plan.objects.all().delete()
        client = APIClient()
        resp = client.post(
            "/api/saas/signup/",
            {
                "empresa_nombre_legal": "Autoseed S.A.",
                "username": "founder_auto",
                "email": "auto@test.local",
                "password": "PasswordFuerte2026!",
                "codigo_pais": "CO",
                "perfil_operativo": "MICROAPP_STANDALONE",
            },
            format="json",
        )
        assert resp.status_code == 201
        assert resp.data["codigo_pais"] == "CO"
        assert resp.data["perfil_operativo"] == "MICROAPP_STANDALONE"

        emp = Empresa.objects.get(pk=resp.data["empresa_id"])
        founder = Usuarios.objects.get(pk=resp.data["usuario_id"])
        assert emp.pais_codigo_iso == "CO"
        assert emp.id_moneda_pais.codigo_iso == "COP"
        assert founder.id_sucursal_predeterminada is not None
        assert founder.sucursales.filter(pk=founder.id_sucursal_predeterminada_id).exists()
        assert not founder.is_staff
        assert not founder.es_superusuario_omni
        assert tiene_permiso_admin_empresa(founder, emp)
        assert Suscripcion.objects.filter(id_empresa=emp, estado="TRIAL").exists()

        # Si existen planes pero todos están inactivos -> 503
        Plan.objects.update(activo=False)
        resp_503 = client.post(
            "/api/saas/signup/",
            {
                "empresa_nombre_legal": "Bloqueada S.A.",
                "username": "founder_503",
                "email": "f503@test.local",
                "password": "PasswordFuerte2026!",
            },
            format="json",
        )
        assert resp_503.status_code == 503

    def test_signup_soporta_generic_y_espana(self):
        call_command("seed_planes_y_metodos_base")
        client = APIClient()
        resp_gen = client.post(
            "/api/saas/signup/",
            {
                "empresa_nombre_legal": "Global Corp",
                "username": "founder_gen",
                "email": "gen@test.local",
                "password": "PasswordFuerte2026!",
                "codigo_pais": "GENERIC",
                "perfil_operativo": "ERP_COMPLETO",
            },
            format="json",
        )
        assert resp_gen.status_code == 201
        assert resp_gen.data["codigo_pais"] == "GEN"

    def test_usuario_roles_viewset_crud_y_aislamiento(self, empresa_a, empresa_b, user_b):
        admin_a = _crear_usuario_en_empresa("admin_ur_a", empresa_a, rol_nombre="Administrador")
        op_a = _crear_usuario_en_empresa("op_ur_a", empresa_a, rol_nombre="Operador")
        rol_vendedor_a = Roles.objects.create(id_empresa=empresa_a, nombre_rol="Vendedor")
        rol_b = Roles.objects.create(id_empresa=empresa_b, nombre_rol="Vendedor B")
        rol_global = Roles.objects.create(id_empresa=None, nombre_rol="Global Test")

        client_admin = _client_for(admin_a)
        # Asignar rol propio a usuario propio -> 201
        resp_post = client_admin.post(
            "/api/core/usuario-roles/",
            {"id_usuario": str(op_a.pk), "id_rol": str(rol_vendedor_a.pk)},
            format="json",
        )
        assert resp_post.status_code == 201
        ur_id = resp_post.data["id_usuario_rol"]

        # Duplicado -> 400
        resp_dup = client_admin.post(
            "/api/core/usuario-roles/",
            {"id_usuario": str(op_a.pk), "id_rol": str(rol_vendedor_a.pk)},
            format="json",
        )
        assert resp_dup.status_code == 400

        # Cross-tenant usuario B con rol A -> 400/403
        resp_cross_u = client_admin.post(
            "/api/core/usuario-roles/",
            {"id_usuario": str(user_b.pk), "id_rol": str(rol_vendedor_a.pk)},
            format="json",
        )
        assert resp_cross_u.status_code in (400, 403)

        # Cross-tenant rol B -> 400/403
        resp_cross_r = client_admin.post(
            "/api/core/usuario-roles/",
            {"id_usuario": str(op_a.pk), "id_rol": str(rol_b.pk)},
            format="json",
        )
        assert resp_cross_r.status_code in (400, 403)

        # Rol global no asignable por admin de tenant -> 403
        resp_global = client_admin.post(
            "/api/core/usuario-roles/",
            {"id_usuario": str(op_a.pk), "id_rol": str(rol_global.pk)},
            format="json",
        )
        assert resp_global.status_code == 403

        # Operador no admin no puede asignar ni revocar -> 403
        client_op = _client_for(op_a)
        assert (
            client_op.post(
                "/api/core/usuario-roles/",
                {"id_usuario": str(op_a.pk), "id_rol": str(rol_vendedor_a.pk)},
                format="json",
            ).status_code
            == 403
        )
        assert client_op.delete(f"/api/core/usuario-roles/{ur_id}/").status_code == 403

        # Admin revoca -> 204
        assert client_admin.delete(f"/api/core/usuario-roles/{ur_id}/").status_code == 204

    def test_empresa_id_moneda_pais_editable_antes_de_primer_asiento(self, empresa_a, moneda_usd):
        admin_a = _crear_usuario_en_empresa("admin_moneda", empresa_a, rol_nombre="Administrador")
        mon_cop, _ = Moneda.objects.get_or_create(
            codigo_iso="COP",
            defaults={"nombre": "Peso Colombiano", "simbolo": "$", "es_publica": True, "pais_codigo_iso": "CO"},
        )
        mon_ves, _ = Moneda.objects.get_or_create(
            codigo_iso="VES",
            defaults={"nombre": "Bolívar", "simbolo": "Bs.", "es_publica": True, "pais_codigo_iso": "VE"},
        )
        empresa_a.pais_codigo_iso = "CO"
        empresa_a.id_moneda_base = moneda_usd
        empresa_a.id_moneda_pais = mon_ves
        empresa_a.save()

        client = _client_for(admin_a)
        # 0 asientos -> se permite cambiar id_moneda_pais a COP
        resp_ok = client.patch(
            f"/api/core/empresas/{empresa_a.pk}/",
            {"id_moneda_pais": str(mon_cop.pk), "pais_codigo_iso": "CO"},
            format="json",
        )
        assert resp_ok.status_code == 200
        empresa_a.refresh_from_db()
        assert empresa_a.id_moneda_pais_id == mon_cop.pk
        assert MonedaEmpresaActiva.objects.filter(empresa=empresa_a, moneda=mon_cop, activa=True).exists()

        # Al existir >= 1 AsientoContable, se bloquea el cambio de moneda/país
        hoy = timezone.localdate()
        diario = DiarioContable.objects.create(
            id_empresa=empresa_a, codigo="DIARIO-1", nombre="Diario General", tipo="GENERAL"
        )
        AsientoContable.objects.create(
            id_empresa=empresa_a,
            id_diario=diario,
            numero_asiento="AS-001",
            fecha_asiento=hoy,
            descripcion="Asiento inicial",
            estado_asiento="BORRADOR",
        )
        resp_blk = client.patch(
            f"/api/core/empresas/{empresa_a.pk}/",
            {"id_moneda_pais": str(mon_ves.pk), "pais_codigo_iso": "VE"},
            format="json",
        )
        assert resp_blk.status_code == 400

    def test_dashboard_kpis_y_stats_reales_y_aislados(self, empresa_a, empresa_b, user_a, user_b, moneda_usd):
        hoy = timezone.localdate()
        cli_a = Cliente.objects.create(id_empresa=empresa_a, razon_social="Cliente A", rif="J-10000001-1")
        cli_b = Cliente.objects.create(id_empresa=empresa_b, razon_social="Cliente B", rif="J-20000002-2")

        FacturaFiscal.objects.create(
            id_empresa=empresa_a,
            id_cliente=cli_a,
            numero_control="00-1",
            numero_factura="F-001",
            fecha_emision=hoy,
            monto_total=Decimal("250.50"),
            id_moneda=moneda_usd,
            estado="EMITIDA",
        )
        FacturaFiscal.objects.create(
            id_empresa=empresa_b,
            id_cliente=cli_b,
            numero_control="00-9",
            numero_factura="F-009",
            fecha_emision=hoy,
            monto_total=Decimal("9999.00"),
            id_moneda=moneda_usd,
            estado="EMITIDA",
        )
        CuentaPorCobrar.objects.create(
            empresa=empresa_a,
            cliente=cli_a,
            monto=Decimal("120.25"),
            fecha_emision=hoy,
            fecha_vencimiento=hoy + timedelta(days=15),
            estado="pendiente",
        )
        prov_a = Proveedor.objects.create(id_empresa=empresa_a, razon_social="Prov A", rif="J-30000003-3")
        CuentaPorPagar.objects.create(
            id_empresa=empresa_a,
            id_proveedor=prov_a,
            monto_total=Decimal("80.00"),
            monto_pendiente=Decimal("60.00"),
            fecha_emision=hoy,
            fecha_vencimiento=hoy + timedelta(days=10),
            estado="PARCIAL",
        )
        Caja.objects.create(
            empresa=empresa_a,
            nombre="Caja A",
            tipo_caja="REGISTRADORA",
            moneda=moneda_usd,
            saldo_actual=Decimal("500.00"),
        )
        cat = CategoriaProducto.objects.create(id_empresa=empresa_a, nombre_categoria="General")
        um = UnidadMedida.objects.create(id_empresa=empresa_a, nombre="Unidad", abreviatura="UND")
        prod = Producto.objects.create(
            id_empresa=empresa_a,
            nombre_producto="Filtro",
            sku="FLT-1",
            id_categoria=cat,
            id_unidad_medida_base=um,
            id_moneda_precio=moneda_usd,
            costo_promedio=Decimal("10.00"),
            punto_reorden=Decimal("5.00"),
        )
        suc = Sucursal.objects.create(id_empresa=empresa_a, nombre="S1", codigo_sucursal="S1-KPI")
        alm = Almacen.objects.create(
            id_empresa=empresa_a, nombre_almacen="A1", codigo_almacen="A1-KPI", id_sucursal=suc
        )
        StockActual.objects.create(
            id_empresa=empresa_a,
            id_producto=prod,
            id_almacen=alm,
            cantidad_disponible=Decimal("3.00"),
            cantidad_minima=Decimal("5.00"),
        )

        client_a = _client_for(user_a)
        resp_kpi = client_a.get("/api/core/dashboard/kpis/")
        assert resp_kpi.status_code == 200
        assert resp_kpi.data["totalRevenue"] == "250.50"
        assert resp_kpi.data["ventas_periodo"] == "250.50"
        assert resp_kpi.data["cxc_pendientes"] == "120.25"
        assert resp_kpi.data["cxp_pendientes"] == "60.00"
        assert resp_kpi.data["efectivo_disponible"] == "500.00"
        assert resp_kpi.data["alertas_inventario"] == 1
        assert resp_kpi.data["inventoryValue"] == "30.00"

        resp_stats = client_a.get("/api/core/dashboard/stats/")
        assert resp_stats.status_code == 200
        assert resp_stats.data["sales_this_month"] == "250.50"
        assert resp_stats.data["low_stock_items"] == 1
        assert resp_stats.data["total_products"] == 1

        # Cross-tenant ?id_empresa= bloqueado
        assert client_a.get(f"/api/core/dashboard/kpis/?id_empresa={empresa_b.pk}").status_code == 403

        # Usuario sin empresa asignada devuelve ceros limpios
        user_huerfano = Usuarios.objects.create_user(
            username="huerfano_kpi",
            email="huerfano@test.local",
            password="PasswordFuerte2026!",
        )
        resp_empty = _client_for(user_huerfano).get("/api/core/dashboard/kpis/")
        assert resp_empty.status_code == 200
        assert resp_empty.data["totalRevenue"] == "0.00"


# ─────────────────────────────────────────────────────────────────────────────
# 2. Aprobaciones Reales con SoD y Bloqueo Post-Aprobación
# ─────────────────────────────────────────────────────────────────────────────


@pytest.mark.django_db
class TestAprobacionesSoDYBloqueos:
    def _setup_flujo_y_actores(self, empresa_a, user_a, moneda_usd):
        aprobador = _crear_usuario_en_empresa("aprobador_sod", empresa_a)
        tipo_oc = TipoAprobacion.objects.create(
            id_empresa=empresa_a,
            codigo_tipo="ORDEN_COMPRA",
            nombre_tipo="OC",
            modulo_origen="compras",
            permitir_autoaprobacion=False,
        )
        etapa_oc = FlujoAprobacion.objects.create(
            id_tipo_aprobacion=tipo_oc,
            orden_etapa=1,
            nombre_etapa="Gerencia",
            id_usuario_aprobador=aprobador,
            monto_minimo=Decimal("100.00"),
        )
        tipo_gasto = TipoAprobacion.objects.create(
            id_empresa=empresa_a,
            codigo_tipo="GASTO",
            nombre_tipo="Gasto",
            modulo_origen="gastos",
            permitir_autoaprobacion=False,
        )
        etapa_gasto = FlujoAprobacion.objects.create(
            id_tipo_aprobacion=tipo_gasto,
            orden_etapa=1,
            nombre_etapa="Finanzas",
            id_usuario_aprobador=aprobador,
            monto_minimo=Decimal("100.00"),
        )
        prov = Proveedor.objects.create(id_empresa=empresa_a, razon_social="Prov SoD", rif="J-40000004-4")
        suc = Sucursal.objects.create(id_empresa=empresa_a, nombre="Suc SoD", codigo_sucursal="SOD-1")
        alm = Almacen.objects.create(
            id_empresa=empresa_a, nombre_almacen="Alm SoD", codigo_almacen="ALM-SOD", id_sucursal=suc
        )
        cat = CategoriaProducto.objects.create(id_empresa=empresa_a, nombre_categoria="Cat SoD")
        um = UnidadMedida.objects.create(id_empresa=empresa_a, nombre="UND", abreviatura="U")
        prod = Producto.objects.create(
            id_empresa=empresa_a,
            nombre_producto="Aceite 1L",
            sku="ACE-1L",
            id_categoria=cat,
            id_unidad_medida_base=um,
            id_moneda_precio=moneda_usd,
        )
        return aprobador, tipo_oc, etapa_oc, tipo_gasto, etapa_gasto, prov, alm, prod

    def test_orden_compra_estado_readonly_sod_y_bloqueo_post_aprobacion(self, empresa_a, user_a, moneda_usd):
        aprobador, tipo_oc, etapa_oc, _, _, prov, alm, prod = self._setup_flujo_y_actores(
            empresa_a, user_a, moneda_usd
        )
        client_sol = _client_for(user_a)
        client_apr = _client_for(aprobador)

        # 1) POST con estado=APROBADA es ignorado -> nace en BORRADOR
        resp_create = client_sol.post(
            "/api/compras/ordenes-compra/",
            {
                "id_proveedor": str(prov.pk),
                "id_almacen_destino": str(alm.pk),
                "numero_orden": "OC-SOD-001",
                "fecha_orden": str(timezone.localdate()),
                "estado": "APROBADA",
            },
            format="json",
        )
        assert resp_create.status_code == 201
        oc_id = resp_create.data["id_orden_compra"]
        assert resp_create.data["estado"] == "BORRADOR"

        # PATCH directo {"estado": "APROBADA"} no cambia el estado
        client_sol.patch(f"/api/compras/ordenes-compra/{oc_id}/", {"estado": "APROBADA"}, format="json")
        oc = OrdenCompra.objects.get(pk=oc_id)
        assert oc.estado == "BORRADOR"

        det = DetalleOrdenCompra.objects.create(
            id_orden_compra=oc,
            id_producto=prod,
            cantidad=Decimal("5.00"),
            precio_unitario=Decimal("100.00"),
            subtotal=Decimal("500.00"),
        )

        # 2) Intentar aprobar dispara creación de SolicitudAprobacion (400)
        resp_try = client_sol.post(f"/api/compras/ordenes-compra/{oc_id}/aprobar/")
        assert resp_try.status_code == 400
        sol = SolicitudAprobacion.objects.get(id_entidad_origen=oc.pk, nombre_modelo_origen="OrdenCompra")
        assert sol.monto == Decimal("500.00")

        # 3) RegistroAprobacionViewSet es solo lectura -> POST/PATCH/DELETE = 405
        assert (
            client_apr.post(
                "/api/gestion-aprobaciones/registros-aprobacion/",
                {
                    "id_solicitud_aprobacion": str(sol.pk),
                    "id_flujo_aprobacion_etapa": str(etapa_oc.pk),
                    "id_usuario_aprobador": str(aprobador.pk),
                    "tipo_decision": "APROBADO",
                },
                format="json",
            ).status_code
            == 405
        )

        # 4) SoD estricto: solicitante asignado como aprobador o abierto NO puede decidir
        etapa_oc.id_usuario_aprobador = None
        etapa_oc.save(update_fields=["id_usuario_aprobador"])
        resp_sod = client_sol.post(
            f"/api/gestion-aprobaciones/solicitudes-aprobacion/{sol.pk}/decidir/",
            {"aprobado": True},
            format="json",
        )
        assert resp_sod.status_code == 400

        # 5) Aprobador distinto decide -> APROBADA; luego aprobar OC pasa
        etapa_oc.id_usuario_aprobador = aprobador
        etapa_oc.save(update_fields=["id_usuario_aprobador"])
        resp_ok = client_apr.post(
            f"/api/gestion-aprobaciones/solicitudes-aprobacion/{sol.pk}/decidir/",
            {"aprobado": True, "comentarios": "Conforme"},
            format="json",
        )
        assert resp_ok.status_code == 200
        assert resp_ok.data["estado_solicitud"] == "APROBADA"
        assert RegistroAprobacion.objects.filter(id_solicitud_aprobacion=sol, tipo_decision="APROBADO").exists()

        # Si se inflara el monto tras aprobar la solicitud, esta_aprobada exigiría re-aprobación
        det.subtotal = Decimal("1500.00")
        det.save()
        assert client_sol.post(f"/api/compras/ordenes-compra/{oc_id}/aprobar/").status_code == 400
        # Al restaurar 500.00 y aprobar la OC, queda APROBADA
        det.subtotal = Decimal("500.00")
        det.save()
        resp_apr_oc = client_sol.post(f"/api/compras/ordenes-compra/{oc_id}/aprobar/")
        assert resp_apr_oc.status_code == 200
        assert resp_apr_oc.data["estado"] == "APROBADA"

        # 6) Post-aprobación: no se pueden crear, editar ni borrar líneas ni cambiar proveedor
        assert (
            client_sol.post(
                "/api/compras/detalles-orden-compra/",
                {
                    "id_orden_compra": str(oc.pk),
                    "id_producto": str(prod.pk),
                    "cantidad": "1.00",
                    "precio_unitario": "50.00",
                    "subtotal": "50.00",
                },
                format="json",
            ).status_code
            == 400
        )
        assert (
            client_sol.patch(
                f"/api/compras/detalles-orden-compra/{det.pk}/",
                {"precio_unitario": "999.00", "subtotal": "4995.00"},
                format="json",
            ).status_code
            == 400
        )
        assert client_sol.delete(f"/api/compras/detalles-orden-compra/{det.pk}/").status_code == 400

    def test_gasto_bloquea_edicion_y_eliminacion_post_aprobacion(self, empresa_a, user_a, moneda_usd):
        aprobador, _, _, tipo_gasto, _, prov, _, _ = self._setup_flujo_y_actores(empresa_a, user_a, moneda_usd)
        cat_g = CategoriaGasto.objects.create(id_empresa=empresa_a, nombre_categoria="Viáticos")
        cuenta_g = PlanCuentas.objects.create(
            id_empresa=empresa_a,
            codigo_cuenta="6.1.99",
            nombre_cuenta="Gastos de Viaje",
            tipo_cuenta="GASTO",
            naturaleza="DEUDORA",
            nivel=1,
        )
        gasto = Gasto.objects.create(
            id_empresa=empresa_a,
            fecha_gasto=timezone.localdate(),
            descripcion="Hotel",
            monto=Decimal("300.00"),
            id_moneda=moneda_usd,
            id_categoria_gasto=cat_g,
            id_proveedor=prov,
            estado_gasto="PENDIENTE_APROBACION",
            ambito="GERENCIAL",
        )
        det = DetalleGasto.objects.create(
            id_gasto=gasto,
            id_cuenta_contable=cuenta_g,
            descripcion="Noche 1",
            monto=Decimal("300.00"),
        )
        client_sol = _client_for(user_a)
        client_apr = _client_for(aprobador)

        assert client_sol.post(f"/api/gastos/gastos/{gasto.pk}/aprobar/").status_code == 400
        sol = SolicitudAprobacion.objects.get(id_entidad_origen=gasto.pk, nombre_modelo_origen="Gasto")
        # SoD bloquea al solicitante
        assert (
            client_sol.post(
                f"/api/gestion-aprobaciones/solicitudes-aprobacion/{sol.pk}/decidir/",
                {"aprobado": True},
                format="json",
            ).status_code
            == 400
        )
        assert (
            client_apr.post(
                f"/api/gestion-aprobaciones/solicitudes-aprobacion/{sol.pk}/decidir/",
                {"aprobado": True},
                format="json",
            ).status_code
            == 200
        )
        assert client_sol.post(f"/api/gastos/gastos/{gasto.pk}/aprobar/").status_code == 200

        # Post-aprobación: no se edita monto, no se crean/editan/eliminan detalles, no se borra el gasto
        assert (
            client_sol.patch(f"/api/gastos/gastos/{gasto.pk}/", {"monto": "999.00"}, format="json").status_code == 400
        )
        assert (
            client_sol.post(
                "/api/gastos/detalles-gasto/",
                {
                    "id_gasto": str(gasto.pk),
                    "id_cuenta_contable": str(cuenta_g.pk),
                    "descripcion": "Extra",
                    "monto": "50.00",
                },
                format="json",
            ).status_code
            == 400
        )
        assert (
            client_sol.patch(f"/api/gastos/detalles-gasto/{det.pk}/", {"monto": "600.00"}, format="json").status_code
            == 400
        )
        assert client_sol.delete(f"/api/gastos/detalles-gasto/{det.pk}/").status_code == 400
        assert client_sol.delete(f"/api/gastos/gastos/{gasto.pk}/").status_code == 400


# ─────────────────────────────────────────────────────────────────────────────
# 3. search_fields, ACL Documental y servicio_cliente
# ─────────────────────────────────────────────────────────────────────────────


@pytest.mark.django_db
class TestSearchACLServicioCliente:
    def test_search_fields_sin_field_error_500(self, empresa_a, user_a):
        Sucursal.objects.create(id_empresa=empresa_a, nombre="Suc Buscar", codigo_sucursal="SB-1")
        Departamento.objects.create(id_empresa=empresa_a, nombre_departamento="Depto Buscar")
        Cliente.objects.create(id_empresa=empresa_a, razon_social="Cli Buscar", rif="J-50000005-5")
        Proveedor.objects.create(id_empresa=empresa_a, razon_social="Prov Buscar", rif="J-60000006-6")
        Carpeta.objects.create(id_empresa=empresa_a, nombre_carpeta="Carp Buscar", id_usuario_creacion=user_a)

        client = _client_for(user_a)
        for endpoint in (
            "/api/core/empresas/?search=test",
            "/api/core/sucursales/?search=Buscar",
            "/api/core/departamentos/?search=Buscar",
            "/api/core/usuarios/?search=user",
            "/api/crm/clientes/?search=Buscar",
            "/api/proveedores/proveedores/?search=Buscar",
            "/api/gestion-documental/carpetas/?search=Buscar",
            "/api/gestion-documental/documentos/?search=pdf",
            "/api/ventas/pedidos/?search=PED",
            "/api/ventas/cotizaciones/?search=COT",
            "/api/finanzas/monedas/?search=USD",
            "/api/finanzas/metodos-pago/?search=Efectivo",
            "/api/finanzas/cajas/?search=Principal",
            "/api/finanzas/cajas-fisicas/?search=Principal",
        ):
            resp = client.get(endpoint)
            assert resp.status_code == 200, f"Falló ?search= en {endpoint}: {resp.status_code} {resp.data}"

    def test_gestion_documental_acl_y_filtro_carpeta(self, empresa_a):
        creador = _crear_usuario_en_empresa("doc_creador", empresa_a)
        lector_sin_permiso = _crear_usuario_en_empresa("doc_sin_perm", empresa_a)
        rol_legal = Roles.objects.create(id_empresa=empresa_a, nombre_rol="Legal")
        lector_con_rol = _crear_usuario_en_empresa("doc_con_rol", empresa_a, rol_nombre="Legal")
        admin_a = _crear_usuario_en_empresa("doc_admin", empresa_a, rol_nombre="Administrador")

        carp_priv = Carpeta.objects.create(
            id_empresa=empresa_a, nombre_carpeta="Privada", id_usuario_creacion=creador, es_publica=False
        )
        carp_pub = Carpeta.objects.create(
            id_empresa=empresa_a, nombre_carpeta="Pública", id_usuario_creacion=creador, es_publica=True
        )
        doc_priv = Documento.objects.create(
            id_empresa=empresa_a,
            nombre_archivo="secreto.pdf",
            tipo_contenido="application/pdf",
            tamano_bytes=123,
            ruta_almacenamiento="a/secreto.pdf",
            id_usuario_subida=creador,
            id_carpeta=carp_priv,
        )
        doc_pub = Documento.objects.create(
            id_empresa=empresa_a,
            nombre_archivo="manual.pdf",
            tipo_contenido="application/pdf",
            tamano_bytes=456,
            ruta_almacenamiento="a/manual.pdf",
            id_usuario_subida=creador,
            id_carpeta=carp_pub,
        )

        # Sin permiso explícito: ve el público pero NO el privado
        c_sin = _client_for(lector_sin_permiso)
        ids_sin = {d["id_documento"] for d in _results(c_sin.get("/api/gestion-documental/documentos/").data)}
        assert str(doc_pub.pk) in ids_sin
        assert str(doc_priv.pk) not in ids_sin
        assert c_sin.get(f"/api/gestion-documental/documentos/{doc_priv.pk}/").status_code == 404

        # Filtro por ?id_carpeta=
        ids_pub_filt = {
            d["id_documento"]
            for d in _results(c_sin.get(f"/api/gestion-documental/documentos/?id_carpeta={carp_pub.pk}").data)
        }
        assert ids_pub_filt == {str(doc_pub.pk)}

        # Con PermisoDocumento por rol (solo ver): ve pero no edita ni elimina
        PermisoDocumento.objects.create(
            id_documento=doc_priv,
            id_rol=rol_legal,
            puede_ver=True,
            puede_editar=False,
            puede_eliminar=False,
        )
        c_rol = _client_for(lector_con_rol)
        assert c_rol.get(f"/api/gestion-documental/documentos/{doc_priv.pk}/").status_code == 200
        assert (
            c_rol.patch(
                f"/api/gestion-documental/documentos/{doc_priv.pk}/", {"descripcion": "Hack"}, format="json"
            ).status_code
            == 403
        )
        assert c_rol.delete(f"/api/gestion-documental/documentos/{doc_priv.pk}/").status_code == 403

        # Admin siempre puede ver y editar
        c_admin = _client_for(admin_a)
        assert (
            c_admin.patch(
                f"/api/gestion-documental/documentos/{doc_priv.pk}/", {"descripcion": "Auditado"}, format="json"
            ).status_code
            == 200
        )

    def test_servicio_cliente_fks_sla_y_vincular_rma(self, empresa_a, empresa_b, user_a, moneda_usd):
        cat_ticket = CategoriaTicket.objects.create(id_empresa=empresa_a, nombre_categoria="Garantía")
        cli_a = Cliente.objects.create(id_empresa=empresa_a, razon_social="Cli SC", rif="J-70000007-7")
        cli_b = Cliente.objects.create(id_empresa=empresa_b, razon_social="Cli B", rif="J-70000008-8")
        contacto = Contacto.objects.create(id_empresa=empresa_a, nombre="Ana Soporte", es_cliente=True)
        cat_p = CategoriaProducto.objects.create(id_empresa=empresa_a, nombre_categoria="Repuestos")
        um = UnidadMedida.objects.create(id_empresa=empresa_a, nombre="UND", abreviatura="U")
        prod = Producto.objects.create(
            id_empresa=empresa_a,
            nombre_producto="Bomba",
            sku="BMB-1",
            id_categoria=cat_p,
            id_unidad_medida_base=um,
            id_moneda_precio=moneda_usd,
        )
        fac = FacturaFiscal.objects.create(
            id_empresa=empresa_a,
            id_cliente=cli_a,
            numero_control="00-SC-1",
            numero_factura="FSC-001",
            fecha_emision=timezone.localdate(),
            monto_total=Decimal("400.00"),
            id_moneda=moneda_usd,
            estado="EMITIDA",
        )
        ped = Pedido.objects.create(
            id_empresa=empresa_a,
            id_cliente=cli_a,
            numero_pedido="PED-SC-1",
            fecha_pedido=timezone.localdate(),
        )

        client = _client_for(user_a)
        # FK de empresa B rechazada
        resp_cross = client.post(
            "/api/servicio-cliente/tickets-soporte/",
            {
                "id_empresa": str(empresa_a.pk),
                "id_categoria_ticket": str(cat_ticket.pk),
                "id_cliente": str(cli_b.pk),
                "numero_ticket": "T-CROSS",
                "asunto": "Falla",
                "descripcion": "Detalle",
                "prioridad": "URGENTE",
                "estado_ticket": "ABIERTO",
            },
            format="json",
        )
        assert resp_cross.status_code == 400

        # Ticket válido URGENTE -> calcula fecha_limite_sla (+4h)
        resp_ok = client.post(
            "/api/servicio-cliente/tickets-soporte/",
            {
                "id_empresa": str(empresa_a.pk),
                "id_categoria_ticket": str(cat_ticket.pk),
                "id_cliente": str(cli_a.pk),
                "id_contacto": str(contacto.pk),
                "id_producto": str(prod.pk),
                "id_factura": str(fac.pk),
                "id_pedido": str(ped.pk),
                "numero_ticket": "T-RMA-001",
                "asunto": "Producto defectuoso",
                "descripcion": "Fuga en sello",
                "prioridad": "URGENTE",
                "estado_ticket": "ABIERTO",
            },
            format="json",
        )
        assert resp_ok.status_code == 201
        ticket = TicketSoporte.objects.get(pk=resp_ok.data["id_ticket"])
        assert ticket.fecha_limite_sla is not None
        assert ticket.sla_vencimiento == ticket.fecha_limite_sla
        delta_horas = (ticket.fecha_limite_sla - ticket.fecha_apertura).total_seconds() / 3600
        assert 3.9 <= delta_horas <= 4.1
        assert ticket.sla_incumplido is False

        # Simular vencimiento de SLA y ejecutar evaluar-sla
        TicketSoporte.objects.filter(pk=ticket.pk).update(
            fecha_limite_sla=timezone.now() - timedelta(hours=2),
            sla_vencimiento=timezone.now() - timedelta(hours=2),
        )
        resp_sla = client.post("/api/servicio-cliente/tickets-soporte/evaluar-sla/")
        assert resp_sla.status_code == 200
        assert resp_sla.data["incumplidos"] >= 1
        ticket.refresh_from_db()
        assert ticket.sla_incumplido is True

        # Vincular / generar RMA desde el ticket
        resp_rma = client.post(
            f"/api/servicio-cliente/tickets-soporte/{ticket.pk}/vincular-rma/",
            {"motivo_devolucion": "DEFECTO", "observaciones": "Retorno autorizado"},
            format="json",
        )
        assert resp_rma.status_code == 201
        ticket.refresh_from_db()
        assert ticket.id_devolucion is not None
        assert isinstance(ticket.id_devolucion, DevolucionVenta)
        assert ticket.id_devolucion.id_factura_origen_id == fac.pk
        assert ticket.id_devolucion.id_cliente_id == cli_a.pk


@pytest.mark.django_db
class TestCoberturaBordesOla2A:
    def test_usuario_roles_filtros_y_guardas_omni(self, empresa_a, empresa_b, user_b):
        admin_a = _crear_usuario_en_empresa("admin_edge_ur", empresa_a, rol_nombre="Administrador")
        op_a = _crear_usuario_en_empresa("op_edge_ur", empresa_a, rol_nombre="Operador")
        omni = Usuarios.objects.create_user(
            username="omni_edge_ur",
            email="omni@test.local",
            password="PasswordFuerte2026!",
            is_active=True,
            is_staff=True,
            es_superusuario_omni=True,
        )
        omni.empresas.add(empresa_a)
        rol_a = Roles.objects.create(id_empresa=empresa_a, nombre_rol="Consultor")
        rol_global = Roles.objects.create(id_empresa=None, nombre_rol="Global Edge")
        ur_global = UsuarioRoles.objects.create(id_usuario=op_a, id_rol=rol_global)
        ur_op = UsuarioRoles.objects.get(id_usuario=op_a, id_rol__nombre_rol="Operador")

        # Operador no admin solo ve su propio UsuarioRoles (GET)
        resp_op = _client_for(op_a).get("/api/core/usuario-roles/")
        assert resp_op.status_code == 200
        assert len(_results(resp_op.data)) >= 1

        # Superusuario omni puede filtrar por ?id_usuario=, ?id_rol=, ?id_empresa=
        c_omni = _client_for(omni)
        resp_filt = c_omni.get(
            f"/api/core/usuario-roles/?id_usuario={op_a.pk}&id_rol={ur_op.id_rol_id}&id_empresa={empresa_a.pk}"
        )
        assert resp_filt.status_code == 200
        assert len(_results(resp_filt.data)) == 1

        # Admin de tenant (miembro también de empresa_b sin rol admin ahí) hit guards de perform_create/perform_destroy
        admin_a.empresas.add(empresa_b)
        rol_b = Roles.objects.create(id_empresa=empresa_b, nombre_rol="Solo B")
        c_admin = _client_for(admin_a)
        assert (
            c_admin.post(
                "/api/core/usuario-roles/",
                {"id_usuario": str(omni.pk), "id_rol": str(rol_a.pk)},
                format="json",
            ).status_code
            == 403
        )
        assert (
            c_admin.post(
                "/api/core/usuario-roles/",
                {"id_usuario": str(user_b.pk), "id_rol": str(rol_b.pk)},
                format="json",
            ).status_code
            == 403
        )
        assert (
            c_admin.post(
                "/api/core/usuario-roles/",
                {"id_usuario": str(user_b.pk), "id_rol": str(rol_a.pk)},
                format="json",
            ).status_code
            == 400
        )
        assert (
            c_admin.post(
                "/api/core/usuario-roles/",
                {"id_usuario": str(admin_a.pk), "id_rol": str(rol_global.pk)},
                format="json",
            ).status_code
            == 403
        )
        ur_b = UsuarioRoles.objects.create(id_usuario=user_b, id_rol=rol_b)
        assert c_admin.get(f"/api/core/usuario-roles/{ur_b.pk}/").status_code == 404
        assert c_admin.delete(f"/api/core/usuario-roles/{ur_b.pk}/").status_code == 404
        assert c_admin.delete(f"/api/core/usuario-roles/{ur_global.pk}/").status_code == 403

    def test_dashboard_kpis_id_empresa_y_variaciones_mes(self, empresa_a, user_a, moneda_usd, monkeypatch):
        from datetime import date

        from apps.core import views as core_views

        cli_a = Cliente.objects.create(id_empresa=empresa_a, razon_social="Cli Var", rif="J-81000001-1")
        FacturaFiscal.objects.create(
            id_empresa=empresa_a,
            id_cliente=cli_a,
            numero_control="00-V1",
            numero_factura="FV-1",
            fecha_emision=date(2026, 1, 10),
            monto_total=Decimal("100.00"),
            id_moneda=moneda_usd,
            estado="EMITIDA",
        )
        FacturaFiscal.objects.create(
            id_empresa=empresa_a,
            id_cliente=cli_a,
            numero_control="00-V2",
            numero_factura="FV-2",
            fecha_emision=date(2025, 12, 15),
            monto_total=Decimal("200.00"),
            id_moneda=moneda_usd,
            estado="EMITIDA",
        )
        monkeypatch.setattr(core_views.timezone, "localdate", lambda: date(2026, 1, 20))
        resp = _client_for(user_a).get(f"/api/core/dashboard/kpis/?id_empresa={empresa_a.pk}")
        assert resp.status_code == 200
        assert resp.data["revenueChange"] == "-50.0%"
        assert resp.data["revenueChangeType"] == "negative"

        assert core_views._variacion_pct(Decimal("100"), Decimal("100")) == ("0.0%", "neutral")

    def test_signup_modulos_activos_explicitos(self):
        call_command("seed_planes_y_metodos_base")
        resp = APIClient().post(
            "/api/saas/signup/",
            {
                "empresa_nombre_legal": "Modulos Explicitos S.A.",
                "username": "founder_mods",
                "email": "mods@test.local",
                "password": "PasswordFuerte2026!",
                "modulos_activos": ["ventas", "crm"],
            },
            format="json",
        )
        assert resp.status_code == 201
        emp = Empresa.objects.get(pk=resp.data["empresa_id"])
        assert emp.modulos_activos == ["ventas", "crm"]

    def test_bloqueos_compras_gastos_y_aprobacion_edge_cases(self, empresa_a, user_a, moneda_usd):
        from apps.gestion_aprobaciones import services as aprob_srv

        aprobador = _crear_usuario_en_empresa("aprob_edge", empresa_a)
        tipo_oc = TipoAprobacion.objects.create(
            id_empresa=empresa_a, codigo_tipo="ORDEN_COMPRA", nombre_tipo="OC", modulo_origen="compras"
        )
        etapa_baja = FlujoAprobacion.objects.create(
            id_tipo_aprobacion=tipo_oc,
            orden_etapa=1,
            nombre_etapa="Rango Medio",
            id_usuario_aprobador=aprobador,
            monto_minimo=Decimal("100.00"),
            monto_maximo=Decimal("1000.00"),
        )
        prov1 = Proveedor.objects.create(id_empresa=empresa_a, razon_social="P1", rif="J-82000001-1")
        prov2 = Proveedor.objects.create(id_empresa=empresa_a, razon_social="P2", rif="J-82000002-2")
        suc = Sucursal.objects.create(id_empresa=empresa_a, nombre="Suc E", codigo_sucursal="SE-1")
        alm = Almacen.objects.create(
            id_empresa=empresa_a, nombre_almacen="Alm E", codigo_almacen="ALM-E", id_sucursal=suc
        )
        cat = CategoriaProducto.objects.create(id_empresa=empresa_a, nombre_categoria="Cat E")
        um = UnidadMedida.objects.create(id_empresa=empresa_a, nombre="UND", abreviatura="U")
        prod = Producto.objects.create(
            id_empresa=empresa_a,
            nombre_producto="Prod E",
            sku="PRE-1",
            id_categoria=cat,
            id_unidad_medida_base=um,
            id_moneda_precio=moneda_usd,
        )
        oc = OrdenCompra.objects.create(
            id_empresa=empresa_a,
            id_proveedor=prov1,
            id_almacen_destino=alm,
            numero_orden="OC-EDGE-1",
            fecha_orden=timezone.localdate(),
            estado="BORRADOR",
        )
        det = DetalleOrdenCompra.objects.create(
            id_orden_compra=oc,
            id_producto=prod,
            cantidad=Decimal("2.00"),
            precio_unitario=Decimal("150.00"),
            subtotal=Decimal("300.00"),
        )
        # En BORRADOR se puede eliminar línea
        client_u = _client_for(user_a)
        assert client_u.delete(f"/api/compras/detalles-orden-compra/{det.pk}/").status_code == 204
        DetalleOrdenCompra.objects.create(
            id_orden_compra=oc,
            id_producto=prod,
            cantidad=Decimal("2.00"),
            precio_unitario=Decimal("150.00"),
            subtotal=Decimal("300.00"),
        )

        # crear_solicitud actualiza monto cuando cambia en borrador
        sol1 = aprob_srv.crear_solicitud(oc, empresa_a, user_a, "ORDEN_COMPRA", Decimal("300.00"))
        sol2 = aprob_srv.crear_solicitud(oc, empresa_a, user_a, "ORDEN_COMPRA", Decimal("600.00"))
        assert sol1.pk == sol2.pk
        sol2.refresh_from_db()
        assert sol2.monto == Decimal("600.00")

        # Si el monto de la solicitud queda fuera del rango de etapa_actual_flujo, registrar_decision falla
        etapa_baja.monto_maximo = Decimal("400.00")
        etapa_baja.save(update_fields=["monto_maximo"])
        with pytest.raises(aprob_srv.AprobacionError) as exc_info:
            aprob_srv.registrar_decision(sol2, aprobador, aprobado=True)
        assert "rango autorizado" in str(exc_info.value)

        # Restaurar rango, aprobar solicitud y OC, verificar bloqueo cambio proveedor en PATCH OC
        etapa_baja.monto_maximo = Decimal("1000.00")
        etapa_baja.save(update_fields=["monto_maximo"])
        aprob_srv.registrar_decision(sol2, aprobador, aprobado=True)
        assert client_u.post(f"/api/compras/ordenes-compra/{oc.pk}/aprobar/").status_code == 200
        assert (
            client_u.patch(
                f"/api/compras/ordenes-compra/{oc.pk}/",
                {"id_proveedor": str(prov2.pk)},
                format="json",
            ).status_code
            == 400
        )

        # Gasto + DetalleGasto en PENDIENTE_APROBACION sí permiten eliminarse
        cat_g = CategoriaGasto.objects.create(id_empresa=empresa_a, nombre_categoria="Varios E")
        cuenta_g = PlanCuentas.objects.create(
            id_empresa=empresa_a,
            codigo_cuenta="6.1.98",
            nombre_cuenta="Gastos Varios",
            tipo_cuenta="GASTO",
            naturaleza="DEUDORA",
            nivel=1,
        )
        gasto = Gasto.objects.create(
            id_empresa=empresa_a,
            fecha_gasto=timezone.localdate(),
            descripcion="Borrador",
            monto=Decimal("50.00"),
            id_moneda=moneda_usd,
            id_categoria_gasto=cat_g,
            estado_gasto="PENDIENTE_APROBACION",
            ambito="GERENCIAL",
        )
        det_g = DetalleGasto.objects.create(
            id_gasto=gasto, id_cuenta_contable=cuenta_g, descripcion="L1", monto=Decimal("50.00")
        )
        assert client_u.delete(f"/api/gastos/detalles-gasto/{det_g.pk}/").status_code == 204
        assert client_u.delete(f"/api/gastos/gastos/{gasto.pk}/").status_code == 204

    def test_gestion_documental_permiso_usuario_y_eliminar_archivo(self, empresa_a):
        creador = _crear_usuario_en_empresa("doc_edge_c", empresa_a)
        lector = _crear_usuario_en_empresa("doc_edge_l", empresa_a)
        carp_padre = Carpeta.objects.create(id_empresa=empresa_a, nombre_carpeta="Padre", id_usuario_creacion=creador)
        carp_hija = Carpeta.objects.create(
            id_empresa=empresa_a,
            nombre_carpeta="Hija",
            id_carpeta_padre=carp_padre,
            id_usuario_creacion=creador,
        )
        doc = Documento.objects.create(
            id_empresa=empresa_a,
            nombre_archivo="archivo_edge.pdf",
            tipo_contenido="application/pdf",
            tamano_bytes=100,
            ruta_almacenamiento="a/archivo_edge.pdf",
            id_usuario_subida=creador,
            id_carpeta=carp_hija,
        )
        perm = PermisoDocumento.objects.create(
            id_documento=doc, id_usuario=lector, puede_ver=True, puede_editar=False, puede_eliminar=False
        )

        c_lector = _client_for(lector)
        r_carp = c_lector.get(f"/api/gestion-documental/carpetas/?id_carpeta_padre={carp_padre.pk}")
        assert r_carp.status_code == 200
        assert {c["id_carpeta"] for c in _results(r_carp.data)} == {str(carp_hija.pk)}

        assert c_lector.delete(f"/api/gestion-documental/documentos/{doc.pk}/eliminar-archivo/").status_code == 403
        assert (
            _client_for(creador)
            .patch(
                f"/api/gestion-documental/documentos/{doc.pk}/",
                {"descripcion": "Editado por creador"},
                format="json",
            )
            .status_code
            == 200
        )
        perm.puede_eliminar = True
        perm.save(update_fields=["puede_eliminar"])
        assert c_lector.delete(f"/api/gestion-documental/documentos/{doc.pk}/eliminar-archivo/").status_code == 200
        doc.refresh_from_db()
        assert doc.activo is False

    def test_servicio_cliente_empleado_sla_cambio_prioridad_rma_existente_y_feedback(
        self, empresa_a, empresa_b, user_a, moneda_usd
    ):
        from apps.rrhh.models import Empleado

        cat_t = CategoriaTicket.objects.create(id_empresa=empresa_a, nombre_categoria="Soporte Edge")
        cli_a = Cliente.objects.create(id_empresa=empresa_a, razon_social="Cli Edge", rif="J-83000001-1")
        cli_b = Cliente.objects.create(id_empresa=empresa_b, razon_social="Cli Edge B", rif="J-83000002-2")
        emp_a = Empleado.objects.create(
            empresa=empresa_a,
            nombre="Luis",
            apellido="Agente",
            cedula="V-12345678",
            fecha_ingreso=timezone.localdate(),
        )

        c = _client_for(user_a)
        r_create = c.post(
            "/api/servicio-cliente/tickets-soporte/",
            {
                "id_empresa": str(empresa_a.pk),
                "id_categoria_ticket": str(cat_t.pk),
                "id_cliente": str(cli_a.pk),
                "numero_ticket": "T-EDGE-1",
                "asunto": "Cambio prioridad",
                "descripcion": "Detalle",
                "prioridad": "URGENTE",
                "estado_ticket": "ABIERTO",
            },
            format="json",
        )
        assert r_create.status_code == 201
        tid = r_create.data["id_ticket"]

        # Actualizar prioridad a BAJA recalcula fecha_limite_sla (+72h)
        r_patch = c.patch(f"/api/servicio-cliente/tickets-soporte/{tid}/", {"prioridad": "BAJA"}, format="json")
        assert r_patch.status_code == 200
        ticket = TicketSoporte.objects.get(pk=tid)
        delta_h = (ticket.fecha_limite_sla - ticket.fecha_apertura).total_seconds() / 3600
        assert 71.5 <= delta_h <= 72.5

        # asignar_agente y escalar con ID numérico de Empleado (+ 404 si inexistente)
        assert (
            c.post(
                f"/api/servicio-cliente/tickets-soporte/{tid}/asignar_agente/",
                {"agente_id": str(emp_a.pk)},
                format="json",
            ).status_code
            == 200
        )
        assert (
            c.post(
                f"/api/servicio-cliente/tickets-soporte/{tid}/asignar_agente/",
                {"agente_id": "999999"},
                format="json",
            ).status_code
            == 404
        )
        assert (
            c.post(
                f"/api/servicio-cliente/tickets-soporte/{tid}/escalar/",
                {"razon": "Escala", "nuevo_agente_id": str(emp_a.pk)},
                format="json",
            ).status_code
            == 200
        )
        assert (
            c.post(
                f"/api/servicio-cliente/tickets-soporte/{tid}/escalar/",
                {"razon": "Escala", "nuevo_agente_id": "999999"},
                format="json",
            ).status_code
            == 404
        )

        # Vincular RMA existente propio (200) y rechazar RMA de empresa B (404)
        rma_a = DevolucionVenta.objects.create(
            id_empresa=empresa_a,
            id_cliente=cli_a,
            numero_devolucion="RMA-EXIST-A",
            fecha_devolucion=timezone.localdate(),
            motivo_devolucion="GARANTIA",
            id_moneda=moneda_usd,
        )
        rma_b = DevolucionVenta.objects.create(
            id_empresa=empresa_b,
            id_cliente=cli_b,
            numero_devolucion="RMA-EXIST-B",
            fecha_devolucion=timezone.localdate(),
            motivo_devolucion="GARANTIA",
            id_moneda=moneda_usd,
        )
        assert (
            c.post(
                f"/api/servicio-cliente/tickets-soporte/{tid}/vincular-rma/",
                {"id_devolucion": str(rma_b.pk)},
                format="json",
            ).status_code
            == 404
        )
        assert (
            c.post(
                f"/api/servicio-cliente/tickets-soporte/{tid}/vincular-rma/",
                {"id_devolucion": str(rma_a.pk)},
                format="json",
            ).status_code
            == 200
        )

        # Feedback válido y cross-tenant bloqueado (400)
        assert (
            c.post(
                "/api/servicio-cliente/feedback-cliente/",
                {
                    "id_empresa": str(empresa_a.pk),
                    "id_cliente": str(cli_a.pk),
                    "id_ticket_origen": str(tid),
                    "tipo_feedback": "ENCUESTA_SATISFACCION",
                    "calificacion": 5,
                },
                format="json",
            ).status_code
            == 201
        )
        assert (
            c.post(
                "/api/servicio-cliente/feedback-cliente/",
                {
                    "id_empresa": str(empresa_a.pk),
                    "id_cliente": str(cli_b.pk),
                    "tipo_feedback": "QUEJA",
                    "calificacion": 1,
                },
                format="json",
            ).status_code
            == 400
        )

        # Ticket con fecha_limite_sla explícita, cambio de id_cliente, usuario reporta ajeno (400), y vincular-rma sin cliente (400)
        user_b_only = _crear_usuario_en_empresa("user_sc_b", empresa_b)
        assert (
            c.post(
                "/api/servicio-cliente/tickets-soporte/",
                {
                    "id_empresa": str(empresa_a.pk),
                    "id_categoria_ticket": str(cat_t.pk),
                    "id_usuario_reporta": str(user_b_only.pk),
                    "numero_ticket": "T-EDGE-UB",
                    "asunto": "Ajeno",
                    "descripcion": "Ajeno",
                    "prioridad": "MEDIA",
                    "estado_ticket": "ABIERTO",
                },
                format="json",
            ).status_code
            == 400
        )
        r_sin_cli = c.post(
            "/api/servicio-cliente/tickets-soporte/",
            {
                "id_empresa": str(empresa_a.pk),
                "id_categoria_ticket": str(cat_t.pk),
                "numero_ticket": "T-EDGE-NOCLI",
                "asunto": "Sin cliente",
                "descripcion": "Detalle",
                "prioridad": "MEDIA",
                "estado_ticket": "ABIERTO",
                "fecha_limite_sla": (timezone.now() + timedelta(hours=12)).isoformat(),
            },
            format="json",
        )
        assert r_sin_cli.status_code == 201
        tid_nocli = r_sin_cli.data["id_ticket"]
        assert (
            c.post(
                f"/api/servicio-cliente/tickets-soporte/{tid_nocli}/vincular-rma/",
                {"motivo_devolucion": "DEFECTO"},
                format="json",
            ).status_code
            == 400
        )
        assert (
            c.patch(
                f"/api/servicio-cliente/tickets-soporte/{tid_nocli}/",
                {"id_cliente": str(cli_a.pk)},
                format="json",
            ).status_code
            == 200
        )

    def test_blindaje_solicitud_patch_delete_oc_delete_signup_y_permisos_doc(
        self, empresa_a, empresa_b, user_a, moneda_usd
    ):
        import uuid

        call_command("seed_planes_y_metodos_base")

        # 1) /api/saas/signup/ con modulos_activos inválidos devuelve 400 (nunca 500)
        resp_bad_mods = APIClient().post(
            "/api/saas/signup/",
            {
                "empresa_nombre_legal": "Modulos Invalidos S.A.",
                "username": "bad_mods_u",
                "email": "badmods@test.local",
                "password": "PasswordFuerte2026!",
                "modulos_activos": ["modulo-inexistente-999"],
            },
            format="json",
        )
        assert resp_bad_mods.status_code == 400
        assert "modulos_activos" in resp_bad_mods.data

        # 2) SolicitudAprobacionViewSet: PATCH no cambia id_usuario_solicitante/id_entidad_origen y DELETE devuelve 405
        aprobador = _crear_usuario_en_empresa("aprob_blindaje", empresa_a)
        tipo_oc = TipoAprobacion.objects.create(
            id_empresa=empresa_a, codigo_tipo="ORDEN_COMPRA", nombre_tipo="OC", modulo_origen="compras"
        )
        FlujoAprobacion.objects.create(
            id_tipo_aprobacion=tipo_oc,
            orden_etapa=1,
            nombre_etapa="Gerencia",
            id_usuario_aprobador=aprobador,
            monto_minimo=Decimal("50.00"),
        )
        prov = Proveedor.objects.create(id_empresa=empresa_a, razon_social="Prov Blind", rif="J-84000001-1")
        suc = Sucursal.objects.create(id_empresa=empresa_a, nombre="Suc Blind", codigo_sucursal="SBL-1")
        alm = Almacen.objects.create(
            id_empresa=empresa_a, nombre_almacen="Alm Blind", codigo_almacen="ABL-1", id_sucursal=suc
        )
        oc_borr = OrdenCompra.objects.create(
            id_empresa=empresa_a,
            id_proveedor=prov,
            id_almacen_destino=alm,
            numero_orden="OC-BLD-BORR",
            fecha_orden=timezone.localdate(),
            estado="BORRADOR",
        )
        oc_apr = OrdenCompra.objects.create(
            id_empresa=empresa_a,
            id_proveedor=prov,
            id_almacen_destino=alm,
            numero_orden="OC-BLD-APR",
            fecha_orden=timezone.localdate(),
            estado="APROBADA",
        )
        sol = SolicitudAprobacion.objects.create(
            id_tipo_aprobacion=tipo_oc,
            id_entidad_origen=oc_borr.pk,
            nombre_modelo_origen="OrdenCompra",
            id_usuario_solicitante=user_a,
            estado_solicitud="PENDIENTE",
            etapa_actual_flujo=FlujoAprobacion.objects.get(id_tipo_aprobacion=tipo_oc),
            monto=Decimal("200.00"),
        )
        c_apr = _client_for(aprobador)
        fake_ent = str(uuid.uuid4())
        r_patch_sol = c_apr.patch(
            f"/api/gestion-aprobaciones/solicitudes-aprobacion/{sol.pk}/",
            {
                "id_usuario_solicitante": str(aprobador.pk),
                "id_entidad_origen": fake_ent,
                "nombre_modelo_origen": "OtroModelo",
                "comentarios_solicitante": "Nota válida",
            },
            format="json",
        )
        assert r_patch_sol.status_code == 200
        sol.refresh_from_db()
        assert sol.id_usuario_solicitante_id == user_a.pk
        assert sol.id_entidad_origen == oc_borr.pk
        assert sol.nombre_modelo_origen == "OrdenCompra"
        assert sol.comentarios_solicitante == "Nota válida"
        assert c_apr.delete(f"/api/gestion-aprobaciones/solicitudes-aprobacion/{sol.pk}/").status_code == 405

        # Una vez decidida la solicitud, ya no admite PATCH ni siquiera en comentarios_solicitante
        assert (
            c_apr.post(
                f"/api/gestion-aprobaciones/solicitudes-aprobacion/{sol.pk}/decidir/",
                {"aprobado": True},
                format="json",
            ).status_code
            == 200
        )
        assert (
            c_apr.patch(
                f"/api/gestion-aprobaciones/solicitudes-aprobacion/{sol.pk}/",
                {"comentarios_solicitante": "Tardío"},
                format="json",
            ).status_code
            == 400
        )

        # 3) OrdenCompraViewSet.perform_destroy bloquea eliminar OC APROBADA (400) y permite BORRADOR (204)
        c_u = _client_for(user_a)
        assert c_u.delete(f"/api/compras/ordenes-compra/{oc_apr.pk}/").status_code == 400
        assert c_u.delete(f"/api/compras/ordenes-compra/{oc_borr.pk}/").status_code == 204

        # 4) DocumentoViewSet rechaza POST directo sin archivo (400), y subir fuerza id_usuario_subida = request.user
        from django.core.files.uploadedfile import SimpleUploadedFile

        lector = _crear_usuario_en_empresa("doc_lector_acl", empresa_a)
        admin_a = _crear_usuario_en_empresa("doc_admin_acl", empresa_a, rol_nombre="Administrador")
        r_direct = c_u.post(
            "/api/gestion-documental/documentos/",
            {
                "id_empresa": str(empresa_a.pk),
                "id_usuario_subida": str(lector.pk),
                "nombre_archivo": "suplantacion.pdf",
                "tipo_contenido": "application/pdf",
                "tamano_bytes": 50,
                "ruta_almacenamiento": "a/suplantacion.pdf",
            },
            format="json",
        )
        assert r_direct.status_code == 400
        pdf_up = SimpleUploadedFile("suplantacion.pdf", b"%PDF-1.4 contenido valido", content_type="application/pdf")
        r_doc = c_u.post(
            "/api/gestion-documental/documentos/subir/",
            {
                "empresa_id": str(empresa_a.pk),
                "id_usuario_subida": str(lector.pk),
                "archivo": pdf_up,
            },
            format="multipart",
        )
        assert r_doc.status_code == 201
        doc_obj = Documento.objects.get(pk=r_doc.data["id_documento"])
        assert doc_obj.id_usuario_subida_id == user_a.pk

        # Usuario sin rol admin ni creador no puede crear ACL sobre doc ajeno
        c_lector = _client_for(lector)
        assert (
            c_lector.post(
                "/api/gestion-documental/permisos-documento/",
                {
                    "id_documento": str(doc_obj.pk),
                    "id_usuario": str(lector.pk),
                    "puede_ver": True,
                    "puede_editar": True,
                },
                format="json",
            ).status_code
            == 403
        )
        # Creador sí crea ACL, pero lector con puede_ver no puede editar ni eliminar esa ACL; admin sí puede
        r_perm = c_u.post(
            "/api/gestion-documental/permisos-documento/",
            {
                "id_documento": str(doc_obj.pk),
                "id_usuario": str(lector.pk),
                "puede_ver": True,
                "puede_editar": False,
            },
            format="json",
        )
        assert r_perm.status_code == 201
        perm_id = r_perm.data["id_permiso_documento"]
        assert (
            c_lector.patch(
                f"/api/gestion-documental/permisos-documento/{perm_id}/",
                {"puede_editar": True},
                format="json",
            ).status_code
            == 403
        )
        assert c_lector.delete(f"/api/gestion-documental/permisos-documento/{perm_id}/").status_code == 403
        assert (
            _client_for(admin_a)
            .patch(
                f"/api/gestion-documental/permisos-documento/{perm_id}/",
                {"puede_editar": True},
                format="json",
            )
            .status_code
            == 200
        )
