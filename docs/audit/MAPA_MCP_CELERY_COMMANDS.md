# Mapa MCP / Celery / Commands (A1 — generado por `manage.py mapa_superficie`)

## Herramientas MCP

| Tool | Módulo |
|---|---|
| `omni_buscar_cliente` | apps.core.mcp_server |
| `omni_buscar_contacto` | apps.core.mcp_server |
| `omni_crear_pedido` | apps.core.mcp_server |
| `omni_cxc_get_acuerdos_vigentes` | apps.core.mcp_server |
| `omni_cxc_get_aging_summary` | apps.core.mcp_server |
| `omni_cxc_get_cartera_vencida` | apps.core.mcp_server |
| `omni_cxc_get_tasa_cambio_hoy` | apps.core.mcp_server |
| `omni_get_clientes` | apps.core.mcp_server |
| `omni_get_correlativo_fiscal` | apps.core.mcp_server |
| `omni_get_cxc_aging` | apps.core.mcp_server |
| `omni_get_empresas` | apps.core.mcp_server |
| `omni_get_pedidos` | apps.core.mcp_server |
| `omni_get_saldo_cliente` | apps.core.mcp_server |
| `omni_get_stock_producto` | apps.core.mcp_server |
| `omni_get_ventas_resumen` | apps.core.mcp_server |
| `omni_ping` | apps.core.mcp_server |
| `omni_registrar_movimiento_inventario` | apps.core.mcp_server |

_Total tools MCP: 17_

## Tareas Celery

| Tarea | Módulo |
|---|---|
| `activaciones.sincronizar_google` | apps.activaciones.tasks |
| `agentes.ejecutar_analisis_agente` | apps.agentes.tasks |
| `agentes.generar_sugerencias_diarias` | apps.agentes.tasks |
| `auditoria.registrar_evento` | apps.auditoria.tasks |
| `bots_ingest.sincronizar_odoo` | apps.bots_ingest.tasks |
| `config.celery.debug_task` | config.celery |
| `connect.purgar_toques_antiguos` | apps.connect.tasks |
| `core.log_evento` | apps.core.tasks |
| `core.ping` | apps.core.tasks |
| `cxc_lubrikca.sync` | apps.cxc_lubrikca.tasks |
| `cxc_lubrikca.sync_todos` | apps.cxc_lubrikca.tasks |
| `flota.verificar_vencimientos_documentos_todos` | apps.flota.tasks |
| `gestion_aprobaciones.escalar_solicitudes_vencidas` | apps.gestion_aprobaciones.tasks |
| `gestion_documental.eliminar_archivo_s3` | apps.gestion_documental.tasks |
| `gestion_documental.limpiar_archivos_huerfanos` | apps.gestion_documental.tasks |
| `integration_hub.despachar_outbox` | apps.integration_hub.tasks |
| `integration_hub.ejecutar_job_sincronizacion` | apps.integration_hub.tasks |
| `integration_hub.export_automatico_todos` | apps.integration_hub.tasks |
| `integration_hub.exportar_instancia` | apps.integration_hub.tasks |
| `integration_hub.limpiar_logs_antiguos` | apps.integration_hub.tasks |
| `integration_hub.sync_automatico_todos` | apps.integration_hub.tasks |
| `integration_hub.sync_cartera_odoo` | apps.integration_hub.tasks |
| `integration_hub.sync_cartera_odoo_todos` | apps.integration_hub.tasks |
| `integration_hub.sync_tasas_ve` | apps.integration_hub.tasks |
| `notificaciones.enviar_notificacion_email` | apps.notificaciones.tasks |
| `tareas.ejecutar_ciclo_empresa` | apps.tareas.tasks |
| `tareas.ejecutar_ciclo_todos` | apps.tareas.tasks |

_Total tareas Celery: 27_

## Management commands

| Comando | App |
|---|---|
| `configurar_conector_odoo` | apps.integration_hub |
| `configurar_conector_sheets` | apps.integration_hub |
| `configurar_rol_rls` | apps.core |
| `consumir_eventos` | apps.eventos |
| `crear_usuario_bot` | apps.bots_ingest |
| `create_initial_data` | apps.core |
| `exportar_a_sheets` | apps.integration_hub |
| `importar_clientes` | apps.migracion_datos |
| `importar_inventario_inicial` | apps.migracion_datos |
| `importar_productos` | apps.migracion_datos |
| `importar_saldos_cxc` | apps.migracion_datos |
| `load_test_data` | apps.core |
| `mapa_superficie` | apps.core |
| `migrar_contactos` | apps.core |
| `run_mcp_server` | apps.core |
| `seed_catalogo_monedas` | apps.finanzas |
| `seed_empresa_inicial` | apps.core |
| `seed_planes_y_metodos_base` | apps.saas |
| `seed_proveedores_integracion` | apps.integration_hub |
| `sincronizar_cxc_lubrikca` | apps.cxc_lubrikca |
| `validar_conector_odoo` | apps.integration_hub |

_Total commands: 21_
