"""
Tests Integrales de Plan 12 Ola E — Micro-App Academia Omni 360 In-App:
- 6 rutas oficiales conscientes del Rol y ``Empresa.modulos_activos`` (>= 8 preguntas por ruta)
- Simuladores sandbox interactivos validados en servidor (IGTF 3 %, RIF Módulo 11 SENIAT, Cajas + Unidades)
- Misiones prácticas Día 1 verificadas contra el ORM bajo PostgreSQL RLS
- Examen final anti-trampa (0 exposición de ``clave_respuestas_servidor_json`` ni ``indice_correcto``)
- Certificado Oficial PDF ReportLab con código ``ACAD-...`` y ``_safe_filename``
- Tablero gerencial de progreso del equipo protegido por RBAC + ``ConfiguracionAcademiaEmpresaViewSet``
- Gate opcional ``exigir_certificacion_pos`` en apertura de sesión de caja POS (``SesionCajaFisica.abrir_sesion``)
- Tools MCP (``academia_mi_progreso``, ``academia_resumen_equipo``) y aislamiento PostgreSQL RLS real
"""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import connection
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from apps.academia.catalogo_rutas import CATALOGO_RUTAS_ACADEMIA, obtener_ruta_catalogo
from apps.academia.mcp import academia_mi_progreso, academia_resumen_equipo
from apps.academia.models import (
    CODIGOS_RUTAS_OFICIALES,
    ConfiguracionAcademiaEmpresa,
    MisionPracticaUsuario,
    ProgresoRutaAcademia,
    SesionExamenAcademia,
)
from apps.academia.pdf_certificado import _formatear_fecha_es, _safe_filename, generar_pdf_certificado_academia
from apps.academia.serializers import rechazar_bytes_nul
from apps.academia.services import verificar_certificacion_pos_requerida
from apps.core import rls
from apps.core.models import (
    CapabilityToken,
    Contacto,
    Dispositivo,
    Permisos,
    Roles,
    RolPermisos,
    Sucursal,
    UsuarioRoles,
)
from apps.crm.models import Cliente
from apps.cxc.models.cobranza import GestionCobranza
from apps.finanzas.models import CajaFisica, SesionCajaFisica
from apps.inventario.models import Producto
from apps.personalizacion.models import ReporteDinamico
from apps.tareas.models import Tarea
from tests.factories import ProductoFactory
from tests.factories.core import UsuariosFactory

pytestmark = [pytest.mark.django_db, pytest.mark.integration, pytest.mark.tenant]


def _asignar_admin(usuario, empresa):
    rol_admin, _ = Roles.objects.get_or_create(
        id_empresa=empresa,
        nombre_rol="Administrador",
        defaults={"activo": True},
    )
    UsuarioRoles.objects.get_or_create(id_usuario=usuario, id_rol=rol_admin)


def _crear_cliente_autenticado(empresa, username: str):
    usr = UsuariosFactory(
        username=username,
        first_name="Colaborador",
        last_name=username.upper(),
        password="ci-only-dummy-key-Password2026!",
    )
    usr.empresas.add(empresa)
    cli = APIClient()
    cli.force_authenticate(user=usr)
    return usr, cli


# ── 1. Catálogo de 6 Rutas, Filtrado por modulos_activos y Recomendación por Rol ──


class TestCatalogoRutasYModulosActivos:
    def test_catalogo_6_rutas_banco_preguntas_y_filtrado_modulos_activos(self, client_a, empresa_a, user_a):
        assert len(CATALOGO_RUTAS_ACADEMIA) == 6
        assert tuple(r["codigo"] for r in CATALOGO_RUTAS_ACADEMIA) == CODIGOS_RUTAS_OFICIALES
        for ruta_def in CATALOGO_RUTAS_ACADEMIA:
            assert len(ruta_def["preguntas_examen"]) >= 8
            assert len(ruta_def["lecciones"]) >= 3
            assert len(ruta_def["simuladores"]) >= 1
            assert len(ruta_def["misiones"]) >= 1

        # Sin restricción de modulos_activos -> las 6 rutas están disponibles y no exponen preguntas
        resp = client_a.get("/api/academia/catalogo/")
        assert resp.status_code == 200, resp.json()
        data = resp.json()
        assert len(data["rutas"]) == 6
        for r in data["rutas"]:
            assert "preguntas_examen" not in r
            assert r["total_preguntas_banco"] >= 8
            assert r["progreso"]["porcentaje_avance"] == 0

        # Rol Cajero + solo ventas y academia activas -> filtra a ESENCIAL_OMNI + CAJERO_POS
        rol_cajero = Roles.objects.create(id_empresa=empresa_a, nombre_rol="Cajero Mostrador", activo=True)
        UsuarioRoles.objects.create(id_usuario=user_a, id_rol=rol_cajero)
        empresa_a.modulos_activos = ["academia", "ventas"]
        empresa_a.save(update_fields=["modulos_activos"])

        resp_filtrado = client_a.get("/api/academia/catalogo/")
        assert resp_filtrado.status_code == 200
        codigos = [r["codigo"] for r in resp_filtrado.json()["rutas"]]
        assert codigos == ["ESENCIAL_OMNI", "CAJERO_POS"]
        mapa_rec = {r["codigo"]: r["recomendada"] for r in resp_filtrado.json()["rutas"]}
        assert mapa_rec["ESENCIAL_OMNI"] is True
        assert mapa_rec["CAJERO_POS"] is True

        # Con incluir_inactivas=true muestra las 6 marcando disponible_empresa=False en las apagadas
        resp_todas = client_a.get("/api/academia/catalogo/?incluir_inactivas=true")
        assert resp_todas.status_code == 200
        assert len(resp_todas.json()["rutas"]) == 6
        disp_map = {r["codigo"]: r["disponible_empresa"] for r in resp_todas.json()["rutas"]}
        assert disp_map["CONTADOR_FISCAL_VE"] is False

        # Intentar iniciar lección de una ruta cuyo módulo asociado no está activo -> 400
        resp_inactiva = client_a.post(
            "/api/academia/progreso/completar-leccion/",
            {"codigo_ruta": "CONTADOR_FISCAL_VE", "codigo_leccion": "FISC_L1_DUAL_NC_CONTROL"},
            format="json",
        )
        assert resp_inactiva.status_code == 400

        # Si la empresa desactiva la micro-app 'academia', HasActiveModulePermission bloquea con 403
        empresa_a.modulos_activos = ["ventas"]
        empresa_a.save(update_fields=["modulos_activos"])
        resp_off = client_a.get("/api/academia/catalogo/")
        assert resp_off.status_code == 403

    def test_validaciones_modelos_y_anti_nul(self, client_a, empresa_a, user_a):
        cfg_bad = ConfiguracionAcademiaEmpresa(id_empresa=empresa_a, umbral_aprobacion_examen=50)
        with pytest.raises(DjangoValidationError):
            cfg_bad.full_clean()

        prog_bad = ProgresoRutaAcademia(
            id_empresa=empresa_a,
            usuario=user_a,
            codigo_ruta="RUTA_FALSA",
            porcentaje_avance=10,
        )
        with pytest.raises(DjangoValidationError):
            prog_bad.full_clean()

        prog_bad_pct = ProgresoRutaAcademia(
            id_empresa=empresa_a,
            usuario=user_a,
            codigo_ruta="ESENCIAL_OMNI",
            porcentaje_avance=120,
        )
        with pytest.raises(DjangoValidationError):
            prog_bad_pct.full_clean()

        prog_bad_exam = ProgresoRutaAcademia(
            id_empresa=empresa_a,
            usuario=user_a,
            codigo_ruta="ESENCIAL_OMNI",
            puntaje_mejor_examen=150,
        )
        with pytest.raises(DjangoValidationError):
            prog_bad_exam.full_clean()

        mis_bad = MisionPracticaUsuario(
            id_empresa=empresa_a,
            usuario=user_a,
            codigo_ruta="RUTA_FALSA",
            codigo_mision="M1",
            iniciada_en=timezone.now(),
        )
        with pytest.raises(DjangoValidationError):
            mis_bad.full_clean()

        ses_bad = SesionExamenAcademia(
            id_empresa=empresa_a,
            usuario=user_a,
            codigo_ruta="RUTA_FALSA",
            iniciada_en=timezone.now(),
            expira_en=timezone.now() + timedelta(minutes=10),
        )
        with pytest.raises(DjangoValidationError):
            ses_bad.full_clean()

        assert "AcademiaConfig" in str(ConfiguracionAcademiaEmpresa(id_empresa=empresa_a))
        assert "Progreso(" in str(ProgresoRutaAcademia(id_empresa=empresa_a, usuario=user_a, codigo_ruta="CAJERO_POS"))
        assert "Mision(" in str(
            MisionPracticaUsuario(
                id_empresa=empresa_a,
                usuario=user_a,
                codigo_ruta="CAJERO_POS",
                codigo_mision="M1",
                iniciada_en=timezone.now(),
            )
        )
        assert "SesionExamen(" in str(
            SesionExamenAcademia(
                id_empresa=empresa_a,
                usuario=user_a,
                codigo_ruta="CAJERO_POS",
                iniciada_en=timezone.now(),
                expira_en=timezone.now() + timedelta(minutes=10),
            )
        )

        # Rechazo de bytes NUL en query params y payload JSON, y rechazo de lista en POST
        assert client_a.get("/api/academia/catalogo/?q=abc\x00def").status_code == 400
        assert (
            client_a.post(
                "/api/academia/progreso/completar-leccion/",
                {"codigo_ruta": "ESENCIAL_OMNI", "codigo_leccion": "ESEN\x00BAD"},
                format="json",
            ).status_code
            == 400
        )
        assert (
            client_a.post(
                "/api/academia/progreso/completar-leccion/",
                ["no_es_dict"],
                format="json",
            ).status_code
            == 400
        )
        with pytest.raises(Exception):
            rechazar_bytes_nul({"a": {"b": {"c": {"d": {"e": {"f": {"g": {"h": {"i": {"j": "x"}}}}}}}}}})


# ── 2. Lecciones, 4 Simuladores Sandbox y 6 Misiones Reales ORM ──────────────


class TestLeccionesSimuladoresYMisionesReales:
    def test_lecciones_y_validacion_servidor_4_simuladores_sandbox(self, client_a):
        # Completar lección válida e idempotente
        r_lec = client_a.post(
            "/api/academia/progreso/completar-leccion/",
            {"codigo_ruta": "ESENCIAL_OMNI", "codigo_leccion": "ESEN_L1_NAVEGACION"},
            format="json",
        )
        assert r_lec.status_code == 200, r_lec.json()
        assert r_lec.json()["puntos_xp"] == 25
        assert r_lec.json()["porcentaje_avance"] > 0

        # Lección inexistente en esa ruta -> 400
        r_lec_bad = client_a.post(
            "/api/academia/progreso/completar-leccion/",
            {"codigo_ruta": "ESENCIAL_OMNI", "codigo_leccion": "LECCION_FANTASMA"},
            format="json",
        )
        assert r_lec_bad.status_code == 400

        # Simulador 1: búsqueda y atajos
        r_sim1 = client_a.post(
            "/api/academia/progreso/completar-simulador/",
            {
                "codigo_ruta": "ESENCIAL_OMNI",
                "codigo_simulador": "SIM_ESEN_ATAJOS",
                "puntaje_obtenido": 100,
                "datos_ejercicio": {"documento_aislado": "FAC-000412"},
            },
            format="json",
        )
        assert r_sim1.status_code == 200, r_sim1.json()
        assert r_sim1.json()["progreso"]["puntos_xp"] == 85

        # Puntaje insuficiente en simulador -> 400
        r_sim_bajo = client_a.post(
            "/api/academia/progreso/completar-simulador/",
            {
                "codigo_ruta": "ESENCIAL_OMNI",
                "codigo_simulador": "SIM_ESEN_ATAJOS",
                "puntaje_obtenido": 40,
            },
            format="json",
        )
        assert r_sim_bajo.status_code == 400

        # Simulador 2: POS + IGTF 3 % (rechaza cálculo errado, aprueba exacto)
        r_igtf_bad = client_a.post(
            "/api/academia/progreso/completar-simulador/",
            {
                "codigo_ruta": "CAJERO_POS",
                "codigo_simulador": "SIM_POS_COBRO_MIXTO",
                "puntaje_obtenido": 100,
                "datos_ejercicio": {"pago_divisa_usd": "60.00", "igtf_calculado_usd": "3.00"},
            },
            format="json",
        )
        assert r_igtf_bad.status_code == 400

        r_igtf_ok = client_a.post(
            "/api/academia/progreso/completar-simulador/",
            {
                "codigo_ruta": "CAJERO_POS",
                "codigo_simulador": "SIM_POS_COBRO_MIXTO",
                "puntaje_obtenido": 100,
                "datos_ejercicio": {"pago_divisa_usd": "60.00", "igtf_calculado_usd": "1.80"},
            },
            format="json",
        )
        assert r_igtf_ok.status_code == 200

        # Simulador 3: Laboratorio Fiscal SENIAT (rechaza RIF Módulo 11 inválido, aprueba válido)
        r_rif_bad = client_a.post(
            "/api/academia/progreso/completar-simulador/",
            {
                "codigo_ruta": "CONTADOR_FISCAL_VE",
                "codigo_simulador": "SIM_FISC_LABORATORIO_SENIAT",
                "puntaje_obtenido": 100,
                "datos_ejercicio": {"rif_validado": "J-30543012-9"},
            },
            format="json",
        )
        assert r_rif_bad.status_code == 400

        r_rif_ok = client_a.post(
            "/api/academia/progreso/completar-simulador/",
            {
                "codigo_ruta": "CONTADOR_FISCAL_VE",
                "codigo_simulador": "SIM_FISC_LABORATORIO_SENIAT",
                "puntaje_obtenido": 100,
                "datos_ejercicio": {"rif_validado": "J-30543012-8"},
            },
            format="json",
        )
        assert r_rif_ok.status_code == 200

        # Simulador 4: Galpón Cajas + Unidades (rechaza conversión errada, aprueba 53 = 4 cj + 5 und)
        r_emp_bad = client_a.post(
            "/api/academia/progreso/completar-simulador/",
            {
                "codigo_ruta": "ALMACEN_DESPACHO",
                "codigo_simulador": "SIM_ALM_GALPON_FLUJO",
                "puntaje_obtenido": 100,
                "datos_ejercicio": {
                    "cantidad_total": 53,
                    "unidades_por_caja": 12,
                    "cajas": 5,
                    "unidades_sueltas": 0,
                },
            },
            format="json",
        )
        assert r_emp_bad.status_code == 400

        r_emp_ok = client_a.post(
            "/api/academia/progreso/completar-simulador/",
            {
                "codigo_ruta": "ALMACEN_DESPACHO",
                "codigo_simulador": "SIM_ALM_GALPON_FLUJO",
                "puntaje_obtenido": 100,
                "datos_ejercicio": {
                    "cantidad_total": 53,
                    "unidades_por_caja": 12,
                    "cajas": 4,
                    "unidades_sueltas": 5,
                },
            },
            format="json",
        )
        assert r_emp_ok.status_code == 200

    def test_misiones_reales_orm_verificadas_en_las_6_rutas(self, client_a, empresa_a, user_a):
        # Verificar sin iniciar primero -> 400
        assert (
            client_a.post(
                "/api/academia/misiones/verificar/",
                {"codigo_mision": "MISION_ESEN_TAREA_O_CONTACTO"},
                format="json",
            ).status_code
            == 400
        )

        # 1) ESENCIAL_OMNI -> Tarea operativa
        assert (
            client_a.post(
                "/api/academia/misiones/iniciar/",
                {"codigo_mision": "MISION_ESEN_TAREA_O_CONTACTO"},
                format="json",
            ).status_code
            == 200
        )
        r_pre = client_a.post(
            "/api/academia/misiones/verificar/",
            {"codigo_mision": "MISION_ESEN_TAREA_O_CONTACTO"},
            format="json",
        )
        assert r_pre.status_code == 200
        assert r_pre.json()["cumplida"] is False

        Tarea.objects.create(id_empresa=empresa_a, titulo="Tarea Día 1 Academia", creado_por=user_a)
        r_ok1 = client_a.post(
            "/api/academia/misiones/verificar/",
            {"codigo_mision": "MISION_ESEN_TAREA_O_CONTACTO"},
            format="json",
        )
        assert r_ok1.status_code == 200
        assert r_ok1.json()["cumplida"] is True
        assert r_ok1.json()["progreso"]["puntos_xp"] == 80

        # Segunda verificación idempotente
        r_idem = client_a.post(
            "/api/academia/misiones/verificar/",
            {"codigo_mision": "MISION_ESEN_TAREA_O_CONTACTO"},
            format="json",
        )
        assert r_idem.status_code == 200
        assert r_idem.json()["cumplida"] is True

        # 2) CAJERO_POS -> verificación negativa previa + Apertura de sesión de Caja Física
        suc = Sucursal.objects.create(id_empresa=empresa_a, nombre="Sucursal POS", codigo_sucursal="SP01")
        caja = CajaFisica.objects.create(empresa=empresa_a, sucursal=suc, nombre="Caja 1 POS", activa=True)
        client_a.post(
            "/api/academia/misiones/iniciar/", {"codigo_mision": "MISION_POS_SESION_O_PEDIDO"}, format="json"
        )
        assert (
            client_a.post(
                "/api/academia/misiones/verificar/",
                {"codigo_mision": "MISION_POS_SESION_O_PEDIDO"},
                format="json",
            ).json()["cumplida"]
            is False
        )
        SesionCajaFisica.abrir_sesion(caja_fisica=caja, usuario=user_a)
        r_ok2 = client_a.post(
            "/api/academia/misiones/verificar/",
            {"codigo_mision": "MISION_POS_SESION_O_PEDIDO"},
            format="json",
        )
        assert r_ok2.json()["cumplida"] is True

        # 3) VENDEDOR_CRM -> verificación negativa previa + RIF inválido + Cliente con RIF Módulo 11 válido
        client_a.post(
            "/api/academia/misiones/iniciar/",
            {"codigo_mision": "MISION_CRM_CLIENTE_O_COTIZACION"},
            format="json",
        )
        assert (
            client_a.post(
                "/api/academia/misiones/verificar/",
                {"codigo_mision": "MISION_CRM_CLIENTE_O_COTIZACION"},
                format="json",
            ).json()["cumplida"]
            is False
        )
        Cliente.objects.create(id_empresa=empresa_a, razon_social="Cliente RIF Malo", rif="INVALIDO")
        assert (
            client_a.post(
                "/api/academia/misiones/verificar/",
                {"codigo_mision": "MISION_CRM_CLIENTE_O_COTIZACION"},
                format="json",
            ).json()["cumplida"]
            is False
        )
        Cliente.objects.create(id_empresa=empresa_a, razon_social="Cliente RIF Válido C.A.", rif="J-30543012-8")
        r_ok3 = client_a.post(
            "/api/academia/misiones/verificar/",
            {"codigo_mision": "MISION_CRM_CLIENTE_O_COTIZACION"},
            format="json",
        )
        assert r_ok3.json()["cumplida"] is True

        # 4) ALMACEN_DESPACHO -> verificación negativa previa + Producto con unidades_por_caja
        client_a.post(
            "/api/academia/misiones/iniciar/",
            {"codigo_mision": "MISION_ALM_PRODUCTO_EMPAQUE"},
            format="json",
        )
        assert (
            client_a.post(
                "/api/academia/misiones/verificar/",
                {"codigo_mision": "MISION_ALM_PRODUCTO_EMPAQUE"},
                format="json",
            ).json()["cumplida"]
            is False
        )
        prod = ProductoFactory(id_empresa=empresa_a, nombre_producto="Aceite 20W50 Caja 12")
        Producto.objects.filter(pk=prod.pk).update(unidades_por_caja=12, fecha_actualizacion=timezone.now())
        r_ok4 = client_a.post(
            "/api/academia/misiones/verificar/",
            {"codigo_mision": "MISION_ALM_PRODUCTO_EMPAQUE"},
            format="json",
        )
        assert r_ok4.json()["cumplida"] is True

        # 5) COBRANZA_TESORERIA -> verificación negativa previa + Gestión de cobranza
        client_a.post("/api/academia/misiones/iniciar/", {"codigo_mision": "MISION_CXC_GESTION"}, format="json")
        assert (
            client_a.post(
                "/api/academia/misiones/verificar/",
                {"codigo_mision": "MISION_CXC_GESTION"},
                format="json",
            ).json()["cumplida"]
            is False
        )
        GestionCobranza.objects.create(
            empresa=empresa_a,
            cliente_id="cli-1",
            cliente_nombre="Cliente Cobranza",
            canal="llamada",
            resultado="promesa_pago",
            fecha_gestion=date.today(),
            gestionado_por=user_a,
        )
        r_ok5 = client_a.post(
            "/api/academia/misiones/verificar/",
            {"codigo_mision": "MISION_CXC_GESTION"},
            format="json",
        )
        assert r_ok5.json()["cumplida"] is True

        # 6) CONTADOR_FISCAL_VE -> verificación negativa previa + Reporte Dinámico IA
        client_a.post(
            "/api/academia/misiones/iniciar/",
            {"codigo_mision": "MISION_FISC_REPORTE_DINAMICO"},
            format="json",
        )
        assert (
            client_a.post(
                "/api/academia/misiones/verificar/",
                {"codigo_mision": "MISION_FISC_REPORTE_DINAMICO"},
                format="json",
            ).json()["cumplida"]
            is False
        )
        ReporteDinamico.objects.create(
            id_empresa=empresa_a,
            codigo="rep-fiscal-ola-e",
            nombre="Reporte IVA Quincenal",
            categoria="FISCAL",
            modelo_base="ventas.FacturaFiscal",
            definicion_json={"columnas": [{"campo": "numero_factura", "etiqueta": "Factura"}]},
        )
        r_ok6 = client_a.post(
            "/api/academia/misiones/verificar/",
            {"codigo_mision": "MISION_FISC_REPORTE_DINAMICO"},
            format="json",
        )
        assert r_ok6.json()["cumplida"] is True

        # Listado propio de misiones y progresos
        assert len(client_a.get("/api/academia/misiones/").json()["results"]) == 6
        assert len(client_a.get("/api/academia/progreso/").json()["results"]) == 6


# ── 3. Examen Final Anti-Trampa y Certificado Oficial PDF ReportLab ──────────


class TestExamenAntiTrampaYCertificadoPdf:
    def test_examen_no_filtra_respuestas_bloquea_otro_usuario_y_emite_certificado_pdf(
        self,
        client_a,
        client_b,
        empresa_a,
        user_a,
    ):
        # Certificado no disponible antes de aprobar -> 404
        assert client_a.get("/api/academia/certificados/CAJERO_POS/pdf/").status_code == 404
        assert client_a.get("/api/academia/certificados/RUTA_INEXISTENTE/pdf/").status_code == 400

        # Iniciar examen
        r_ini = client_a.post("/api/academia/examenes/iniciar/", {"codigo_ruta": "CAJERO_POS"}, format="json")
        assert r_ini.status_code == 201, r_ini.json()
        payload_ini = r_ini.json()
        sesion_id = payload_ini["id_sesion_examen"]
        assert payload_ini["total_preguntas"] == 8
        assert payload_ini["umbral_requerido"] == 85

        # INVARIANTE ANTI-TRAMPA: ninguna clave ni índice correcto viaja en la respuesta ni en el listado GET
        texto_ini = str(payload_ini)
        assert "clave_respuestas_servidor_json" not in texto_ini
        assert "indice_correcto" not in texto_ini
        for preg in payload_ini["preguntas"]:
            assert set(preg.keys()) == {"indice", "tema", "pregunta", "opciones"}
            assert len(preg["opciones"]) == 4

        r_list = client_a.get(f"/api/academia/examenes/{sesion_id}/")
        assert r_list.status_code == 200
        assert "clave_respuestas_servidor_json" not in r_list.json()
        assert "indice_correcto" not in str(r_list.json())

        # Otro usuario de la MISMA empresa no puede responder la sesión de user_a (403)
        _, cli_colega = _crear_cliente_autenticado(empresa_a, "colega_misma_emp")
        r_spoof = cli_colega.post(
            f"/api/academia/examenes/{sesion_id}/responder/",
            {"indice_pregunta": 0, "opcion_elegida": 0},
            format="json",
        )
        assert r_spoof.status_code == 403

        # Otro tenant recibe 404
        assert (
            client_b.post(
                f"/api/academia/examenes/{sesion_id}/responder/",
                {"indice_pregunta": 0, "opcion_elegida": 0},
                format="json",
            ).status_code
            == 404
        )

        # Intento fallido (todas las respuestas equivocadas) -> REPROBADO, sin certificado
        sesion_db = SesionExamenAcademia.objects.get(pk=sesion_id)
        respuestas_malas = {
            str(i): (int(sesion_db.clave_respuestas_servidor_json[str(i)]["indice_correcto"]) + 1) % 4
            for i in range(sesion_db.total_preguntas)
        }
        r_fail = client_a.post(
            f"/api/academia/examenes/{sesion_id}/responder/",
            {"respuestas": respuestas_malas},
            format="json",
        )
        assert r_fail.status_code == 200
        assert r_fail.json()["estado"] == "REPROBADO"
        assert r_fail.json()["aprobado"] is False
        assert r_fail.json()["certificado_emitido"] is False

        # Reutilizar una sesión ya finalizada -> 400
        assert (
            client_a.post(
                f"/api/academia/examenes/{sesion_id}/responder/",
                {"respuestas": respuestas_malas},
                format="json",
            ).status_code
            == 400
        )

        # Sesión expirada -> marca EXPIRADO y devuelve 400
        r_exp_ini = client_a.post("/api/academia/examenes/iniciar/", {"codigo_ruta": "CAJERO_POS"}, format="json")
        id_exp = r_exp_ini.json()["id_sesion_examen"]
        SesionExamenAcademia.objects.filter(pk=id_exp).update(expira_en=timezone.now() - timedelta(minutes=1))
        r_exp = client_a.post(
            f"/api/academia/examenes/{id_exp}/responder/",
            {"indice_pregunta": 0, "opcion_elegida": 0},
            format="json",
        )
        assert r_exp.status_code == 400
        assert SesionExamenAcademia.objects.get(pk=id_exp).estado == "EXPIRADO"

        # Nuevo intento paso a paso con 100 % de aciertos -> APROBADO + Certificado PDF
        r_ok_ini = client_a.post("/api/academia/examenes/iniciar/", {"codigo_ruta": "CAJERO_POS"}, format="json")
        id_ok = r_ok_ini.json()["id_sesion_examen"]
        sesion_ok = SesionExamenAcademia.objects.get(pk=id_ok)

        # Responder fuera de orden en modo paso a paso -> 400
        assert (
            client_a.post(
                f"/api/academia/examenes/{id_ok}/responder/",
                {"indice_pregunta": 2, "opcion_elegida": 0},
                format="json",
            ).status_code
            == 400
        )

        # Responder pregunta 0 paso a paso -> sigue EN_CURSO y NO revela respuestas correctas
        opt_0 = int(sesion_ok.clave_respuestas_servidor_json["0"]["indice_correcto"])
        r_step0 = client_a.post(
            f"/api/academia/examenes/{id_ok}/responder/",
            {"indice_pregunta": 0, "opcion_elegida": opt_0},
            format="json",
        )
        assert r_step0.status_code == 200
        assert r_step0.json()["estado"] == "EN_CURSO"
        assert "indice_correcto" not in str(r_step0.json())
        assert "retroalimentacion" not in r_step0.json()

        # Completar el resto mediante endpoint /finalizar/ con el mapa completo correcto
        respuestas_perfectas = {
            str(i): int(sesion_ok.clave_respuestas_servidor_json[str(i)]["indice_correcto"])
            for i in range(sesion_ok.total_preguntas)
        }
        r_aprob = client_a.post(
            f"/api/academia/examenes/{id_ok}/finalizar/",
            {"respuestas": respuestas_perfectas},
            format="json",
        )
        assert r_aprob.status_code == 200, r_aprob.json()
        res_data = r_aprob.json()
        assert res_data["estado"] == "APROBADO"
        assert res_data["aprobado"] is True
        assert res_data["puntaje_porcentaje"] == 100
        assert res_data["certificado_emitido"] is True
        assert res_data["codigo_certificado"].startswith("ACAD-")
        assert res_data["progreso"]["porcentaje_avance"] == 100

        # Descargar Certificado PDF ReportLab oficial
        r_pdf = client_a.get("/api/academia/certificados/CAJERO_POS/pdf/")
        assert r_pdf.status_code == 200
        assert r_pdf["Content-Type"] == "application/pdf"
        assert 'attachment; filename="certificado_cajero_pos_' in r_pdf["Content-Disposition"]
        assert r_pdf.content.startswith(b"%PDF-")
        assert len(r_pdf.content) > 1500

        # El colega de la misma empresa NO puede descargar el certificado de user_a
        assert cli_colega.get("/api/academia/certificados/CAJERO_POS/pdf/").status_code == 404

        # Helpers de sanitización PDF
        assert _safe_filename('..\\..\\hack\r\n"bad') == "hack_bad.pdf"
        assert _safe_filename("") == "certificado_academia_omni_360.pdf"
        assert "verificada" in _formatear_fecha_es(None)
        prog_obj = ProgresoRutaAcademia.objects.get(id_empresa=empresa_a, usuario=user_a, codigo_ruta="CAJERO_POS")
        assert generar_pdf_certificado_academia(prog_obj).startswith(b"%PDF-")


# ── 4. Tablero Gerencial RBAC, Políticas y Gate Opcional POS ─────────────────


class TestTableroGerencialYGateCertificacionPos:
    def test_rbac_tablero_gerencial_y_configuracion_empresa(self, empresa_a, user_a, client_a):
        _, cli_estandar = _crear_cliente_autenticado(empresa_a, "cajero_sin_admin")

        # Usuario estándar sin rol admin/supervisor -> 403 en tablero y en escritura de políticas
        assert cli_estandar.get("/api/academia/equipo/tablero/").status_code == 403
        assert (
            cli_estandar.post(
                "/api/academia/configuracion/",
                {"umbral_aprobacion_examen": 90, "exigir_certificacion_pos": True},
                format="json",
            ).status_code
            == 403
        )

        # Administrador de empresa -> puede configurar políticas y ver tablero
        _asignar_admin(user_a, empresa_a)
        r_cfg = client_a.post(
            "/api/academia/configuracion/",
            {
                "umbral_aprobacion_examen": 90,
                "exigir_certificacion_pos": True,
                "habilitar_misiones_reales": False,
            },
            format="json",
        )
        assert r_cfg.status_code == 201, r_cfg.json()
        cfg_id = r_cfg.json()["id_configuracion"]

        # Con habilitar_misiones_reales=False se rechaza iniciar misión
        assert (
            cli_estandar.post(
                "/api/academia/misiones/iniciar/",
                {"codigo_mision": "MISION_ESEN_TAREA_O_CONTACTO"},
                format="json",
            ).status_code
            == 400
        )

        # Usuario estándar tampoco puede hacer PATCH, DELETE, desactivar ni activar sobre la configuración existente
        assert (
            cli_estandar.patch(
                f"/api/academia/configuracion/{cfg_id}/",
                {"umbral_aprobacion_examen": 75},
                format="json",
            ).status_code
            == 403
        )
        assert cli_estandar.delete(f"/api/academia/configuracion/{cfg_id}/").status_code == 403
        assert (
            cli_estandar.post(f"/api/academia/configuracion/{cfg_id}/desactivar/", {}, format="json").status_code
            == 403
        )
        assert (
            cli_estandar.post(f"/api/academia/configuracion/{cfg_id}/activar/", {}, format="json").status_code == 403
        )
        assert (
            client_a.post(
                "/api/academia/configuracion/01900000-0000-7000-8000-000000000999/desactivar/",
                {},
                format="json",
            ).status_code
            == 404
        )
        assert (
            client_a.post(
                "/api/academia/configuracion/01900000-0000-7000-8000-000000000999/activar/",
                {},
                format="json",
            ).status_code
            == 404
        )

        # Admin sí puede desactivar, filtrar activos/inactivos vía ActiveFilterMixin y reactivar
        r_desact = client_a.post(f"/api/academia/configuracion/{cfg_id}/desactivar/", {}, format="json")
        assert r_desact.status_code == 200, r_desact.json()
        assert r_desact.json()["activo"] is False
        r_list_act = client_a.get("/api/academia/configuracion/")
        assert r_list_act.status_code == 200
        ids_activos = [
            it["id_configuracion"]
            for it in (r_list_act.json().get("results") if isinstance(r_list_act.json(), dict) else r_list_act.json())
        ]
        assert cfg_id not in ids_activos
        r_list_inact = client_a.get("/api/academia/configuracion/?incluir_inactivos=true")
        assert r_list_inact.status_code == 200
        ids_todos = [
            it["id_configuracion"]
            for it in (
                r_list_inact.json().get("results") if isinstance(r_list_inact.json(), dict) else r_list_inact.json()
            )
        ]
        assert cfg_id in ids_todos

        # Incluso estando inactiva, cli_estandar sigue bloqueado con 403 en /activar/
        assert (
            cli_estandar.post(f"/api/academia/configuracion/{cfg_id}/activar/", {}, format="json").status_code == 403
        )
        r_act = client_a.post(f"/api/academia/configuracion/{cfg_id}/activar/", {}, format="json")
        assert r_act.status_code == 200, r_act.json()
        assert r_act.json()["activo"] is True

        # Reactivar misiones por PATCH como admin
        r_patch = client_a.patch(
            f"/api/academia/configuracion/{cfg_id}/",
            {"habilitar_misiones_reales": True, "umbral_aprobacion_examen": 80},
            format="json",
        )
        assert r_patch.status_code == 200
        assert r_patch.json()["umbral_aprobacion_examen"] == 80

        # Permiso explícito academia.supervisar habilita acceso al tablero sin ser Administrador
        usr_sup, cli_sup = _crear_cliente_autenticado(empresa_a, "supervisor_formacion")
        rol_custom = Roles.objects.create(id_empresa=empresa_a, nombre_rol="Coordinador Capacitación", activo=True)
        perm_sup = Permisos.objects.create(
            codigo_permiso="academia.supervisar",
            nombre_permiso="Supervisar Academia Omni 360",
            modulo="academia",
            activo=True,
        )
        RolPermisos.objects.create(id_rol=rol_custom, id_permiso=perm_sup)
        UsuarioRoles.objects.create(id_usuario=usr_sup, id_rol=rol_custom)

        r_tab = cli_sup.get(
            "/api/academia/equipo/tablero/",
            HTTP_X_EMPRESA_ID=str(empresa_a.pk),
        )
        assert r_tab.status_code == 200, r_tab.json()
        tab = r_tab.json()
        assert tab["kpis"]["usuarios_empresa"] >= 3
        assert tab["kpis"]["rutas_habilitadas"] == 6
        assert len(tab["leaderboard"]) >= 3
        assert len(tab["matriz_certificacion"]) >= 3

        assert client_a.delete(f"/api/academia/configuracion/{cfg_id}/").status_code in (200, 204)

    def test_gate_opcional_exigir_certificacion_pos_en_apertura_sesion_caja(self, empresa_a):
        usr_cajero, cli_cajero = _crear_cliente_autenticado(empresa_a, "cajero_mostrador_pos")
        suc = Sucursal.objects.create(id_empresa=empresa_a, nombre="Tienda Centro", codigo_sucursal="TC01")
        caja = CajaFisica.objects.create(empresa=empresa_a, sucursal=suc, nombre="Caja Mostrador 1", activa=True)

        # 1) Por defecto (sin ConfiguracionAcademiaEmpresa o exigir_certificacion_pos=False) -> 0 impacto, abre normal
        verificar_certificacion_pos_requerida(None, None)
        r_open_default = cli_cajero.post(f"/api/finanzas/cajas-fisicas/{caja.pk}/abrir-sesion/", {}, format="json")
        assert r_open_default.status_code == 200, r_open_default.json()

        # 2) Activamos exigir_certificacion_pos=True -> bloquea apertura en los 3 puntos de entrada con HTTP 400 claro
        ConfiguracionAcademiaEmpresa.objects.create(
            id_empresa=empresa_a,
            umbral_aprobacion_examen=85,
            exigir_certificacion_pos=True,
            activo=True,
        )

        r_blocked_1 = cli_cajero.post(f"/api/finanzas/cajas-fisicas/{caja.pk}/abrir-sesion/", {}, format="json")
        assert r_blocked_1.status_code == 400
        assert "CAJERO_POS" in str(r_blocked_1.json())

        r_blocked_2 = cli_cajero.post(
            "/api/finanzas/sesiones-caja/",
            {"caja_fisica_principal": str(caja.pk)},
            format="json",
        )
        assert r_blocked_2.status_code == 400
        assert "CAJERO_POS" in str(r_blocked_2.json())

        disp = Dispositivo.objects.create(
            fingerprint="disp-pos-ola-e-001",
            nombre_dispositivo="POS Terminal 1",
            user_agent="Mozilla/5.0 Chrome Windows",
            ip_address="127.0.0.1",
            empresa=empresa_a,
            sucursal=suc,
            caja_fisica=caja,
            creado_por=usr_cajero,
        )
        r_blocked_3 = cli_cajero.post(
            "/api/core/dispositivos/accion/",
            {"id_dispositivo": str(disp.id_dispositivo), "accion": "abrir_sesion"},
            format="json",
        )
        assert r_blocked_3.status_code == 400
        assert "CAJERO_POS" in str(r_blocked_3.json())

        # 3) El cajero aprueba su examen oficial CAJERO_POS -> queda certificado y abre sesión de caja sin bloqueo
        r_exam = cli_cajero.post("/api/academia/examenes/iniciar/", {"codigo_ruta": "CAJERO_POS"}, format="json")
        sid = r_exam.json()["id_sesion_examen"]
        ses = SesionExamenAcademia.objects.get(pk=sid)
        resp_ok = {
            str(i): int(ses.clave_respuestas_servidor_json[str(i)]["indice_correcto"])
            for i in range(ses.total_preguntas)
        }
        r_fin = cli_cajero.post(f"/api/academia/examenes/{sid}/responder/", {"respuestas": resp_ok}, format="json")
        assert r_fin.status_code == 200
        assert r_fin.json()["certificado_emitido"] is True

        r_open_cert = cli_cajero.post(
            f"/api/finanzas/cajas-fisicas/{caja.pk}/abrir-sesion/",
            {"saldo_inicial": Decimal("25.00")},
            format="json",
        )
        assert r_open_cert.status_code == 200, r_open_cert.json()


# ── 5. Tools MCP y Aislamiento PostgreSQL RLS Real bajo Rol No-Privilegiado ──


class TestMcpYRlsAcademiaOmni360:
    @override_settings(RLS_ENABLED=True)
    def test_mcp_tools_y_aislamiento_rls_estricto_entre_tenants(
        self,
        empresa_a,
        empresa_b,
        user_a,
        user_b,
        rls_test_role,
    ):
        with rls.rls_bypass():
            tok_a = str(
                CapabilityToken.objects.create(
                    empresa=empresa_a,
                    nombre="MCP Academia A",
                    scopes=["academia:read"],
                ).token
            )
            ConfiguracionAcademiaEmpresa.objects.create(
                id_empresa=empresa_a,
                umbral_aprobacion_examen=85,
                exigir_certificacion_pos=True,
            )
            ConfiguracionAcademiaEmpresa.objects.create(
                id_empresa=empresa_b,
                umbral_aprobacion_examen=90,
                exigir_certificacion_pos=False,
            )
            ProgresoRutaAcademia.objects.create(
                id_empresa=empresa_a,
                usuario=user_a,
                codigo_ruta="ESENCIAL_OMNI",
                porcentaje_avance=100,
                puntos_xp=310,
                certificado_emitido=True,
                codigo_certificado="ACAD-EMPA-ESENCI-USRA",
                puntaje_mejor_examen=100,
            )
            ProgresoRutaAcademia.objects.create(
                id_empresa=empresa_b,
                usuario=user_b,
                codigo_ruta="CAJERO_POS",
                porcentaje_avance=50,
                puntos_xp=120,
            )
            Contacto.objects.create(id_empresa=empresa_a, nombre="Contacto RLS A")

        if rls_test_role is not None:
            with connection.cursor() as cur:
                cur.execute(f'SET ROLE "{rls_test_role}"')

        try:
            # Fail-closed sin contexto de tenant -> 0 filas visibles en las 4 tablas
            rls.apply_system_default()
            assert ConfiguracionAcademiaEmpresa.objects.count() == 0
            assert ProgresoRutaAcademia.objects.count() == 0
            assert MisionPracticaUsuario.objects.count() == 0
            assert SesionExamenAcademia.objects.count() == 0

            # Bajo contexto de Empresa A solo se ven registros de Empresa A
            with rls.rls_tenant_context([empresa_a.pk]):
                assert ConfiguracionAcademiaEmpresa.objects.count() == 1
                assert ProgresoRutaAcademia.objects.count() == 1
                assert ProgresoRutaAcademia.objects.first().codigo_ruta == "ESENCIAL_OMNI"

            # Tools MCP operan desde fail-closed, respetan tenant y restauran ('off', '')
            rls.apply_system_default()
            res_prog = academia_mi_progreso(tok_a, str(empresa_a.pk), usuario_id=str(user_a.pk))
            assert res_prog["total_registros"] == 1
            assert res_prog["progresos"][0]["codigo_certificado"] == "ACAD-EMPA-ESENCI-USRA"
            assert rls._get_current_context() == ("off", "")

            res_bad_uid = academia_mi_progreso(tok_a, str(empresa_a.pk), usuario_id="no-es-uuid")
            assert "error" in res_bad_uid

            res_equipo = academia_resumen_equipo(tok_a, str(empresa_a.pk))
            assert res_equipo["empresa_id"] == str(empresa_a.pk)
            assert res_equipo["kpis"]["total_certificados_emitidos"] == 1
            assert rls._get_current_context() == ("off", "")

            # Cruce de tenant con token de A hacia empresa_b -> PermissionError
            with pytest.raises(PermissionError):
                academia_resumen_equipo(tok_a, str(empresa_b.pk))
            assert rls._get_current_context() == ("off", "")

            res_no_usr = academia_mi_progreso(
                tok_a,
                str(empresa_a.pk),
                usuario_id="01900000-0000-7000-8000-000000000999",
            )
            assert res_no_usr == {"error": "Usuario no encontrado."}
        finally:
            if rls_test_role is not None:
                with connection.cursor() as cur:
                    cur.execute("RESET ROLE")
            rls.apply_system_default()
        assert obtener_ruta_catalogo("ESENCIAL_OMNI") is not None

    def test_ramas_validacion_y_bordes_academia(self, client_a, empresa_a, empresa_b, user_a):
        from apps.academia.services import (
            AcademiaError,
            _validar_ruta_activa_para_empresa,
            tiene_permiso_gestion_academia,
        )

        # Bordes de rechazar_bytes_nul (listas, >100 items/claves)
        rechazar_bytes_nul(["uno", "dos"])
        with pytest.raises(Exception):
            rechazar_bytes_nul({f"k{i}": i for i in range(105)})
        with pytest.raises(Exception):
            rechazar_bytes_nul(list(range(105)))

        # Bordes de tiene_permiso_gestion_academia y ruta inexistente
        assert tiene_permiso_gestion_academia(None, empresa_a) is False
        usr_sup, cli_sup = _crear_cliente_autenticado(empresa_a, "sup_rol_directo")
        rol_sup = Roles.objects.create(id_empresa=empresa_a, nombre_rol="Supervisor Academia", activo=True)
        UsuarioRoles.objects.create(id_usuario=usr_sup, id_rol=rol_sup)
        assert tiene_permiso_gestion_academia(usr_sup, empresa_a) is True
        with pytest.raises(AcademiaError):
            _validar_ruta_activa_para_empresa(empresa_a, "NO_EXISTE")

        # Empresa fuera de alcance y usuario sin empresas
        assert client_a.get(f"/api/academia/catalogo/?id_empresa={empresa_b.pk}").status_code == 400
        usr_huerfano = UsuariosFactory(username="usr_sin_emp", password="ci-only-dummy-key-Pass2026!")
        cli_huerfano = APIClient()
        cli_huerfano.force_authenticate(user=usr_huerfano)
        assert cli_huerfano.get("/api/academia/catalogo/").status_code in (400, 403)

        # Tablero con query params verificados anti-NUL
        assert cli_sup.get("/api/academia/equipo/tablero/?vista=resumen").status_code == 200
        assert cli_sup.get("/api/academia/equipo/tablero/?vista=bad\x00").status_code == 400

        # Bordes de simuladores (código errado, montos no numéricos, unidades_por_caja <= 0)
        assert (
            client_a.post(
                "/api/academia/progreso/completar-simulador/",
                {"codigo_ruta": "ESENCIAL_OMNI", "codigo_simulador": "SIM_AJENO", "puntaje_obtenido": 100},
                format="json",
            ).status_code
            == 400
        )
        assert (
            client_a.post(
                "/api/academia/progreso/completar-simulador/",
                {
                    "codigo_ruta": "CAJERO_POS",
                    "codigo_simulador": "SIM_POS_COBRO_MIXTO",
                    "puntaje_obtenido": 100,
                    "datos_ejercicio": {"pago_divisa_usd": "abc", "igtf_calculado_usd": "xyz"},
                },
                format="json",
            ).status_code
            == 400
        )
        assert (
            client_a.post(
                "/api/academia/progreso/completar-simulador/",
                {
                    "codigo_ruta": "ALMACEN_DESPACHO",
                    "codigo_simulador": "SIM_ALM_GALPON_FLUJO",
                    "puntaje_obtenido": 100,
                    "datos_ejercicio": {
                        "cantidad_total": "bad",
                        "unidades_por_caja": 12,
                        "cajas": 1,
                        "unidades_sueltas": 0,
                    },
                },
                format="json",
            ).status_code
            == 400
        )
        assert (
            client_a.post(
                "/api/academia/progreso/completar-simulador/",
                {
                    "codigo_ruta": "ALMACEN_DESPACHO",
                    "codigo_simulador": "SIM_ALM_GALPON_FLUJO",
                    "puntaje_obtenido": 100,
                    "datos_ejercicio": {
                        "cantidad_total": 10,
                        "unidades_por_caja": 0,
                        "cajas": 0,
                        "unidades_sueltas": 0,
                    },
                },
                format="json",
            ).status_code
            == 400
        )

        # Reinicio de misión en progreso + misión desconocida + Contacto fallback
        assert (
            client_a.post(
                "/api/academia/misiones/iniciar/", {"codigo_mision": "MISION_NO_EXISTE"}, format="json"
            ).status_code
            == 400
        )
        assert (
            client_a.post(
                "/api/academia/misiones/iniciar/",
                {"codigo_mision": "MISION_ESEN_TAREA_O_CONTACTO"},
                format="json",
            ).status_code
            == 200
        )
        assert (
            client_a.post(
                "/api/academia/misiones/iniciar/",
                {"codigo_mision": "MISION_ESEN_TAREA_O_CONTACTO"},
                format="json",
            ).status_code
            == 200
        )
        Contacto.objects.create(id_empresa=empresa_a, nombre="Contacto Día 1")
        assert (
            client_a.post(
                "/api/academia/misiones/verificar/",
                {"codigo_mision": "MISION_ESEN_TAREA_O_CONTACTO"},
                format="json",
            ).json()["cumplida"]
            is True
        )

        # Bordes de examen (sin respuestas, mapa vacío, clave no numérica, índice fuera de rango, ruta inactiva)
        r_ex = client_a.post("/api/academia/examenes/iniciar/", {"codigo_ruta": "ESENCIAL_OMNI"}, format="json")
        sid = r_ex.json()["id_sesion_examen"]
        assert client_a.post(f"/api/academia/examenes/{sid}/responder/", {}, format="json").status_code == 400
        assert (
            client_a.post(f"/api/academia/examenes/{sid}/responder/", {"respuestas": {}}, format="json").status_code
            == 400
        )
        assert (
            client_a.post(
                f"/api/academia/examenes/{sid}/responder/",
                {"respuestas": {"abc": 1}},
                format="json",
            ).status_code
            == 400
        )
        assert (
            client_a.post(
                f"/api/academia/examenes/{sid}/responder/",
                {"respuestas": {"25": 1}},
                format="json",
            ).status_code
            == 400
        )
        assert (
            client_a.post(
                f"/api/academia/examenes/{sid}/responder/",
                {"indice_pregunta": 25, "opcion_elegida": 1},
                format="json",
            ).status_code
            == 400
        )
        assert (
            client_a.post(
                f"/api/academia/examenes/{sid}/responder/",
                {"indice_pregunta": 0, "opcion_elegida": 9},
                format="json",
            ).status_code
            == 400
        )

        empresa_a.modulos_activos = ["academia"]
        empresa_a.save(update_fields=["modulos_activos"])
        assert (
            client_a.post("/api/academia/examenes/iniciar/", {"codigo_ruta": "CAJERO_POS"}, format="json").status_code
            == 400
        )
        assert (
            client_a.post(
                "/api/academia/misiones/iniciar/",
                {"codigo_mision": "MISION_POS_SESION_O_PEDIDO"},
                format="json",
            ).status_code
            == 400
        )

    def test_regresion_rbac_mcp_interna_uuid_fuzzing_y_finalizar_examen(self, client_a, empresa_a, user_a):
        from apps.core.mcp_server import ejecutar_tool_mcp_interna

        _asignar_admin(user_a, empresa_a)
        usr_std, cli_std = _crear_cliente_autenticado(empresa_a, "operador_mcp_std")

        ProgresoRutaAcademia.objects.update_or_create(
            id_empresa=empresa_a,
            usuario=user_a,
            codigo_ruta="ESENCIAL_OMNI",
            defaults={"porcentaje_avance": 100, "puntos_xp": 320, "certificado_emitido": True},
        )
        ProgresoRutaAcademia.objects.update_or_create(
            id_empresa=empresa_a,
            usuario=usr_std,
            codigo_ruta="ESENCIAL_OMNI",
            defaults={"porcentaje_avance": 40, "puntos_xp": 95, "certificado_emitido": False},
        )

        # 1) [P1-1] RBAC intra-tenant en tools MCP vía ejecutar_tool_mcp_interna (actor_id="user:<uuid>")
        res_eq_std = ejecutar_tool_mcp_interna("academia_resumen_equipo", {}, empresa=empresa_a, user=usr_std)
        assert "error" in res_eq_std
        assert "Solo administradores o supervisores" in res_eq_std["error"]

        res_own_std = ejecutar_tool_mcp_interna("academia_mi_progreso", {}, empresa=empresa_a, user=usr_std)
        assert res_own_std["total_registros"] == 1
        assert res_own_std["progresos"][0]["usuario_id"] == str(usr_std.pk)

        res_cross_std = ejecutar_tool_mcp_interna(
            "academia_mi_progreso",
            {"usuario_id": str(user_a.pk)},
            empresa=empresa_a,
            user=usr_std,
        )
        assert "error" in res_cross_std
        assert "otros usuarios" in res_cross_std["error"]

        res_bad_uid_std = ejecutar_tool_mcp_interna(
            "academia_mi_progreso",
            {"usuario_id": "no-es-un-uuid"},
            empresa=empresa_a,
            user=usr_std,
        )
        assert res_bad_uid_std == {"error": "usuario_id inválido."}

        # Fail-closed cuando user=None -> actor_id="user:None" / "user:anon"
        res_anon_prog = ejecutar_tool_mcp_interna("academia_mi_progreso", {}, empresa=empresa_a, user=None)
        assert "error" in res_anon_prog
        res_anon_eq = ejecutar_tool_mcp_interna("academia_resumen_equipo", {}, empresa=empresa_a, user=None)
        assert "error" in res_anon_eq

        # Admin sí puede consultar tablero completo y progreso de colaboradores vía MCP interna
        res_eq_adm = ejecutar_tool_mcp_interna("academia_resumen_equipo", {}, empresa=empresa_a, user=user_a)
        assert res_eq_adm["empresa_id"] == str(empresa_a.pk)
        assert "kpis" in res_eq_adm

        res_col_adm = ejecutar_tool_mcp_interna(
            "academia_mi_progreso",
            {"usuario_id": str(usr_std.pk)},
            empresa=empresa_a,
            user=user_a,
        )
        assert res_col_adm["total_registros"] == 1
        assert res_col_adm["progresos"][0]["usuario_id"] == str(usr_std.pk)

        # 2) [P1-2] Fuzzing Schemathesis con UUID inválido de 36 guiones -> HTTP 400/404 (jamás 500)
        bad_id = "-" * 36
        for path in (
            f"/api/academia/configuracion/{bad_id}/",
            f"/api/academia/progreso/{bad_id}/",
            f"/api/academia/misiones/{bad_id}/",
            f"/api/academia/examenes/{bad_id}/",
        ):
            resp_get = cli_std.get(path)
            assert resp_get.status_code in (400, 404), (path, resp_get.status_code)

        for path_post in (
            f"/api/academia/configuracion/{bad_id}/activar/",
            f"/api/academia/configuracion/{bad_id}/desactivar/",
            f"/api/academia/examenes/{bad_id}/responder/",
            f"/api/academia/examenes/{bad_id}/finalizar/",
        ):
            resp_post = cli_std.post(path_post, {}, format="json")
            assert resp_post.status_code in (400, 404), (path_post, resp_post.status_code)

        # 3) [P2-1] POST /api/academia/examenes/{pk}/finalizar/ cierra y califica aunque no venga "finalizar": true
        r_ini_1 = cli_std.post("/api/academia/examenes/iniciar/", {"codigo_ruta": "ESENCIAL_OMNI"}, format="json")
        assert r_ini_1.status_code == 201
        sid_1 = r_ini_1.json()["id_sesion_examen"]
        r_step = cli_std.post(
            f"/api/academia/examenes/{sid_1}/responder/",
            {"indice_pregunta": 0, "opcion_elegida": 0},
            format="json",
        )
        assert r_step.status_code == 200
        assert r_step.json()["estado"] == "EN_CURSO"

        r_fin_1 = cli_std.post(
            f"/api/academia/examenes/{sid_1}/finalizar/",
            {"indice_pregunta": 1, "opcion_elegida": 0},
            format="json",
        )
        assert r_fin_1.status_code == 200, r_fin_1.json()
        assert r_fin_1.json()["finalizado"] is True
        assert r_fin_1.json()["estado"] in ("APROBADO", "REPROBADO")

        # Y también permite /finalizar/ con cuerpo vacío {} tras haber respondido preguntas previas
        r_ini_2 = cli_std.post("/api/academia/examenes/iniciar/", {"codigo_ruta": "ESENCIAL_OMNI"}, format="json")
        sid_2 = r_ini_2.json()["id_sesion_examen"]
        cli_std.post(
            f"/api/academia/examenes/{sid_2}/responder/",
            {"indice_pregunta": 0, "opcion_elegida": 1},
            format="json",
        )
        r_fin_2 = cli_std.post(f"/api/academia/examenes/{sid_2}/finalizar/", {}, format="json")
        assert r_fin_2.status_code == 200, r_fin_2.json()
        assert r_fin_2.json()["finalizado"] is True
        assert r_fin_2.json()["estado"] in ("APROBADO", "REPROBADO")
