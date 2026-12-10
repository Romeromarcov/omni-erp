"""Tests de integración Plan 12 · Ola C: Logística de Galpón, Picking, Cumplimiento Vial,
Acceso Ligero Chofer QR+PIN, Causales/Devoluciones en Puerta (180 días), Auto-Aprendizaje GPS y Mapa TMS.
"""

from __future__ import annotations

import io
import json
import uuid
from contextlib import contextmanager
from datetime import timedelta
from decimal import Decimal
from unittest.mock import patch
from urllib.error import URLError

import pytest
from django.contrib.auth.hashers import check_password
from django.db import connection, transaction
from django.utils import timezone
from rest_framework.test import APIClient

from apps.core import rls
from apps.despacho.pdf_ruta import _safe_filename
from apps.inventario.empaque import etiqueta_resumen_totales, formatear_cajas_y_unidades

pytestmark = [pytest.mark.django_db]


def _crear_escenario_ola_c(empresa, moneda_usd):
    from apps.almacenes.models import Almacen, StockUbicacion, UbicacionAlmacen
    from apps.core.models import Contacto, Usuarios
    from apps.crm.models import Cliente, DireccionCliente
    from apps.despacho.models import (
        Conductor,
        Despacho,
        DetalleDespacho,
        ParadaEntrega,
        RutaDespacho,
        Vehiculo,
        ZonaLogistica,
    )
    from apps.finanzas.models import Moneda, TasaCambio
    from apps.inventario.models import CategoriaProducto, Producto, StockActual, UnidadMedida
    from apps.ventas.models import DetalleFacturaFiscal, FacturaFiscal, NotaVenta

    moneda_ves, _ = Moneda.objects.get_or_create(
        codigo_iso="VES",
        defaults={"nombre": "Bolívar", "simbolo": "Bs.", "es_generica": True, "es_publica": True},
    )
    empresa.id_moneda_base = moneda_usd
    empresa.id_moneda_pais = moneda_ves
    if isinstance(empresa.modulos_activos, list) and empresa.modulos_activos:
        for mod in ("despacho", "inventario", "almacenes", "ventas", "flota"):
            if mod not in empresa.modulos_activos:
                empresa.modulos_activos.append(mod)
    empresa.save()

    TasaCambio.objects.get_or_create(
        id_empresa=empresa,
        id_moneda_origen=moneda_usd,
        id_moneda_destino=moneda_ves,
        fecha_tasa=timezone.localdate(),
        tipo_tasa="OFICIAL_BCV",
        defaults={"valor_tasa": Decimal("50.0000")},
    )

    admin = Usuarios.objects.create_user(
        username=f"olac_adm_{uuid.uuid4().hex[:6]}",
        email=f"olac_adm_{uuid.uuid4().hex[:6]}@omni.test",
        password="ci-only-dummy-key-pass-123!",
        is_staff=True,
    )
    admin.empresas.add(empresa)

    um = UnidadMedida.objects.create(id_empresa=empresa, nombre="Unidad", abreviatura="UND", tipo="CANTIDAD")
    cat = CategoriaProducto.objects.create(id_empresa=empresa, nombre_categoria="Lubricantes Motor")

    prod_caja12 = Producto.objects.create(
        id_empresa=empresa,
        nombre_producto="Aceite Mineral 20W50 Cuarto",
        sku=f"LUB-20W50-{uuid.uuid4().hex[:4].upper()}",
        codigo_barras=f"75912{uuid.uuid4().hex[:7].upper()}",
        id_categoria=cat,
        id_unidad_medida_base=um,
        id_moneda_precio=moneda_usd,
        unidades_por_caja=12,
        peso_unitario_kg=Decimal("0.9500"),
        volumen_unitario_m3=Decimal("0.001200"),
        costo_promedio=Decimal("4.5000"),
        precio_venta_sugerido=Decimal("7.0000"),
    )
    prod_paila = Producto.objects.create(
        id_empresa=empresa,
        nombre_producto="Paila Diesel 15W40 19L",
        sku=f"LUB-PAILA-{uuid.uuid4().hex[:4].upper()}",
        codigo_barras=f"75919{uuid.uuid4().hex[:7].upper()}",
        id_categoria=cat,
        id_unidad_medida_base=um,
        id_moneda_precio=moneda_usd,
        unidades_por_caja=1,
        peso_unitario_kg=Decimal("18.5000"),
        volumen_unitario_m3=Decimal("0.025000"),
        costo_promedio=Decimal("65.0000"),
        precio_venta_sugerido=Decimal("95.0000"),
    )

    almacen = Almacen.objects.create(
        id_empresa=empresa,
        nombre_almacen="Galpón Central Valencia",
        codigo_almacen=f"GCV-{uuid.uuid4().hex[:4].upper()}",
    )
    ubic_a = UbicacionAlmacen.objects.create(
        id_empresa=empresa,
        id_almacen=almacen,
        codigo_ubicacion="A-01-01",
        nombre_ubicacion="Pasillo A Rack 1",
        tipo_ubicacion="ESTANTERIA",
    )
    ubic_b = UbicacionAlmacen.objects.create(
        id_empresa=empresa,
        id_almacen=almacen,
        codigo_ubicacion="B-02-01",
        nombre_ubicacion="Pasillo B Piso",
        tipo_ubicacion="PISO",
    )
    StockActual.objects.create(
        id_empresa=empresa,
        id_producto=prod_caja12,
        id_almacen=almacen,
        cantidad_disponible=Decimal("200.0000"),
    )
    StockActual.objects.create(
        id_empresa=empresa,
        id_producto=prod_paila,
        id_almacen=almacen,
        cantidad_disponible=Decimal("50.0000"),
    )
    StockUbicacion.objects.create(
        id_empresa=empresa,
        id_almacen=almacen,
        id_ubicacion=ubic_a,
        id_producto=prod_caja12,
        cantidad_disponible=Decimal("200.0000"),
    )
    StockUbicacion.objects.create(
        id_empresa=empresa,
        id_almacen=almacen,
        id_ubicacion=ubic_b,
        id_producto=prod_paila,
        cantidad_disponible=Decimal("50.0000"),
    )

    rif_1 = f"J-31{uuid.uuid4().int % 1000000:06d}-1"
    contacto_1 = Contacto.objects.create(
        id_empresa=empresa,
        nombre="Autorepuestos El Viñedo CA",
        rif=rif_1,
        es_cliente=True,
        latitud=None,
        longitud=None,
    )
    cliente_1 = Cliente.objects.create(
        id_empresa=empresa,
        razon_social="Autorepuestos El Viñedo CA",
        rif=rif_1,
        contacto=contacto_1,
    )
    dir_1 = DireccionCliente.objects.create(
        id_empresa=empresa,
        id_cliente=cliente_1,
        tipo_direccion="ENTREGA",
        direccion_completa="Av. Bolívar Norte, Valencia",
        ciudad="Valencia",
        estado_provincia="Carabobo",
        latitud=Decimal("10.210000"),
        longitud=Decimal("-68.005000"),
        es_direccion_principal=True,
    )

    rif_2 = f"J-40{uuid.uuid4().int % 1000000:06d}-2"
    contacto_2 = Contacto.objects.create(
        id_empresa=empresa,
        nombre="Serviteca Naguanagua CA",
        rif=rif_2,
        es_cliente=True,
        latitud=Decimal("10.255000"),
        longitud=Decimal("-68.010000"),
    )
    cliente_2 = Cliente.objects.create(
        id_empresa=empresa,
        razon_social="Serviteca Naguanagua CA",
        rif=rif_2,
        contacto=contacto_2,
    )
    dir_2 = DireccionCliente.objects.create(
        id_empresa=empresa,
        id_cliente=cliente_2,
        tipo_direccion="ENTREGA",
        direccion_completa="Av. Universidad, Naguanagua",
        ciudad="Naguanagua",
        estado_provincia="Carabobo",
        latitud=Decimal("10.255000"),
        longitud=Decimal("-68.010000"),
        es_direccion_principal=True,
    )

    zona = ZonaLogistica.objects.create(
        id_empresa=empresa,
        codigo=f"CAR-{uuid.uuid4().hex[:3].upper()}",
        nombre="Gran Valencia",
        ciudad="Valencia",
        tarifa_base_usd=Decimal("15.0000"),
    )
    vehiculo = Vehiculo.objects.create(
        id_empresa=empresa,
        placa=f"A{uuid.uuid4().hex[:5].upper()}V",
        marca_modelo="Isuzu NPR 750",
        tipo_vehiculo="CAMION_750",
        capacidad_kg=Decimal("5000.0000"),
        latitud_actual=Decimal("10.180000"),
        longitud_actual=Decimal("-67.990000"),
    )
    # Conductor externo SIN usuario ERP (caso real de chofer tercerizado con QR+PIN)
    conductor = Conductor.objects.create(
        id_empresa=empresa,
        id_usuario=None,
        nombre_completo="José Gregorio Chofer",
        cedula="V-15925879",
        grado_licencia="5TA",
        fecha_vencimiento_licencia=timezone.localdate() + timedelta(days=180),
        fecha_vencimiento_certificado_medico=timezone.localdate() + timedelta(days=120),
        id_vehiculo_asignado=vehiculo,
    )

    # Dos notas/facturas/despachos para cliente_1 y uno intermedio para cliente_2
    nv_1a = NotaVenta.objects.create(
        id_empresa=empresa,
        id_cliente=cliente_1,
        numero_nota=f"NV-1A-{uuid.uuid4().hex[:4]}",
        fecha_nota=timezone.localdate(),
        estado="CONFIRMADA",
    )
    fac_1a = FacturaFiscal.objects.create(
        id_empresa=empresa,
        id_cliente=cliente_1,
        id_nota_venta_origen=nv_1a,
        numero_control=f"00-{uuid.uuid4().hex[:6]}",
        numero_factura=f"FAC-1A-{uuid.uuid4().hex[:4].upper()}",
        fecha_emision=timezone.localdate() - timedelta(days=10),
        monto_total=Decimal("280.0000"),
        id_moneda=moneda_usd,
        estado="EMITIDA",
    )
    DetalleFacturaFiscal.objects.create(
        id_factura=fac_1a,
        id_producto=prod_caja12,
        cantidad=Decimal("40.0000"),
        precio_unitario=Decimal("7.0000"),
        subtotal=Decimal("280.0000"),
        total_linea=Decimal("280.0000"),
    )

    nv_1b = NotaVenta.objects.create(
        id_empresa=empresa,
        id_cliente=cliente_1,
        numero_nota=f"NV-1B-{uuid.uuid4().hex[:4]}",
        fecha_nota=timezone.localdate(),
        estado="CONFIRMADA",
    )
    fac_1b = FacturaFiscal.objects.create(
        id_empresa=empresa,
        id_cliente=cliente_1,
        id_nota_venta_origen=nv_1b,
        numero_control=f"00-{uuid.uuid4().hex[:6]}",
        numero_factura=f"FAC-1B-{uuid.uuid4().hex[:4].upper()}",
        fecha_emision=timezone.localdate() - timedelta(days=2),
        monto_total=Decimal("190.0000"),
        id_moneda=moneda_usd,
        estado="EMITIDA",
    )

    nv_2 = NotaVenta.objects.create(
        id_empresa=empresa,
        id_cliente=cliente_2,
        numero_nota=f"NV-2-{uuid.uuid4().hex[:4]}",
        fecha_nota=timezone.localdate(),
        estado="CONFIRMADA",
    )
    fac_2 = FacturaFiscal.objects.create(
        id_empresa=empresa,
        id_cliente=cliente_2,
        id_nota_venta_origen=nv_2,
        numero_control=f"00-{uuid.uuid4().hex[:6]}",
        numero_factura=f"FAC-2-{uuid.uuid4().hex[:4].upper()}",
        fecha_emision=timezone.localdate() - timedelta(days=5),
        monto_total=Decimal("95.0000"),
        id_moneda=moneda_usd,
        estado="EMITIDA",
    )

    desp_1a = Despacho.objects.create(
        id_empresa=empresa,
        numero_despacho=f"DSP-1A-{uuid.uuid4().hex[:4].upper()}",
        id_nota_venta=nv_1a,
        fecha_despacho=timezone.now(),
        id_almacen_origen=almacen,
        direccion_destino=dir_1.direccion_completa,
        estado_despacho="PENDIENTE",
    )
    # 40 cuartos en cajas de 12 => 3 cj + 4 und
    det_1a = DetalleDespacho.objects.create(
        id_despacho=desp_1a,
        id_producto=prod_caja12,
        cantidad_despachada=Decimal("40.0000"),
        id_unidad_medida=um,
    )

    desp_2 = Despacho.objects.create(
        id_empresa=empresa,
        numero_despacho=f"DSP-2-{uuid.uuid4().hex[:4].upper()}",
        id_nota_venta=nv_2,
        fecha_despacho=timezone.now(),
        id_almacen_origen=almacen,
        direccion_destino=dir_2.direccion_completa,
        estado_despacho="PENDIENTE",
    )
    # 2 pailas (unidades_por_caja=1) => 0 cj + 2 und
    DetalleDespacho.objects.create(
        id_despacho=desp_2,
        id_producto=prod_paila,
        cantidad_despachada=Decimal("2.0000"),
        id_unidad_medida=um,
    )

    desp_1b = Despacho.objects.create(
        id_empresa=empresa,
        numero_despacho=f"DSP-1B-{uuid.uuid4().hex[:4].upper()}",
        id_nota_venta=nv_1b,
        fecha_despacho=timezone.now(),
        id_almacen_origen=almacen,
        direccion_destino=dir_1.direccion_completa,
        estado_despacho="PENDIENTE",
    )
    # 24 cuartos en cajas de 12 => 2 cj + 0 und
    DetalleDespacho.objects.create(
        id_despacho=desp_1b,
        id_producto=prod_caja12,
        cantidad_despachada=Decimal("24.0000"),
        id_unidad_medida=um,
    )

    ruta = RutaDespacho.objects.create(
        id_empresa=empresa,
        codigo=f"RUTA-OLAC-{uuid.uuid4().hex[:4].upper()}",
        fecha_ruta=timezone.localdate(),
        id_almacen_origen=almacen,
        origen_lat=Decimal("10.175000"),
        origen_lng=Decimal("-67.995000"),
        id_vehiculo=vehiculo,
        id_conductor=conductor,
        id_zona=zona,
        estado="PLANIFICADA",
        ayudante_nombre="Carlos Ayudante",
        ayudante_cedula="V-22334455",
        numeros_precinto="PREC-0091, PREC-0092",
        observaciones="Despacho prioritario zona norte",
    )
    # Secuencia inicial intercalada: Cliente 1 (#1) -> Cliente 2 (#2) -> Cliente 1 (#3)
    par_1a = ParadaEntrega.objects.create(
        id_empresa=empresa,
        id_ruta=ruta,
        id_despacho=desp_1a,
        id_direccion_cliente=dir_1,
        secuencia=1,
        estado="PENDIENTE",
        latitud=dir_1.latitud,
        longitud=dir_1.longitud,
        direccion_texto=dir_1.direccion_completa,
    )
    par_2 = ParadaEntrega.objects.create(
        id_empresa=empresa,
        id_ruta=ruta,
        id_despacho=desp_2,
        id_direccion_cliente=dir_2,
        secuencia=2,
        estado="PENDIENTE",
        latitud=dir_2.latitud,
        longitud=dir_2.longitud,
        direccion_texto=dir_2.direccion_completa,
    )
    par_1b = ParadaEntrega.objects.create(
        id_empresa=empresa,
        id_ruta=ruta,
        id_despacho=desp_1b,
        id_direccion_cliente=dir_1,
        secuencia=3,
        estado="PENDIENTE",
        latitud=dir_1.latitud,
        longitud=dir_1.longitud,
        direccion_texto=dir_1.direccion_completa,
    )

    return {
        "admin": admin,
        "um": um,
        "cat": cat,
        "prod_caja12": prod_caja12,
        "prod_paila": prod_paila,
        "almacen": almacen,
        "contacto_1": contacto_1,
        "cliente_1": cliente_1,
        "dir_1": dir_1,
        "contacto_2": contacto_2,
        "cliente_2": cliente_2,
        "dir_2": dir_2,
        "zona": zona,
        "vehiculo": vehiculo,
        "conductor": conductor,
        "fac_1a": fac_1a,
        "fac_1b": fac_1b,
        "fac_2": fac_2,
        "desp_1a": desp_1a,
        "det_1a": det_1a,
        "desp_1b": desp_1b,
        "desp_2": desp_2,
        "ruta": ruta,
        "par_1a": par_1a,
        "par_2": par_2,
        "par_1b": par_1b,
    }


# ---------------------------------------------------------------------------
# Bloque 1: Empaque Cajas + Unidades, Migrador 1-Click y Consolidación Multi-Factura
# ---------------------------------------------------------------------------


class TestBloque1EmpaqueYConsolidacionCliente:
    def test_formatear_cajas_y_unidades_casos_borde(self):
        assert formatear_cajas_y_unidades(40, 1) == {
            "cajas": 0,
            "unidades_sueltas": 40,
            "etiqueta": "40 und",
        }
        assert formatear_cajas_y_unidades(40, 0) == {
            "cajas": 0,
            "unidades_sueltas": 40,
            "etiqueta": "40 und",
        }
        assert formatear_cajas_y_unidades(40, "invalido") == {  # type: ignore[arg-type]
            "cajas": 0,
            "unidades_sueltas": 40,
            "etiqueta": "40 und",
        }
        assert formatear_cajas_y_unidades(40, 12) == {
            "cajas": 3,
            "unidades_sueltas": 4,
            "etiqueta": "3 cj + 4 und",
        }
        assert formatear_cajas_y_unidades(36, 12) == {
            "cajas": 3,
            "unidades_sueltas": 0,
            "etiqueta": "3 cj",
        }
        assert formatear_cajas_y_unidades(4, 12) == {
            "cajas": 0,
            "unidades_sueltas": 4,
            "etiqueta": "4 und",
        }
        assert formatear_cajas_y_unidades(Decimal("40.5000"), 12) == {
            "cajas": 3,
            "unidades_sueltas": Decimal("4.5"),
            "etiqueta": "3 cj + 4.5 und",
        }
        assert formatear_cajas_y_unidades(Decimal("36.0000"), 12) == {
            "cajas": 3,
            "unidades_sueltas": Decimal("0"),
            "etiqueta": "3 cj",
        }
        assert formatear_cajas_y_unidades(Decimal("5.2500"), 1) == {
            "cajas": 0,
            "unidades_sueltas": Decimal("5.2500"),
            "etiqueta": "5.25 und",
        }
        assert etiqueta_resumen_totales(5, 2) == "5 cj + 2 und"
        assert etiqueta_resumen_totales(5, 0) == "5 cj"
        assert etiqueta_resumen_totales(0, Decimal("3.5")) == "3.5 und"

        with pytest.raises(ValueError):
            formatear_cajas_y_unidades(Decimal("NaN"), 12)
        with pytest.raises(ValueError):
            formatear_cajas_y_unidades("no-numero", 12)  # type: ignore[arg-type]

    def test_producto_unidades_por_caja_migrador_y_consolidacion_paradas(self, empresa_a, moneda_usd):
        from apps.despacho.serializers import DetalleDespachoSerializer
        from apps.inventario.models import Producto
        from apps.migracion_datos.migrador_1click import (
            MigracionError,
            _aplicar_fila_normalizada,
            _normalizar_fila,
            _parsear_csv_filas,
        )

        ctx = _crear_escenario_ola_c(empresa_a, moneda_usd)
        cli = APIClient()
        cli.force_authenticate(user=ctx["admin"])

        # Validación de rangos en ProductoSerializer (1..100000)
        bad_prod = cli.post(
            "/api/inventario/productos/",
            {
                "id_empresa": str(empresa_a.pk),
                "nombre_producto": "Producto Caja Inválida",
                "sku": f"BAD-BOX-{uuid.uuid4().hex[:4]}",
                "id_categoria": str(ctx["cat"].pk),
                "id_unidad_medida_base": str(ctx["um"].pk),
                "id_moneda_precio": str(moneda_usd.pk),
                "unidades_por_caja": 0,
            },
            format="json",
        )
        assert bad_prod.status_code == 400
        assert "unidades_por_caja" in bad_prod.json()

        ok_prod = cli.post(
            "/api/inventario/productos/",
            {
                "id_empresa": str(empresa_a.pk),
                "nombre_producto": "Caja Filtro Aceite x24",
                "sku": f"FIL-24-{uuid.uuid4().hex[:4].upper()}",
                "id_categoria": str(ctx["cat"].pk),
                "id_unidad_medida_base": str(ctx["um"].pk),
                "id_moneda_precio": str(moneda_usd.pk),
                "unidades_por_caja": 24,
            },
            format="json",
        )
        assert ok_prod.status_code == 201
        assert ok_prod.json()["unidades_por_caja"] == 24

        # Persistencia de units_per_box en migrador_1click (Odoo 20 GS360 -> Producto.unidades_por_caja)
        sku_mig = f"MIG-G360-{uuid.uuid4().hex[:5].upper()}"
        filas_csv = _parsear_csv_filas(
            f"sku,name,units_per_box,list_price\n{sku_mig},Grasa Litio Cartucho,18,6.50\n",
            "productos",
            10,
        )
        assert filas_csv[0]["unidades_por_caja"] == "18"
        fila_norm = _normalizar_fila("productos", filas_csv[0])
        assert fila_norm["unidades_por_caja"] == 18
        accion = _aplicar_fila_normalizada(empresa_a, "productos", fila_norm)
        assert accion == "creado"
        assert Producto.objects.get(id_empresa=empresa_a, sku=sku_mig).unidades_por_caja == 18
        # Actualización idempotente del mismo SKU cambiando unidades_por_caja
        fila_norm["unidades_por_caja"] = 24
        assert _aplicar_fila_normalizada(empresa_a, "productos", fila_norm) == "actualizado"
        assert Producto.objects.get(id_empresa=empresa_a, sku=sku_mig).unidades_por_caja == 24

        fila_default = _normalizar_fila(
            "productos",
            {"sku": f"{sku_mig}-DEF", "nombre_producto": "Tambor 200L", "unidades_por_caja": 0},
        )
        assert fila_default["unidades_por_caja"] == 1

        with pytest.raises(MigracionError):
            _normalizar_fila(
                "productos",
                {"sku": f"{sku_mig}-BIG", "nombre_producto": "Exceso", "unidades_por_caja": 100001},
            )

        # DetalleDespachoSerializer expone cajas, unidades_sueltas, etiqueta_empaque y unidades_por_caja
        det_data = DetalleDespachoSerializer(ctx["det_1a"]).data
        assert det_data["unidades_por_caja"] == 12
        assert det_data["cajas"] == 3
        assert det_data["unidades_sueltas"] == 4
        assert det_data["etiqueta_empaque"] == "3 cj + 4 und"

        # RutaDespachoSerializer: totales (3 cj + 4 und) + (2 und) + (2 cj) = 5 cj + 6 und
        res_ruta = cli.get(f"/api/despacho/rutas-despacho/{ctx['ruta'].pk}/")
        assert res_ruta.status_code == 200
        body_ruta = res_ruta.json()
        assert body_ruta["total_cajas"] == 5
        assert body_ruta["total_unidades_sueltas"] == 6
        assert body_ruta["etiqueta_empaque"] == "5 cj + 6 und"

        grupos = body_ruta["paradas_agrupadas_por_cliente"]
        assert len(grupos) == 2
        grupo_c1 = next(g for g in grupos if g["id_cliente"] == str(ctx["cliente_1"].pk))
        assert grupo_c1["cantidad_paradas"] == 2
        assert grupo_c1["total_cajas"] == 5
        assert grupo_c1["total_unidades_sueltas"] == 4
        assert grupo_c1["etiqueta_empaque"] == "5 cj + 4 und"
        assert ctx["fac_1a"].numero_factura in grupo_c1["facturas"]
        assert ctx["fac_1b"].numero_factura in grupo_c1["facturas"]

        # Consolidación física de paradas del mismo cliente: [c1, c2, c1] -> [c1, c1, c2]
        res_cons = cli.post(f"/api/despacho/rutas-despacho/{ctx['ruta'].pk}/consolidar-paradas-cliente/")
        assert res_cons.status_code == 200
        paradas_ordenadas = res_cons.json()["paradas"]
        assert [p["cliente_id"] for p in paradas_ordenadas] == [
            str(ctx["cliente_1"].pk),
            str(ctx["cliente_1"].pk),
            str(ctx["cliente_2"].pk),
        ]
        assert [p["secuencia"] for p in paradas_ordenadas] == [1, 2, 3]


# ---------------------------------------------------------------------------
# Bloque 2: Control Preventivo Vehículo / Chofer (Licencia, Médico, RCV, SADA, INTT)
# ---------------------------------------------------------------------------


class TestBloque2CumplimientoVialRuta:
    def test_cumplimiento_vial_alertas_y_bloqueo_estricto(self, empresa_a, moneda_usd):
        from apps.flota.models import DocumentoVehiculo, UnidadFlota

        ctx = _crear_escenario_ola_c(empresa_a, moneda_usd)
        cli = APIClient()
        cli.force_authenticate(user=ctx["admin"])

        # API Conductor: aliases grado_licencia / fecha_vencimiento_licencia + certificado médico
        hoy = timezone.localdate()
        res_patch_cond = cli.patch(
            f"/api/despacho/conductores/{ctx['conductor'].pk}/",
            {
                "grado_licencia": "3RA",
                "fecha_vencimiento_licencia": (hoy - timedelta(days=5)).isoformat(),
                "fecha_vencimiento_certificado_medico": (hoy + timedelta(days=10)).isoformat(),
            },
            format="json",
        )
        assert res_patch_cond.status_code == 200
        assert res_patch_cond.json()["grado_licencia"] == "3RA"
        assert res_patch_cond.json()["licencia_grado"] == "3RA"
        assert "pin_portal_hash" not in res_patch_cond.json()

        # Vinculamos UnidadFlota con documentos SADA vencido, RCV por vencer (<=15d) e INTT vencido
        unidad = UnidadFlota.objects.create(
            id_empresa=empresa_a,
            codigo=f"UF-{uuid.uuid4().hex[:4].upper()}",
            placa=ctx["vehiculo"].placa,
            marca="Isuzu",
            modelo="NPR 750",
            tipo_unidad="CAMION_750",
            id_vehiculo_tms=ctx["vehiculo"],
        )
        DocumentoVehiculo.objects.create(
            id_empresa=empresa_a,
            id_unidad=unidad,
            tipo_documento="PERMISO_SADA",
            numero_documento="SADA-2025-991",
            fecha_vencimiento=hoy - timedelta(days=3),
            estado="VENCIDO",
        )
        DocumentoVehiculo.objects.create(
            id_empresa=empresa_a,
            id_unidad=unidad,
            tipo_documento="RCV",
            numero_documento="RCV-2026-881",
            fecha_vencimiento=hoy + timedelta(days=12),
            estado="POR_VENCER",
        )
        DocumentoVehiculo.objects.create(
            id_empresa=empresa_a,
            id_unidad=unidad,
            tipo_documento="INSPECCION_INTT",
            numero_documento="INTT-2025-110",
            fecha_vencimiento=hoy - timedelta(days=20),
            estado="VENCIDO",
        )

        # GET verificar-cumplimiento detecta y persiste todas las alertas
        res_ver = cli.get(f"/api/despacho/rutas-despacho/{ctx['ruta'].pk}/verificar-cumplimiento/")
        assert res_ver.status_code == 200
        vbody = res_ver.json()
        assert vbody["cumple"] is False
        assert vbody["tiene_vencidos_criticos"] is True
        codigos = {a["codigo"] for a in vbody["alertas"]}
        assert "LICENCIA_VENCIDO" in codigos
        assert "CERTIFICADO_MEDICO_POR_VENCER" in codigos
        assert "GRADO_LICENCIA_INSUFICIENTE" in codigos
        assert "PERMISO_SADA_VENCIDO" in codigos
        assert "RCV_POR_VENCER" in codigos
        assert "INSPECCION_INTT_VENCIDO" in codigos

        # Iniciar con bloquear_si_vencido=True -> bloqueado con HTTP 400 y ruta sigue PLANIFICADA
        res_blk = cli.post(
            f"/api/despacho/rutas-despacho/{ctx['ruta'].pk}/iniciar/",
            {"bloquear_si_vencido": True},
            format="json",
        )
        assert res_blk.status_code == 400
        assert "bloqueado por cumplimiento vial" in res_blk.json()["detail"].lower()
        ctx["ruta"].refresh_from_db()
        assert ctx["ruta"].estado == "PLANIFICADA"

        # Iniciar en modo default (bloquear_si_vencido=False) -> inicia registrando alertas en ruta.alertas_cumplimiento
        res_ok = cli.post(f"/api/despacho/rutas-despacho/{ctx['ruta'].pk}/iniciar/", {}, format="json")
        assert res_ok.status_code == 200
        assert res_ok.json()["estado"] == "EN_CURSO"
        ctx["ruta"].refresh_from_db()
        assert len(ctx["ruta"].alertas_cumplimiento) >= 5


# ---------------------------------------------------------------------------
# Bloque 3: Dos Reportes PDF Operativos de Galpón y Ruta (ReportLab)
# ---------------------------------------------------------------------------


class TestBloque3ReportesPdfRutaGalpon:
    def test_manifiesto_y_consolidado_carga_pdf_y_aislamiento_tenant(self, empresa_a, empresa_b, moneda_usd):
        from apps.despacho.models import RutaDespacho

        ctx = _crear_escenario_ola_c(empresa_a, moneda_usd)
        cli = APIClient()
        cli.force_authenticate(user=ctx["admin"])

        # Sanitización _safe_filename contra header injection / path traversal
        assert _safe_filename('ruta../maliciosa"\r\nX-Inj: 1') == "ruta_maliciosa_X-Inj_1.pdf"
        assert _safe_filename("...") == "reporte_ruta.pdf"

        # Generamos QR primero para cubrir rama con token_acceso_qr y alertas viales en el PDF
        cli.post(f"/api/despacho/rutas-despacho/{ctx['ruta'].pk}/generar-acceso-qr/", {}, format="json")

        # base_url con esquema inválido -> HTTP 400
        bad_base = cli.get(
            f"/api/despacho/rutas-despacho/{ctx['ruta'].pk}/manifiesto-pdf/?base_url=javascript:alert(1)"
        )
        assert bad_base.status_code == 400

        res_manif = cli.get(
            f"/api/despacho/rutas-despacho/{ctx['ruta'].pk}/manifiesto-pdf/?base_url=https://erp.omni.test"
        )
        assert res_manif.status_code == 200
        assert res_manif["Content-Type"] == "application/pdf"
        assert 'inline; filename="manifiesto_ruta_' in res_manif["Content-Disposition"]
        assert res_manif.content.startswith(b"%PDF-")
        assert b"%%EOF" in res_manif.content[-128:]
        assert len(res_manif.content) > 1500

        res_carga = cli.get(f"/api/despacho/rutas-despacho/{ctx['ruta'].pk}/consolidado-carga-pdf/")
        assert res_carga.status_code == 200
        assert res_carga["Content-Type"] == "application/pdf"
        assert 'inline; filename="consolidado_carga_' in res_carga["Content-Disposition"]
        assert res_carga.content.startswith(b"%PDF-")
        assert b"%%EOF" in res_carga.content[-128:]
        assert len(res_carga.content) > 1500

        # Ruta sin paradas: ambos generadores PDF responden limpiamente sin errores
        ruta_vacia = RutaDespacho.objects.create(
            id_empresa=empresa_a,
            codigo=f"RUTA-VACIA-{uuid.uuid4().hex[:4].upper()}",
            fecha_ruta=timezone.localdate(),
            id_almacen_origen=ctx["almacen"],
            estado="PLANIFICADA",
        )
        assert cli.get(f"/api/despacho/rutas-despacho/{ruta_vacia.pk}/manifiesto-pdf/").status_code == 200
        assert cli.get(f"/api/despacho/rutas-despacho/{ruta_vacia.pk}/consolidado-carga-pdf/").status_code == 200

        # Aislamiento multi-tenant: usuario de empresa_b recibe 404 en ambos PDFs de empresa_a
        ctx_b = _crear_escenario_ola_c(empresa_b, moneda_usd)
        cli_b = APIClient()
        cli_b.force_authenticate(user=ctx_b["admin"])
        assert cli_b.get(f"/api/despacho/rutas-despacho/{ctx['ruta'].pk}/manifiesto-pdf/").status_code == 404
        assert cli_b.get(f"/api/despacho/rutas-despacho/{ctx['ruta'].pk}/consolidado-carga-pdf/").status_code == 404


# ---------------------------------------------------------------------------
# Bloque 4: Acceso Ligero de Chofer por QR + Cédula + PIN de 6 Dígitos y Lockout
# ---------------------------------------------------------------------------


class TestBloque4AccesoLigeroChoferQrPin:
    def test_pin_pbkdf2_lockout_5_intentos_y_aislamiento_estricto_token_efimero(
        self, empresa_a, empresa_b, moneda_usd
    ):
        from apps.despacho.models import Despacho, DetalleDespacho, ParadaEntrega, RutaDespacho

        ctx = _crear_escenario_ola_c(empresa_a, moneda_usd)
        ctx_b = _crear_escenario_ola_c(empresa_b, moneda_usd)

        cli_admin = APIClient()
        cli_admin.force_authenticate(user=ctx["admin"])

        # 1. Validación PIN numérico estricto de 6 dígitos y almacenamiento exclusivo con hash PBKDF2
        assert (
            cli_admin.post(
                f"/api/despacho/conductores/{ctx['conductor'].pk}/configurar-pin/",
                {"pin": "12345"},
                format="json",
            ).status_code
            == 400
        )
        pin_plano = "482910"
        res_pin = cli_admin.post(
            f"/api/despacho/conductores/{ctx['conductor'].pk}/configurar-pin/",
            {"pin": pin_plano},
            format="json",
        )
        assert res_pin.status_code == 200
        assert res_pin.json()["pin_configurado"] is True
        ctx["conductor"].refresh_from_db()
        assert ctx["conductor"].pin_portal_hash != pin_plano
        assert ctx["conductor"].pin_portal_hash.startswith("pbkdf2_")
        assert check_password(pin_plano, ctx["conductor"].pin_portal_hash)

        # Jamás se expone pin_portal_hash en GET /conductores/
        det_cond = cli_admin.get(f"/api/despacho/conductores/{ctx['conductor'].pk}/").json()
        assert "pin_portal_hash" not in det_cond
        assert det_cond["pin_configurado"] is True

        # 2. Generar acceso QR en la ruta principal y crear una SEGUNDA ruta del MISMO conductor
        res_qr = cli_admin.post(
            f"/api/despacho/rutas-despacho/{ctx['ruta'].pk}/generar-acceso-qr/",
            {"ttl_horas": 24, "base_url": "https://erp.omni.test"},
            format="json",
        )
        assert res_qr.status_code == 200
        token_qr = res_qr.json()["token_qr"]
        assert len(token_qr) >= 32
        assert res_qr.json()["portal_url"].startswith("https://erp.omni.test/despacho/portal-conductor?qr=")

        desp_otra = Despacho.objects.create(
            id_empresa=empresa_a,
            numero_despacho=f"DSP-OTRA-{uuid.uuid4().hex[:4]}",
            fecha_despacho=timezone.now(),
            id_almacen_origen=ctx["almacen"],
            direccion_destino="Otra Ruta Mismo Chofer",
            estado_despacho="PENDIENTE",
        )
        DetalleDespacho.objects.create(
            id_despacho=desp_otra,
            id_producto=ctx["prod_paila"],
            cantidad_despachada=Decimal("1.0000"),
            id_unidad_medida=ctx["um"],
        )
        otra_ruta = RutaDespacho.objects.create(
            id_empresa=empresa_a,
            codigo=f"RUTA-OTRA-{uuid.uuid4().hex[:4]}",
            fecha_ruta=timezone.localdate(),
            id_almacen_origen=ctx["almacen"],
            id_vehiculo=ctx["vehiculo"],
            id_conductor=ctx["conductor"],
            estado="PLANIFICADA",
        )
        parada_otra_ruta = ParadaEntrega.objects.create(
            id_empresa=empresa_a,
            id_ruta=otra_ruta,
            id_despacho=desp_otra,
            secuencia=1,
            estado="PENDIENTE",
            direccion_texto="Otra Ruta Mismo Chofer",
        )

        # 3. Lockout tras 5 intentos fallidos en /autenticar-pin/
        cli_anon = APIClient()
        assert (
            cli_anon.post(
                "/api/despacho/portal-conductor/autenticar-pin/",
                {"token_qr": "qr-inexistente-0000000000000000", "cedula": "V-15925879", "pin": pin_plano},
                format="json",
            ).status_code
            == 403
        )
        for intento in range(1, 5):
            r_fail = cli_anon.post(
                "/api/despacho/portal-conductor/autenticar-pin/",
                {"token_qr": token_qr, "cedula": "V-15925879", "pin": "000000"},
                format="json",
            )
            assert r_fail.status_code == 403
            ctx["conductor"].refresh_from_db()
            assert ctx["conductor"].intentos_fallidos_pin == intento

        # 5to intento fallido -> bloquea por 15 minutos con HTTP 429
        r_lock = cli_anon.post(
            "/api/despacho/portal-conductor/autenticar-pin/",
            {"token_qr": token_qr, "cedula": "V-15925879", "pin": "000000"},
            format="json",
        )
        assert r_lock.status_code == 429
        ctx["conductor"].refresh_from_db()
        assert ctx["conductor"].bloqueado_pin_hasta is not None

        # Incluso con el PIN correcto, sigue bloqueado con 429 mientras no venza el lockout
        r_while_locked = cli_anon.post(
            "/api/despacho/portal-conductor/autenticar-pin/",
            {"token_qr": token_qr, "cedula": "V-15925879", "pin": pin_plano},
            format="json",
        )
        assert r_while_locked.status_code == 429

        # Rotar/configurar PIN desde logística limpia el lockout
        cli_admin.post(
            f"/api/despacho/conductores/{ctx['conductor'].pk}/configurar-pin/",
            {"pin": pin_plano},
            format="json",
        )

        # Autenticación exitosa (probando normalización de cédula "15.925.879" contra "V-15925879")
        r_auth = cli_anon.post(
            "/api/despacho/portal-conductor/autenticar-pin/",
            {"token_qr": token_qr, "cedula": "15.925.879", "pin": pin_plano},
            format="json",
        )
        assert r_auth.status_code == 200
        driver_token = r_auth.json()["driver_token"]
        assert r_auth.json()["ruta_id"] == str(ctx["ruta"].pk)

        # 4. Operación autorizada exclusivamente sobre ctx["ruta"] con X-Driver-Portal-Token y Bearer
        cli_chofer = APIClient()
        cli_chofer.credentials(HTTP_X_DRIVER_PORTAL_TOKEN=driver_token)

        mis_rutas = cli_chofer.get("/api/despacho/portal-conductor/mis-rutas/")
        assert mis_rutas.status_code == 200
        rutas_visibles = mis_rutas.json()["rutas"]
        # Solo ve SU única ruta del QR (NO ve otra_ruta aunque sea del mismo conductor!)
        assert [r["id_ruta"] for r in rutas_visibles] == [str(ctx["ruta"].pk)]

        # Escaneo de bulto válido e inválido
        assert (
            cli_chofer.post(
                f"/api/despacho/portal-conductor/paradas/{ctx['par_1a'].pk}/escanear-bulto/",
                {"codigo_bulto": "SKU-NO-EXISTE"},
                format="json",
            ).status_code
            == 400
        )
        res_scan = cli_chofer.post(
            f"/api/despacho/portal-conductor/paradas/{ctx['par_1a'].pk}/escanear-bulto/",
            {"codigo_bulto": ctx["prod_caja12"].sku},
            format="json",
        )
        assert res_scan.status_code == 200
        assert res_scan.json()["verificado"] is True

        # Reporte de ubicación GPS del vehículo y mapa de la ruta del chofer
        res_ubic = cli_chofer.post(
            "/api/despacho/portal-conductor/registrar-ubicacion/",
            {"latitud": "10.195000", "longitud": "-68.001000"},
            format="json",
        )
        assert res_ubic.status_code == 200
        assert res_ubic.json()["latitud_actual"] == "10.195000"
        assert cli_chofer.get("/api/despacho/portal-conductor/mapa-ruta/").status_code == 200

        # También acepta Authorization: Bearer <driver_token> en portal-conductor sin interferir con JWT
        cli_bearer = APIClient()
        cli_bearer.credentials(HTTP_AUTHORIZATION=f"Bearer {driver_token}")
        assert cli_bearer.get("/api/despacho/portal-conductor/mis-rutas/").status_code == 200

        # 5. Aislamiento estricto: bloqueado fuera de su ruta, fuera de su empresa y en todo el backoffice ERP
        assert (
            cli_chofer.post(
                f"/api/despacho/portal-conductor/paradas/{parada_otra_ruta.pk}/escanear-bulto/",
                {"codigo_bulto": ctx["prod_paila"].sku},
                format="json",
            ).status_code
            == 403
        )
        assert (
            cli_chofer.post(
                f"/api/despacho/portal-conductor/paradas/{ctx_b['par_1a'].pk}/escanear-bulto/",
                {"codigo_bulto": ctx_b["prod_caja12"].sku},
                format="json",
            ).status_code
            == 403
        )
        assert cli_chofer.get(f"/api/despacho/portal-conductor/mis-rutas/?empresa={empresa_b.pk}").status_code == 403
        assert cli_chofer.get("/api/despacho/rutas-despacho/").status_code == 401
        assert cli_bearer.get("/api/despacho/conductores/").status_code == 401
        assert cli_bearer.get("/api/inventario/productos/").status_code == 401

        # ePOD directo por el chofer externo (sin usuario ERP) sobre su parada autorizada
        res_epod_ext = cli_chofer.post(
            "/api/despacho/portal-conductor/registrar-epod/",
            {
                "id_parada": str(ctx["par_1a"].pk),
                "resultado": "ENTREGADA",
                "receptor_nombre": "Encargado Almacén Cliente",
                "receptor_cedula": "V-18001122",
                "latitud": "10.210000",
                "longitud": "-68.005000",
            },
            format="json",
        )
        assert res_epod_ext.status_code == 200
        assert res_epod_ext.json()["despacho_estado"] == "ENTREGADO"

        # Rotar el QR de la ruta invalida inmediatamente el token efímero anterior
        cli_admin.post(
            f"/api/despacho/rutas-despacho/{ctx['ruta'].pk}/generar-acceso-qr/",
            {},
            format="json",
        )
        assert cli_chofer.get("/api/despacho/portal-conductor/mis-rutas/").status_code == 401


# ---------------------------------------------------------------------------
# Bloque 5: Causales RLS, Devoluciones en Puerta (180d), Auto-Aprendizaje GPS y Mapa OSRM
# ---------------------------------------------------------------------------


class TestBloque5CausalesDevolucionesPuertaGpsYMapa:
    def test_rls_tablas_ola_c_bajo_rol_no_superuser(self, rls_test_role, empresa_a, empresa_b, moneda_usd):
        from apps.despacho.models import CausalNovedadDespacho, DevolucionPuertaRuta

        for tabla in ("despacho_causal_novedad", "despacho_devolucion_puerta"):
            assert rls.RLS_TABLES.get(tabla) == "id_empresa_id"
            with connection.cursor() as cur:
                cur.execute(
                    "SELECT relrowsecurity, relforcerowsecurity FROM pg_class WHERE relname = %s",
                    [tabla],
                )
                row = cur.fetchone()
                assert row == (True, True), f"RLS/FORCE RLS inactivo en {tabla}: {row}"

        ctx_a = _crear_escenario_ola_c(empresa_a, moneda_usd)
        ctx_b = _crear_escenario_ola_c(empresa_b, moneda_usd)

        cau_a = CausalNovedadDespacho.objects.create(
            id_empresa=empresa_a,
            codigo="AVERIA_A",
            nombre="Avería A",
            tipo="DEVOLUCION_PUERTA",
        )
        CausalNovedadDespacho.objects.create(
            id_empresa=empresa_b,
            codigo="AVERIA_B",
            nombre="Avería B",
            tipo="DEVOLUCION_PUERTA",
        )
        dev_a = DevolucionPuertaRuta.objects.create(
            id_empresa=empresa_a,
            id_ruta=ctx_a["ruta"],
            id_cliente=ctx_a["cliente_1"],
            causal=cau_a,
            items_json=[{"sku": ctx_a["prod_caja12"].sku, "cantidad": "2.0000"}],
        )
        DevolucionPuertaRuta.objects.create(
            id_empresa=empresa_b,
            id_ruta=ctx_b["ruta"],
            id_cliente=ctx_b["cliente_1"],
            items_json=[{"sku": ctx_b["prod_caja12"].sku, "cantidad": "1.0000"}],
        )

        with transaction.atomic():
            with connection.cursor() as cur:
                if rls_test_role:
                    cur.execute(f"SET LOCAL ROLE {rls_test_role}")
                # Fail-closed sin contexto
                cur.execute("SELECT set_config(%s, 'off', true)", [rls.GUC_BYPASS])
                cur.execute("SELECT set_config(%s, '', true)", [rls.GUC_EMPRESAS])
                assert CausalNovedadDespacho.objects.count() == 0
                assert DevolucionPuertaRuta.objects.count() == 0

                # Solo ve empresa_a
                cur.execute("SELECT set_config(%s, %s, true)", [rls.GUC_EMPRESAS, str(empresa_a.pk)])
                assert list(CausalNovedadDespacho.objects.values_list("pk", flat=True)) == [cau_a.pk]
                assert list(DevolucionPuertaRuta.objects.values_list("pk", flat=True)) == [dev_a.pk]

    def test_causales_devolucion_puerta_180_dias_sin_nc_hasta_recepcion_galpon(self, empresa_a, moneda_usd):
        from apps.inventario.models import MovimientoInventario, StockActual
        from apps.ventas.models import FacturaFiscal, NotaCreditoFiscal

        ctx = _crear_escenario_ola_c(empresa_a, moneda_usd)
        cli = APIClient()
        cli.force_authenticate(user=ctx["admin"])

        # 1. Siembra idempotente del catálogo estándar de causales
        r_cat1 = cli.post("/api/despacho/causales-novedad/cargar-catalogo/", {}, format="json")
        assert r_cat1.status_code == 200
        assert r_cat1.json()["creadas"] == 8
        r_cat2 = cli.post("/api/despacho/causales-novedad/cargar-catalogo/", {}, format="json")
        assert r_cat2.status_code == 200
        assert r_cat2.json()["creadas"] == 0
        assert r_cat2.json()["actualizadas"] == 8

        causales = r_cat2.json()["causales"]
        cau_con_foto = next(c for c in causales if c["codigo"] == "ENVASE_AVERIADO_HISTORICO")
        cau_sin_foto = next(c for c in causales if c["codigo"] == "ACUERDO_COMERCIAL_DEVOLUCION")

        # 2. Factura histórica vencida (> 180 días: 195 días) excluida de facturas-retornables y rechazada
        fac_vieja = FacturaFiscal.objects.create(
            id_empresa=empresa_a,
            id_cliente=ctx["cliente_1"],
            numero_control=f"00-{uuid.uuid4().hex[:6]}",
            numero_factura=f"FAC-OLD-{uuid.uuid4().hex[:4]}",
            fecha_emision=timezone.localdate() - timedelta(days=195),
            monto_total=Decimal("100.0000"),
            id_moneda=moneda_usd,
            estado="EMITIDA",
        )
        res_ret = cli.get(
            f"/api/despacho/portal-conductor/facturas-retornables/?cliente={ctx['cliente_1'].pk}&ruta={ctx['ruta'].pk}"
        )
        assert res_ret.status_code == 200
        ids_retornables = {f["id_factura"] for f in res_ret.json()["facturas"]}
        assert str(ctx["fac_1a"].pk) in ids_retornables
        assert str(fac_vieja.pk) not in ids_retornables

        # Rechaza factura > 180 días (HTTP 400)
        r_old = cli.post(
            "/api/despacho/portal-conductor/registrar-devolucion-puerta/",
            {
                "id_ruta": str(ctx["ruta"].pk),
                "id_parada": str(ctx["par_1a"].pk),
                "id_cliente": str(ctx["cliente_1"].pk),
                "id_factura_historica": str(fac_vieja.pk),
                "items": [{"id_producto": str(ctx["prod_caja12"].pk), "cantidad": "5"}],
            },
            format="json",
        )
        assert r_old.status_code == 400
        assert "180 días" in r_old.json()["detail"]

        # Rechaza factura de otro cliente (HTTP 400)
        r_otro_cli = cli.post(
            "/api/despacho/portal-conductor/registrar-devolucion-puerta/",
            {
                "id_ruta": str(ctx["ruta"].pk),
                "id_cliente": str(ctx["cliente_1"].pk),
                "id_factura_historica": str(ctx["fac_2"].pk),
                "items": [{"id_producto": str(ctx["prod_caja12"].pk), "cantidad": "2"}],
            },
            format="json",
        )
        assert r_otro_cli.status_code == 400

        # Rechaza causal con requiere_foto=True si no envía foto_evidencia
        r_no_foto = cli.post(
            "/api/despacho/portal-conductor/registrar-devolucion-puerta/",
            {
                "id_ruta": str(ctx["ruta"].pk),
                "id_cliente": str(ctx["cliente_1"].pk),
                "id_factura_historica": str(ctx["fac_1a"].pk),
                "causal": cau_con_foto["id_causal"],
                "items": [{"id_producto": str(ctx["prod_caja12"].pk), "cantidad": "14"}],
            },
            format="json",
        )
        assert r_no_foto.status_code == 400

        # 3. Registro válido queda en REGISTRADA_CHOFER SIN emitir NC Fiscal NI alterar inventario
        stock_antes = StockActual.objects.get(
            id_empresa=empresa_a, id_producto=ctx["prod_caja12"], id_almacen=ctx["almacen"]
        ).cantidad_disponible
        ncs_antes = NotaCreditoFiscal.objects.filter(id_empresa=empresa_a).count()
        movs_antes = MovimientoInventario.objects.filter(
            id_empresa=empresa_a, nombre_modelo_origen="despacho.DevolucionPuertaRuta"
        ).count()

        r_dev = cli.post(
            "/api/despacho/portal-conductor/registrar-devolucion-puerta/",
            {
                "id_ruta": str(ctx["ruta"].pk),
                "id_parada": str(ctx["par_1a"].pk),
                "id_cliente": str(ctx["cliente_1"].pk),
                "id_factura_historica": str(ctx["fac_1a"].pk),
                "causal": cau_sin_foto["id_causal"],
                "items": [{"id_producto": str(ctx["prod_caja12"].pk), "cantidad": "14", "lote": "L-2026"}],
                "latitud": "10.210000",
                "longitud": "-68.005000",
                "observaciones": "Cliente devuelve 1 caja + 2 cuartos de factura hace 10 días",
            },
            format="json",
        )
        assert r_dev.status_code == 201
        dev_body = r_dev.json()
        assert dev_body["estado"] == "REGISTRADA_CHOFER"
        assert dev_body["items_json"][0]["etiqueta_empaque"] == "1 cj + 2 und"
        assert NotaCreditoFiscal.objects.filter(id_empresa=empresa_a).count() == ncs_antes
        assert (
            MovimientoInventario.objects.filter(
                id_empresa=empresa_a, nombre_modelo_origen="despacho.DevolucionPuertaRuta"
            ).count()
            == movs_antes
        )
        assert (
            StockActual.objects.get(
                id_empresa=empresa_a, id_producto=ctx["prod_caja12"], id_almacen=ctx["almacen"]
            ).cantidad_disponible
            == stock_antes
        )

        # 4. Recepción en Galpón confirma físicamente e ingresa stock por ENTRADA
        dev_id = dev_body["id_devolucion_puerta"]
        r_conf = cli.post(
            f"/api/despacho/devoluciones-puerta/{dev_id}/confirmar-recepcion/",
            {"decision": "RECIBIDA_GALPON", "ingresar_inventario": True, "observaciones": "Auditado conforme"},
            format="json",
        )
        assert r_conf.status_code == 200
        assert r_conf.json()["estado"] == "RECIBIDA_GALPON"
        assert len(r_conf.json()["movimientos_inventario"]) == 1
        stock_despues = StockActual.objects.get(
            id_empresa=empresa_a, id_producto=ctx["prod_caja12"], id_almacen=ctx["almacen"]
        ).cantidad_disponible
        assert stock_despues == stock_antes + Decimal("14.0000")

        # Doble confirmación rechazada con HTTP 400
        assert (
            cli.post(
                f"/api/despacho/devoluciones-puerta/{dev_id}/confirmar-recepcion/",
                {"decision": "RECIBIDA_GALPON"},
                format="json",
            ).status_code
            == 400
        )

        # También validamos creación backoffice y rechazo en galpón (sin mover stock)
        r_dev2 = cli.post(
            "/api/despacho/devoluciones-puerta/",
            {
                "id_ruta": str(ctx["ruta"].pk),
                "id_cliente": str(ctx["cliente_1"].pk),
                "items": [{"sku": ctx["prod_paila"].sku, "cantidad": "1"}],
            },
            format="json",
        )
        assert r_dev2.status_code == 201
        r_rej = cli.post(
            f"/api/despacho/devoluciones-puerta/{r_dev2.json()['id_devolucion_puerta']}/confirmar-recepcion/",
            {"decision": "RECHAZADA", "observaciones": "Envase abierto no retornable"},
            format="json",
        )
        assert r_rej.status_code == 200
        assert r_rej.json()["estado"] == "RECHAZADA"
        assert r_rej.json()["movimientos_inventario"] == []

    def test_auto_aprendizaje_gps_guarda_antideriva_500m_y_mapa_osrm_antissrf(self, empresa_a, moneda_usd):
        ctx = _crear_escenario_ola_c(empresa_a, moneda_usd)
        cli = APIClient()
        cli.force_authenticate(user=ctx["admin"])

        # 1. Cliente 1 NO tiene coordenadas en Contacto:
        #    - Parada 1a con actualizar_gps_cliente=False -> NO aprende coordenadas
        assert ctx["contacto_1"].latitud is None
        r_epod_no_learn = cli.post(
            f"/api/despacho/paradas/{ctx['par_1a'].pk}/registrar-epod/",
            {
                "resultado": "ENTREGADA",
                "receptor_nombre": "María Gómez",
                "latitud": "10.210500",
                "longitud": "-68.005200",
                "actualizar_gps_cliente": False,
            },
            format="json",
        )
        assert r_epod_no_learn.status_code == 200
        assert r_epod_no_learn.json()["gps_cliente_aprendido"] is False
        ctx["contacto_1"].refresh_from_db()
        assert ctx["contacto_1"].latitud is None

        #    - Parada 1b del mismo Cliente 1 con actualizar_gps_cliente=True -> aprende GPS en Contacto
        r_epod_learn = cli.post(
            f"/api/despacho/paradas/{ctx['par_1b'].pk}/registrar-epod/",
            {
                "resultado": "ENTREGADA",
                "receptor_nombre": "María Gómez",
                "latitud": "10.210500",
                "longitud": "-68.005200",
                "actualizar_gps_cliente": True,
            },
            format="json",
        )
        assert r_epod_learn.status_code == 200
        assert r_epod_learn.json()["gps_cliente_aprendido"] is True
        ctx["contacto_1"].refresh_from_db()
        assert ctx["contacto_1"].latitud == Decimal("10.210500")
        assert ctx["contacto_1"].longitud == Decimal("-68.005200")

        # 2. Cliente 2 YA tiene coordenadas maestras (10.255000, -68.010000):
        #    - ePOD registrado a > 2 km de distancia (10.280000, -68.010000) -> NO sobrescribe Contacto
        #      y registra alerta_desviacion_gps_metros > 500
        r_epod_drift = cli.post(
            f"/api/despacho/paradas/{ctx['par_2'].pk}/registrar-epod/",
            {
                "resultado": "ENTREGADA",
                "receptor_nombre": "Pedro Taller",
                "latitud": "10.280000",
                "longitud": "-68.010000",
                "actualizar_gps_cliente": True,
            },
            format="json",
        )
        assert r_epod_drift.status_code == 200
        assert r_epod_drift.json()["gps_cliente_aprendido"] is False
        desviacion = Decimal(r_epod_drift.json()["alerta_desviacion_gps_metros"])
        assert desviacion > Decimal("500")
        ctx["contacto_2"].refresh_from_db()
        assert ctx["contacto_2"].latitud == Decimal("10.255000")
        assert ctx["contacto_2"].longitud == Decimal("-68.010000")

        # 3. Mapa de ruta: Haversine por defecto, OSRM con caché, fallback offline y bloqueo anti-SSRF
        r_map_hav = cli.get(f"/api/despacho/rutas-despacho/{ctx['ruta'].pk}/mapa-ruta/")
        assert r_map_hav.status_code == 200
        assert r_map_hav.json()["polilinea"]["fuente"] == "HAVERSINE_FALLBACK"
        assert len(r_map_hav.json()["polilinea"]["coordenadas"]) >= 3

        # Bloqueo anti-SSRF ante URL interna o HTTP no seguro
        r_ssrf_http = cli.get(
            f"/api/despacho/rutas-despacho/{ctx['ruta'].pk}/mapa-ruta/?usar_osrm=1&osrm_url=http://127.0.0.1:5000"
        )
        assert r_ssrf_http.status_code == 400
        assert "anti-ssrf" in r_ssrf_http.json()["detail"].lower()

        r_ssrf_meta = cli.get(
            f"/api/despacho/rutas-despacho/{ctx['ruta'].pk}/mapa-ruta/?usar_osrm=1&osrm_url=https://169.254.169.254"
        )
        assert r_ssrf_meta.status_code == 400

        # OSRM exitoso mockeado -> persiste en caché y segunda consulta no invoca red
        osrm_payload = json.dumps(
            {
                "code": "Ok",
                "routes": [
                    {
                        "distance": 8450.0,
                        "duration": 920.0,
                        "geometry": {
                            "type": "LineString",
                            "coordinates": [[-67.995, 10.175], [-68.005, 10.21], [-68.01, 10.255]],
                        },
                    }
                ],
            }
        ).encode("utf-8")

        @contextmanager
        def _fake_urlopen(_req, timeout=4):
            assert timeout <= 5
            yield io.BytesIO(osrm_payload)

        with (
            patch("apps.despacho.services_tms.validar_url_externa_segura", return_value="93.184.216.34"),
            patch("apps.despacho.services_tms.abrir_url_sin_redirects", side_effect=_fake_urlopen) as mock_open,
        ):
            r_osrm_1 = cli.get(f"/api/despacho/rutas-despacho/{ctx['ruta'].pk}/mapa-ruta/?usar_osrm=1")
            assert r_osrm_1.status_code == 200
            assert r_osrm_1.json()["polilinea"]["fuente"] == "OSRM"
            assert r_osrm_1.json()["polilinea"]["distancia_km"] == 8.45
            assert mock_open.call_count == 1

            # Segunda llamada usa caché en BD sin abrir conexión externa
            r_osrm_2 = cli.get(f"/api/despacho/rutas-despacho/{ctx['ruta'].pk}/mapa-ruta/?usar_osrm=1")
            assert r_osrm_2.status_code == 200
            assert r_osrm_2.json()["polilinea"]["fuente"] == "OSRM"
            assert mock_open.call_count == 1

        # Fallback determinístico a Haversine cuando OSRM falla o está offline (forzando recálculo)
        with (
            patch("apps.despacho.services_tms.validar_url_externa_segura", return_value="93.184.216.34"),
            patch("apps.despacho.services_tms.abrir_url_sin_redirects", side_effect=URLError("offline")),
        ):
            r_osrm_fb = cli.get(
                f"/api/despacho/rutas-despacho/{ctx['ruta'].pk}/mapa-ruta/?usar_osrm=1&forzar_recalculo=1"
            )
            assert r_osrm_fb.status_code == 200
            assert r_osrm_fb.json()["polilinea"]["fuente"] == "HAVERSINE_FALLBACK"


# ---------------------------------------------------------------------------
# Cobertura exhaustiva de ramas defensivas, validadores, idempotencia QR y clean()
# ---------------------------------------------------------------------------


class TestCoberturaExhaustivaRamasOlaC:
    def test_validaciones_defensivas_modelos_serializers_servicios_y_endpoints(self, empresa_a, empresa_b, moneda_usd):
        from django.core import signing
        from django.core.exceptions import ValidationError as DjangoValidationError
        from rest_framework import serializers as drf_serializers

        from apps.configuracion_motor.models import ParametroSistema
        from apps.despacho.models import CausalNovedadDespacho, DevolucionPuertaRuta, ParadaEntrega, RutaDespacho
        from apps.despacho.portal_conductor import DRIVER_TOKEN_SALT, _cedulas_coinciden
        from apps.despacho.serializers_tms import (
            CausalNovedadDespachoSerializer,
            CerrarRutaInputSerializer,
            DevolucionPuertaRutaSerializer,
            ItemDevolucionPuertaInputSerializer,
            RegistrarDevolucionPuertaInputSerializer,
        )
        from apps.despacho.services_tms import (
            TMSError,
            _evaluar_auto_aprendizaje_gps_cliente,
            _numero_suelto_json,
            _resolver_usuario_orm,
            agrupar_paradas_por_cliente,
            configurar_pin_conductor,
            confirmar_recepcion_devolucion_puerta,
            consolidar_paradas_mismo_cliente,
            generar_acceso_qr_ruta,
            listar_facturas_retornables_cliente,
            obtener_geometria_mapa_ruta,
            registrar_devolucion_puerta_ruta,
            registrar_epod_parada,
            resolver_cliente_y_documentos_parada,
            resumen_empaque_parada,
        )
        from apps.ventas.models import FacturaFiscal

        ctx_a = _crear_escenario_ola_c(empresa_a, moneda_usd)
        ctx_b = _crear_escenario_ola_c(empresa_b, moneda_usd)

        # 1. Helpers puros y comparación de cédula/RIF
        assert _numero_suelto_json(3) == 3
        assert _numero_suelto_json(Decimal("2.5")) == 2.5
        assert _cedulas_coinciden("V-15925879-3", "15925879") is True
        assert _cedulas_coinciden("12", "12") is False
        assert resumen_empaque_parada(ParadaEntrega())["total_cajas"] == 0

        # 2. __str__ y clean() de CausalNovedadDespacho y DevolucionPuertaRuta
        causal_a = CausalNovedadDespacho.objects.create(
            id_empresa=empresa_a,
            codigo="FOTO_REQ",
            nombre="Daño en recepción",
            tipo="ENTREGA_PARCIAL",
            requiere_foto=True,
        )
        causal_b = CausalNovedadDespacho.objects.create(
            id_empresa=empresa_b,
            codigo="CAUSAL_B",
            nombre="Causal B",
            tipo="DEVOLUCION_PUERTA",
        )
        assert "FOTO_REQ" in str(causal_a)

        dev_sin_emp = DevolucionPuertaRuta()
        dev_sin_emp.clean()  # sin id_empresa_id retorna sin error

        dev_ok = DevolucionPuertaRuta(
            id_empresa=empresa_a,
            id_ruta=ctx_a["ruta"],
            id_cliente=ctx_a["cliente_1"],
            items_json=[{"sku": "X", "cantidad": "1"}],
        )
        assert ctx_a["ruta"].codigo in str(dev_ok)

        fac_vieja = FacturaFiscal.objects.create(
            id_empresa=empresa_a,
            id_cliente=ctx_a["cliente_1"],
            numero_control=f"00-{uuid.uuid4().hex[:6]}",
            numero_factura=f"F-OLD-{uuid.uuid4().hex[:4]}",
            fecha_emision=timezone.localdate() - timedelta(days=200),
            monto_total=Decimal("50.0000"),
            id_moneda=moneda_usd,
            estado="EMITIDA",
        )
        fac_futura = FacturaFiscal.objects.create(
            id_empresa=empresa_a,
            id_cliente=ctx_a["cliente_1"],
            numero_control=f"00-{uuid.uuid4().hex[:6]}",
            numero_factura=f"F-FUT-{uuid.uuid4().hex[:4]}",
            fecha_emision=timezone.localdate() + timedelta(days=5),
            monto_total=Decimal("50.0000"),
            id_moneda=moneda_usd,
            estado="EMITIDA",
        )

        for kwargs_bad in (
            {"id_empresa": empresa_a, "id_ruta": ctx_b["ruta"], "id_cliente": ctx_a["cliente_1"]},
            {
                "id_empresa": empresa_a,
                "id_ruta": ctx_a["ruta"],
                "id_parada": ctx_b["par_1a"],
                "id_cliente": ctx_a["cliente_1"],
            },
            {"id_empresa": empresa_a, "id_ruta": ctx_a["ruta"], "id_cliente": ctx_b["cliente_1"]},
            {
                "id_empresa": empresa_a,
                "id_ruta": ctx_a["ruta"],
                "id_cliente": ctx_a["cliente_1"],
                "causal": causal_b,
            },
            {
                "id_empresa": empresa_a,
                "id_ruta": ctx_a["ruta"],
                "id_cliente": ctx_a["cliente_1"],
                "id_factura_historica": ctx_b["fac_1a"],
            },
            {
                "id_empresa": empresa_a,
                "id_ruta": ctx_a["ruta"],
                "id_cliente": ctx_a["cliente_1"],
                "id_factura_historica": ctx_a["fac_2"],
            },
            {
                "id_empresa": empresa_a,
                "id_ruta": ctx_a["ruta"],
                "id_cliente": ctx_a["cliente_1"],
                "id_factura_historica": fac_vieja,
            },
            {
                "id_empresa": empresa_a,
                "id_ruta": ctx_a["ruta"],
                "id_cliente": ctx_a["cliente_1"],
                "id_factura_historica": fac_futura,
            },
        ):
            with pytest.raises(DjangoValidationError):
                DevolucionPuertaRuta(**kwargs_bad).clean()

        # 3. Serializers: rechazo de NUL bytes, campos vacíos y FKs cross-tenant
        assert not CausalNovedadDespachoSerializer(
            data={"codigo": "   ", "nombre": "Vacío", "tipo": "ENTREGA_FALLIDA"}
        ).is_valid()
        assert not CausalNovedadDespachoSerializer(
            data={"codigo": "BAD\x00", "nombre": "Nul", "tipo": "ENTREGA_FALLIDA"}
        ).is_valid()
        assert not ItemDevolucionPuertaInputSerializer(data={"cantidad": "2"}).is_valid()
        assert not RegistrarDevolucionPuertaInputSerializer(
            data={
                "id_cliente": str(ctx_a["cliente_1"].pk),
                "items": [{"sku": "SKU1", "cantidad": "1"}],
                "foto_evidencia": "data:image/png\x00bad",
            }
        ).is_valid()
        assert not CerrarRutaInputSerializer(data={"observaciones": "obs\x00bad"}).is_valid()
        assert CerrarRutaInputSerializer(
            data={"kilometraje_final": "1200.50", "observaciones": "Cierre OK"}
        ).is_valid()

        from apps.core.models import Usuarios
        from apps.crm.models import DireccionCliente
        from apps.despacho.models import Conductor, Despacho
        from apps.despacho.portal_conductor import DriverPortalPrincipal

        ruta_a2 = RutaDespacho.objects.create(
            id_empresa=empresa_a,
            codigo=f"R-A2-{uuid.uuid4().hex[:4]}",
            fecha_ruta=timezone.localdate(),
            id_almacen_origen=ctx_a["almacen"],
            id_conductor=ctx_a["conductor"],
            id_vehiculo=None,
            estado="PLANIFICADA",
        )
        desp_ref = Despacho.objects.create(
            id_empresa=empresa_a,
            numero_despacho=f"DSP-REF-{uuid.uuid4().hex[:4]}",
            referencia_externa="GUIA-EXT-77",
            fecha_despacho=timezone.now(),
            id_almacen_origen=ctx_a["almacen"],
            direccion_destino="Sin Nota Venta",
            estado_despacho="PENDIENTE",
        )
        dir_sin_gps = DireccionCliente.objects.create(
            id_empresa=empresa_a,
            id_cliente=ctx_a["cliente_1"],
            tipo_direccion="ENTREGA",
            direccion_completa="Sucursal Sin GPS",
            ciudad="Valencia",
            estado_provincia="Carabobo",
            latitud=None,
            longitud=None,
        )
        par_a2 = ParadaEntrega.objects.create(
            id_empresa=empresa_a,
            id_ruta=ruta_a2,
            id_despacho=desp_ref,
            id_direccion_cliente=dir_sin_gps,
            secuencia=1,
            estado="RECHAZADA",
            latitud=None,
            longitud=None,
            direccion_texto="Sucursal Sin GPS",
        )
        desp_ref2 = Despacho.objects.create(
            id_empresa=empresa_a,
            numero_despacho=f"DSP-REF2-{uuid.uuid4().hex[:4]}",
            fecha_despacho=timezone.now(),
            id_almacen_origen=ctx_a["almacen"],
            direccion_destino="Sucursal Con GPS",
            estado_despacho="PENDIENTE",
        )
        ParadaEntrega.objects.create(
            id_empresa=empresa_a,
            id_ruta=ruta_a2,
            id_despacho=desp_ref2,
            id_direccion_cliente=dir_sin_gps,
            secuencia=2,
            estado="ENTREGA_PARCIAL",
            latitud=Decimal("10.220000"),
            longitud=Decimal("-68.010000"),
            direccion_texto="Sucursal Con GPS",
        )
        info_ref = resolver_cliente_y_documentos_parada(par_a2)
        assert "GUIA-EXT-77" in info_ref["documentos"]
        grupos_a2 = agrupar_paradas_por_cliente(ruta_a2)
        assert grupos_a2[0]["estado_grupo"] == "ENTREGA_PARCIAL"
        assert grupos_a2[0]["latitud"] == "10.220000"
        ParadaEntrega.objects.filter(id_ruta=ruta_a2).update(estado="RECHAZADA")
        assert agrupar_paradas_por_cliente(ruta_a2)[0]["estado_grupo"] == "RECHAZADA"

        with pytest.raises(DjangoValidationError):
            DevolucionPuertaRuta(
                id_empresa=empresa_a,
                id_ruta=ctx_a["ruta"],
                id_parada=par_a2,
                id_cliente=ctx_a["cliente_1"],
            ).clean()

        cond_con_usr = Conductor.objects.create(
            id_empresa=empresa_a,
            id_usuario=ctx_a["admin"],
            nombre_completo="Chofer Interno",
            cedula="V-19887766",
        )
        princ_interno = DriverPortalPrincipal(conductor=cond_con_usr, ruta=ruta_a2, empresa=empresa_a)
        assert _resolver_usuario_orm(princ_interno, empresa_a) == ctx_a["admin"]

        assert (
            _evaluar_auto_aprendizaje_gps_cliente(par_a2, lat_q=None, lng_q=None, actualizar_gps_cliente=True)[
                "gps_aprendido"
            ]
            is False
        )
        ctx_a["contacto_1"].latitud = None
        ctx_a["contacto_1"].longitud = None
        ctx_a["contacto_1"].save(update_fields=["latitud", "longitud"])
        assert (
            _evaluar_auto_aprendizaje_gps_cliente(
                par_a2,
                lat_q=Decimal("10.211100"),
                lng_q=Decimal("-68.006600"),
                actualizar_gps_cliente=True,
            )["gps_aprendido"]
            is True
        )
        dir_sin_gps.refresh_from_db()
        assert dir_sin_gps.latitud == Decimal("10.211100")
        ctx_a["contacto_1"].latitud = None
        ctx_a["contacto_1"].longitud = None
        ctx_a["contacto_1"].save(update_fields=["latitud", "longitud"])

        with pytest.raises(TMSError):
            registrar_epod_parada(
                ctx_a["par_1a"],
                ctx_a["admin"],
                resultado="RECHAZADA",
                motivo_rechazo="X",
                causal_id=uuid.uuid4(),
            )

        class _ReqStub:
            def __init__(self, user):
                self.user = user

        req_ctx = {"request": _ReqStub(ctx_a["admin"])}
        for payload_ser_bad in (
            {
                "id_ruta": ctx_a["ruta"].pk,
                "id_cliente": ctx_a["cliente_1"].pk,
                "foto_evidencia": "x\x00y",
            },
            {"id_ruta": ctx_b["ruta"].pk, "id_cliente": ctx_a["cliente_1"].pk},
            {
                "id_ruta": ctx_a["ruta"].pk,
                "id_parada": ctx_b["par_1a"].pk,
                "id_cliente": ctx_a["cliente_1"].pk,
            },
            {"id_ruta": ctx_a["ruta"].pk, "id_cliente": ctx_b["cliente_1"].pk},
            {
                "id_ruta": ctx_a["ruta"].pk,
                "id_cliente": ctx_a["cliente_1"].pk,
                "causal": causal_b.pk,
            },
            {
                "id_ruta": ctx_a["ruta"].pk,
                "id_cliente": ctx_a["cliente_1"].pk,
                "id_factura_historica": ctx_b["fac_1a"].pk,
            },
            {
                "id_ruta": ctx_a["ruta"].pk,
                "id_cliente": ctx_a["cliente_1"].pk,
                "id_factura_historica": ctx_a["fac_2"].pk,
            },
            {
                "id_ruta": ctx_a["ruta"].pk,
                "id_parada": par_a2.pk,
                "id_cliente": ctx_a["cliente_1"].pk,
            },
            {
                "id_ruta": ctx_a["ruta"].pk,
                "id_cliente": ctx_a["cliente_1"].pk,
                "id_factura_historica": fac_vieja.pk,
            },
        ):
            ser_dev = DevolucionPuertaRutaSerializer(data=payload_ser_bad, context=req_ctx)
            assert not ser_dev.is_valid()

        assert DevolucionPuertaRutaSerializer(
            data={
                "id_ruta": ctx_a["ruta"].pk,
                "id_parada": ctx_a["par_1a"].pk,
                "id_cliente": ctx_a["cliente_1"].pk,
                "id_factura_historica": ctx_a["fac_1a"].pk,
                "items_json": [{"sku": "S", "cantidad": "1"}],
            },
            context=req_ctx,
        ).is_valid()

        # _SafeSaveSerializerMixin captura IntegrityError (código duplicado en misma empresa) -> ValidationError (400)
        ser_dup = CausalNovedadDespachoSerializer(
            data={"codigo": "FOTO_REQ", "nombre": "Duplicada", "tipo": "ENTREGA_FALLIDA"},
            context=req_ctx,
        )
        assert ser_dup.is_valid()
        with pytest.raises(drf_serializers.ValidationError):
            ser_dup.save(id_empresa=empresa_a)

        # 4. Ramas defensivas de servicios TMS
        with pytest.raises(TMSError):
            configurar_pin_conductor(ctx_a["conductor"], pin="12ab")
        with pytest.raises(TMSError):
            generar_acceso_qr_ruta(ctx_a["ruta"], ttl_horas=0)
        with pytest.raises(TMSError):
            generar_acceso_qr_ruta(ctx_a["ruta"], base_url="ftp://invalido")

        ruta_sin_cond = RutaDespacho.objects.create(
            id_empresa=empresa_a,
            codigo=f"R-NOCOND-{uuid.uuid4().hex[:4]}",
            fecha_ruta=timezone.localdate(),
            id_almacen_origen=ctx_a["almacen"],
            estado="PLANIFICADA",
        )
        with pytest.raises(TMSError):
            generar_acceso_qr_ruta(ruta_sin_cond)
        # consolidar_paradas_mismo_cliente con <=1 parada retorna sin error y mapa sin tramos
        assert consolidar_paradas_mismo_cliente(ruta_sin_cond).pk == ruta_sin_cond.pk
        assert obtener_geometria_mapa_ruta(ruta_sin_cond)["polilinea"]["fuente"] == "SIN_TRAMO"

        ruta_cancelada = RutaDespacho.objects.create(
            id_empresa=empresa_a,
            codigo=f"R-CANC-{uuid.uuid4().hex[:4]}",
            fecha_ruta=timezone.localdate(),
            id_almacen_origen=ctx_a["almacen"],
            id_conductor=ctx_a["conductor"],
            estado="CANCELADA",
        )
        with pytest.raises(TMSError):
            generar_acceso_qr_ruta(ruta_cancelada)
        with pytest.raises(TMSError):
            consolidar_paradas_mismo_cliente(ruta_cancelada)

        with pytest.raises(TMSError):
            listar_facturas_retornables_cliente(empresa=empresa_a, cliente=ctx_b["cliente_1"])

        fac_anulada = FacturaFiscal.objects.create(
            id_empresa=empresa_a,
            id_cliente=ctx_a["cliente_1"],
            numero_control=f"00-{uuid.uuid4().hex[:6]}",
            numero_factura=f"F-ANU-{uuid.uuid4().hex[:4]}",
            fecha_emision=timezone.localdate() - timedelta(days=3),
            monto_total=Decimal("50.0000"),
            id_moneda=moneda_usd,
            estado="ANULADA",
        )
        for bad_dev_args in (
            {
                "empresa": empresa_a,
                "ruta": ctx_b["ruta"],
                "cliente": ctx_a["cliente_1"],
                "items": [{"sku": "S", "cantidad": "1"}],
            },
            {
                "empresa": empresa_a,
                "ruta": ruta_cancelada,
                "cliente": ctx_a["cliente_1"],
                "items": [{"sku": "S", "cantidad": "1"}],
            },
            {
                "empresa": empresa_a,
                "ruta": ctx_a["ruta"],
                "cliente": ctx_b["cliente_1"],
                "items": [{"sku": "S", "cantidad": "1"}],
            },
            {
                "empresa": empresa_a,
                "ruta": ctx_a["ruta"],
                "parada": par_a2,
                "cliente": ctx_a["cliente_1"],
                "items": [{"sku": "S", "cantidad": "1"}],
            },
            {
                "empresa": empresa_a,
                "ruta": ctx_a["ruta"],
                "cliente": ctx_a["cliente_1"],
                "causal": causal_b,
                "items": [{"sku": "S", "cantidad": "1"}],
            },
            {
                "empresa": empresa_a,
                "ruta": ctx_a["ruta"],
                "cliente": ctx_a["cliente_1"],
                "factura_historica": fac_anulada,
                "items": [{"sku": "S", "cantidad": "1"}],
            },
            {"empresa": empresa_a, "ruta": ctx_a["ruta"], "cliente": ctx_a["cliente_1"], "items": []},
            {"empresa": empresa_a, "ruta": ctx_a["ruta"], "cliente": ctx_a["cliente_1"], "items": ["no-dict"]},
            {"empresa": empresa_a, "ruta": ctx_a["ruta"], "cliente": ctx_a["cliente_1"], "items": [{"cantidad": "1"}]},
            {
                "empresa": empresa_a,
                "ruta": ctx_a["ruta"],
                "cliente": ctx_a["cliente_1"],
                "items": [{"sku": "BAD\x01SKU", "cantidad": "1"}],
            },
            {
                "empresa": empresa_a,
                "ruta": ctx_a["ruta"],
                "cliente": ctx_a["cliente_1"],
                "items": [{"sku": "S", "cantidad": "0"}],
            },
            {
                "empresa": empresa_a,
                "ruta": ctx_a["ruta"],
                "cliente": ctx_a["cliente_1"],
                "items": [{"id_producto": uuid.uuid4(), "cantidad": "1"}],
            },
            {
                "empresa": empresa_a,
                "ruta": ctx_a["ruta"],
                "cliente": ctx_a["cliente_1"],
                "factura_historica": fac_futura,
                "items": [{"sku": "S", "cantidad": "1"}],
            },
            {
                "empresa": empresa_a,
                "ruta": ctx_a["ruta"],
                "cliente": ctx_a["cliente_1"],
                "latitud": "999",
                "longitud": "-68",
                "items": [{"sku": "S", "cantidad": "1"}],
            },
        ):
            with pytest.raises(TMSError):
                registrar_devolucion_puerta_ruta(**bad_dev_args)

        dev_tmp = registrar_devolucion_puerta_ruta(
            empresa=empresa_a,
            ruta=ctx_a["ruta"],
            cliente=ctx_a["cliente_1"],
            items=[{"sku": "SKU-LIBRE", "nombre_producto": "Ítem Libre", "cantidad": "3", "unidades_por_caja": 2}],
        )
        with pytest.raises(TMSError):
            confirmar_recepcion_devolucion_puerta(dev_tmp, ctx_a["admin"], decision="INVALIDA")
        with pytest.raises(TMSError):
            confirmar_recepcion_devolucion_puerta(
                dev_tmp, ctx_a["admin"], decision="RECIBIDA_GALPON", almacen_destino=ctx_b["almacen"]
            )

        # 5. Endpoints Backoffice Causales y Devoluciones Puerta + filtros + almacén destino
        cli = APIClient()
        cli.force_authenticate(user=ctx_a["admin"])

        assert cli.get("/api/despacho/causales-novedad/?tipo=ENTREGA_PARCIAL").status_code == 200
        r_create_cau = cli.post(
            "/api/despacho/causales-novedad/",
            {"codigo": "  nueva_cau  ", "nombre": "Causal Nueva", "tipo": "ENTREGA_FALLIDA", "requiere_foto": False},
            format="json",
        )
        assert r_create_cau.status_code == 201
        assert r_create_cau.json()["codigo"] == "NUEVA_CAU"

        assert (
            cli.get(f"/api/despacho/devoluciones-puerta/?ruta={ctx_a['ruta'].pk}&estado=REGISTRADA_CHOFER").status_code
            == 200
        )
        assert cli.get("/api/despacho/devoluciones-puerta/facturas-retornables/").status_code == 400
        assert (
            cli.get(f"/api/despacho/devoluciones-puerta/facturas-retornables/?cliente={uuid.uuid4()}").status_code
            == 404
        )
        assert (
            cli.get(
                f"/api/despacho/devoluciones-puerta/facturas-retornables/?cliente={ctx_a['cliente_1'].pk}"
            ).status_code
            == 200
        )

        # Errores 400 controlados en POST /api/despacho/devoluciones-puerta/, generar-acceso-qr y confirmar-recepcion
        assert (
            cli.post(
                f"/api/despacho/rutas-despacho/{ruta_sin_cond.pk}/generar-acceso-qr/",
                {},
                format="json",
            ).status_code
            == 400
        )
        assert (
            cli.post(
                "/api/despacho/devoluciones-puerta/",
                {"id_cliente": str(ctx_a["cliente_1"].pk), "items": [{"sku": "X", "cantidad": "1"}]},
                format="json",
            ).status_code
            == 400
        )
        assert (
            cli.post(
                "/api/despacho/devoluciones-puerta/",
                {
                    "id_ruta": str(ctx_b["ruta"].pk),
                    "id_cliente": str(ctx_a["cliente_1"].pk),
                    "items": [{"sku": "X", "cantidad": "1"}],
                },
                format="json",
            ).status_code
            == 400
        )
        assert (
            cli.post(
                "/api/despacho/devoluciones-puerta/",
                {
                    "id_ruta": str(ctx_a["ruta"].pk),
                    "id_cliente": str(ctx_b["cliente_1"].pk),
                    "items": [{"sku": "X", "cantidad": "1"}],
                },
                format="json",
            ).status_code
            == 400
        )
        assert (
            cli.post(
                "/api/despacho/devoluciones-puerta/",
                {
                    "id_ruta": str(ctx_a["ruta"].pk),
                    "id_parada": str(ctx_b["par_1a"].pk),
                    "id_cliente": str(ctx_a["cliente_1"].pk),
                    "items": [{"sku": "X", "cantidad": "1"}],
                },
                format="json",
            ).status_code
            == 400
        )
        assert (
            cli.post(
                "/api/despacho/devoluciones-puerta/",
                {
                    "id_ruta": str(ctx_a["ruta"].pk),
                    "id_cliente": str(ctx_a["cliente_1"].pk),
                    "id_factura_historica": str(ctx_b["fac_1a"].pk),
                    "items": [{"sku": "X", "cantidad": "1"}],
                },
                format="json",
            ).status_code
            == 400
        )
        assert (
            cli.post(
                "/api/despacho/devoluciones-puerta/",
                {
                    "id_ruta": str(ctx_a["ruta"].pk),
                    "id_cliente": str(ctx_a["cliente_1"].pk),
                    "causal": str(causal_b.pk),
                    "items": [{"sku": "X", "cantidad": "1"}],
                },
                format="json",
            ).status_code
            == 400
        )
        assert (
            cli.post(
                f"/api/despacho/devoluciones-puerta/{dev_tmp.pk}/confirmar-recepcion/",
                {"decision": "RECIBIDA_GALPON", "id_almacen_destino": str(ctx_b["almacen"].pk)},
                format="json",
            ).status_code
            == 400
        )
        assert (
            cli.post(
                f"/api/despacho/devoluciones-puerta/{dev_tmp.pk}/confirmar-recepcion/",
                {"decision": "RECIBIDA_GALPON", "id_almacen_destino": str(ctx_a["almacen"].pk)},
                format="json",
            ).status_code
            == 200
        )

        # 6. Autenticación DriverPortalTokenAuthentication + Idempotency-Key con DriverPortalPrincipal + Política GPS
        ParametroSistema.objects.update_or_create(
            id_empresa=empresa_a,
            codigo_parametro="despacho.auto_aprendizaje_gps_cliente",
            defaults={
                "nombre_parametro": "Auto-aprendizaje GPS clientes en ePOD",
                "valor_parametro": "true",
                "tipo_dato": "BOOLEANO",
                "activo": True,
            },
        )
        configurar_pin_conductor(ctx_a["conductor"], pin="918273")
        qr_data = generar_acceso_qr_ruta(ctx_a["ruta"], ttl_horas=12)

        cli_anon = APIClient()
        # NUL byte en autenticar-pin -> 400
        assert (
            cli_anon.post(
                "/api/despacho/portal-conductor/autenticar-pin/",
                {"token_qr": "abcd1234abcd1234\x00", "cedula": "V-15925879", "pin": "918273"},
                format="json",
            ).status_code
            == 400
        )
        r_login = cli_anon.post(
            "/api/despacho/portal-conductor/autenticar-pin/",
            {"token_qr": qr_data["token_qr"], "cedula": "V-15925879", "pin": "918273"},
            format="json",
        )
        assert r_login.status_code == 200
        drv_tok = r_login.json()["driver_token"]

        # Tokens malformados, demasiado largos, alcance inválido y expirados -> 401
        for bad_tok in (
            "x" * 2055,
            "corrupt-token",
            signing.dumps({"scope": "otro_scope"}, salt=DRIVER_TOKEN_SALT),
            signing.dumps(
                {
                    "scope": "driver_portal",
                    "ruta_id": str(ctx_a["ruta"].pk),
                    "conductor_id": str(ctx_a["conductor"].pk),
                    "empresa_id": str(empresa_a.pk),
                    "qr_sig": "0000",
                    "exp_ts": 1000,
                },
                salt=DRIVER_TOKEN_SALT,
            ),
            signing.dumps(
                {
                    "scope": "driver_portal",
                    "ruta_id": str(ruta_cancelada.pk),
                    "conductor_id": str(ctx_a["conductor"].pk),
                    "empresa_id": str(empresa_a.pk),
                    "qr_sig": "0000",
                    "exp_ts": int((timezone.now() + timedelta(hours=2)).timestamp()),
                },
                salt=DRIVER_TOKEN_SALT,
            ),
        ):
            c_bad = APIClient()
            c_bad.credentials(HTTP_AUTHORIZATION=f"DriverPortal {bad_tok}")
            assert c_bad.get("/api/despacho/portal-conductor/mis-rutas/").status_code == 401

        qr_a2 = generar_acceso_qr_ruta(ruta_a2, ttl_horas=4)
        r_login_a2 = cli_anon.post(
            "/api/despacho/portal-conductor/autenticar-pin/",
            {"token_qr": qr_a2["token_qr"], "cedula": "V-15925879", "pin": "918273"},
            format="json",
        )
        cli_drv_a2 = APIClient()
        cli_drv_a2.credentials(HTTP_X_DRIVER_PORTAL_TOKEN=r_login_a2.json()["driver_token"])
        assert (
            cli_drv_a2.post(
                "/api/despacho/portal-conductor/registrar-ubicacion/",
                {"latitud": "10.20", "longitud": "-68.00"},
                format="json",
            ).status_code
            == 400
        )
        usr_sin_ruta = Usuarios.objects.create_user(
            username=f"noruta_{uuid.uuid4().hex[:6]}",
            email=f"noruta_{uuid.uuid4().hex[:6]}@omni.test",
            password="ci-only-dummy-key-pass-123!",
            is_staff=False,
        )
        usr_sin_ruta.empresas.add(empresa_a)
        cli_sin_ruta = APIClient()
        cli_sin_ruta.force_authenticate(user=usr_sin_ruta)
        assert (
            cli_sin_ruta.post(
                "/api/despacho/portal-conductor/registrar-ubicacion/",
                {"latitud": "10.20", "longitud": "-68.00"},
                format="json",
            ).status_code
            == 400
        )

        # Esquema Authorization: DriverPortal <tok> + Idempotency-Key (cubre apps/core/idempotency.py línea 137)
        cli_drv = APIClient()
        cli_drv.credentials(HTTP_AUTHORIZATION=f"DriverPortal {drv_tok}")
        idem_key = f"idem-drv-{uuid.uuid4().hex[:12]}"
        r_idem_1 = cli_drv.post(
            f"/api/despacho/portal-conductor/paradas/{ctx_a['par_1a'].pk}/escanear-bulto/",
            {"codigo_bulto": ctx_a["prod_caja12"].sku},
            format="json",
            HTTP_IDEMPOTENCY_KEY=idem_key,
        )
        r_idem_2 = cli_drv.post(
            f"/api/despacho/portal-conductor/paradas/{ctx_a['par_1a'].pk}/escanear-bulto/",
            {"codigo_bulto": ctx_a["prod_caja12"].sku},
            format="json",
            HTTP_IDEMPOTENCY_KEY=idem_key,
        )
        assert r_idem_1.status_code == 200
        assert r_idem_2.status_code == 200
        assert r_idem_1.json() == r_idem_2.json()

        # Permisos cruzados en mis-rutas/?conductor= y ruta_id ajeno
        assert (
            cli_drv.get(f"/api/despacho/portal-conductor/mis-rutas/?conductor={ctx_b['conductor'].pk}").status_code
            == 403
        )
        assert cli_drv.get(f"/api/despacho/portal-conductor/mapa-ruta/?ruta={ctx_b['ruta'].pk}").status_code == 403
        assert cli_drv.get("/api/despacho/portal-conductor/facturas-retornables/").status_code == 400
        assert (
            cli_drv.get(f"/api/despacho/portal-conductor/facturas-retornables/?cliente={uuid.uuid4()}").status_code
            == 404
        )
        assert (
            cli_drv.get(
                f"/api/despacho/portal-conductor/facturas-retornables/?cliente={ctx_a['cliente_1'].pk}"
            ).status_code
            == 200
        )
        assert (
            cli_drv.post(
                f"/api/despacho/portal-conductor/paradas/{ctx_a['par_1a'].pk}/escanear-bulto/",
                {"codigo_bulto": "SKU\x00BAD"},
                format="json",
            ).status_code
            == 400
        )
        for bad_portal_dev in (
            {"id_cliente": str(ctx_b["cliente_1"].pk), "items": [{"sku": "S", "cantidad": "1"}]},
            {
                "id_cliente": str(ctx_a["cliente_1"].pk),
                "id_parada": str(ctx_b["par_1a"].pk),
                "items": [{"sku": "S", "cantidad": "1"}],
            },
            {
                "id_cliente": str(ctx_a["cliente_1"].pk),
                "id_factura_historica": str(ctx_b["fac_1a"].pk),
                "items": [{"sku": "S", "cantidad": "1"}],
            },
            {
                "id_cliente": str(ctx_a["cliente_1"].pk),
                "causal": str(causal_b.pk),
                "items": [{"sku": "S", "cantidad": "1"}],
            },
        ):
            assert cli_drv.post(
                "/api/despacho/portal-conductor/registrar-devolucion-puerta/",
                bad_portal_dev,
                format="json",
            ).status_code in (400, 403)

        # ePOD con causal que exige foto sin foto -> 400; luego con foto + auto-aprendizaje por ParametroSistema
        assert (
            cli_drv.post(
                f"/api/despacho/portal-conductor/paradas/{ctx_a['par_1a'].pk}/epod/",
                {
                    "resultado": "ENTREGA_PARCIAL",
                    "receptor_nombre": "Ana",
                    "causal": str(causal_a.pk),
                    "detalles_entrega": [
                        {"id_detalle_despacho": str(ctx_a["det_1a"].pk), "cantidad_entregada": "36.0000"}
                    ],
                },
                format="json",
            ).status_code
            == 400
        )
        r_epod_cau = cli_drv.post(
            f"/api/despacho/portal-conductor/paradas/{ctx_a['par_1a'].pk}/epod/",
            {
                "resultado": "ENTREGA_PARCIAL",
                "receptor_nombre": "Ana",
                "causal": str(causal_a.pk),
                "foto_url": "data:image/jpeg;base64,AAECAw==",
                "latitud": "10.210100",
                "longitud": "-68.005100",
                "detalles_entrega": [
                    {"id_detalle_despacho": str(ctx_a["det_1a"].pk), "cantidad_entregada": "36.0000"}
                ],
            },
            format="json",
        )
        assert r_epod_cau.status_code == 200
        assert r_epod_cau.json()["gps_cliente_aprendido"] is True

        # Parada 2 (Contacto 2 ya tiene GPS 10.255000, -68.010000): entrega a <500m NO genera alerta
        r_epod_cerca = cli_drv.post(
            f"/api/despacho/portal-conductor/paradas/{ctx_a['par_2'].pk}/epod/",
            {
                "resultado": "ENTREGADA",
                "receptor_nombre": "Luis",
                "latitud": "10.255200",
                "longitud": "-68.010100",
            },
            format="json",
        )
        assert r_epod_cerca.status_code == 200
        assert r_epod_cerca.json()["alerta_desviacion_gps_metros"] is None

        # 7. Regresiones QA/Seguridad (P1-1 CORS, P2-1 aislamiento cliente por ruta QR, P2-2 inmutabilidad tras galpón)
        from django.conf import settings

        from apps.core.models import Contacto
        from apps.crm.models import Cliente

        assert "x-driver-portal-token" in settings.CORS_ALLOW_HEADERS
        assert "x-portal-cliente-token" in settings.CORS_ALLOW_HEADERS

        # [P2-1] Cliente 3 de la MISMA empresa_a pero ajeno a las paradas de ctx_a["ruta"] -> 403 con token QR
        rif_3 = f"J-50{uuid.uuid4().int % 1000000:06d}-3"
        contacto_3 = Contacto.objects.create(
            id_empresa=empresa_a, nombre="Cliente Ajeno Ruta CA", rif=rif_3, es_cliente=True
        )
        cliente_3 = Cliente.objects.create(
            id_empresa=empresa_a,
            razon_social="Cliente Ajeno Ruta CA",
            rif=rif_3,
            contacto=contacto_3,
        )
        FacturaFiscal.objects.create(
            id_empresa=empresa_a,
            id_cliente=cliente_3,
            numero_control=f"00-{uuid.uuid4().hex[:6]}",
            numero_factura=f"F-AJENA-{uuid.uuid4().hex[:4]}",
            fecha_emision=timezone.localdate() - timedelta(days=5),
            monto_total=Decimal("120.0000"),
            id_moneda=moneda_usd,
            estado="EMITIDA",
        )
        assert (
            cli_drv.get(f"/api/despacho/portal-conductor/facturas-retornables/?cliente={cliente_3.pk}").status_code
            == 403
        )
        assert (
            cli_drv.post(
                "/api/despacho/portal-conductor/registrar-devolucion-puerta/",
                {
                    "id_cliente": str(cliente_3.pk),
                    "items": [{"sku": ctx_a["prod_caja12"].sku, "cantidad": "1"}],
                },
                format="json",
            ).status_code
            == 403
        )

        # [P2-2] Validación estricta de items_json en PATCH mientras está REGISTRADA_CHOFER e inmutabilidad tras galpón
        dev_edit = registrar_devolucion_puerta_ruta(
            empresa=empresa_a,
            ruta=ctx_a["ruta"],
            cliente=ctx_a["cliente_1"],
            items=[{"sku": ctx_a["prod_caja12"].sku, "cantidad": "4"}],
        )
        assert (
            cli.patch(
                f"/api/despacho/devoluciones-puerta/{dev_edit.pk}/",
                {"items_json": "no-es-lista"},
                format="json",
            ).status_code
            == 400
        )
        assert (
            cli.patch(
                f"/api/despacho/devoluciones-puerta/{dev_edit.pk}/",
                {"items_json": [{"sku": "BAD\x00SKU", "cantidad": "2"}]},
                format="json",
            ).status_code
            == 400
        )
        r_patch_ok = cli.patch(
            f"/api/despacho/devoluciones-puerta/{dev_edit.pk}/",
            {"items_json": [{"sku": ctx_a["prod_caja12"].sku, "cantidad": "15"}]},
            format="json",
        )
        assert r_patch_ok.status_code == 200
        assert r_patch_ok.json()["items_json"][0]["etiqueta_empaque"] == "1 cj + 3 und"

        # Confirmamos recepción en galpón -> queda bloqueada ante PATCH y DELETE (HTTP 400)
        assert (
            cli.post(
                f"/api/despacho/devoluciones-puerta/{dev_edit.pk}/confirmar-recepcion/",
                {"decision": "RECIBIDA_GALPON", "ingresar_inventario": False},
                format="json",
            ).status_code
            == 200
        )
        assert (
            cli.patch(
                f"/api/despacho/devoluciones-puerta/{dev_edit.pk}/",
                {"observaciones": "Intento alterar devolución auditada"},
                format="json",
            ).status_code
            == 400
        )
        assert cli.delete(f"/api/despacho/devoluciones-puerta/{dev_edit.pk}/").status_code == 400
