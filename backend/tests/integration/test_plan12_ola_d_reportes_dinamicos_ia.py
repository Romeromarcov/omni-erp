"""
Tests Integrales de Plan 12 Ola D — Motor Universal Declarativo de Reportes Dinámicos IA,
4 Exportadores Binarios (XLSX/PDF/CSV/XML), Portabilidad JSON, 7.ª Primitiva ``reportes`` en
Omni Studio IA, Tools MCP y Suscripciones Programadas por Correo con Celery Beat + RLS.
"""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
import io
import json
from unittest.mock import patch
import zipfile

import defusedxml.ElementTree as DefusedET
import pytest
from django.core import mail
from django.db import connection
from django.test import override_settings
from django.utils import timezone

from apps.core import rls
from apps.core.models import CapabilityToken, PoliticaAccesoRol, Roles, UsuarioRoles
from apps.crm.models import Cliente
from apps.finanzas.models import Moneda
from apps.notificaciones.services import enviar_correo_con_adjuntos
from apps.personalizacion.dsl import aplicar_config, validar_config
from apps.personalizacion.mcp import personalizacion_ejecutar_reporte, personalizacion_listar_reportes
from apps.personalizacion.models import ReporteDinamico, SuscripcionReporte
from apps.personalizacion.reportes_engine import (
    MODELOS_REPORTE_PERMITIDOS,
    PRESETS_FECHA_CANONICOS,
    ReporteAccesoDenegadoError,
    ReporteDefinicionInvalidaError,
    cargar_plantillas_reportes,
    ejecutar_reporte_declarativo,
    evaluar_formula_ast,
    invalidar_cache_reporte,
    listar_catalogo_modelos_reporte,
    obtener_zona_horaria_empresa,
    resolver_campo_orm_seguro,
    resolver_preset_fecha,
    validar_definicion_reporte,
    validar_formula_ast,
)
from apps.personalizacion.reportes_exporters import (
    _safe_filename,
    exportar_definicion_portable,
    exportar_reporte_dinamico_csv,
    exportar_reporte_dinamico_pdf,
    exportar_reporte_dinamico_xlsx,
    exportar_reporte_dinamico_xml,
    importar_definicion_portable,
    renderizar_reporte_binario,
    resolver_orientacion_efectiva_pdf,
    sanitizar_celda_formula_injection,
)
from apps.personalizacion.tasks import (
    calcular_proxima_ejecucion_suscripcion,
    despachar_suscripciones_reportes,
    ejecutar_envio_suscripcion,
)
from apps.ventas.models import FacturaFiscal

pytestmark = [pytest.mark.django_db, pytest.mark.tenant]


def _seed_facturas_demo(empresa_a, empresa_b):
    mon_usd, _ = Moneda.objects.get_or_create(
        codigo_iso="USD",
        empresa=None,
        defaults={"nombre": "Dólar", "simbolo": "$", "tipo_moneda": "FIAT", "es_generica": True, "es_publica": True},
    )
    cli_a1 = Cliente.objects.create(
        id_empresa=empresa_a,
        razon_social="=SUM(1,2) Cliente Peligroso A1",
        rif="J-40000001-1",
    )
    cli_a2 = Cliente.objects.create(
        id_empresa=empresa_a,
        razon_social="Lubrikca Oriente C.A.",
        rif="J-40000002-9",
    )
    cli_b1 = Cliente.objects.create(
        id_empresa=empresa_b,
        razon_social="Cliente Secreto Empresa B",
        rif="J-50000001-8",
    )

    hoy = timezone.localdate()
    f1 = FacturaFiscal.objects.create(
        id_empresa=empresa_a,
        id_cliente=cli_a1,
        numero_factura="FAC-A-001",
        numero_control="00-000001",
        fecha_emision=hoy,
        base_imponible=Decimal("100.00"),
        monto_iva=Decimal("16.00"),
        monto_igtf=Decimal("3.48"),
        monto_total=Decimal("119.48"),
        id_moneda=mon_usd,
        tasa_cambio=Decimal("36.50"),
        estado="EMITIDA",
        observaciones="+cmd|' /C calc'!A0",
    )
    f2 = FacturaFiscal.objects.create(
        id_empresa=empresa_a,
        id_cliente=cli_a1,
        numero_factura="FAC-A-002",
        numero_control="00-000002",
        fecha_emision=hoy,
        base_imponible=Decimal("200.00"),
        monto_iva=Decimal("32.00"),
        monto_igtf=Decimal("0.00"),
        monto_total=Decimal("232.00"),
        id_moneda=mon_usd,
        tasa_cambio=Decimal("36.50"),
        estado="EMITIDA",
    )
    f3 = FacturaFiscal.objects.create(
        id_empresa=empresa_a,
        id_cliente=cli_a2,
        numero_factura="FAC-A-003",
        numero_control="00-000003",
        fecha_emision=hoy,
        base_imponible=Decimal("50.00"),
        monto_iva=Decimal("8.00"),
        monto_igtf=Decimal("0.00"),
        monto_total=Decimal("58.00"),
        id_moneda=mon_usd,
        tasa_cambio=Decimal("36.50"),
        estado="PAGADA",
    )
    fb = FacturaFiscal.objects.create(
        id_empresa=empresa_b,
        id_cliente=cli_b1,
        numero_factura="FAC-B-999",
        numero_control="00-999999",
        fecha_emision=hoy,
        base_imponible=Decimal("9999.00"),
        monto_iva=Decimal("1599.84"),
        monto_igtf=Decimal("0.00"),
        monto_total=Decimal("11598.84"),
        id_moneda=mon_usd,
        tasa_cambio=Decimal("36.50"),
        estado="EMITIDA",
    )
    return {"f1": f1, "f2": f2, "f3": f3, "fb": fb, "cli_a1": cli_a1, "cli_a2": cli_a2}


class TestSafeOrmEnginePresetsYAst:
    def test_whitelist_bloquea_modelos_campos_sensibles_y_profundidad_excesiva(self):
        assert len(MODELOS_REPORTE_PERMITIDOS) >= 16

        with pytest.raises(ReporteDefinicionInvalidaError, match="no está permitido"):
            validar_definicion_reporte(
                "core.Usuarios",
                {"columnas": [{"campo": "username", "etiqueta": "User"}]},
            )
        with pytest.raises(ReporteDefinicionInvalidaError, match="no está permitido"):
            validar_definicion_reporte(
                "agentes.ProveedorLLMEmpresa",
                {"columnas": [{"campo": "nombre", "etiqueta": "Prov"}]},
            )

        from django.apps import apps

        pedido_cls = apps.get_model("ventas.Pedido")
        ruta_cls = apps.get_model("despacho.RutaDespacho")

        # Bloqueo explícito de password, pin_portal_hash, token_acceso_qr, documento_json y profundidad > 2
        for modelo_cls, ruta_prohibida in (
            (pedido_cls, "id_vendedor__password"),
            (ruta_cls, "id_conductor__pin_portal_hash"),
            (ruta_cls, "token_acceso_qr"),
            (pedido_cls, "documento_json"),
            (pedido_cls, "id_cliente__id_vendedor_asignado__id_sucursal_predeterminada__nombre"),
            (pedido_cls, "id_cliente"),  # relación sin atributo escalar final
            (pedido_cls, "campo_inexistente"),
            (pedido_cls, "_privado"),
        ):
            with pytest.raises(ReporteDefinicionInvalidaError):
                resolver_campo_orm_seguro(modelo_cls, ruta_prohibida)

        # Rutas relacionales válidas hasta profundidad 2 sí pasan
        field_1, rels_1 = resolver_campo_orm_seguro(pedido_cls, "id_cliente__razon_social")
        assert field_1.name == "razon_social" and rels_1 == ["id_cliente"]

        factura_cls = apps.get_model("ventas.FacturaFiscal")
        field_2, rels_2 = resolver_campo_orm_seguro(factura_cls, "id_pedido_origen__id_vendedor__username")
        assert field_2.name == "username" and rels_2 == ["id_pedido_origen", "id_vendedor"]

    def test_evaluador_ast_cerrado_sin_eval_y_division_por_cero_segura(self):
        cols_num = {"base_imponible", "monto_iva", "monto_igtf", "monto_total"}
        tree = validar_formula_ast("(base_imponible + monto_iva - -monto_igtf) * 1.5 / monto_igtf", cols_num)

        # División por cero devuelve Decimal("0.00") sin excepción
        assert evaluar_formula_ast(
            tree,
            {"base_imponible": Decimal("100"), "monto_iva": Decimal("16"), "monto_igtf": Decimal("0")},
        ) == Decimal("0.00")

        # Cálculo aritmético exacto
        tree_margen = validar_formula_ast("(monto_total - monto_iva) / base_imponible * 100", cols_num)
        assert evaluar_formula_ast(
            tree_margen,
            {"monto_total": Decimal("116"), "monto_iva": Decimal("16"), "base_imponible": Decimal("100")},
        ) == Decimal("100.00")

        # Construcciones maliciosas / no permitidas rechazadas estáticamente
        for ataque in (
            "__import__('os').system('whoami')",
            "open('/etc/passwd')",
            "base_imponible ** 999999",
            "base_imponible // 2",
            "base_imponible > 10",
            "lambda x: x",
            "'texto' + 'a'",
            "True + 1",
            "columna_desconocida + 1",
            "1 + ",
        ):
            with pytest.raises(ReporteDefinicionInvalidaError):
                validar_formula_ast(ataque, cols_num)

    def test_19_presets_relativos_fecha_y_aliases_g360(self, empresa_a):
        assert len(PRESETS_FECHA_CANONICOS) >= 18
        ref = date(2026, 3, 18)  # Miércoles 18 de marzo 2026
        for item in PRESETS_FECHA_CANONICOS:
            d_ini, d_fin = resolver_preset_fecha(item["codigo"], hoy=ref, empresa=empresa_a)
            assert isinstance(d_ini, date) and isinstance(d_fin, date)
            assert d_ini <= d_fin, f"Preset {item['codigo']} devolvió rango invertido"

        # Verificaciones puntuales + aliases G360 (prev_week, month_to_date, prev_month)
        assert resolver_preset_fecha("hoy", hoy=ref) == (date(2026, 3, 18), date(2026, 3, 18))
        assert resolver_preset_fecha("ayer", hoy=ref) == (date(2026, 3, 17), date(2026, 3, 17))
        assert resolver_preset_fecha("prev_week", hoy=ref) == (date(2026, 3, 9), date(2026, 3, 15))
        assert resolver_preset_fecha("month_to_date", hoy=ref) == (date(2026, 3, 1), date(2026, 3, 18))
        assert resolver_preset_fecha("prev_month", hoy=date(2026, 1, 10)) == (date(2025, 12, 1), date(2025, 12, 31))
        assert resolver_preset_fecha("quincena_anterior", hoy=date(2026, 3, 10)) == (
            date(2026, 2, 16),
            date(2026, 2, 28),
        )
        assert resolver_preset_fecha("quincena_anterior", hoy=date(2026, 3, 20)) == (
            date(2026, 3, 1),
            date(2026, 3, 15),
        )
        assert resolver_preset_fecha("trimestre_anterior", hoy=date(2026, 2, 5)) == (
            date(2025, 10, 1),
            date(2025, 12, 31),
        )
        assert resolver_preset_fecha("trimestre_anterior", hoy=date(2026, 5, 5)) == (
            date(2026, 1, 1),
            date(2026, 3, 31),
        )
        assert str(obtener_zona_horaria_empresa(empresa_a)) in ("America/Caracas", "UTC")

        with pytest.raises(ReporteDefinicionInvalidaError, match="Preset de fecha desconocido"):
            resolver_preset_fecha("siglo_pasado", hoy=ref)

    def test_ejecucion_agrupada_2_niveles_subtotales_cache_rbac_y_modulos_activos(self, empresa_a, empresa_b, user_a):
        _seed_facturas_demo(empresa_a, empresa_b)

        definicion = {
            "columnas": [
                {"campo": "estado", "etiqueta": "Estado", "tipo_formato": "texto", "agregacion": "conteo"},
                {
                    "campo": "id_cliente__razon_social",
                    "etiqueta": "Cliente",
                    "tipo_formato": "texto",
                    "agregacion": "ninguna",
                },
                {"campo": "numero_factura", "etiqueta": "Factura", "tipo_formato": "texto", "agregacion": "ninguna"},
                {
                    "id": "base",
                    "campo": "base_imponible",
                    "etiqueta": "Base",
                    "tipo_formato": "moneda",
                    "agregacion": "suma",
                },
                {"id": "iva", "campo": "monto_iva", "etiqueta": "IVA", "tipo_formato": "moneda", "agregacion": "suma"},
                {
                    "id": "subtotal_calc",
                    "campo": "subtotal_calc",
                    "etiqueta": "Base + IVA",
                    "tipo_formato": "moneda",
                    "agregacion": "suma",
                    "formula_ast": "base + iva",
                },
            ],
            "parametros": [
                {
                    "nombre": "periodo",
                    "etiqueta": "Período",
                    "tipo": "preset_fecha",
                    "campo_destino": "fecha_emision",
                    "operador": "between",
                    "obligatorio": True,
                    "valor_defecto": "este_mes",
                }
            ],
            "filtros_fijos": [{"campo": "activo", "operador": "eq", "valor": True}],
            "agrupaciones": ["estado", "id_cliente__razon_social"],
            "ordenamiento": [{"campo": "numero_factura", "direccion": "asc"}],
            "limite_filas": 100,
        }

        rep = ReporteDinamico.objects.create(
            id_empresa=empresa_a,
            codigo="rep_agrup_2n",
            nombre="Facturas 2 Niveles",
            categoria="VENTAS",
            modelo_base="ventas.FacturaFiscal",
            definicion_json=validar_definicion_reporte("ventas.FacturaFiscal", definicion),
        )

        res1 = ejecutar_reporte_declarativo(
            empresa=empresa_a,
            modelo_base=rep.modelo_base,
            definicion=rep.definicion_json,
            parametros_valores={},
            usuario=user_a,
            reporte_obj=rep,
            usar_cache=True,
        )
        # Jamás incluye la factura de empresa_b (FAC-B-999)
        assert res1["total_filas"] == 3
        assert all(f["numero_factura"] != "FAC-B-999" for f in res1["filas"])
        assert res1["totales_generales"]["base_imponible"] == "350.00"
        assert res1["totales_generales"]["monto_iva"] == "56.00"
        assert res1["totales_generales"]["subtotal_calc"] == "406.00"
        assert len(res1["grupos"]) == 2
        assert any(s["nivel"] == 2 for s in res1["subtotales"])
        assert any(s["nivel"] == 1 for s in res1["subtotales"])

        # Segunda llamada devuelve hit de caché; invalidar_cache_reporte fuerza refresco
        res_cached = ejecutar_reporte_declarativo(
            empresa=empresa_a,
            modelo_base=rep.modelo_base,
            definicion=rep.definicion_json,
            parametros_valores={},
            usuario=user_a,
            reporte_obj=rep,
            usar_cache=True,
        )
        assert res_cached == res1
        invalidar_cache_reporte(rep)

        # Bloqueo por modulos_activos cuando ventas no está activo en la empresa
        empresa_a.modulos_activos = ["crm", "personalizacion"]
        empresa_a.save(update_fields=["modulos_activos"])
        with pytest.raises(ReporteAccesoDenegadoError, match="no está habilitado"):
            ejecutar_reporte_declarativo(
                empresa=empresa_a,
                modelo_base="ventas.FacturaFiscal",
                definicion=rep.definicion_json,
                usuario=user_a,
            )
        empresa_a.modulos_activos = []
        empresa_a.save(update_fields=["modulos_activos"])

        # Bloqueo por RBAC cuando el usuario tiene rol que deniega VER en ventas
        rol_sin_ventas = Roles.objects.create(id_empresa=empresa_a, nombre_rol="SinVentas", activo=True)
        PoliticaAccesoRol.objects.create(
            id_empresa=empresa_a,
            id_rol=rol_sin_ventas,
            modulo="ventas",
            accion="VER",
            permitido=False,
        )
        UsuarioRoles.objects.create(id_usuario=user_a, id_rol=rol_sin_ventas)
        with pytest.raises(ReporteAccesoDenegadoError, match="permiso de lectura"):
            ejecutar_reporte_declarativo(
                empresa=empresa_a,
                modelo_base="ventas.FacturaFiscal",
                definicion=rep.definicion_json,
                usuario=user_a,
            )


class TestCuatroExportadoresBinariosYCwe1236:
    def test_sanitizacion_cwe_1236_y_safe_filename(self):
        for payload_peligroso in (
            "=CMD|' /C calc'!A0",
            "+SUM(A1:A5)",
            "-2+3+cmd",
            "@SUM(1,2)",
            "\t=1+1",
            "\r=1+1",
            "  =HYPERLINK('http://evil')",
        ):
            limpio = sanitizar_celda_formula_injection(payload_peligroso)
            assert limpio.startswith("'"), f"No sanitizó {payload_peligroso!r} -> {limpio!r}"

        # Números negativos reales se preservan en columnas numéricas
        assert sanitizar_celda_formula_injection("-145.50", permitir_negativo_numerico=True) == "-145.50"
        assert sanitizar_celda_formula_injection("-145.50+1", permitir_negativo_numerico=True) == "'-145.50+1"

        # _safe_filename neutraliza CRLF / path traversal
        fname = _safe_filename("../../reporte\r\nSet-Cookie: evil=1", "xlsx")
        assert "\r" not in fname and "\n" not in fname and "/" not in fname and ".." not in fname
        assert fname.endswith(".xlsx")

    def test_xlsx_pdf_auto_orientacion_csv_bom_xml_y_portabilidad_json(self, empresa_a, empresa_b, user_a):
        _seed_facturas_demo(empresa_a, empresa_b)
        plantillas = cargar_plantillas_reportes(empresa_a, usuario=user_a)
        assert plantillas["total_disponibles"] == 6

        rep = ReporteDinamico.objects.get(id_empresa=empresa_a, codigo="ventas_fiscales_cliente_vendedor")
        # Añadimos observaciones para verificar CWE-1236 en XLSX/CSV con datos reales
        def_con_obs = dict(rep.definicion_json)
        def_con_obs["columnas"] = list(def_con_obs["columnas"]) + [
            {"campo": "observaciones", "etiqueta": "Observaciones", "tipo_formato": "texto", "agregacion": "ninguna"}
        ]
        resultado = ejecutar_reporte_declarativo(
            empresa=empresa_a,
            modelo_base=rep.modelo_base,
            definicion=def_con_obs,
            reporte_obj=rep,
        )

        # 1. XLSX válido (ZIP OOXML con freeze_panes, numFmts #,##0.00, subtotales, total general y CWE-1236)
        xlsx_bytes = exportar_reporte_dinamico_xlsx(resultado, empresa=empresa_a)
        assert xlsx_bytes[:4] == b"PK\x03\x04"
        with zipfile.ZipFile(io.BytesIO(xlsx_bytes), "r") as zf:
            sheet_xml = zf.read("xl/worksheets/sheet1.xml").decode("utf-8")
            styles_xml = zf.read("xl/styles.xml").decode("utf-8")
        assert 'state="frozen"' in sheet_xml
        assert 'formatCode="#,##0.00"' in styles_xml
        assert "TOTAL GENERAL" in sheet_xml
        assert "&apos;=SUM(1,2) Cliente Peligroso A1" in sheet_xml
        assert "&apos;+cmd|" in sheet_xml

        # 2. PDF: orientación automática Portrait (<=7 cols) vs Landscape (>7 cols)
        assert resolver_orientacion_efectiva_pdf(7, "AUTO") == "PORTRAIT"
        assert resolver_orientacion_efectiva_pdf(8, "AUTO") == "LANDSCAPE"
        assert resolver_orientacion_efectiva_pdf(10, "PORTRAIT") == "PORTRAIT"
        pdf_wide = exportar_reporte_dinamico_pdf(resultado, empresa=empresa_a, orientacion_pdf="AUTO")
        assert pdf_wide.startswith(b"%PDF-")

        rep_inv = ReporteDinamico.objects.get(id_empresa=empresa_a, codigo="valorizacion_rotacion_inventario")
        res_inv = ejecutar_reporte_declarativo(
            empresa=empresa_a,
            modelo_base=rep_inv.modelo_base,
            definicion=rep_inv.definicion_json,
            reporte_obj=rep_inv,
        )
        assert len(res_inv["columnas"]) <= 7
        pdf_portrait = exportar_reporte_dinamico_pdf(res_inv, empresa=empresa_a, orientacion_pdf="AUTO")
        assert pdf_portrait.startswith(b"%PDF-")

        # 3. CSV con UTF-8 BOM + sanitización CWE-1236
        csv_bytes = exportar_reporte_dinamico_csv(resultado)
        assert csv_bytes.startswith(b"\xef\xbb\xbf")
        csv_txt = csv_bytes.decode("utf-8-sig")
        assert "'=SUM(1,2) Cliente Peligroso A1" in csv_txt
        assert "'+cmd|" in csv_txt
        assert "TOTAL GENERAL" in csv_txt

        # 4. XML bien formado (parseado con defusedxml) con estructura <Reporte><Parametros/><Filas/><Totales/>
        xml_bytes = exportar_reporte_dinamico_xml(resultado, empresa=empresa_a)
        xml_root = DefusedET.fromstring(xml_bytes)
        assert xml_root.tag == "Reporte"
        assert xml_root.find("Parametros") is not None
        assert len(xml_root.findall("./Filas/Fila")) == 3
        assert xml_root.find("Totales") is not None

        # Despachador universal renderizar_reporte_binario
        for fmt in ("XLSX", "PDF", "CSV", "XML"):
            b_data, mime, fname = renderizar_reporte_binario(fmt, resultado, empresa=empresa_a, reporte_obj=rep)
            assert len(b_data) > 20 and mime and fname.endswith(fmt.lower())

        # 5. Portabilidad JSON sin UUIDs de empresa_a hacia empresa_b
        portable = exportar_definicion_portable(rep)
        assert "id_empresa" not in portable and "id_reporte" not in portable
        importado_b = importar_definicion_portable(empresa_b, portable)
        assert importado_b.id_empresa_id == empresa_b.pk
        assert importado_b.codigo == rep.codigo


class TestDslStudioIaMcpCeleryYRlsOlaD:
    @pytest.fixture(autouse=True)
    def _otorgar_admin_studio_ola_d(self, empresa_a, user_a):
        rol, _ = Roles.objects.get_or_create(
            id_empresa=empresa_a, nombre_rol="Administrador", defaults={"activo": True}
        )
        UsuarioRoles.objects.get_or_create(id_usuario=user_a, id_rol=rol)

    def test_7ma_primitiva_dsl_y_omni_studio_ia_con_rollback_1_clic(self, client_a, client_b, empresa_a):
        # Validador DSL para 'reportes'
        errs_bad = validar_config({"reportes": [{"codigo": "", "nombre": ""}]})
        assert any("falta 'codigo'" in e for e in errs_bad)

        # Omni Studio IA genera propuesta desde lenguaje natural con reporte + suscripción lunes 8am Excel
        r_gen = client_a.post(
            "/api/personalizacion/propuestas/generar/",
            {
                "prompt": (
                    "Créame un reporte de facturas de venta del mes a la fecha agrupado por cliente "
                    "con suma de monto total y saldo, y prográmalo todos los lunes a las 8am en Excel "
                    "para finanzas@lubrikca.test"
                )
            },
            format="json",
        )
        assert r_gen.status_code == 201, r_gen.data
        prop_id = r_gen.data["id_propuesta"]
        assert r_gen.data["nivel"] == "L1"
        rep_dsl = r_gen.data["propuesta_json"]["dsl"]["reportes"][0]
        codigo_generado = rep_dsl["codigo"]
        assert rep_dsl["formato_defecto"] == "XLSX"
        assert rep_dsl["suscripcion"]["frecuencia"] == "SEMANAL"
        assert rep_dsl["suscripcion"]["dia_semana"] == 0
        assert rep_dsl["suscripcion"]["hora_envio"] == 8
        assert "finanzas@lubrikca.test" in rep_dsl["suscripcion"]["destinatarios_emails"]

        # Aprobar y Aplicar -> crea ReporteDinamico y SuscripcionReporte activos
        assert (
            client_a.post(f"/api/personalizacion/propuestas/{prop_id}/aprobar/", {}, format="json").status_code == 200
        )
        r_apl = client_a.post(f"/api/personalizacion/propuestas/{prop_id}/aplicar/", {}, format="json")
        assert r_apl.status_code == 200, r_apl.data
        rep_creado = ReporteDinamico.objects.get(id_empresa=empresa_a, codigo=codigo_generado)
        assert rep_creado.activo is True
        susc_creada = SuscripcionReporte.objects.get(id_empresa=empresa_a, reporte=rep_creado)
        assert susc_creada.activo is True

        # Rollback en 1 clic -> desactiva reporte y suscripción creados
        r_rev = client_a.post(f"/api/personalizacion/propuestas/{prop_id}/revertir/", {}, format="json")
        assert r_rev.status_code == 200
        rep_creado.refresh_from_db()
        susc_creada.refresh_from_db()
        assert rep_creado.activo is False
        assert susc_creada.activo is False

        # Aislamiento cross-tenant HTTP en endpoints REST de reportes y suscripciones
        r_plant = client_a.post("/api/personalizacion/reportes-dinamicos/cargar-plantillas/", {}, format="json")
        assert r_plant.status_code == 200
        rep_a = ReporteDinamico.objects.filter(id_empresa=empresa_a, activo=True).first()
        assert rep_a is not None

        assert client_a.get("/api/personalizacion/reportes-dinamicos/catalogo-modelos/").status_code == 200
        assert (
            client_a.post(
                f"/api/personalizacion/reportes-dinamicos/{rep_a.pk}/ejecutar/", {}, format="json"
            ).status_code
            == 200
        )

        for fmt in ("XLSX", "PDF", "CSV", "XML"):
            r_exp = client_a.get(f"/api/personalizacion/reportes-dinamicos/{rep_a.pk}/exportar/?formato={fmt}")
            assert r_exp.status_code == 200
            assert "attachment; filename=" in r_exp["Content-Disposition"]

        r_json_exp = client_a.get(f"/api/personalizacion/reportes-dinamicos/{rep_a.pk}/exportar-definicion/")
        assert r_json_exp.status_code == 200
        doc_portado = json.loads(r_json_exp.content.decode("utf-8"))
        r_imp_b = client_b.post(
            "/api/personalizacion/reportes-dinamicos/importar-definicion/",
            {"definicion": doc_portado, "sobrescribir": False},
            format="json",
        )
        assert r_imp_b.status_code == 201

        # client_b jamás puede acceder ni exportar ni suscribirse al reporte de empresa_a
        assert client_b.get(f"/api/personalizacion/reportes-dinamicos/{rep_a.pk}/").status_code == 404
        assert (
            client_b.post(
                f"/api/personalizacion/reportes-dinamicos/{rep_a.pk}/ejecutar/", {}, format="json"
            ).status_code
            == 404
        )
        r_fk_ajena = client_b.post(
            "/api/personalizacion/suscripciones-reportes/",
            {
                "reporte": str(rep_a.pk),
                "nombre": "Intento Cross-Tenant",
                "frecuencia": "DIARIA",
                "formato": "XLSX",
                "destinatarios_emails": ["atacante@empresa-b.test"],
            },
            format="json",
        )
        assert r_fk_ajena.status_code == 400
        assert "reporte" in r_fk_ajena.data

        # Validaciones de rangos enteros, NUL bytes y payload no-dict -> 400 (jamás 500)
        r_bad_int = client_a.post(
            "/api/personalizacion/suscripciones-reportes/",
            {
                "reporte": str(rep_a.pk),
                "nombre": "Hora Mala",
                "frecuencia": "DIARIA",
                "hora_envio": 99,
                "destinatarios_emails": ["ok@test.local"],
            },
            format="json",
        )
        assert r_bad_int.status_code == 400 and "hora_envio" in r_bad_int.data

        r_nul = client_a.post(
            "/api/personalizacion/reportes-dinamicos/",
            {
                "codigo": "mal\x00cod",
                "nombre": "Nul",
                "modelo_base": "ventas.FacturaFiscal",
                "definicion_json": rep_a.definicion_json,
            },
            format="json",
        )
        assert r_nul.status_code == 400

        assert (
            client_a.post(
                f"/api/personalizacion/reportes-dinamicos/{rep_a.pk}/ejecutar/",
                ["no", "dict"],
                format="json",
            ).status_code
            == 400
        )

    @override_settings(RLS_ENABLED=True)
    def test_rls_postgresql_mcp_tools_y_celery_beat_suscripciones_con_adjuntos(
        self, client_a, empresa_a, empresa_b, rls_test_role
    ):
        with rls.rls_bypass():
            _seed_facturas_demo(empresa_a, empresa_b)
            cargar_plantillas_reportes(empresa_a)
            cargar_plantillas_reportes(empresa_b)
            rep_a = ReporteDinamico.objects.get(id_empresa=empresa_a, codigo="ventas_fiscales_cliente_vendedor")
            rep_b = ReporteDinamico.objects.get(id_empresa=empresa_b, codigo="ventas_fiscales_cliente_vendedor")

            # Reporte vacío en empresa_a (filtro imposible) para probar enviar_si_vacio=False
            rep_vacio = ReporteDinamico.objects.create(
                id_empresa=empresa_a,
                codigo="rep_sin_filas",
                nombre="Reporte Sin Filas",
                categoria="VENTAS",
                modelo_base="ventas.FacturaFiscal",
                definicion_json=validar_definicion_reporte(
                    "ventas.FacturaFiscal",
                    {
                        "columnas": [{"campo": "numero_factura", "etiqueta": "Factura"}],
                        "filtros_fijos": [{"campo": "numero_factura", "operador": "eq", "valor": "INEXISTENTE-999"}],
                    },
                ),
            )

            ayer_utc = timezone.now() - timedelta(hours=1)
            susc_a = SuscripcionReporte.objects.create(
                id_empresa=empresa_a,
                reporte=rep_a,
                nombre="Cierre Ventas A",
                frecuencia="SEMANAL",
                hora_envio=8,
                minuto_envio=0,
                dia_semana=0,
                formato="XLSX",
                parametros_valores={"periodo": "este_mes"},
                destinatarios_emails=["gerencia-a@lubrikca.test"],
                enviar_si_vacio=False,
                proxima_ejecucion_en=ayer_utc,
            )
            susc_vacia = SuscripcionReporte.objects.create(
                id_empresa=empresa_a,
                reporte=rep_vacio,
                nombre="Alerta Vacía A",
                frecuencia="DIARIA",
                hora_envio=7,
                minuto_envio=30,
                formato="CSV",
                destinatarios_emails=["alerta@lubrikca.test"],
                enviar_si_vacio=False,
                proxima_ejecucion_en=ayer_utc,
            )
            susc_b = SuscripcionReporte.objects.create(
                id_empresa=empresa_b,
                reporte=rep_b,
                nombre="Cierre Ventas B",
                frecuencia="MENSUAL",
                dia_mes=15,
                hora_envio=9,
                formato="PDF",
                parametros_valores={"periodo": "este_mes"},
                destinatarios_emails=["gerencia-b@otra.test"],
                enviar_si_vacio=False,
                proxima_ejecucion_en=ayer_utc,
            )
            tok_a = str(
                CapabilityToken.objects.create(
                    empresa=empresa_a,
                    nombre="Token Reportes MCP",
                    scopes=["personalizacion:read"],
                ).token
            )

        if rls_test_role:
            with connection.cursor() as cur:
                cur.execute(f'SET ROLE "{rls_test_role}"')
        try:
            rls.apply_system_default()
            # Fail-closed sin contexto devuelve 0 registros
            assert ReporteDinamico.objects.count() == 0
            assert SuscripcionReporte.objects.count() == 0

            # 1. Aislamiento RLS directo bajo rol restringido
            with rls.rls_tenant_context([empresa_a.pk]):
                assert set(ReporteDinamico.objects.values_list("id_empresa_id", flat=True)) == {empresa_a.pk}
                assert not SuscripcionReporte.objects.filter(pk=susc_b.pk).exists()

            # 2. Tools MCP operan desde fail-closed y restauran ('off', '')
            lista_mcp = personalizacion_listar_reportes(tok_a, str(empresa_a.pk))
            assert lista_mcp["total"] >= 6
            assert rls._get_current_context() == ("off", "")

            ejec_mcp = personalizacion_ejecutar_reporte(
                tok_a,
                str(empresa_a.pk),
                "ventas_fiscales_cliente_vendedor",
                {"periodo": "este_mes"},
            )
            assert ejec_mcp["total_filas"] == 3
            assert all(f["numero_factura"] != "FAC-B-999" for f in ejec_mcp["filas"])
            assert rls._get_current_context() == ("off", "")

            with pytest.raises(PermissionError):
                personalizacion_listar_reportes(tok_a, str(empresa_b.pk))

            # 3. Celery task despachar_suscripciones_reportes procesa cada tenant aislado y adjunta binarios
            mail.outbox.clear()
            res_beat = despachar_suscripciones_reportes()
            assert res_beat["evaluadas"] == 3
            assert res_beat["enviadas"] == 2  # susc_a (XLSX) y susc_b (PDF)
            assert res_beat["omitidas"] == 1  # susc_vacia (0 filas y enviar_si_vacio=False)
            assert res_beat["errores"] == 0
            assert rls._get_current_context() == ("off", "")

            assert len(mail.outbox) == 2
            destinos_enviados = {tuple(m.to) for m in mail.outbox}
            assert ("gerencia-a@lubrikca.test",) in destinos_enviados
            assert ("gerencia-b@otra.test",) in destinos_enviados
            for msg in mail.outbox:
                assert len(msg.attachments) == 1
                fname, content, mimetype = msg.attachments[0]
                assert len(content) > 50
                if msg.to == ["gerencia-a@lubrikca.test"]:
                    assert fname.endswith(".xlsx")
                    assert content[:4] == b"PK\x03\x04"
                    # El adjunto de A jamás contiene datos de B
                    with zipfile.ZipFile(io.BytesIO(content), "r") as zf:
                        assert "FAC-B-999" not in zf.read("xl/worksheets/sheet1.xml").decode("utf-8")
                else:
                    assert fname.endswith(".pdf")
                    assert content.startswith(b"%PDF-")

            with rls.rls_tenant_context([empresa_a.pk]):
                susc_a.refresh_from_db()
                susc_vacia.refresh_from_db()
                assert susc_a.ultimo_estado == "ENVIADO"
                assert susc_a.proxima_ejecucion_en > timezone.now()
                assert susc_vacia.ultimo_estado == "OMITIDO_VACIO"
        finally:
            if rls_test_role:
                with connection.cursor() as cur:
                    cur.execute("RESET ROLE")

        # 4. Acción manual POST /api/personalizacion/suscripciones-reportes/{pk}/enviar-ahora/ bajo RLS con JWT real
        with rls.rls_bypass():
            user_a_obj = empresa_a.usuarios.first()
            user_a_obj.set_password("ci-only-dummy-key-OlaDRls2026!")
            user_a_obj.save(update_fields=["password"])
        from rest_framework.test import APIClient

        jwt_client = APIClient()
        tok_resp = jwt_client.post(
            "/api/auth/token/",
            {"username": user_a_obj.username, "password": "ci-only-dummy-key-OlaDRls2026!"},
            format="json",
        )
        assert tok_resp.status_code == 200
        jwt_client.credentials(HTTP_AUTHORIZATION=f"Bearer {tok_resp.data['access']}")

        mail.outbox.clear()
        r_now = jwt_client.post(
            f"/api/personalizacion/suscripciones-reportes/{susc_a.pk}/enviar-ahora/",
            {},
            format="json",
        )
        assert r_now.status_code == 200
        assert r_now.data["enviado"] is True
        assert len(mail.outbox) == 1

    def test_cobertura_bordes_fechas_suscripcion_operadores_y_errores_email(self, client_a, empresa_a):
        # Frecuencias DIARIA, SEMANAL, QUINCENAL y MENSUAL avanzan siempre hacia el futuro
        ref = datetime(2026, 4, 16, 15, 0, tzinfo=UTC)
        for frec in ("DIARIA", "SEMANAL", "QUINCENAL", "MENSUAL"):
            prox = calcular_proxima_ejecucion_suscripcion(
                frecuencia=frec,
                hora_envio=8,
                minuto_envio=30,
                dia_semana=2,
                dia_mes=20,
                empresa=empresa_a,
                referencia=ref,
            )
            assert prox > ref

        # Validaciones de enviar_correo_con_adjuntos contra CRLF / asunto vacío / sin destinatarios
        with pytest.raises(ValueError, match="asunto"):
            enviar_correo_con_adjuntos(asunto="", destinatarios=["a@b.com"])
        with pytest.raises(ValueError, match="destinatario"):
            enviar_correo_con_adjuntos(asunto="Prueba", destinatarios=[])
        with pytest.raises(ValueError, match="control"):
            enviar_correo_con_adjuntos(asunto="Prueba", destinatarios=["bad\r\n@b.com"])

        # Previsualización ad-hoc con operadores in, neq, gt, gte, lt, lte, icontains, isnull
        r_prev = client_a.post(
            "/api/personalizacion/reportes-dinamicos/previsualizar-definicion/",
            {
                "modelo_base": "ventas.FacturaFiscal",
                "definicion_json": {
                    "columnas": [
                        {
                            "campo": "numero_factura",
                            "etiqueta": "Factura",
                            "tipo_formato": "texto",
                            "agregacion": "min",
                        },
                        {"campo": "afecta_inventario_fiscal", "etiqueta": "Fiscal", "tipo_formato": "booleano"},
                        {"campo": "monto_total", "etiqueta": "Total", "tipo_formato": "moneda", "agregacion": "max"},
                    ],
                    "filtros_fijos": [
                        {"campo": "estado", "operador": "in", "valor": ["EMITIDA", "PAGADA"]},
                        {"campo": "estado", "operador": "neq", "valor": "ANULADA"},
                        {"campo": "monto_total", "operador": "gte", "valor": "0"},
                        {"campo": "numero_factura", "operador": "icontains", "valor": "FAC"},
                        {"campo": "id_cotizacion_origen__numero_cotizacion", "operador": "isnull", "valor": True},
                    ],
                    "ordenamiento": ["-fecha_emision"],
                    "limite_filas": 50,
                },
                "parametros_valores": {},
            },
            format="json",
        )
        assert r_prev.status_code == 200, r_prev.data

        # Catálogo filtrado + DSL aplicar_config directo con primitiva reportes y suscripción
        cat = listar_catalogo_modelos_reporte(empresa=empresa_a)
        assert len(cat) >= 10
        res_dsl = aplicar_config(
            {
                "reportes": [
                    {
                        "codigo": "rep_dsl_directo",
                        "nombre": "Reporte DSL Directo",
                        "categoria": "INVENTARIO",
                        "modelo_base": "inventario.Producto",
                        "formato_defecto": "CSV",
                        "definicion_json": {
                            "columnas": [
                                {"campo": "sku", "etiqueta": "SKU"},
                                {
                                    "campo": "unidades_por_caja",
                                    "etiqueta": "Und/Caja",
                                    "tipo_formato": "numero",
                                    "agregacion": "suma",
                                },
                            ]
                        },
                        "suscripcion": {
                            "nombre": "Envío Diario Inventario",
                            "frecuencia": "DIARIA",
                            "hora_envio": 7,
                            "minuto_envio": 0,
                            "formato": "CSV",
                            "destinatarios_emails": ["almacen@lubrikca.test"],
                        },
                    }
                ]
            },
            empresa_a,
        )
        assert any("reporte:rep_dsl_directo" in a for a in res_dsl["aplicadas"])
        susc_inv = SuscripcionReporte.objects.get(id_empresa=empresa_a, reporte__codigo="rep_dsl_directo")
        # Si desactivamos el reporte, ejecutar_envio_suscripcion marca REPORTE_INACTIVO limpiamente
        ReporteDinamico.objects.filter(pk=susc_inv.reporte_id).update(activo=False)
        susc_inv.refresh_from_db()
        res_inact = ejecutar_envio_suscripcion(susc_inv)
        assert res_inact["estado"] == "REPORTE_INACTIVO"

    def test_cobertura_exhaustiva_crud_dsl_studio_mcp_tasks_y_exportadores(
        self, client_a, empresa_a, empresa_b, user_a
    ):
        _seed_facturas_demo(empresa_a, empresa_b)

        # 1. CRUD completo ReporteDinamico (POST create, PATCH update, __str__, duplicado 400, validaciones serializer)
        r_create = client_a.post(
            "/api/personalizacion/reportes-dinamicos/",
            {
                "codigo": "ventas_crud_custom",
                "nombre": "Reporte CRUD Ventas",
                "descripcion": "Creado por API REST",
                "categoria": "VENTAS",
                "modelo_base": "ventas.FacturaFiscal",
                "formato_defecto": "CSV",
                "orientacion_pdf": "PORTRAIT",
                "definicion_json": {
                    "columnas": [
                        {
                            "campo": "numero_factura",
                            "etiqueta": "Factura",
                            "tipo_formato": "texto",
                            "agregacion": "conteo",
                        },
                        {"campo": "fecha_emision", "etiqueta": "Fecha", "tipo_formato": "fecha"},
                        {"campo": "afecta_inventario_fiscal", "etiqueta": "Afecta Inv", "tipo_formato": "booleano"},
                        {
                            "campo": "monto_total",
                            "etiqueta": "Total",
                            "tipo_formato": "moneda",
                            "agregacion": "promedio",
                        },
                    ],
                    "parametros": [
                        {
                            "nombre": "estado_sel",
                            "etiqueta": "Estado",
                            "tipo": "seleccion",
                            "campo_destino": "estado",
                            "operador": "eq",
                            "obligatorio": False,
                            "valor_defecto": "EMITIDA",
                            "opciones": ["EMITIDA", "PAGADA"],
                        },
                        {
                            "nombre": "afecta_inv",
                            "etiqueta": "Afecta",
                            "tipo": "booleano",
                            "campo_destino": "afecta_inventario_fiscal",
                            "operador": "eq",
                            "obligatorio": False,
                        },
                        {
                            "nombre": "rango_manual",
                            "etiqueta": "Rango",
                            "tipo": "rango_fechas",
                            "campo_destino": "fecha_emision",
                            "operador": "between",
                            "obligatorio": False,
                        },
                        {
                            "nombre": "min_base",
                            "etiqueta": "Base Mínima",
                            "tipo": "numero",
                            "campo_destino": "base_imponible",
                            "operador": "gte",
                            "obligatorio": False,
                        },
                    ],
                    "agrupaciones": [],
                    "ordenamiento": [{"campo": "fecha_emision", "direccion": "asc"}],
                    "limite_filas": 50,
                },
            },
            format="json",
        )
        assert r_create.status_code == 201, r_create.data
        rep_id = r_create.data["id_reporte"]
        rep_obj = ReporteDinamico.objects.get(pk=rep_id)
        assert "ventas_crud_custom" in str(rep_obj)

        # Duplicado de código devuelve 400 limpio (IntegrityError capturado)
        r_dup = client_a.post(
            "/api/personalizacion/reportes-dinamicos/",
            {
                "codigo": "ventas_crud_custom",
                "nombre": "Duplicado",
                "modelo_base": "ventas.FacturaFiscal",
                "definicion_json": rep_obj.definicion_json,
            },
            format="json",
        )
        assert r_dup.status_code == 400

        # Validaciones de ReporteDinamicoSerializer (código inválido, nombre vacío, definicion no-dict, modelo prohibido)
        for bad_payload in (
            {
                "codigo": "!",
                "nombre": "X",
                "modelo_base": "ventas.FacturaFiscal",
                "definicion_json": rep_obj.definicion_json,
            },
            {
                "codigo": "cod_ok",
                "nombre": "   ",
                "modelo_base": "ventas.FacturaFiscal",
                "definicion_json": rep_obj.definicion_json,
            },
            {
                "codigo": "cod_ok",
                "nombre": "Ok",
                "modelo_base": "ventas.FacturaFiscal",
                "definicion_json": ["no-dict"],
            },
            {
                "codigo": "cod_ok",
                "nombre": "Ok",
                "modelo_base": "core.Usuarios",
                "definicion_json": {"columnas": [{"campo": "username"}]},
            },
        ):
            assert (
                client_a.post("/api/personalizacion/reportes-dinamicos/", bad_payload, format="json").status_code
                == 400
            )

        # PATCH update sobre ReporteDinamico (invalida caché)
        r_patch_rep = client_a.patch(
            f"/api/personalizacion/reportes-dinamicos/{rep_id}/",
            {"nombre": "Reporte CRUD Ventas Editado"},
            format="json",
        )
        assert r_patch_rep.status_code == 200

        # Ejecutar con parámetros variados + exportar vía POST y vía GET con parametros_valores JSON
        hoy_iso = timezone.localdate().isoformat()
        params_prueba = {
            "estado_sel": "EMITIDA",
            "afecta_inv": "false",
            "rango_manual": {"desde": hoy_iso, "hasta": hoy_iso},
            "min_base": "10.00",
        }
        r_exec = client_a.post(
            f"/api/personalizacion/reportes-dinamicos/{rep_id}/ejecutar/",
            {"parametros_valores": params_prueba, "usar_cache": False},
            format="json",
        )
        assert r_exec.status_code == 200

        # Selección fuera de opciones permitidas -> 400
        assert (
            client_a.post(
                f"/api/personalizacion/reportes-dinamicos/{rep_id}/ejecutar/",
                {"parametros_valores": {"estado_sel": "NO_EXISTE"}},
                format="json",
            ).status_code
            == 400
        )

        for fmt in ("XLSX", "PDF", "CSV", "XML"):
            r_post_exp = client_a.post(
                f"/api/personalizacion/reportes-dinamicos/{rep_id}/exportar/",
                {"formato": fmt, "parametros_valores": params_prueba},
                format="json",
            )
            assert r_post_exp.status_code == 200
        r_get_params = client_a.get(
            f'/api/personalizacion/reportes-dinamicos/{rep_id}/exportar/?formato=CSV&parametros_valores={{"min_base":"0"}}'
        )
        assert r_get_params.status_code == 200
        assert (
            client_a.get(
                f"/api/personalizacion/reportes-dinamicos/{rep_id}/exportar/?parametros_valores=json_invalido"
            ).status_code
            == 400
        )
        assert (
            client_a.get(
                f"/api/personalizacion/reportes-dinamicos/{rep_id}/exportar/?parametros_valores=[1,2]"
            ).status_code
            == 400
        )
        assert (
            client_a.get(f"/api/personalizacion/reportes-dinamicos/{rep_id}/exportar/?formato=DOCX").status_code == 400
        )

        # Importar definición colisionando código con sobrescribir=False (genera sufijo _2) y payload inválido
        doc_port = exportar_definicion_portable(rep_obj)
        r_imp_dup = client_a.post(
            "/api/personalizacion/reportes-dinamicos/importar-definicion/",
            doc_port,
            format="json",
        )
        assert r_imp_dup.status_code == 201
        assert r_imp_dup.data["codigo"] == "ventas_crud_custom_2"
        assert (
            client_a.post(
                "/api/personalizacion/reportes-dinamicos/importar-definicion/",
                {"definicion": "no-dict"},
                format="json",
            ).status_code
            == 400
        )

        # 2. CRUD completo SuscripcionReporte (POST create, PATCH update, __str__, validaciones)
        r_susc = client_a.post(
            "/api/personalizacion/suscripciones-reportes/",
            {
                "reporte": rep_id,
                "nombre": "Suscripción Mensual Ventas",
                "frecuencia": "MENSUAL",
                "hora_envio": 9,
                "minuto_envio": 15,
                "formato": "PDF",
                "parametros_valores": {"min_base": "0"},
                "destinatarios_emails": ["Dir@Lubrikca.test", "dir@lubrikca.test"],
            },
            format="json",
        )
        assert r_susc.status_code == 201, r_susc.data
        susc_id = r_susc.data["id_suscripcion"]
        assert r_susc.data["dia_mes"] == 1
        assert len(r_susc.data["destinatarios_emails"]) == 1
        susc_obj = SuscripcionReporte.objects.get(pk=susc_id)
        assert "PDF" in str(susc_obj)

        r_susc_patch = client_a.patch(
            f"/api/personalizacion/suscripciones-reportes/{susc_id}/",
            {"frecuencia": "SEMANAL", "hora_envio": 10},
            format="json",
        )
        assert r_susc_patch.status_code == 200

        # Validaciones de SuscripcionReporteSerializer
        for bad_susc in (
            {"reporte": rep_id, "nombre": "X", "destinatarios_emails": []},
            {"reporte": rep_id, "nombre": "X", "destinatarios_emails": [f"u{i}@t.co" for i in range(21)]},
            {"reporte": rep_id, "nombre": "X", "destinatarios_emails": [123]},
            {"reporte": rep_id, "nombre": "X", "destinatarios_emails": ["correo-invalido"]},
            {"reporte": rep_id, "nombre": "   ", "destinatarios_emails": ["ok@t.co"]},
            {"reporte": rep_id, "nombre": "X", "parametros_valores": ["lista"], "destinatarios_emails": ["ok@t.co"]},
        ):
            assert (
                client_a.post("/api/personalizacion/suscripciones-reportes/", bad_susc, format="json").status_code
                == 400
            )

        # 3. Todas las ramas de _validar_reportes en dsl.py
        errs_dsl = validar_config(
            {
                "reportes": [
                    "no-dict",
                    {
                        "codigo": "dup_r",
                        "nombre": "R1",
                        "modelo_base": "",
                        "formato_defecto": "MALO",
                        "orientacion_pdf": "DIAGONAL",
                        "suscripcion": "no-dict",
                    },
                    {
                        "codigo": "dup_r",
                        "nombre": "R2",
                        "modelo_base": "ventas.FacturaFiscal",
                        "definicion_json": "no-dict",
                        "suscripcion": {
                            "frecuencia": "ANUAL",
                            "hora_envio": 25,
                            "minuto_envio": 70,
                            "dia_semana": 9,
                            "dia_mes": 31,
                            "formato": "ZIP",
                            "destinatarios_emails": ["mal-correo"],
                        },
                    },
                    {
                        "codigo": "rep_bad_def",
                        "nombre": "R3",
                        "modelo_base": "core.Usuarios",
                        "definicion_json": {"columnas": []},
                        "suscripcion": {"destinatarios_emails": []},
                    },
                ]
            }
        )
        assert len(errs_dsl) >= 10
        assert validar_config({"reportes": "no-lista"}) == ["'reportes' debe ser una lista"]

        # 4. Todas las variantes de lenguaje natural en Omni Studio IA + rollback sobre reporte existente
        for prompt_nl in (
            "Genera un reporte de cuentas por cobrar y cartera vencida agrupado por estado en PDF diario a las 2pm",
            "Quiero un informe de pagos y cobranza IGTF agrupado por método de pago en CSV quincenal",
            "Dame un reporte de inventario y stock de productos agrupado por categoría en XML mensual",
            "Crear reporte de despacho y rutas TMS de choferes agrupado de los últimos 30 días",
            "Crear reporte de retenciones SENIAT IVA de la quincena anterior agrupado",
            "Crear reporte de pedidos de venta de esta semana agrupado por vendedor a las 12am",
        ):
            r_p = client_a.post("/api/personalizacion/propuestas/generar/", {"prompt": prompt_nl}, format="json")
            assert r_p.status_code == 201, r_p.data
            assert r_p.data["nivel"] == "L1"
            assert "reportes" in r_p.data["propuesta_json"]["dsl"]

        # Rollback de propuesta que modifica un ReporteDinamico PREEXISTENTE (restaura definición y suscripción previa)
        prop_upd = aplicar_config(
            {
                "reportes": [
                    {
                        "codigo": "ventas_crud_custom",
                        "nombre": "Versión Previa Studio",
                        "categoria": "VENTAS",
                        "modelo_base": "ventas.FacturaFiscal",
                        "definicion_json": {"columnas": [{"campo": "numero_factura", "etiqueta": "Factura"}]},
                    }
                ]
            },
            empresa_a,
        )
        assert prop_upd["version"] >= 1
        from apps.personalizacion.models import PropuestaCambioERP
        from apps.personalizacion.studio_ia import aplicar_propuesta, aprobar_propuesta, revertir_propuesta

        prop_exist = PropuestaCambioERP.objects.create(
            id_empresa=empresa_a,
            nivel="L1",
            riesgo="LOW",
            estado="BORRADOR",
            prompt_usuario="Actualizar reporte ventas_crud_custom",
            titulo="Update ventas_crud_custom",
            propuesta_json={
                "tipo": "DSL",
                "dsl": {
                    "reportes": [
                        {
                            "codigo": "ventas_crud_custom",
                            "nombre": "Versión Nueva Studio",
                            "categoria": "VENTAS",
                            "modelo_base": "ventas.FacturaFiscal",
                            "definicion_json": {
                                "columnas": [
                                    {"campo": "numero_factura", "etiqueta": "Factura"},
                                    {
                                        "campo": "monto_total",
                                        "etiqueta": "Monto",
                                        "tipo_formato": "moneda",
                                        "agregacion": "suma",
                                    },
                                ]
                            },
                        }
                    ]
                },
            },
        )
        aprobar_propuesta(prop_exist, usuario=user_a)
        aplicar_propuesta(prop_exist, usuario=user_a)
        assert ReporteDinamico.objects.get(pk=rep_id).nombre == "Versión Nueva Studio"
        revertir_propuesta(prop_exist)
        assert ReporteDinamico.objects.get(pk=rep_id).nombre == "Versión Previa Studio"

        # 5. Ramas extra de MCP tools y manejo de error en Celery task despachar_suscripciones_reportes
        tok_a = str(
            CapabilityToken.objects.create(
                empresa=empresa_a,
                nombre="Token Extra MCP",
                scopes=["personalizacion:read"],
            ).token
        )
        res_cat_mcp = personalizacion_listar_reportes(tok_a, str(empresa_a.pk), categoria="VENTAS")
        assert res_cat_mcp["total"] >= 1
        res_uuid_mcp = personalizacion_ejecutar_reporte(tok_a, str(empresa_a.pk), str(rep_id))
        assert "total_filas" in res_uuid_mcp
        assert "error" in personalizacion_ejecutar_reporte(tok_a, str(empresa_a.pk), "")
        assert "error" in personalizacion_ejecutar_reporte(tok_a, str(empresa_a.pk), "no_existe_xyz")
        assert "error" in personalizacion_ejecutar_reporte(
            tok_a, str(empresa_a.pk), str(rep_id), {"param_control": "malo\x00valor"}
        )

        # Error controlado durante despachar_suscripciones_reportes persiste ultimo_estado="ERROR"
        susc_obj.proxima_ejecucion_en = timezone.now() - timedelta(minutes=5)
        susc_obj.save(update_fields=["proxima_ejecucion_en"])
        with patch(
            "apps.personalizacion.tasks.ejecutar_envio_suscripcion",
            side_effect=RuntimeError("Fallo SMTP simulado"),
        ):
            res_err = despachar_suscripciones_reportes()
        assert res_err["errores"] >= 1
        susc_obj.refresh_from_db()
        assert susc_obj.ultimo_estado == "ERROR"
        assert "Fallo SMTP simulado" in susc_obj.ultimo_error

        # Envío de correo con bytearray y entradas vacías ignoradas
        mail.outbox.clear()
        enviados_n = enviar_correo_con_adjuntos(
            asunto="Adjunto Bytearray",
            destinatarios=["", "destino@lubrikca.test"],
            cuerpo_texto="Texto",
            cuerpo_html="<b>HTML</b>",
            adjuntos=[("prueba.txt", bytearray(b"hola"), "text/plain")],
        )
        assert enviados_n == 1

        # 6. Ramas defensivas del motor declarativo, exportadores, serializers y views (403/400)
        from apps.personalizacion.reportes_engine import (
            _adaptar_valor_campo,
            _calcular_agregacion,
            _construir_q_predicado,
            _serializar_valor_celda,
        )
        from apps.personalizacion.reportes_exporters import _formatear_valor_humano, _sanitizar_tag_xml_ascii

        assert _safe_filename("...", "xlsx") == "reporte_dinamico.xlsx"
        assert _safe_filename("ya_tiene.xlsx", "xlsx") == "ya_tiene.xlsx"
        assert _sanitizar_tag_xml_ascii("!!!", "col_x") == "col_x"
        assert _sanitizar_tag_xml_ascii("123_total", "col_x") == "c_123_total"
        assert _formatear_valor_humano("true", "booleano") == "Sí"
        assert _formatear_valor_humano("no", "booleano") == "No"
        assert _formatear_valor_humano("otro", "booleano") == "otro"
        assert _formatear_valor_humano("25", "porcentaje") == "25.00%"
        assert _formatear_valor_humano("abc", "moneda") == "abc"

        # PDF sin filas y con empresa=None
        res_vacio = ejecutar_reporte_declarativo(
            empresa=empresa_a,
            modelo_base="ventas.FacturaFiscal",
            definicion={
                "columnas": [
                    {"campo": "numero_factura", "etiqueta": "F"},
                    {"campo": "monto_total", "etiqueta": "T", "tipo_formato": "moneda"},
                ],
                "filtros_fijos": [{"campo": "numero_factura", "operador": "eq", "valor": "NADA-000"}],
            },
        )
        pdf_sin_emp = exportar_reporte_dinamico_pdf(res_vacio, empresa=None)
        assert pdf_sin_emp.startswith(b"%PDF-")

        # importar_definicion_portable bordes
        for bad_imp in (
            "no-dict",
            {"modelo_base": "ventas.FacturaFiscal", "definicion_json": "no-dict"},
            {
                "modelo_base": "ventas.FacturaFiscal",
                "nombre": "",
                "definicion_json": {"columnas": [{"campo": "numero_factura"}]},
            },
            {
                "modelo_base": "ventas.FacturaFiscal",
                "nombre": "Desc Nul",
                "descripcion": "malo\x00texto",
                "definicion_json": {"columnas": [{"campo": "numero_factura"}]},
            },
        ):
            with pytest.raises(ReporteDefinicionInvalidaError):
                importar_definicion_portable(empresa_a, bad_imp)  # type: ignore[arg-type]

        imp_fallbacks = importar_definicion_portable(
            empresa_a,
            {
                "modelo_base": "ventas.FacturaFiscal",
                "nombre": "Fallbacks Portables",
                "categoria": "INEXISTENTE",
                "formato_defecto": "INEXISTENTE",
                "orientacion_pdf": "INEXISTENTE",
                "definicion_json": {"columnas": [{"campo": "numero_factura"}]},
            },
        )
        assert imp_fallbacks.categoria == "GENERAL"
        assert imp_fallbacks.formato_defecto == "XLSX"
        assert imp_fallbacks.orientacion_pdf == "AUTO"

        # Casos de rechazo de validar_definicion_reporte
        for bad_def in (
            "no-dict",
            {"columnas": [{"campo": "numero_factura"}], "clave_rara": 1},
            {"columnas": []},
            {"columnas": ["no-dict"]},
            {"columnas": [{"etiqueta": "Sin campo"}]},
            {"columnas": [{"campo": "numero_factura", "tipo_formato": "invalido"}]},
            {"columnas": [{"campo": "numero_factura", "agregacion": "invalida"}]},
            {"columnas": [{"campo": "numero_factura", "tipo_formato": "texto", "agregacion": "suma"}]},
            {"columnas": [{"campo": "numero_factura"}], "parametros": "no-lista"},
            {"columnas": [{"campo": "numero_factura"}], "parametros": ["no-dict"]},
            {
                "columnas": [{"campo": "numero_factura"}],
                "parametros": [{"nombre": "1malo", "campo_destino": "estado"}],
            },
            {
                "columnas": [{"campo": "numero_factura"}],
                "parametros": [
                    {"nombre": "dup", "campo_destino": "estado"},
                    {"nombre": "dup", "campo_destino": "estado"},
                ],
            },
            {
                "columnas": [{"campo": "numero_factura"}],
                "parametros": [{"nombre": "p1", "tipo": "raro", "campo_destino": "estado"}],
            },
            {
                "columnas": [{"campo": "numero_factura"}],
                "parametros": [{"nombre": "p1", "operador": "raro", "campo_destino": "estado"}],
            },
            {
                "columnas": [{"campo": "numero_factura"}],
                "parametros": [{"nombre": "p1", "campo_destino": "estado", "opciones": "no-lista"}],
            },
            {"columnas": [{"campo": "numero_factura"}], "filtros_fijos": "no-lista"},
            {"columnas": [{"campo": "numero_factura"}], "filtros_fijos": ["no-dict"]},
            {
                "columnas": [{"campo": "numero_factura"}],
                "filtros_fijos": [{"campo": "estado", "operador": "raro", "valor": "X"}],
            },
            {
                "columnas": [{"campo": "numero_factura"}],
                "filtros_fijos": [{"campo": "estado", "operador": "eq", "valor": "mal\x00"}],
            },
            {
                "columnas": [{"campo": "numero_factura"}],
                "agrupaciones": ["estado", "numero_factura", "numero_control"],
            },
            {"columnas": [{"campo": "numero_factura"}], "ordenamiento": "no-lista"},
            {"columnas": [{"campo": "numero_factura"}], "ordenamiento": [123]},
            {
                "columnas": [{"campo": "numero_factura"}],
                "ordenamiento": [{"campo": "estado", "direccion": "diagonal"}],
            },
            {"columnas": [{"campo": "numero_factura"}], "limite_filas": True},
            {"columnas": [{"campo": "numero_factura"}], "limite_filas": "abc"},
            {"columnas": [{"campo": "numero_factura"}], "limite_filas": 0},
        ):
            with pytest.raises(ReporteDefinicionInvalidaError):
                validar_definicion_reporte("ventas.FacturaFiscal", bad_def)  # type: ignore[arg-type]

        # _adaptar_valor_campo, _construir_q_predicado, _serializar_valor_celda y _calcular_agregacion
        from django.apps import apps

        tz = obtener_zona_horaria_empresa(empresa_a)
        fac_cls = apps.get_model("ventas.FacturaFiscal")
        prod_cls = apps.get_model("inventario.Producto")
        f_uuid, _ = resolver_campo_orm_seguro(fac_cls, "id_factura")
        f_dec, _ = resolver_campo_orm_seguro(fac_cls, "monto_total")
        f_int, _ = resolver_campo_orm_seguro(prod_cls, "unidades_por_caja")
        f_bool, _ = resolver_campo_orm_seguro(fac_cls, "afecta_inventario_fiscal")
        f_dt, _ = resolver_campo_orm_seguro(fac_cls, "fecha_creacion")
        f_date, _ = resolver_campo_orm_seguro(fac_cls, "fecha_emision")

        assert _adaptar_valor_campo(f_uuid, None, tz=tz) is None
        assert _adaptar_valor_campo(f_dt, datetime(2026, 5, 1, 10, 0), tz=tz).year == 2026
        assert _adaptar_valor_campo(f_bool, "true", tz=tz) is True
        assert _adaptar_valor_campo(f_int, "12", tz=tz) == 12
        for fld, bad_v in (
            (f_uuid, "no-uuid"),
            (f_dec, True),
            (f_dec, "NaN"),
            (f_int, True),
            (f_int, "abc"),
            (f_bool, "quizas"),
            (f_date, "fecha-mala"),
            (f_date, 12345),
        ):
            with pytest.raises(ReporteDefinicionInvalidaError):
                _adaptar_valor_campo(fld, bad_v, tz=tz)

        assert _construir_q_predicado(
            fac_cls, "fecha_emision", "between", "este_mes", tz=tz, empresa=empresa_a, etiqueta="t"
        )
        assert _construir_q_predicado(
            fac_cls, "estado", "in", "EMITIDA,PAGADA", tz=tz, empresa=empresa_a, etiqueta="t"
        )
        for op_b, val_b in (
            ("between", 123),
            ("between", {"desde": "2026-01-01"}),
            ("in", 123),
            ("raro", "x"),
        ):
            with pytest.raises(ReporteDefinicionInvalidaError):
                _construir_q_predicado(fac_cls, "fecha_emision", op_b, val_b, tz=tz, empresa=empresa_a, etiqueta="t")

        assert _serializar_valor_celda(rep_obj.pk, "texto", tz=tz) == str(rep_obj.pk)
        assert _serializar_valor_celda(12.345, "numero", tz=tz) == 12.35
        assert _serializar_valor_celda(float("nan"), "numero", tz=tz) is None
        assert _serializar_valor_celda(Decimal("NaN"), "moneda", tz=tz) is None
        assert _serializar_valor_celda(5, "numero", tz=tz) == 5
        assert _calcular_agregacion([], "suma", "moneda") == "0.00"
        assert _calcular_agregacion([1, 2, 3], "min", "numero") == 1
        assert _calcular_agregacion([1, 2, 3], "max", "numero") == 3
        assert _calcular_agregacion(["B", "A"], "min", "texto") == "A"
        assert _calcular_agregacion(["B", "A"], "max", "texto") == "B"

        # 403 en endpoints de views.py y serializer cuando el módulo del modelo base está desactivado en empresa_a
        empresa_a.modulos_activos = ["personalizacion"]
        empresa_a.save(update_fields=["modulos_activos"])
        try:
            assert (
                client_a.post(
                    "/api/personalizacion/reportes-dinamicos/",
                    {
                        "codigo": "bloqueado_mod",
                        "nombre": "Bloqueado Módulo",
                        "modelo_base": "ventas.FacturaFiscal",
                        "definicion_json": {"columnas": [{"campo": "numero_factura"}]},
                    },
                    format="json",
                ).status_code
                == 403
            )
            assert (
                client_a.post(
                    "/api/personalizacion/reportes-dinamicos/previsualizar-definicion/",
                    {
                        "modelo_base": "ventas.FacturaFiscal",
                        "definicion_json": {"columnas": [{"campo": "numero_factura"}]},
                    },
                    format="json",
                ).status_code
                == 403
            )
            assert (
                client_a.post(
                    f"/api/personalizacion/reportes-dinamicos/{rep_id}/ejecutar/", {}, format="json"
                ).status_code
                == 403
            )
            assert client_a.get(f"/api/personalizacion/reportes-dinamicos/{rep_id}/exportar/").status_code == 403
            assert (
                client_a.post(
                    "/api/personalizacion/reportes-dinamicos/importar-definicion/",
                    {"definicion": doc_port},
                    format="json",
                ).status_code
                == 403
            )
            assert (
                client_a.post(
                    f"/api/personalizacion/suscripciones-reportes/{susc_id}/enviar-ahora/",
                    {},
                    format="json",
                ).status_code
                == 403
            )
        finally:
            empresa_a.modulos_activos = []
            empresa_a.save(update_fields=["modulos_activos"])

        # 7. Bordes adicionales de serializers, views, tasks y reportes_engine para cobertura >= 97%
        from apps.personalizacion.reportes_engine import (
            _a_decimal_seguro,
            _validar_texto_limpio,
            evaluar_formula_ast,
            fecha_hoy_empresa,
            invalidar_cache_reporte,
            validar_formula_ast,
        )
        from apps.personalizacion.serializers import (
            EjecutarReporteInputSerializer,
            ExportarReporteInputSerializer,
            PrevisualizarDefinicionInputSerializer,
            ReporteDinamicoSerializer,
            SuscripcionReporteSerializer,
        )

        # Serializers directos sin contexto HTTP y con valores nulos/inválidos
        ser_no_ctx = ReporteDinamicoSerializer(
            data={
                "codigo": "sin_ctx_ok",
                "nombre": "Sin Contexto",
                "modelo_base": "ventas.FacturaFiscal",
                "definicion_json": {"columnas": [{"campo": "numero_factura"}]},
            }
        )
        assert ser_no_ctx.is_valid(), ser_no_ctx.errors

        for ser_cls, ok_data, bad_data in (
            (
                EjecutarReporteInputSerializer,
                {},
                {"parametros_valores": ["no-dict"]},
            ),
            (
                PrevisualizarDefinicionInputSerializer,
                {
                    "modelo_base": "ventas.FacturaFiscal",
                    "definicion_json": {"columnas": [{"campo": "numero_factura"}]},
                },
                {
                    "modelo_base": "ventas.FacturaFiscal",
                    "definicion_json": ["no-dict"],
                    "parametros_valores": ["no-dict"],
                },
            ),
            (
                ExportarReporteInputSerializer,
                {"formato": "CSV"},
                {"formato": "CSV", "parametros_valores": ["no-dict"]},
            ),
        ):
            s_ok = ser_cls(data=ok_data)
            assert s_ok.is_valid(), s_ok.errors
            assert s_ok.validate_parametros_valores(None) == {}
            assert not ser_cls(data=bad_data).is_valid()

        assert SuscripcionReporteSerializer().validate_parametros_valores(None) == {}
        assert not SuscripcionReporteSerializer(
            instance=susc_obj,
            data={"parametros_valores": {"k": "malo\r\n"}},
            partial=True,
        ).is_valid()
        assert not SuscripcionReporteSerializer(
            instance=susc_obj,
            data={"destinatarios_emails": ["a" * 250 + "@lubrikca.test"]},
            partial=True,
        ).is_valid()

        # Ramas HTTP defensivas en views.py
        assert (
            client_a.post(
                "/api/personalizacion/reportes-dinamicos/cargar-plantillas/",
                ["no-dict"],
                format="json",
            ).status_code
            == 400
        )
        assert (
            client_a.post(
                "/api/personalizacion/reportes-dinamicos/previsualizar-definicion/",
                {
                    "modelo_base": "ventas.FacturaFiscal",
                    "definicion_json": {
                        "columnas": [{"campo": "numero_factura"}],
                        "parametros": [
                            {
                                "nombre": "req_f",
                                "etiqueta": "Fecha Req",
                                "tipo": "fecha",
                                "campo_destino": "fecha_emision",
                                "operador": "eq",
                                "obligatorio": True,
                            }
                        ],
                    },
                    "parametros_valores": {},
                },
                format="json",
            ).status_code
            == 400
        )
        assert (
            client_a.post(
                "/api/personalizacion/reportes-dinamicos/importar-definicion/",
                {"modelo_base": "core.Usuarios", "nombre": "Invalido", "definicion_json": {"columnas": []}},
                format="json",
            ).status_code
            == 400
        )
        with patch(
            "apps.personalizacion.views.exportar_definicion_portable",
            side_effect=ReporteDefinicionInvalidaError("Definición corrupta"),
        ):
            assert (
                client_a.get(f"/api/personalizacion/reportes-dinamicos/{rep_id}/exportar-definicion/").status_code
                == 400
            )
        with patch(
            "apps.personalizacion.views.ejecutar_envio_suscripcion",
            side_effect=ReporteDefinicionInvalidaError("Parámetro inválido en suscripción"),
        ):
            assert (
                client_a.post(
                    f"/api/personalizacion/suscripciones-reportes/{susc_id}/enviar-ahora/",
                    {},
                    format="json",
                ).status_code
                == 400
            )
        with patch(
            "apps.personalizacion.views.ejecutar_envio_suscripcion",
            side_effect=RuntimeError("Error inesperado SMTP"),
        ):
            assert (
                client_a.post(
                    f"/api/personalizacion/suscripciones-reportes/{susc_id}/enviar-ahora/",
                    {},
                    format="json",
                ).status_code
                == 500
            )

        # Naive datetime en tasks.calcular_proxima_ejecucion_suscripcion y motor de fechas
        prox_naive = calcular_proxima_ejecucion_suscripcion(
            frecuencia="SEMANAL",
            hora_envio=8,
            minuto_envio=0,
            dia_semana=0,
            empresa=empresa_a,
            referencia=datetime(2026, 4, 16, 15, 0),
        )
        assert timezone.is_aware(prox_naive)
        assert fecha_hoy_empresa(empresa_a, referencia=datetime(2026, 5, 10, 12, 0)).year == 2026
        with override_settings(TIME_ZONE="Zona/NoExiste"):
            assert str(obtener_zona_horaria_empresa(None)) == "UTC"

        # Validadores internos de reportes_engine (_validar_texto_limpio, resolver_campo_orm_seguro, AST, RBAC ocultos, truncado)
        for bad_txt in (123, "malo\x07texto", "   ", "x" * 250):
            with pytest.raises(ReporteDefinicionInvalidaError):
                _validar_texto_limpio(bad_txt, "Etiqueta", max_len=200)
        for bad_ruta in ("", "campo$malo", "numero_factura__subcampo"):
            with pytest.raises(ReporteDefinicionInvalidaError):
                resolver_campo_orm_seguro(fac_cls, bad_ruta)
        for bad_ast in ("", "1+" * 180, " + ".join(["1"] * 40)):
            with pytest.raises(ReporteDefinicionInvalidaError):
                validar_formula_ast(bad_ast, {"a"})

        tree_uadd = validar_formula_ast("+a + 1.5", {"a"})
        assert evaluar_formula_ast(tree_uadd, {"a": Decimal("2.50")}) == Decimal("4.00")
        assert _a_decimal_seguro("") == Decimal("0")
        assert _a_decimal_seguro(12.5) == Decimal("12.5")
        assert _a_decimal_seguro("no-num") == Decimal("0")

        invalidar_cache_reporte(None)
        with pytest.raises(ReporteAccesoDenegadoError):
            ejecutar_reporte_declarativo(
                empresa=None,
                modelo_base="ventas.FacturaFiscal",
                definicion={"columnas": [{"campo": "numero_factura"}]},
            )
        with pytest.raises(ReporteDefinicionInvalidaError):
            ejecutar_reporte_declarativo(
                empresa=empresa_a,
                modelo_base="ventas.FacturaFiscal",
                definicion={"columnas": [{"campo": "numero_factura"}]},
                parametros_valores=["no-dict"],  # type: ignore[arg-type]
            )

        with patch(
            "apps.personalizacion.reportes_engine.verificar_acceso",
            return_value={"permitido": True, "campos_ocultos": ["monto_total"]},
        ):
            res_trunc_rbac = ejecutar_reporte_declarativo(
                empresa=empresa_a,
                modelo_base="ventas.FacturaFiscal",
                definicion={
                    "columnas": [
                        {"campo": "numero_factura", "etiqueta": "Factura"},
                        {"campo": "monto_total", "etiqueta": "Total", "tipo_formato": "moneda", "agregacion": "suma"},
                    ],
                    "agrupaciones": ["estado"],
                    "ordenamiento": [{"campo": "estado", "direccion": "desc"}],
                    "limite_filas": 1,
                },
                usuario=user_a,
                usar_cache=False,
            )
        assert res_trunc_rbac["truncado"] is True
        assert res_trunc_rbac["filas"][0]["monto_total"] is None

        # Ramas unitarias finales (FloatField, DateTimeField con fecha ISO, agregaciones, swagger_fake_view, SEMANAL mismo día)
        from types import SimpleNamespace

        from django.db import models as dj_models

        from apps.personalizacion.reportes_engine import _clave_columna_ast, _parse_date_val
        from apps.personalizacion.views import ReporteDinamicoViewSet, SuscripcionReporteViewSet, _exigir_dict_payload

        assert _clave_columna_ast("123_col") == "col_123_col"
        assert _parse_date_val(datetime(2026, 5, 1, 10, 0), "t") == datetime(2026, 5, 1).date()
        assert _adaptar_valor_campo(f_dt, "2026-05-01", tz=tz, es_cota_superior_fecha=True).hour == 23
        f_float = dj_models.FloatField()
        assert _adaptar_valor_campo(f_float, "12.5", tz=tz) == 12.5
        for bad_fl in (True, "inf", "no-float"):
            with pytest.raises(ReporteDefinicionInvalidaError):
                _adaptar_valor_campo(f_float, bad_fl, tz=tz)
        with pytest.raises(ReporteDefinicionInvalidaError):
            _adaptar_valor_campo(dj_models.CharField(), "malo\x07", tz=tz)
        with pytest.raises(ReporteDefinicionInvalidaError):
            validar_definicion_reporte("ventas.FacturaFiscal", {"columnas": [{"campo": "numero_factura"}] * 50})
        with pytest.raises(ReporteDefinicionInvalidaError):
            validar_formula_ast("~a", {"a"})
        with pytest.raises(ReporteDefinicionInvalidaError):
            _construir_q_predicado(fac_cls, "estado", "in", ["A"] * 205, tz=tz, empresa=empresa_a, etiqueta="t")

        ahora_aw = timezone.now()
        assert len(_serializar_valor_celda(ahora_aw, "fecha", tz=tz)) == 10
        assert len(_serializar_valor_celda(ahora_aw, "texto", tz=tz)) == 16
        assert _calcular_agregacion([1, 2], "ninguna", "numero") is None
        assert _calcular_agregacion([1, 2], "desconocida", "numero") is None
        assert _calcular_agregacion(["A", "B"], "suma", "texto") is None

        empresa_a.modulos_activos = ["ventas"]
        cat_mod = listar_catalogo_modelos_reporte(empresa=empresa_a, usuario=user_a)
        assert all(m["modulo_requerido"] == "ventas" for m in cat_mod)
        with patch(
            "apps.personalizacion.reportes_engine.verificar_acceso",
            return_value={"permitido": False},
        ):
            assert listar_catalogo_modelos_reporte(empresa=empresa_a, usuario=user_a) == []
        empresa_a.modulos_activos = []

        # Frecuencia SEMANAL cuando el mismo día de la semana ya pasó la hora configurada (+7 días)
        ref_jueves_tarde = datetime(2026, 4, 16, 18, 0, tzinfo=UTC)  # jueves (weekday=3), 14:00 Caracas > 08:00
        prox_sem_7 = calcular_proxima_ejecucion_suscripcion(
            frecuencia="SEMANAL",
            hora_envio=8,
            minuto_envio=0,
            dia_semana=3,
            empresa=empresa_a,
            referencia=ref_jueves_tarde,
        )
        assert (prox_sem_7 - ref_jueves_tarde).days >= 6

        assert _exigir_dict_payload(SimpleNamespace(data=None)) == {}
        vs_rep = ReporteDinamicoViewSet()
        vs_rep.swagger_fake_view = True
        assert vs_rep.get_queryset().count() == 0
        vs_susc = SuscripcionReporteViewSet()
        vs_susc.swagger_fake_view = True
        assert vs_susc.get_queryset().count() == 0

    def test_regresiones_auditoria_seguridad_p0_p1_p2(self, client_a, empresa_a, empresa_b, user_a):
        from django.apps import apps
        from django.db import DataError, models as dj_models

        from apps.personalizacion.models import PropuestaCambioERP
        from apps.personalizacion.reportes_engine import _adaptar_valor_campo
        from apps.personalizacion.studio_ia import aprobar_propuesta

        _seed_facturas_demo(empresa_a, empresa_b)

        # ── [P0-1] Bloqueo cross-tenant (core.Empresa), cross-módulo (RRHH/Nómina), Usuarios y JSONField ──
        fac_cls = apps.get_model("ventas.FacturaFiscal")
        ped_cls = apps.get_model("ventas.Pedido")
        ruta_cls = apps.get_model("despacho.RutaDespacho")
        gasto_cls = apps.get_model("gastos.Gasto")

        for model_cls, ruta_prohibida in (
            (fac_cls, "id_empresa__empresa_matriz__nombre_legal"),
            (fac_cls, "id_empresa__nombre_legal"),
            (ruta_cls, "id_conductor__id_empleado__salario_mensual"),
            (gasto_cls, "id_empleado_responsable__salario_mensual"),
            (ped_cls, "id_vendedor__es_superusuario_omni"),
            (ped_cls, "id_vendedor__is_superuser"),
            (ped_cls, "id_vendedor__last_login"),
            (ped_cls, "id_vendedor__id_sucursal_predeterminada__nombre"),
            (ruta_cls, "id_conductor__intentos_fallidos_pin"),
            (ruta_cls, "id_conductor__bloqueado_pin_hasta"),
        ):
            with pytest.raises(ReporteDefinicionInvalidaError):
                resolver_campo_orm_seguro(model_cls, ruta_prohibida)

        # La whitelist escalar de core.Usuarios sí sigue funcionando en 1 o 2 saltos válidos
        f_usr, _ = resolver_campo_orm_seguro(ped_cls, "id_vendedor__username")
        assert f_usr.name == "username"
        f_usr2, _ = resolver_campo_orm_seguro(fac_cls, "id_pedido_origen__id_vendedor__email")
        assert f_usr2.name == "email"

        # Bloqueo de cualquier JSONField directo aunque no esté en _CAMPOS_CRUDOS_BLOQUEADOS
        cli_cls = apps.get_model("crm.Cliente")
        json_fields_cli = [f.name for f in cli_cls._meta.concrete_fields if isinstance(f, dj_models.JSONField)]
        for jf_name in json_fields_cli:
            with pytest.raises(ReporteDefinicionInvalidaError):
                resolver_campo_orm_seguro(cli_cls, jf_name)

        catalogo = listar_catalogo_modelos_reporte(empresa=empresa_a)
        todos_campos_cat = {c["campo"] for m in catalogo for c in m["campos"]}
        for prohibido_sub in (
            "empresa_matriz",
            "es_superusuario_omni",
            "is_superuser",
            "salario_mensual",
            "intentos_fallidos_pin",
            "bloqueado_pin_hasta",
        ):
            assert not any(prohibido_sub in campo_c for campo_c in todos_campos_cat)

        # ── [P0-2] RBAC en SuscripcionReporte, Studio IA / DSL y Celery Beat (inactivo, desvinculado, ocultos) ──
        rep_sec = ReporteDinamico.objects.create(
            id_empresa=empresa_a,
            codigo="rep_sec_p02",
            nombre="Reporte Seguridad P0-2",
            categoria="VENTAS",
            modelo_base="ventas.FacturaFiscal",
            creado_por=user_a,
            definicion_json={
                "columnas": [
                    {"campo": "numero_factura", "etiqueta": "Factura"},
                    {"campo": "monto_total", "etiqueta": "Monto Total", "tipo_formato": "moneda"},
                ]
            },
        )

        # Sin permiso VER sobre ventas -> 403 al intentar suscribirse
        with patch(
            "apps.personalizacion.reportes_engine.verificar_acceso",
            return_value={"permitido": False, "campos_ocultos": []},
        ):
            r_forb_susc = client_a.post(
                "/api/personalizacion/suscripciones-reportes/",
                {
                    "reporte": str(rep_sec.pk),
                    "nombre": "Intento Suscripción Sin RBAC",
                    "frecuencia": "DIARIA",
                    "formato": "CSV",
                    "destinatarios_emails": ["auditoria@lubrikca.test"],
                },
                format="json",
            )
            assert r_forb_susc.status_code == 403

        # Propuesta Studio IA propaga actor, persiste creado_por y rechaza con 403 si actor pierde permiso VER
        prop_ok = PropuestaCambioERP.objects.create(
            id_empresa=empresa_a,
            nivel="L1",
            riesgo="LOW",
            estado="BORRADOR",
            solicitado_por=user_a,
            prompt_usuario="Crear reporte P0-2 con suscripción",
            titulo="Reporte Studio P0-2",
            propuesta_json={
                "tipo": "DSL",
                "dsl": {
                    "reportes": [
                        {
                            "codigo": "rep_studio_actor",
                            "nombre": "Reporte Studio Actor",
                            "categoria": "VENTAS",
                            "modelo_base": "ventas.FacturaFiscal",
                            "definicion_json": {
                                "columnas": [
                                    {"campo": "numero_factura", "etiqueta": "Factura"},
                                    {"campo": "monto_total", "etiqueta": "Total", "tipo_formato": "moneda"},
                                ]
                            },
                            "suscripcion": {
                                "nombre": "Suscripción Studio Actor",
                                "frecuencia": "DIARIA",
                                "formato": "CSV",
                                "destinatarios_emails": ["finanzas@lubrikca.test"],
                            },
                        }
                    ]
                },
            },
        )
        aprobar_propuesta(prop_ok, usuario=user_a)
        with patch(
            "apps.personalizacion.reportes_engine.verificar_acceso",
            return_value={"permitido": False, "campos_ocultos": []},
        ):
            r_ap_403 = client_a.post(f"/api/personalizacion/propuestas/{prop_ok.pk}/aplicar/", {}, format="json")
            assert r_ap_403.status_code == 403

        r_ap_200 = client_a.post(f"/api/personalizacion/propuestas/{prop_ok.pk}/aplicar/", {}, format="json")
        assert r_ap_200.status_code == 200
        rep_actor = ReporteDinamico.objects.get(id_empresa=empresa_a, codigo="rep_studio_actor")
        susc_actor = SuscripcionReporte.objects.get(id_empresa=empresa_a, reporte=rep_actor)
        assert rep_actor.creado_por_id == user_a.pk
        assert susc_actor.creado_por_id == user_a.pk

        # Celery Beat: 1) Creador con campos_ocultos=["monto_total"] -> adjunto CSV enmascara 119.48
        mail.outbox.clear()
        susc_actor.proxima_ejecucion_en = timezone.now() - timedelta(minutes=5)
        susc_actor.save(update_fields=["proxima_ejecucion_en"])
        with patch(
            "apps.personalizacion.reportes_engine.verificar_acceso",
            return_value={"permitido": True, "campos_ocultos": ["monto_total"]},
        ):
            res_mask = despachar_suscripciones_reportes()
        assert res_mask["enviadas"] >= 1
        csv_adjunto = mail.outbox[-1].attachments[0][1]
        csv_txt = csv_adjunto.decode("utf-8") if isinstance(csv_adjunto, bytes) else str(csv_adjunto)
        assert "FAC-A-001" in csv_txt
        assert "119.48" not in csv_txt

        # Celery Beat: 2) Creador pierde RBAC VER -> ACCESO_REVOCADO y cero correos
        mail.outbox.clear()
        susc_actor.proxima_ejecucion_en = timezone.now() - timedelta(minutes=5)
        susc_actor.save(update_fields=["proxima_ejecucion_en"])
        with patch(
            "apps.personalizacion.reportes_engine.verificar_acceso",
            return_value={"permitido": False, "campos_ocultos": []},
        ):
            despachar_suscripciones_reportes()
        susc_actor.refresh_from_db()
        assert susc_actor.ultimo_estado == "ACCESO_REVOCADO"
        assert len(mail.outbox) == 0

        # Celery Beat: 3) Creador desactivado (is_active=False) -> ACCESO_REVOCADO
        user_a.is_active = False
        user_a.save(update_fields=["is_active"])
        try:
            susc_actor.proxima_ejecucion_en = timezone.now() - timedelta(minutes=5)
            susc_actor.save(update_fields=["proxima_ejecucion_en"])
            res_inact_u = ejecutar_envio_suscripcion(susc_actor, usuario=None)
            assert res_inact_u["estado"] == "ACCESO_REVOCADO"
            assert "inactivo" in res_inact_u["motivo"].lower()
        finally:
            user_a.is_active = True
            user_a.save(update_fields=["is_active"])

        # Celery Beat: 4) Creador removido de la empresa (sin es_superusuario_omni) -> ACCESO_REVOCADO
        orig_super = getattr(user_a, "es_superusuario_omni", False)
        user_a.es_superusuario_omni = False
        user_a.save(update_fields=["es_superusuario_omni"])
        user_a.empresas.remove(empresa_a)
        try:
            susc_actor.refresh_from_db()
            res_desvinc = ejecutar_envio_suscripcion(susc_actor, usuario=None)
            assert res_desvinc["estado"] == "ACCESO_REVOCADO"
            assert "pertenece" in res_desvinc["motivo"].lower()
        finally:
            user_a.empresas.add(empresa_a)
            user_a.es_superusuario_omni = orig_super
            user_a.save(update_fields=["es_superusuario_omni"])

        # ── [P1-1] Escape OOXML completo con comillas dobles/simples y caracteres de control en sheet_title ──
        res_q = ejecutar_reporte_declarativo(
            empresa=empresa_a,
            modelo_base="ventas.FacturaFiscal",
            definicion={"columnas": [{"campo": "numero_factura", "etiqueta": "Col \"A\" & 'B'"}]},
            usar_cache=False,
        )
        xlsx_quotes = exportar_reporte_dinamico_xlsx(
            res_q,
            empresa=empresa_a,
            titulo="Reporte \"Ventas\" 'Q4' \x07 [SENIAT]",
        )
        with zipfile.ZipFile(io.BytesIO(xlsx_quotes), "r") as zf_q:
            for member in zf_q.namelist():
                if member.endswith((".xml", ".rels")):
                    DefusedET.fromstring(zf_q.read(member))
            wb_root = DefusedET.fromstring(zf_q.read("xl/workbook.xml"))
            sheet_el = wb_root.find(".//{http://schemas.openxmlformats.org/spreadsheetml/2006/main}sheet")
            assert sheet_el is not None
            assert '"Ventas"' in (sheet_el.attrib.get("name") or "")

        # ── [P1-2] Límites numéricos SQL anti-DataError y traducción DataError -> HTTP 400 en ViewSet ──
        tz = obtener_zona_horaria_empresa(empresa_a)
        for field_inst, val_overflow in (
            (dj_models.SmallIntegerField(), 40000),
            (dj_models.SmallIntegerField(), -40000),
            (dj_models.PositiveSmallIntegerField(), -1),
            (dj_models.IntegerField(), 10**12),
            (dj_models.PositiveIntegerField(), -5),
            (dj_models.BigIntegerField(), 10**25),
            (dj_models.PositiveBigIntegerField(), -1),
            (dj_models.DecimalField(max_digits=10, decimal_places=2), "999999999.99"),
            (dj_models.DecimalField(max_digits=24, decimal_places=2), "1e16"),
        ):
            with pytest.raises(ReporteDefinicionInvalidaError):
                _adaptar_valor_campo(field_inst, val_overflow, tz=tz)

        with patch("apps.personalizacion.views.cargar_plantillas_reportes", side_effect=DataError("overflow")):
            assert (
                client_a.post(
                    "/api/personalizacion/reportes-dinamicos/cargar-plantillas/", {}, format="json"
                ).status_code
                == 400
            )
        with patch("apps.personalizacion.views.ejecutar_reporte_declarativo", side_effect=DataError("overflow")):
            assert (
                client_a.post(
                    "/api/personalizacion/reportes-dinamicos/previsualizar-definicion/",
                    {
                        "modelo_base": "ventas.FacturaFiscal",
                        "definicion_json": {"columnas": [{"campo": "numero_factura"}]},
                    },
                    format="json",
                ).status_code
                == 400
            )
            assert (
                client_a.post(
                    f"/api/personalizacion/reportes-dinamicos/{rep_sec.pk}/ejecutar/", {}, format="json"
                ).status_code
                == 400
            )
            assert client_a.get(f"/api/personalizacion/reportes-dinamicos/{rep_sec.pk}/exportar/").status_code == 400

        # ── [P2-1] Sanitización CWE-1236 de '\n' inicial y whitespace antes de '-' / '=' ──
        assert sanitizar_celda_formula_injection("\n=CMD()") == "'\n=CMD()"
        assert sanitizar_celda_formula_injection("   -1+2") == "'   -1+2"
        assert sanitizar_celda_formula_injection("\t  =1+1") == "'\t  =1+1"
        assert sanitizar_celda_formula_injection("-125.50", permitir_negativo_numerico=True) == "-125.50"

        # ── [P2-2] Endurecimiento de enviar_correo_con_adjuntos (validate_email, <=20, from_email/mimetype sin CRLF) ──
        with pytest.raises(ValueError, match="correo inválida"):
            enviar_correo_con_adjuntos(asunto="Test", destinatarios=["no-es-correo"])
        with pytest.raises(ValueError, match="20 destinatarios"):
            enviar_correo_con_adjuntos(
                asunto="Test",
                destinatarios=[f"u{i}@lubrikca.test" for i in range(21)],
            )
        with pytest.raises(ValueError, match="remitente"):
            enviar_correo_con_adjuntos(
                asunto="Test",
                destinatarios=["ok@lubrikca.test"],
                from_email="malo\r\n@lubrikca.test",
            )
        with pytest.raises(ValueError, match="MIME"):
            enviar_correo_con_adjuntos(
                asunto="Test",
                destinatarios=["ok@lubrikca.test"],
                adjuntos=[("rep.csv", b"a,b", "text/csv\r\nX-Injected: 1")],
            )

        # X-Empresa-ID multi-empresa en SuscripcionReporteSerializer.validate_reporte
        rep_b_sec = ReporteDinamico.objects.create(
            id_empresa=empresa_b,
            codigo="rep_b_multi",
            nombre="Reporte Empresa B Multi",
            categoria="VENTAS",
            modelo_base="ventas.FacturaFiscal",
            definicion_json={"columnas": [{"campo": "numero_factura"}]},
        )
        user_a.empresas.add(empresa_b)
        try:
            r_xemp = client_a.post(
                "/api/personalizacion/suscripciones-reportes/",
                {
                    "reporte": str(rep_b_sec.pk),
                    "nombre": "Suscripción con X-Empresa-ID B",
                    "frecuencia": "DIARIA",
                    "formato": "CSV",
                    "destinatarios_emails": ["dir_b@lubrikca.test"],
                },
                format="json",
                HTTP_X_EMPRESA_ID=str(empresa_b.pk),
            )
            assert r_xemp.status_code == 201, r_xemp.data
            assert str(r_xemp.data["id_empresa"]) == str(empresa_b.pk)
        finally:
            user_a.empresas.remove(empresa_b)
