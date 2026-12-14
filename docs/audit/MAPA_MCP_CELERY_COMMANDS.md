# Mapa MCP / Celery / Commands (A1 — generado por `manage.py mapa_superficie`)

## Herramientas MCP

| Tool | Módulo |
|---|---|
| `academia_mi_progreso` | apps.academia.mcp |
| `academia_resumen_equipo` | apps.academia.mcp |
| `agentes_calificar_lead_connect` | apps.agentes.mcp |
| `agentes_diagnostico_auto_mejora` | apps.agentes.mcp |
| `agentes_disparar_analisis` | apps.agentes.mcp |
| `agentes_ejecutar_operativo` | apps.agentes.mcp |
| `agentes_listar_ejecuciones` | apps.agentes.mcp |
| `agentes_listar_lecciones` | apps.agentes.mcp |
| `agentes_listar_operativos` | apps.agentes.mcp |
| `agentes_obtener_ejecucion` | apps.agentes.mcp |
| `agentes_proponer_seguimiento_connect` | apps.agentes.mcp |
| `agentes_resumen_consumo_llm` | apps.agentes.mcp |
| `aprobaciones_decidir` | apps.gestion_aprobaciones.mcp |
| `aprobaciones_pendientes` | apps.gestion_aprobaciones.mcp |
| `banca_listar_lotes_pago` | apps.banca_electronica.mcp |
| `banca_validar_referencia` | apps.banca_electronica.mcp |
| `bots_cambiar_habilitado` | apps.bots_ingest.mcp |
| `bots_estado_flota` | apps.bots_ingest.mcp |
| `compras_adjudicar_oferta` | apps.compras.mcp |
| `compras_crear_requisicion` | apps.compras.mcp |
| `connect_actualizar_perfil` | apps.connect.mcp |
| `connect_analiticas` | apps.connect.mcp |
| `connect_gestionar_tarjeta` | apps.connect.mcp |
| `connect_listar_tarjetas` | apps.connect.mcp |
| `connect_mi_perfil` | apps.connect.mcp |
| `contabilidad_balance_comprobacion` | apps.contabilidad.mcp |
| `contabilidad_balance_general` | apps.contabilidad.mcp |
| `contabilidad_estado_resultados` | apps.contabilidad.mcp |
| `contabilidad_libro_mayor_auxiliar` | apps.contabilidad.mcp |
| `contabilidad_listar_centros_costo` | apps.contabilidad.mcp |
| `core_estado_mfa_usuario` | apps.core.mcp_server |
| `crm_anonimizar_lead` | apps.crm.mcp |
| `crm_convertir_lead_cliente` | apps.crm.mcp |
| `crm_crear_lead` | apps.crm.mcp |
| `crm_listar_leads` | apps.crm.mcp |
| `crm_listar_pipelines` | apps.crm.mcp |
| `crm_mover_etapa_lead` | apps.crm.mcp |
| `crm_registrar_actividad` | apps.crm.mcp |
| `despacho_get_pendientes` | apps.despacho.mcp |
| `finanzas_calcular_equivalencias_trimonetarias` | apps.finanzas.mcp |
| `finanzas_conciliar_pago_multiple` | apps.finanzas.mcp |
| `finanzas_get_metodos_pago` | apps.finanzas.mcp |
| `finanzas_get_pagos` | apps.finanzas.mcp |
| `finanzas_get_saldo_caja` | apps.finanzas.mcp |
| `finanzas_get_saldos_favor_contacto` | apps.finanzas.mcp |
| `finanzas_listar_tipos_tasa` | apps.finanzas.mcp |
| `finanzas_pagos_terceros_pendientes` | apps.finanzas.mcp |
| `finanzas_revertir_asignacion_pago` | apps.finanzas.mcp |
| `fiscal_parafiscales_pendientes` | apps.fiscal.mcp |
| `flota_get_alertas` | apps.flota.mcp |
| `flota_get_tco_resumen` | apps.flota.mcp |
| `flota_get_unidades` | apps.flota.mcp |
| `flota_registrar_odometro` | apps.flota.mcp |
| `hub_listar_outbox` | apps.integration_hub.mcp |
| `hub_reintentar_outbox` | apps.integration_hub.mcp |
| `integration_hub_estado_sync` | apps.integration_hub.mcp |
| `integration_hub_listar_conectores` | apps.integration_hub.mcp |
| `integration_hub_push_cobranza` | apps.integration_hub.mcp |
| `integration_hub_sincronizar` | apps.integration_hub.mcp |
| `integration_hub_test_conector` | apps.integration_hub.mcp |
| `inventario_consultar_lotes` | apps.inventario.mcp |
| `inventario_evaluar_reabastecimiento` | apps.inventario.mcp |
| `inventario_get_alertas_stock` | apps.inventario.mcp |
| `inventario_get_productos` | apps.inventario.mcp |
| `inventario_get_stock_resumen` | apps.inventario.mcp |
| `localizacion_estado_empresa` | apps.localizacion.mcp |
| `manufactura_calcular_mrp` | apps.manufactura.mcp |
| `manufactura_get_costeo_orden` | apps.manufactura.mcp |
| `migracion_listar_formatos_1click` | apps.migracion_datos.mcp |
| `migracion_preview_1click` | apps.migracion_datos.mcp |
| `nomina_procesar_proceso` | apps.nomina.mcp |
| `nomina_resumen_proceso` | apps.nomina.mcp |
| `notificaciones_enviar_whatsapp_documento` | apps.notificaciones.mcp |
| `notificaciones_listar_chatter_documento` | apps.notificaciones.mcp |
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
| `personalizacion_crear_entidad_instancia` | apps.personalizacion.mcp |
| `personalizacion_ejecutar_reporte` | apps.personalizacion.mcp |
| `personalizacion_listar_entidades_instancias` | apps.personalizacion.mcp |
| `personalizacion_listar_reportes` | apps.personalizacion.mcp |
| `personalizacion_obtener_config_activa` | apps.personalizacion.mcp |
| `personalizacion_proponer_cambio` | apps.personalizacion.mcp |
| `sync_aplicar_actualizacion_optimista` | apps.sync.mcp |
| `tareas_cambiar_estado` | apps.tareas.mcp |
| `tareas_confirmar_minuta` | apps.tareas.mcp |
| `tareas_crear` | apps.tareas.mcp |
| `tareas_crear_minuta_borrador` | apps.tareas.mcp |
| `tareas_listar` | apps.tareas.mcp |
| `tareas_resumen_equipo` | apps.tareas.mcp |
| `tesoreria_generar_propuestas_conciliacion` | apps.tesoreria.mcp |
| `tesoreria_listar_extractos` | apps.tesoreria.mcp |
| `tesoreria_listar_propuestas_conciliacion` | apps.tesoreria.mcp |
| `tesoreria_saldos_extractos` | apps.tesoreria.mcp |
| `ventas_cotizar_precio_dinamico` | apps.ventas.mcp |
| `ventas_get_cotizacion` | apps.ventas.mcp |
| `ventas_get_facturas` | apps.ventas.mcp |
| `ventas_get_notas_venta` | apps.ventas.mcp |
| `ventas_listar_notas_debito_fiscales` | apps.ventas.mcp |

_Total tools MCP: 113_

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
| `personalizacion.despachar_suscripciones_reportes` | apps.personalizacion.tasks |
| `personalizacion.enviar_webhook_conector_dsl` | apps.personalizacion.tasks |
| `tareas.ejecutar_ciclo_empresa` | apps.tareas.tasks |
| `tareas.ejecutar_ciclo_todos` | apps.tareas.tasks |

_Total tareas Celery: 29_

## Management commands

| Comando | App |
|---|---|
| `cargar_catalogo_islr_seniat` | apps.fiscal |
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

_Total commands: 22_
