"""Catálogo pedagógico oficial de las 6 rutas de Academia Omni 360 (Plan 12 · Ola E).

Cada ruta declara:
- ``codigo``: identificador canónico (``ESENCIAL_OMNI``, ``CAJERO_POS``, etc.).
- ``modulo_asociado``: micro-app requerida/recomendada (``None`` = siempre disponible).
- ``roles_sugeridos``: palabras clave de rol para recomendación inteligente al usuario.
- ``lecciones``: guías paso a paso con puntos clave operativos y atajos de Omni ERP.
- ``simuladores``: ejercicios sandbox 100 % en memoria (validados también en servidor).
- ``misiones``: misiones prácticas Día 1 verificadas contra el ORM bajo PostgreSQL RLS.
- ``preguntas_examen``: banco de >= 8 preguntas por ruta donde ``opciones[0]`` es SIEMPRE
  la respuesta correcta en servidor; al iniciar sesión de examen se barajan preguntas y
  opciones con ``secrets.SystemRandom`` sin enviar jamás la respuesta correcta al cliente.
"""

from __future__ import annotations

from typing import Any

from apps.core.permissions import empresa_tiene_modulo_activo

XP_POR_LECCION = 25
XP_POR_SIMULADOR = 60
XP_POR_MISION = 80
XP_POR_CERTIFICACION = 150

TIPOS_SIMULADOR_VALIDOS: frozenset[str] = frozenset(
    {
        "SIM_BUSQUEDA_ATAJOS",
        "SIM_POS_IGTF_MIXTO",
        "SIM_FISCAL_SENIAT",
        "SIM_GALPON_FLUJO",
    }
)

CATALOGO_RUTAS_ACADEMIA: tuple[dict[str, Any], ...] = (
    # ── 1. ESENCIAL_OMNI ──────────────────────────────────────────────────────
    {
        "codigo": "ESENCIAL_OMNI",
        "titulo": "Dominio Esencial de Omni ERP",
        "subtitulo": "Navegación modular, multi-empresa/trimoneda, atajos, Chatter y modo Offline-First",
        "modulo_asociado": None,
        "icono": "school",
        "color_hex": "#1976D2",
        "duracion_estimada_min": 20,
        "roles_sugeridos": ("todos", "general", "operador", "analista", "gerente", "admin"),
        "lecciones": (
            {
                "codigo": "ESEN_L1_NAVEGACION",
                "titulo": "Lanzador de Micro-Apps, Multi-Empresa y Trimoneda",
                "resumen": "Cómo cambiar de empresa/sucursal activa, leer montos en USD/VES/USDT y navegar sin perder contexto.",
                "pasos": (
                    "Abre el lanzador «Aplicaciones» (/inicio) para visualizar únicamente las micro-apps activas de tu empresa.",
                    "Verifica en la barra superior la empresa activa y la tasa BCV vigente antes de emitir documentos.",
                    "Usa las migas de pan (breadcrumbs) superiores para regresar a listados conservando tus filtros activos.",
                ),
            },
            {
                "codigo": "ESEN_L2_BUSQUEDA_ATAJOS",
                "titulo": "Búsqueda Global, Filtros Combinados y Atajos Rápidos",
                "resumen": "Localiza módulos, clientes, facturas o SKUs en menos de 3 segundos desde el teclado.",
                "pasos": (
                    "Escribe en «Buscar módulo…» de la barra superior para saltar directamente a cualquier pantalla.",
                    "Combina filtros de estado, ámbito (FISCAL / GERENCIAL) y rango de fechas en las tablas operativas.",
                    "Aplica acciones rápidas con teclado: foco de búsqueda (/ o Ctrl+K), confirmar diálogos y limpiar filtros.",
                ),
            },
            {
                "codigo": "ESEN_L3_CHATTER_TAREAS",
                "titulo": "Colaboración en Chatter, Notas Internas y Tareas",
                "resumen": "Trazabilidad auditable por documento, menciones al equipo y seguimiento de compromisos.",
                "pasos": (
                    "Registra notas internas en el Chatter del documento para dejar evidencia sin salir del ERP.",
                    "Crea tareas operativas con responsable y fecha de vencimiento en la micro-app Tareas y Proyectos.",
                    "Revisa la campana de notificaciones para atender aprobaciones o alertas asignadas a tu rol.",
                ),
            },
            {
                "codigo": "ESEN_L4_OFFLINE_OUTBOX",
                "titulo": "Continuidad Operativa Offline-First y Cola domainOutbox",
                "resumen": "Cómo seguir operando ante caídas de internet o recargas F5 sin duplicar transacciones.",
                "pasos": (
                    "Cuando cae la conexión, Omni conserva tu sesión local hasta 24 h (incluso si recargas con F5).",
                    "Las operaciones compatibles se encolan en domainOutbox con clave de idempotencia (Idempotency-Key).",
                    "Al volver la red, la cola sincroniza automáticamente evitando cobros o pedidos duplicados.",
                ),
            },
        ),
        "simuladores": (
            {
                "codigo": "SIM_ESEN_ATAJOS",
                "tipo_simulador": "SIM_BUSQUEDA_ATAJOS",
                "titulo": "Simulador 1 — Entrenador de Búsqueda, Filtros y Atajos Rápidos Omni",
                "descripcion": "Resuelve retos interactivos de búsqueda rápida, filtrado multi-criterio y atajos en memoria sin tocar datos reales.",
                "puntaje_minimo": 75,
            },
        ),
        "misiones": (
            {
                "codigo": "MISION_ESEN_TAREA_O_CONTACTO",
                "titulo": "Misión Día 1 — Crea tu primera Tarea Operativa o Contacto en Omni",
                "instrucciones": "Pulsa «Iniciar misión», ve a Tareas (/tareas) o Clientes (/crm/clientes) y registra una tarea o contacto real. Luego vuelve y pulsa «Verificar cumplimiento».",
                "ruta_frontend": "/tareas",
            },
        ),
        "preguntas_examen": (
            {
                "tema": "navegacion",
                "pregunta": "¿Dónde visualizas de un vistazo todas las micro-apps habilitadas para tu empresa activa?",
                "opciones": [
                    "En el lanzador de Aplicaciones (/inicio) y el menú lateral adaptado a modulos_activos",
                    "Únicamente pidiendo acceso por consola SQL al administrador",
                    "En una hoja de cálculo externa fuera del navegador",
                    "Cerrando sesión y creando un usuario nuevo por cada módulo",
                ],
                "explicacion": "Omni ERP filtra dinámicamente el lanzador /inicio y el menú según Empresa.modulos_activos.",
            },
            {
                "tema": "offline",
                "pregunta": "Si se corta el internet en plena jornada y presionas F5 en el navegador, ¿qué ocurre con una sesión offline válida?",
                "opciones": [
                    "Omni ERP rehidrata la sesión offline local (hasta 24 h) y preserva las operaciones en domainOutbox",
                    "Se borran todos los datos locales y el navegador queda bloqueado",
                    "Las operaciones pendientes se envían duplicadas cinco veces sin control",
                    "El sistema cambia automáticamente la moneda base de la empresa",
                ],
                "explicacion": "La arquitectura Offline-First conserva sesión local 24 h y usa Idempotency-Key en domainOutbox.",
            },
            {
                "tema": "idempotencia",
                "pregunta": "¿Para qué utiliza Omni ERP el encabezado Idempotency-Key al sincronizar escrituras críticas?",
                "opciones": [
                    "Para garantizar que un reintento de red no duplique cobros, facturas ni movimientos de stock",
                    "Para encriptar el color del logotipo en los reportes PDF",
                    "Para desactivar las políticas PostgreSQL RLS de la empresa",
                    "Para ocultar las columnas de búsqueda en las tablas",
                ],
                "explicacion": "La clave de idempotencia asegura ejecución exactamente una vez ante reintentos de red.",
            },
            {
                "tema": "busqueda",
                "pregunta": "¿Cuál es la vía más rápida para saltar a «Conciliación Bancaria» desde cualquier pantalla?",
                "opciones": [
                    "Usar el buscador global de módulos en la barra superior y escribir «Conciliación»",
                    "Cerrar sesión y entrar por otro navegador",
                    "Revisar manualmente cada pestaña de Configuración Fiscal",
                    "Exportar el listado de usuarios a CSV",
                ],
                "explicacion": "El buscador global de la barra superior indexa todas las rutas activas del usuario.",
            },
            {
                "tema": "multiempresa",
                "pregunta": "Trabajas en un grupo empresarial con dos sucursales/empresas. Antes de registrar un gasto o pedido, ¿qué debes verificar?",
                "opciones": [
                    "Que la empresa activa seleccionada en la barra superior corresponda a la operación",
                    "Que todos los demás usuarios hayan cerrado sesión",
                    "Que el navegador esté en modo incógnito obligatorio",
                    "Que no existan productos con código SKU en el catálogo",
                ],
                "explicacion": "Todo registro TenantModel queda aislado por PostgreSQL RLS bajo la empresa activa.",
            },
            {
                "tema": "chatter",
                "pregunta": "¿Cuál es la ventaja de registrar una nota o comentario en el Chatter de un documento en lugar de enviarlo por chat personal?",
                "opciones": [
                    "Queda vinculado de forma auditable al documento para todo el equipo autorizado de la empresa",
                    "Elimina automáticamente los impuestos de la factura",
                    "Reemplaza el RIF fiscal del cliente en el SENIAT",
                    "Borra el historial de auditoría anterior",
                ],
                "explicacion": "El Chatter centraliza el contexto operativo y la trazabilidad por documento dentro del tenant.",
            },
            {
                "tema": "trimoneda",
                "pregunta": "En una empresa venezolana configurada con esquema trimonetario en Omni ERP, ¿cuáles son las tres referencias monetarias habituales?",
                "opciones": [
                    "USD (moneda base), VES (moneda legal del país) y USDT (moneda de referencia)",
                    "Solo Euros en efectivo sin conversión",
                    "Únicamente Bolívares sin tasa de cambio",
                    "Libras esterlinas, Yenes y Francos suizos exclusivamente",
                ],
                "explicacion": "Omni ERP soporta nativamente contabilidad y operación trimonetaria USD + VES + USDT.",
            },
            {
                "tema": "seguridad",
                "pregunta": "¿Qué garantiza el aislamiento PostgreSQL Row-Level Security (RLS) activo en Omni ERP?",
                "opciones": [
                    "Que ninguna consulta pueda leer ni modificar registros pertenecientes a otra empresa (tenant)",
                    "Que los cajeros no necesiten iniciar sesión con usuario y contraseña",
                    "Que cualquier usuario pueda editar asientos contables cerrados",
                    "Que los reportes PDF se impriman sin membrete",
                ],
                "explicacion": "FORCE ROW LEVEL SECURITY aísla todas las tablas multi-tenant a nivel del motor PostgreSQL.",
            },
        ),
    },
    # ── 2. CAJERO_POS ─────────────────────────────────────────────────────────
    {
        "codigo": "CAJERO_POS",
        "titulo": "Cajero POS Trimonetario, Pagos Mixtos e IGTF",
        "subtitulo": "Apertura de caja, cobro mixto USD + Bs + Pago Móvil, 3 modos IGTF 3 %, vuelto y arqueo ciego",
        "modulo_asociado": "ventas",
        "icono": "point_of_sale",
        "color_hex": "#2E7D32",
        "duracion_estimada_min": 25,
        "roles_sugeridos": ("cajero", "pos", "mostrador", "tienda", "facturador", "caja"),
        "lecciones": (
            {
                "codigo": "POS_L1_APERTURA",
                "titulo": "Apertura de Sesión de Caja Física y Fondo Inicial",
                "resumen": "Verificación de caja física asignada, saldo inicial declarado o heredado y políticas de seguridad.",
                "pasos": (
                    "Selecciona tu Caja Física asignada y verifica el fondo inicial en efectivo antes de atender al primer cliente.",
                    "Recuerda que solo puede existir una sesión ABIERTA simultánea por caja física para resguardar la responsabilidad individual.",
                    "Si la empresa activó «Exigir certificación POS», debes contar con tu certificado CAJERO_POS vigente.",
                ),
            },
            {
                "codigo": "POS_L2_COBRO_MIXTO_IGTF",
                "titulo": "Cobro Mixto Multimoneda y los 3 Modos Reales de IGTF (3 %)",
                "resumen": "Cómo cobrar una venta combinando divisas en efectivo/Zelle y Bolívares calculando el IGTF exacto.",
                "pasos": (
                    "El IGTF (3 %) grava exclusivamente la porción pagada en divisas o criptoactivos distintos al Bolívar.",
                    "Modo 1 (MISMO_METODO): el cliente entrega el 3 % adicional en la misma divisa del pago.",
                    "Modo 2 (METODO_ALTERNO_VES): el cliente paga la base en USD efectivo/Zelle y transfiere el 3 % de IGTF en Bs (Pago Móvil/Punto); Modo 3 (CARGO_DIFERIDO_VES): genera cargo fijo en Bs no re-indexable.",
                ),
            },
            {
                "codigo": "POS_L3_VUELTO_OFFLINE",
                "titulo": "Vuelto Multimoneda (Efectivo USD / Pago Móvil Bs) y Contingencia Offline",
                "resumen": "Entrega exacta de cambio combinando billetes USD y transferencia/Pago Móvil en Bolívares a tasa BCV.",
                "pasos": (
                    "Si el cliente entrega un billete de $50 por una compra menor, registra el vuelto exacto indicando cuánto sale en USD efectivo y cuánto en Bs por Pago Móvil.",
                    "Todo vuelto impacta automáticamente el saldo esperado de cada caja/método de pago al cierre.",
                    "Ante corte de internet en mostrador, continúa facturando en modo Offline-First; la cola sincronizará al reconectar.",
                ),
            },
            {
                "codigo": "POS_L4_ARQUEO_CIEGO",
                "titulo": "Cierre de Turno y Arqueo Ciego sin Faltantes",
                "resumen": "Conteo físico por método y moneda, tolerancias y generación automática de asientos de sobrante/faltante.",
                "pasos": (
                    "Cuenta físicamente los billetes y lotes de punto de venta antes de declarar los saldos reales de cierre.",
                    "Ingresa los montos contados por cada caja virtual/método de pago y revisa cualquier diferencia reportada.",
                    "Documenta en observaciones cualquier novedad autorizada por el supervisor antes de confirmar el cierre.",
                ),
            },
        ),
        "simuladores": (
            {
                "codigo": "SIM_POS_COBRO_MIXTO",
                "tipo_simulador": "SIM_POS_IGTF_MIXTO",
                "titulo": "Simulador 2 — Caja POS Multimoneda + 3 Modos IGTF (3 %) y Vuelto Mixto",
                "descripcion": "Practica un cobro mixto USD + VES con cálculo exacto de IVA 16 %, IGTF 3 % y vuelto combinado sin afectar cajas reales.",
                "puntaje_minimo": 80,
            },
        ),
        "misiones": (
            {
                "codigo": "MISION_POS_SESION_O_PEDIDO",
                "titulo": "Misión Día 1 — Abre una Sesión de Caja o Registra un Pedido/Cobro",
                "instrucciones": "Inicia la misión, abre tu sesión en Cajas Físicas (/finanzas/cajas-fisicas) o registra un pedido de mostrador (/ventas/pedidos), y verifica tu cumplimiento.",
                "ruta_frontend": "/finanzas/cajas-fisicas",
            },
        ),
        "preguntas_examen": (
            {
                "tema": "igtf",
                "pregunta": "Una factura totaliza $100.00 (IVA incluido). El cliente paga $60.00 en efectivo USD y el equivalente a $40.00 en Bolívares por Pago Móvil. ¿Sobre qué monto se calcula el 3 % de IGTF?",
                "opciones": [
                    "Únicamente sobre los $60.00 pagados en divisa ($1.80 de IGTF)",
                    "Sobre los $100.00 completos ($3.00 de IGTF)",
                    "Sobre los $40.00 pagados en Bolívares ($1.20 de IGTF)",
                    "No aplica IGTF cuando hay pagos mixtos",
                ],
                "explicacion": "El IGTF del 3 % solo grava la porción cancelada en moneda extranjera o criptoactivos no soberanos.",
            },
            {
                "tema": "modos_igtf",
                "pregunta": "El cliente tiene un único billete de $100 exactos para pagar una factura de $100 y desea pagar los $3.00 del IGTF por Pago Móvil en Bolívares. ¿Qué modo de IGTF seleccionas?",
                "opciones": [
                    "METODO_ALTERNO_VES (pago del 3 % de IGTF en Bolívares desde otro método)",
                    "Anular la factura y emitirla sin IVA",
                    "Registrar el pago como si fuera 100 % en Bolívares para omitir el billete",
                    "Rechazar la venta porque no se permite combinar USD y Pago Móvil",
                ],
                "explicacion": "El modo METODO_ALTERNO_VES permite recibir la base en USD y cobrar el 3 % de IGTF en Bs.",
            },
            {
                "tema": "vuelto",
                "pregunta": "La venta más IGTF suma $41.20. El cliente entrega $50.00 en efectivo USD y tú entregas $5.00 en efectivo USD y el resto ($3.80 a tasa BCV) por Pago Móvil Bs. ¿Cómo debes registrarlo en POS?",
                "opciones": [
                    "Desglosando ambos vueltos ($5.00 en caja USD efectivo y el equivalente de $3.80 en banco Bs)",
                    "Registrando que el cliente pagó exactamente $41.20 sin vuelto",
                    "Anotando el Pago Móvil en un cuaderno sin registrarlo en el POS",
                    "Restando $3.80 del precio unitario del producto facturado",
                ],
                "explicacion": "Desglosar el vuelto mixto mantiene cuadrados tanto el efectivo USD en gaveta como el saldo bancario en Bs.",
            },
            {
                "tema": "sesion",
                "pregunta": "¿Cuántas sesiones en estado ABIERTA pueden coexistir simultáneamente sobre una misma Caja Física?",
                "opciones": [
                    "Solo una sesión ABIERTA a la vez por cada Caja Física",
                    "Hasta diez sesiones abiertas al mismo tiempo en la misma gaveta",
                    "Infinitas sesiones sin necesidad de cierre",
                    "Ninguna, las cajas físicas nunca abren sesión",
                ],
                "explicacion": "La restricción unique_sesion_abierta_por_caja garantiza responsabilidad unívoca sobre el efectivo.",
            },
            {
                "tema": "igtf_diferido",
                "pregunta": "¿Qué característica contable/operativa tiene un cargo de IGTF registrado en modo CARGO_DIFERIDO_VES?",
                "opciones": [
                    "Queda expresado como monto fijo en Bolívares (VES) y no se re-indexa a variaciones posteriores del USD",
                    "Se duplica automáticamente cada fin de mes en dólares",
                    "Genera una devolución de inventario en el almacén",
                    "Elimina la factura fiscal original",
                ],
                "explicacion": "El cargo IGTF diferido nace en Bolívares a la tasa del pago que lo causó y no es re-indexable.",
            },
            {
                "tema": "arqueo",
                "pregunta": "Al cerrar turno en tu Caja Física detectas que el conteo real difiere del saldo esperado del sistema. ¿Qué ocurre al procesar el cierre?",
                "opciones": [
                    "Omni ERP registra la diferencia de arqueo y genera la trazabilidad/asiento de sobrante o faltante de caja",
                    "El sistema borra los pagos del día para que coincidan con el conteo",
                    "La diferencia se transfiere silenciosamente a otra empresa",
                    "No queda ningún registro de auditoría del cierre",
                ],
                "explicacion": "El cierre concilia saldo esperado vs. contado y contabiliza sobrantes o faltantes con auditoría.",
            },
            {
                "tema": "piso_precio",
                "pregunta": "Si un cajero intenta vender por debajo del piso de precio mínimo configurado sin autorización, ¿qué hace el POS de Omni ERP?",
                "opciones": [
                    "Bloquea la operación y exige aprobación de un supervisor o administrador autorizado",
                    "Permite vender a $0.01 sin dejar registro",
                    "Cambia automáticamente el costo promedio del inventario a cero",
                    "Desactiva el cálculo del IVA 16 %",
                ],
                "explicacion": "El control de piso de precio protege el margen y requiere rol autorizado o solicitud aprobada.",
            },
            {
                "tema": "offline_pos",
                "pregunta": "Durante una falla momentánea de internet en la tienda, ¿cómo debes proceder en el POS de Omni ERP?",
                "opciones": [
                    "Continuar facturando en modo Offline-First y verificar que la cola sincronice al restablecerse la red",
                    "Entregar la mercancía sin registrar nada en el computador",
                    "Reiniciar el servidor de base de datos",
                    "Crear productos duplicados con nombres temporales",
                ],
                "explicacion": "El POS Offline-First resguarda los comprobantes localmente con sincronización idempotente.",
            },
        ),
    },
    # ── 3. VENDEDOR_CRM ───────────────────────────────────────────────────────
    {
        "codigo": "VENDEDOR_CRM",
        "titulo": "Ejecutivo Comercial, Preventa & Omni Connect",
        "subtitulo": "RIF Módulo 11 SENIAT, tarjetas NFC/QR Omni Connect, listas por brecha, cotizaciones y auto-split",
        "modulo_asociado": "crm",
        "icono": "handshake",
        "color_hex": "#ED6C02",
        "duracion_estimada_min": 25,
        "roles_sugeridos": ("vendedor", "comercial", "crm", "asesor", "ejecutivo", "preventa", "ventas"),
        "lecciones": (
            {
                "codigo": "CRM_L1_RIF_CLIENTES",
                "titulo": "Alta Limpia de Clientes y Validación Matemática RIF Módulo 11 SENIAT",
                "resumen": "Evita rechazos en libros SENIAT validando prefijos V/E/J/P/G/C y el 9.º dígito verificador.",
                "pasos": (
                    "Antes de crear un cliente nuevo, búscalo por RIF o razón social para evitar duplicados.",
                    "Ingresa el RIF con su prefijo oficial (V, E, J, P, G o C para Consejos Comunales); Omni valida el dígito Módulo 11.",
                    "Configura condición de pago (CONTADO/CRÉDITO), límite de crédito y días de plazo autorizados.",
                ),
            },
            {
                "codigo": "CRM_L2_OMNI_CONNECT",
                "titulo": "Captura Instantánea de Leads con Omni Connect (NFC / QR) y Pipeline Kanban",
                "resumen": "Convierte toques de tu tarjeta digital ejecutiva en oportunidades con seguimiento programado.",
                "pasos": (
                    "Comparte tu perfil digital o QR de Omni Connect (/connect/perfil) en visitas comerciales y eventos.",
                    "Gestiona cada oportunidad en el Pipeline Kanban (/crm/pipeline) arrastrando entre etapas reales.",
                    "Programa siempre la próxima actividad (llamada, visita GPS o propuesta) para no enfriar el negocio.",
                ),
            },
            {
                "codigo": "CRM_L3_PRECIOS_COTIZACION",
                "titulo": "Listas de Precios Dinámicas y Conversión Cotización → Pedido",
                "resumen": "Manejo de listas por canal/ciudad, reglas dinámicas y conversión en 1 clic a pedido en firme.",
                "pasos": (
                    "Selecciona la Lista de Precios asignada al cliente y verifica disponibilidad de stock por almacén.",
                    "Envía la cotización en PDF profesional con membrete corporativo y vigencia clara.",
                    "Al aprobar el cliente, conviértela en Pedido sin volver a transcribir renglones.",
                ),
            },
            {
                "codigo": "CRM_L4_AUTO_SPLIT",
                "titulo": "Facturación en Formas Libres Preimpresas y Auto-Split de Renglones",
                "resumen": "Qué ocurre cuando un pedido mayorista supera el límite físico de líneas del papel preimpreso.",
                "pasos": (
                    "En empresas que imprimen sobre Formas Libres con tope de renglones (ej. 15 líneas por página), Omni protege la impresión.",
                    "En modo AUTO_SPLIT, un pedido de 45 ítems se divide automáticamente en 3 Facturas Fiscales correlativas independientes.",
                    "Cada factura recibe su propio Número de Factura y Número de Control único secuencial.",
                ),
            },
        ),
        "simuladores": (
            {
                "codigo": "SIM_CRM_RIF_FLUJO",
                "tipo_simulador": "SIM_FISCAL_SENIAT",
                "titulo": "Simulador 3A — Validador RIF Módulo 11 SENIAT y Cálculo Comercial",
                "descripcion": "Verifica dígitos verificadores reales de RIF (V/E/J/P/G/C) y retenciones esperadas de clientes especiales.",
                "puntaje_minimo": 80,
            },
        ),
        "misiones": (
            {
                "codigo": "MISION_CRM_CLIENTE_O_COTIZACION",
                "titulo": "Misión Día 1 — Registra un Cliente con ID Fiscal Válido o una Cotización",
                "instrucciones": "Inicia la misión, crea un cliente con RIF/ID fiscal válido en /crm/clientes o una cotización en /ventas/cotizaciones, y pulsa «Verificar cumplimiento».",
                "ruta_frontend": "/crm/clientes",
            },
        ),
        "preguntas_examen": (
            {
                "tema": "rif",
                "pregunta": "¿Cuáles son los 6 prefijos oficiales admitidos por el algoritmo Módulo 11 SENIAT en Omni ERP para RIF venezolano?",
                "opciones": [
                    "V, E, J, P, G y C (incluyendo Consejos Comunales)",
                    "Solo J y V, rechazando organismos gubernamentales",
                    "A, B, C, D, X y Z",
                    "Cualquier letra del alfabeto sin dígito verificador",
                ],
                "explicacion": "La tabla oficial SENIAT asigna V=1, E=2, J=3, P=4, G=5 y C=6 con pesos [4,3,2,7,6,5,4,3,2].",
            },
            {
                "tema": "rif_calculo",
                "pregunta": "Si al cargar el RIF de un cliente nuevo el 9.º dígito verificador no coincide con el cálculo Módulo 11, ¿por qué debes corregirlo antes de facturar?",
                "opciones": [
                    "Porque un RIF inválido causa rechazo del TXT/XML en el portal SENIAT del cliente y de la empresa",
                    "Porque el RIF define el color del camión de despacho",
                    "Porque el sistema multiplica el precio por 11",
                    "No tiene ninguna importancia fiscal ni contable",
                ],
                "explicacion": "El portal SENIAT valida matemáticamente el Módulo 11 en declaraciones de IVA e ISLR.",
            },
            {
                "tema": "auto_split",
                "pregunta": "La empresa usa Formas Libres con tope de 15 líneas en modo AUTO_SPLIT y confirmas facturar un pedido de 32 productos distintos. ¿Qué genera Omni ERP?",
                "opciones": [
                    "3 Facturas Fiscales correlativas (15 + 15 + 2 líneas), cada una con su propio Número de Control único",
                    "Una sola factura truncada con solo 15 productos, perdiendo los otros 17",
                    "3 facturas compartiendo exactamente el mismo Número de Control",
                    "Un error fatal que borra el pedido del cliente",
                ],
                "explicacion": "ceil(32 / 15) = 3 facturas fiscales independientes con numeración y control propios.",
            },
            {
                "tema": "duplicados",
                "pregunta": "Al buscar «Lubricantes Oriente» ves que el cliente ya existe en el catálogo. ¿Cuál es la práctica correcta?",
                "opciones": [
                    "Seleccionar la ficha existente para conservar su historial de crédito, CxC y validación fiscal",
                    "Crear un segundo registro con un guion extra en el RIF",
                    "Facturar a nombre de un cliente genérico distinto",
                    "Eliminar las facturas anteriores del cliente",
                ],
                "explicacion": "Evitar duplicados preserva el control de límite de crédito y el estado de cuenta unificado.",
            },
            {
                "tema": "credito",
                "pregunta": "Un cliente tiene activado «bloquear_por_mora = True» y mantiene facturas vencidas fuera de sus días de gracia. ¿Qué ocurre al intentar confirmar un nuevo pedido a crédito?",
                "opciones": [
                    "Omni ERP bloquea preventivamente la confirmación hasta regularizar la mora o contar con aprobación autorizada",
                    "El pedido se despacha automáticamente sin control",
                    "Las facturas vencidas se marcan como pagadas solas",
                    "El cliente pasa automáticamente a ser proveedor",
                ],
                "explicacion": "El control de riesgo crediticio frena ventas a clientes morosos según la política configurada.",
            },
            {
                "tema": "connect",
                "pregunta": "¿Qué beneficio aporta Omni Connect (NFC / QR) al equipo comercial en visitas de calle?",
                "opciones": [
                    "Comparte la tarjeta digital verificada del ejecutivo y captura prospectos directamente hacia el CRM",
                    "Reemplaza la declaración quincenal de IVA ante el SENIAT",
                    "Permite modificar asientos contables cerrados",
                    "Calcula la depreciación de maquinaria industrial",
                ],
                "explicacion": "Omni Connect enlaza tarjetas físicas NFC y códigos QR dinámicos con la captura de leads CRM.",
            },
            {
                "tema": "flujo_venta",
                "pregunta": "¿Cuál es la secuencia documental estándar y trazable de una venta corporativa B2B en Omni ERP?",
                "opciones": [
                    "Cotización → Pedido confirmado → Despacho / Entrega → Factura Fiscal → Cobro / Conciliación",
                    "Pago → Cotización → Borrar Pedido → Nota de Débito",
                    "Asiento manual → Requisición interna → Cierre de nómina",
                    "Crear factura en borrador y archivarla sin confirmar",
                ],
                "explicacion": "Cada eslabón del ciclo Order-to-Cash conserva trazabilidad hacia el documento origen.",
            },
            {
                "tema": "listas_precio",
                "pregunta": "¿Para qué sirven las Listas de Precio y Reglas de Precio Dinámico en Ventas?",
                "opciones": [
                    "Para aplicar automáticamente tarifas diferenciadas por canal, volumen, zona o condición comercial sin errores manuales",
                    "Para cambiar el RIF legal de la empresa en cada factura",
                    "Para desactivar el control de stock en los almacenes",
                    "Para ocultar los cobros en el módulo de Tesorería",
                ],
                "explicacion": "Las listas y reglas dinámicas automatizan el pricing comercial respetando pisos de margen.",
            },
        ),
    },
    # ── 4. ALMACEN_DESPACHO ───────────────────────────────────────────────────
    {
        "codigo": "ALMACEN_DESPACHO",
        "titulo": "Galpón, Picking Cajas + Unidades y Despacho TMS",
        "subtitulo": "Conversión Cajas + Unidades, picking Code128, Manifiesto SADA/RCV, QR+PIN chofer y ePOD",
        "modulo_asociado": "inventario",
        "icono": "local_shipping",
        "color_hex": "#00897B",
        "duracion_estimada_min": 25,
        "roles_sugeridos": ("almacen", "almacenista", "galpon", "despacho", "logistica", "chofer", "inventario"),
        "lecciones": (
            {
                "codigo": "ALM_L1_CAJAS_UNIDADES",
                "titulo": "Empaque Logístico «Cajas + Unidades» (unidades_por_caja) y Recepción",
                "resumen": "Cómo hablar el mismo idioma físico del galpón («3 cj + 4 und») sin perder exactitud en unidades base.",
                "pasos": (
                    "Configura unidades_por_caja en cada SKU (ej. caja de 12 cuartos de lubricante).",
                    "Al preparar 40 unidades de un SKU de 12 und/caja, Omni muestra automáticamente «3 cj + 4 und» en hojas de picking y manifiestos.",
                    "Verifica siempre lotes/seriales y estrategia FIFO/FEFO en productos sujetos a vencimiento.",
                ),
            },
            {
                "codigo": "ALM_L2_PICKING_MANIFIESTO",
                "titulo": "Consolidado de Carga SKU con Code128 y Manifiesto de Ruta con Triple Firma",
                "resumen": "Los dos documentos PDF críticos que blindan el chequeo en puerta de galpón antes de salir el camión.",
                "pasos": (
                    "Imprime el «Resumen Consolidado de Carga» agrupado por ubicación/SKU con código de barras Code128 y casilla [ ] Verificado.",
                    "Consolida múltiples facturas del mismo cliente en una sola parada para optimizar tiempos de descarga.",
                    "Emite la «Guía / Manifiesto Consolidado de Ruta» con precintos, ayudante, QR y triple firma (Almacén, Conductor, Vigilancia).",
                ),
            },
            {
                "codigo": "ALM_L3_CUMPLIMIENTO_VIAL",
                "titulo": "Validación Preventiva de Chofer y Flota (Licencia, Médico, RCV, SADA, INTT)",
                "resumen": "Evita retenciones en alcabalas cruzando vigencias documentales antes de iniciar la ruta.",
                "pasos": (
                    "Antes de despachar, ejecuta la verificación de cumplimiento vial sobre la RutaDespacho.",
                    "Omni cruza grado/vencimiento de licencia y certificado médico del conductor contra RCV, Permiso SADA e Inspección INTT del vehículo.",
                    "Con bloqueo estricto activo, ningún camión con documento crítico vencido puede iniciar ruta.",
                ),
            },
            {
                "codigo": "ALM_L4_CHOFER_EPOD_DEVOLUCIONES",
                "titulo": "Portal Conductor QR + PIN 6 Dígitos, ePOD Parcial y Devoluciones en Puerta (180 días)",
                "resumen": "Operación móvil del chofer externo sin usuario administrativo, foto comprimida y control de retorno.",
                "pasos": (
                    "El chofer ingresa escaneando el QR del manifiesto e introduciendo su Cédula + PIN de 6 dígitos (con lockout tras 5 fallos).",
                    "En entregas parciales, ajusta línea por línea la cantidad entregada y adjunta foto ePOD comprimida en cliente.",
                    "Las devoluciones en puerta de facturas históricas (<= 180 días) quedan en REGISTRADA_CHOFER hasta que almacén confirme recepción física.",
                ),
            },
        ),
        "simuladores": (
            {
                "codigo": "SIM_ALM_GALPON_FLUJO",
                "tipo_simulador": "SIM_GALPON_FLUJO",
                "titulo": "Simulador 4 — Galpón Cajas + Unidades y Flujo Pedido → Picking → Despacho → ePOD",
                "descripcion": "Calcula conversiones exactas de cajas/unidades sueltas y ordena el flujo completo de despacho y recepción de devoluciones.",
                "puntaje_minimo": 80,
            },
        ),
        "misiones": (
            {
                "codigo": "MISION_ALM_PRODUCTO_EMPAQUE",
                "titulo": "Misión Día 1 — Configura o Registra un Producto en Inventario",
                "instrucciones": "Inicia la misión, crea o actualiza un producto con SKU y unidades_por_caja en /inventario/productos, y verifica el cumplimiento.",
                "ruta_frontend": "/inventario/productos",
            },
        ),
        "preguntas_examen": (
            {
                "tema": "empaque",
                "pregunta": "Un lubricante tiene unidades_por_caja = 12. Si una ruta despacha 53 unidades en total, ¿cómo lo expresa el Consolidado de Carga de Omni ERP?",
                "opciones": [
                    "4 cajas + 5 unidades sueltas (4 cj + 5 und)",
                    "5 cajas + 3 unidades sueltas",
                    "12 cajas exactas sin unidades sueltas",
                    "53 cajas completas",
                ],
                "explicacion": "53 // 12 = 4 cajas completas (48 und) y 53 % 12 = 5 unidades sueltas.",
            },
            {
                "tema": "pdfs_ruta",
                "pregunta": "¿Cuáles son las tres firmas obligatorias al pie del Manifiesto Consolidado de Ruta?",
                "opciones": [
                    "Despachador / Jefe de Almacén, Conductor Responsable y Auditoría / Vigilancia de Salida",
                    "Vendedor, Proveedor Internacional y Cajero de Banco",
                    "Solo el chofer sin revisión de almacén ni vigilancia",
                    "Contador externo, Alcaldía y Recepcionista",
                ],
                "explicacion": "La triple firma deslinda responsabilidades entre preparación, custodia en tránsito y control de portón.",
            },
            {
                "tema": "cumplimiento_vial",
                "pregunta": "¿Qué documentos cruza la validación preventiva de cumplimiento vial antes de iniciar una RutaDespacho?",
                "opciones": [
                    "Licencia y certificado médico del conductor junto con RCV, Permiso SADA, Inspección INTT y Trimestre Municipal del vehículo",
                    "Únicamente el recibo de electricidad de la oficina principal",
                    "Solo el contrato de arrendamiento del galpón",
                    "Las declaraciones de ISLR del año anterior",
                ],
                "explicacion": "Cruzar conductor + flota evita multas o retención de carga en puntos de control vial.",
            },
            {
                "tema": "portal_chofer",
                "pregunta": "¿Qué mecanismo protege el acceso ligero por QR + Cédula + PIN de 6 dígitos del Portal Conductor frente a intentos de fuerza bruta?",
                "opciones": [
                    "Hash PBKDF2 del PIN y bloqueo temporal (lockout de 15 min con HTTP 429) al 5.º intento fallido, además de token acotado a esa única ruta",
                    "El PIN se guarda en texto plano visible en el PDF del manifiesto",
                    "El token del chofer otorga permisos de superusuario sobre toda la contabilidad",
                    "No existe límite de intentos fallidos",
                ],
                "explicacion": "El PIN jamás se almacena en claro y el token efímero solo da acceso a la ruta asignada en PortalConductorViewSet.",
            },
            {
                "tema": "devolucion_puerta",
                "pregunta": "Cuando un chofer registra en la puerta del cliente una devolución de una factura histórica (<= 180 días), ¿cuándo se mueve el stock y se emite la Nota de Crédito?",
                "opciones": [
                    "Recién cuando el almacén verifica físicamente la mercancía y ejecuta «Confirmar recepción», nunca por la sola declaración del chofer",
                    "De inmediato en el teléfono del chofer antes de que el camión regrese al galpón",
                    "A los 365 días de forma automática sin revisión",
                    "Nunca se puede registrar una devolución en ruta",
                ],
                "explicacion": "El estado REGISTRADA_CHOFER separa la captura en calle de la recepción física auditada en almacén.",
            },
            {
                "tema": "epod_parcial",
                "pregunta": "En una ENTREGA_PARCIAL desde el Portal Conductor, ¿qué exige Omni ERP para registrar el ePOD válidamente?",
                "opciones": [
                    "Indicar línea por línea las cantidades realmente entregadas (0 <= entregada <= despachada, con al menos un faltante)",
                    "Borrar la factura fiscal del sistema",
                    "Marcar todos los productos con cantidad negativa",
                    "Cambiar el RIF del destinatario",
                ],
                "explicacion": "El detalle línea por línea permite ajustar exactamente el inventario y liquidar la ruta con precisión.",
            },
            {
                "tema": "gps_antideriva",
                "pregunta": "Si el cliente ya posee coordenadas GPS maestras y el chofer entrega a más de 500 metros de distancia, ¿qué hace la guarda anti-deriva GPS?",
                "opciones": [
                    "Registra la alerta de desviación en metros en la parada sin sobrescribir las coordenadas maestras del cliente",
                    "Sobrescribe siempre la dirección fiscal del cliente con cualquier ubicación lejana",
                    "Cancela todas las rutas de la empresa",
                    "Elimina el vehículo de la flota",
                ],
                "explicacion": "El auto-aprendizaje solo fija coordenadas faltantes; si hay desvío > 500 m alerta para auditoría.",
            },
            {
                "tema": "consolidar_paradas",
                "pregunta": "Un mismo cliente tiene 3 facturas asignadas al mismo camión en el día. ¿Para qué sirve «Consolidar paradas por cliente»?",
                "opciones": [
                    "Agrupa las entregas del mismo cliente para optimizar la visita y mostrar el total consolidado de Cajas + Unidades",
                    "Fusiona las 3 facturas fiscales en un solo Número de Control retroactivo",
                    "Anula 2 de las 3 facturas",
                    "Cambia la moneda de las facturas a Euros",
                ],
                "explicacion": "La consolidación logística unifica la parada física preservando intacto cada documento fiscal individual.",
            },
        ),
    },
    # ── 5. COBRANZA_TESORERIA ─────────────────────────────────────────────────
    {
        "codigo": "COBRANZA_TESORERIA",
        "titulo": "Analista de CxC, Retenciones Cliente y Conciliación",
        "subtitulo": "Saldo neto CxC S/Ret, diferencial cambiario con ND/NC + IVA proporcional y fecha valor bancaria",
        "modulo_asociado": "cobranza",
        "icono": "account_balance_wallet",
        "color_hex": "#7B1FA2",
        "duracion_estimada_min": 25,
        "roles_sugeridos": ("cobranza", "cxc", "tesoreria", "tesorero", "credito", "recaudacion", "finanzas"),
        "lecciones": (
            {
                "codigo": "CXC_L1_SALDO_SIN_RETENCION",
                "titulo": "Cartera por Antigüedad y Cobro Neto «CxC S/Ret» a Contribuyentes Especiales",
                "resumen": "Cómo cobrar exactamente el disponible líquido cuando el cliente retiene 75 % o 100 % del IVA.",
                "pasos": (
                    "Revisa en Cuentas por Cobrar las columnas retencion_iva_esperada y saldo_neto_cobrar_sin_retencion.",
                    "Un Contribuyente Especial que compra $100 + $16 IVA con retención 75 % ($12) transferirá $104 líquidos y entregará comprobante por $12.",
                    "Usa el monto neto sin retención esperada para evitar reclamar falsos saldos pendientes mientras llega el comprobante quincenal.",
                ),
            },
            {
                "codigo": "CXC_L2_DIFERENCIAL_CAMBIARIO",
                "titulo": "Diferencial Cambiario Realizado en VES con Emisión Atómica de ND / NC Fiscal",
                "resumen": "Cumplimiento del Art. 25 Ley de IVA al cobrar en Bolívares a una tasa distinta a la de emisión.",
                "pasos": (
                    "Cuando una factura emitida a tasa 40 Bs/USD se cobra en Bolívares a tasa 45 Bs/USD, se genera un diferencial positivo en Bs.",
                    "Si |diff_ves| > 0.05 Bs, Omni emite atómicamente NotaDebitoFiscal (o NotaCreditoFiscal si bajó) por DIFERENCIA_CAMBIARIA con su propio Número de Control e IVA proporcional.",
                    "Si |diff_ves| <= 0.05 Bs, el sistema envía el céntimo a ajuste contable de redondeo sin emitir documento fiscal innecesario.",
                ),
            },
            {
                "codigo": "CXC_L3_FECHA_VALOR_CONCILIACION",
                "titulo": "Fecha Valor Banco vs. Fecha Contable y Regla BCV Viernes → Lunes",
                "resumen": "Conciliación bancaria limpia en Venezuela separando fecha de transferencia, registro y vigencia BCV.",
                "pasos": (
                    "Distingue siempre fecha_valor_banco (cuándo cayó realmente en el extracto) de fecha_contable y registra referencia_secundaria.",
                    "La tasa publicada por el BCV el viernes por la tarde tiene Fecha Valor del lunes (o siguiente día hábil bancario): no pisa la tasa del fin de semana.",
                    "Ejecuta la pre-conciliación de extractos bancarios VE para parear referencias automáticamente.",
                ),
            },
            {
                "codigo": "CXC_L4_GESTION_ACUERDOS",
                "titulo": "Bitácora de Gestiones, Promesas de Pago y Acuerdos de Cobranza",
                "resumen": "Disciplina diaria de seguimiento omnicanal y alertas tempranas sobre acuerdos vencidos.",
                "pasos": (
                    "Registra cada contacto (WhatsApp, llamada, visita, correo) con su resultado y fecha de próxima acción.",
                    "Formaliza planes de cuotas en Acuerdos de Pago para monitorear cumplimiento automático.",
                    "Apóyate en el Agente IA de Cobranza para priorizar cuentas según riesgo e historial.",
                ),
            },
        ),
        "simuladores": (
            {
                "codigo": "SIM_CXC_RET_DIFERENCIAL",
                "tipo_simulador": "SIM_POS_IGTF_MIXTO",
                "titulo": "Simulador 2B — Liquidación Multimétodo, Diferencial y Cuadre de Cobro",
                "descripcion": "Simula cobros combinados en divisas y Bolívares verificando tasas BCV, IGTF y saldos exactos.",
                "puntaje_minimo": 80,
            },
        ),
        "misiones": (
            {
                "codigo": "MISION_CXC_GESTION",
                "titulo": "Misión Día 1 — Registra una Gestión de Cobranza o Acuerdo de Pago",
                "instrucciones": "Inicia la misión, ve a /cobranza/gestiones y registra una gestión de seguimiento con fecha de próxima acción. Luego verifica tu cumplimiento.",
                "ruta_frontend": "/cobranza/gestiones",
            },
        ),
        "preguntas_examen": (
            {
                "tema": "retencion_esperada",
                "pregunta": "Facturas $100.00 de base + $16.00 de IVA ($116.00 total) a un Contribuyente Especial con retención de IVA del 75 %. ¿Cuál es el saldo_neto_cobrar_sin_retencion que te transferirá?",
                "opciones": [
                    "$104.00 (porque retendrá $12.00 equivalentes al 75 % de los $16.00 de IVA)",
                    "$116.00 completos sin ninguna retención",
                    "$29.00 (restando el 75 % del total de la factura)",
                    "$84.00 (restando el 100 % del IVA dos veces)",
                ],
                "explicacion": "La retención de IVA se calcula sobre el impuesto ($16 × 75 % = $12), quedando $104 líquidos por cobrar.",
            },
            {
                "tema": "diferencial_positivo",
                "pregunta": "Una factura indexada a $100 se emitió a tasa 40.00 Bs/USD (4.000 Bs) y el cliente la paga en Bolívares días después a tasa 50.00 Bs/USD (5.000 Bs). ¿Qué emite el motor de Diferencial Cambiario Realizado?",
                "opciones": [
                    "Emite atómicamente una NotaDebitoFiscal por los 1.000 Bs de diferencia (desglosando base e IVA proporcional) con su propio Número de Control y cierra ambos documentos a 0.00",
                    "Deja la factura con saldo negativo de -1.000 Bs para siempre",
                    "Modifica ilegalmente la factura original ya declarada cambiándole la fecha",
                    "Envía los 1.000 Bs a gastos de papelería sin IVA",
                ],
                "explicacion": "Conforme al Art. 25 Ley de IVA / Art. 38 Reglamento, el mayor valor en Bs genera ND fiscal con IVA proporcional.",
            },
            {
                "tema": "redondeo_centimos",
                "pregunta": "Al cobrar en Bolívares una factura a la misma tasa, surge una diferencia matemática de 0.02 Bs por redondeo de decimales. ¿Qué hace Omni ERP?",
                "opciones": [
                    "Como |diff_ves| <= 0.05 Bs, aplica un ajuste contable automático de redondeo sin gastar un Número de Control en una ND/NC de 2 céntimos",
                    "Emite 5 Notas de Débito fiscales por 0.02 Bs",
                    "Rechaza el cobro e impide conciliar el banco",
                    "Bloquea la cuenta del cliente por mora",
                ],
                "explicacion": "El umbral de tolerancia de ±0.05 Bs evita consumir correlativos fiscales por diferencias de redondeo.",
            },
            {
                "tema": "fecha_valor_bcv",
                "pregunta": "El viernes a las 5:00 PM el BCV publica en su portal la tasa con Fecha Valor lunes siguiente (día hábil). ¿Qué tasa debe aplicarse a una operación realizada el sábado?",
                "opciones": [
                    "La tasa vigente del viernes (la tasa con Fecha Valor lunes entra en vigencia recién el lunes)",
                    "La tasa del lunes aplicada retroactivamente desde el jueves",
                    "Un promedio inventado manualmente por el cajero",
                    "Tasa cero porque es fin de semana",
                ],
                "explicacion": "Omni ERP respeta estrictamente la Fecha Valor bancaria publicada por el BCV junto al calendario bancario VE.",
            },
            {
                "tema": "fecha_valor_banco",
                "pregunta": "¿Por qué el modelo Pago separa fecha_valor_banco de fecha_contable?",
                "opciones": [
                    "Porque el cliente puede transferir el día 30 (fecha valor en extracto bancario) aunque cobranza registre y contabilice el soporte el día 1 o 2",
                    "Porque una está en años bisiestos y la otra no",
                    "Para duplicar el ingreso en dos períodos contables distintos",
                    "No tiene ninguna utilidad en la conciliación bancaria",
                ],
                "explicacion": "Separar fecha_valor_banco permite cuadrar el extracto bancario exacto sin violar períodos contables cerrados.",
            },
            {
                "tema": "eur_bcv",
                "pregunta": "Además del USD oficial, ¿qué otra divisa oficial sincroniza Omni ERP desde el BCV con contingencia cruzada segura?",
                "opciones": [
                    "EUR (Euro oficial BCV)",
                    "Peso argentino no oficial",
                    "Rublo en efectivo únicamente",
                    "Ninguna otra moneda",
                ],
                "explicacion": "services_tasas sincroniza USD y EUR oficiales del BCV respetando Fecha Valor y validación net_security.",
            },
            {
                "tema": "referencia_secundaria",
                "pregunta": "¿Para qué resulta útil el campo referencia_secundaria en pagos venezolanos?",
                "opciones": [
                    "Para guardar tanto el número de lote/confirmación corta del Pago Móvil como la referencia interbancaria completa del extracto",
                    "Para escribir la contraseña del banco del cliente",
                    "Para sustituir el RIF de la empresa",
                    "Para ocultar el pago en los reportes gerenciales",
                ],
                "explicacion": "En banca venezolana suelen coexistir referencia corta del cliente y secuencia larga en el estado de cuenta.",
            },
            {
                "tema": "seguimiento_cxc",
                "pregunta": "Cuando un cliente promete pagar el próximo jueves durante una llamada de cobranza, ¿cuál es el registro obligatorio en Omni ERP?",
                "opciones": [
                    "Crear una Gestión de Cobranza con resultado «promesa_pago» y fijar proxima_accion al jueves para activar seguimiento",
                    "Confiar en la memoria sin dejar registro en el sistema",
                    "Emitir una Nota de Crédito anulando la deuda antes de que pague",
                    "Archivar al cliente para que no aparezca en el dashboard",
                ],
                "explicacion": "Registrar la promesa y su fecha próxima alimenta las alertas automáticas y métricas de efectividad.",
            },
        ),
    },
    # ── 6. CONTADOR_FISCAL_VE ─────────────────────────────────────────────────
    {
        "codigo": "CONTADOR_FISCAL_VE",
        "titulo": "Contabilidad Dual VEN-NIF, SENIAT 360° y Reportes Dinámicos IA",
        "subtitulo": "Ámbitos FISCAL/GERENCIAL, NC con control propio, TXT IVA quincenal, XML ISLR 1.808, IAE Municipal y Studio IA",
        "modulo_asociado": "fiscal",
        "icono": "receipt_long",
        "color_hex": "#0288D1",
        "duracion_estimada_min": 30,
        "roles_sugeridos": ("contador", "fiscal", "tributario", "auditor", "contabilidad", "impuestos", "seniat"),
        "lecciones": (
            {
                "codigo": "FISC_L1_DUAL_NC_CONTROL",
                "titulo": "Contabilidad Dual (FISCAL vs. GERENCIAL) y Control Propio en Notas de Crédito/Débito",
                "resumen": "Separación estricta de libros legales SENIAT frente a gestión interna y cumplimiento Providencia 0071 / 000102.",
                "pasos": (
                    "Verifica siempre el filtro de ámbito: los libros SENIAT y declaraciones tributarias consolidan exclusivamente ámbito FISCAL.",
                    "Bajo Providencias SNAT/2011/0071 y SNAT/2024/000102, toda Nota de Crédito y Nota de Débito consume su propio Número de Control único secuencial.",
                    "El PDF y el Libro de Ventas exponen el control propio de la NC/ND y citan aparte número y control de la Factura Afectada.",
                ),
            },
            {
                "codigo": "FISC_L2_IVA_QUINCENAL",
                "titulo": "Comprobantes de Retención IVA Quincenales Agrupados y Exportación TXT SENIAT",
                "resumen": "Agrupación multi-factura / multi-alícuota (16 %, 8 %, 31 %) sin duplicar el Monto Exento.",
                "pasos": (
                    "Filtra por 1.ª o 2.ª Quincena y emite comprobantes correlativos de 14 dígitos (AAAAMM + 8 dígitos).",
                    "Cuando una factura combina líneas gravadas (16 % + 8 %) y monto exento, el TXT SENIAT reporta el Monto Exento solo en la primera fila de esa factura.",
                    "Si un documento carece de número de control aplicable, el archivo fiscal exporta 'NA' conforme al formato del portal.",
                ),
            },
            {
                "codigo": "FISC_L3_ISLR_1808_IAE",
                "titulo": "ISLR Decreto 1.808 (87 Códigos, UT, Tarifa N° 2, XML ISO-8859-1, ARC) y Municipales IAE",
                "resumen": "Precisión tributaria nacional y municipal multi-alcaldía por Sucursal.",
                "pasos": (
                    "Carga el catálogo oficial de 87 conceptos SENIAT (001..087) y mantén actualizada la UnidadTributaria vigente por Gaceta.",
                    "Respeta el umbral de pagos mínimos en UT (debajo del cual la retención es 0), el sustraendo para personas naturales residentes y la Tarifa N° 2 progresiva (15 % / 22 % - 140 UT / 34 % - 500 UT).",
                    "Exporta el XML ISLR en codificación estricta ISO-8859-1, emite el Certificado Anual ARC en PDF (Art. 24) y gestiona Retenciones Municipales IAE por Sucursal/Alcaldía.",
                ),
            },
            {
                "codigo": "FISC_L4_REPORTES_IA",
                "titulo": "Motor Universal de Reportes Dinámicos IA (Sin eval) y Suscripciones Programadas",
                "resumen": "Construye reportes contables/fiscales agrupados con fórmulas seguras y envíalos automáticamente en XLSX/PDF/CSV/XML.",
                "pasos": (
                    "Abre Reportes Dinámicos IA (/reportes-dinamicos), carga las plantillas ejecutivas o describe en lenguaje natural el reporte que necesitas.",
                    "El motor construye consultas ORM seguras con fórmulas aritméticas AST cerradas (cero eval), subtotales y bloqueo CWE-1236 contra inyección de fórmulas en Excel/CSV.",
                    "Configura una SuscripcionReporte (diaria, semanal, quincenal o mensual) para recibir el adjunto binario automáticamente por correo.",
                ),
            },
        ),
        "simuladores": (
            {
                "codigo": "SIM_FISC_LABORATORIO_SENIAT",
                "tipo_simulador": "SIM_FISCAL_SENIAT",
                "titulo": "Simulador 3 — Laboratorio Fiscal SENIAT (RIF Módulo 11 + Retención IVA / ISLR / Municipal IAE)",
                "descripcion": "Resuelve casos prácticos de validación Módulo 11, retención IVA 75 %/100 %, sustraendo ISLR Decreto 1.808 y alícuota municipal IAE.",
                "puntaje_minimo": 80,
            },
        ),
        "misiones": (
            {
                "codigo": "MISION_FISC_REPORTE_DINAMICO",
                "titulo": "Misión Día 1 — Crea o Carga Plantillas en Reportes Dinámicos IA",
                "instrucciones": "Inicia la misión, entra a /reportes-dinamicos, pulsa «Cargar plantillas ejecutivas» o guarda un reporte dinámico propio, y verifica el cumplimiento.",
                "ruta_frontend": "/reportes-dinamicos",
            },
        ),
        "preguntas_examen": (
            {
                "tema": "numero_control_nc",
                "pregunta": "Según las Providencias SNAT/2011/0071 y SNAT/2024/000102, ¿qué Número de Control debe llevar una Nota de Crédito Fiscal al emitirse?",
                "opciones": [
                    "Su propio Número de Control único secuencial nuevo, referenciando aparte el número y control de la factura afectada",
                    "Exactamente el mismo Número de Control de la factura original repetido",
                    "Ninguno, las Notas de Crédito nunca llevan Número de Control",
                    "El RIF del proveedor escrito al revés",
                ],
                "explicacion": "Reutilizar el Número de Control de la factura origen es una infracción formal; cada NC/ND consume su propio correlativo.",
            },
            {
                "tema": "islr_xml",
                "pregunta": "¿En qué codificación de caracteres exige el portal SENIAT el archivo XML de relación mensual de retenciones ISLR y qué valor lleva NumeroControl cuando está vacío?",
                "opciones": [
                    "Codificación ISO-8859-1 y valor «NA» cuando NumeroControl está vacío, omitiendo líneas con monto retenido <= 0",
                    "UTF-32 con emojis y espacio en blanco en NumeroControl",
                    "Formato JSON comprimido en ZIP",
                    "HTML con estilos CSS embebidos",
                ],
                "explicacion": "El validador XML del SENIAT exige encabezado ISO-8859-1, códigos de 3 dígitos, 'NA' sin control y montos > 0.",
            },
            {
                "tema": "islr_tarifa2",
                "pregunta": "¿Cuáles son los tres tramos oficiales de la Tarifa N° 2 progresiva del Decreto 1.808 para personas jurídicas no domiciliadas / conceptos acumulativos en Unidades Tributarias?",
                "opciones": [
                    "Hasta 2.000 UT: 15 % (sust. 0); de 2.000 a 3.000 UT: 22 % (sust. 140 UT); más de 3.000 UT: 34 % (sust. 500 UT)",
                    "Tarifa plana única de 5 % sin importar las Unidades Tributarias",
                    "10 % hasta 100 UT y 90 % sobre 100 UT",
                    "16 % igual que la alícuota general del IVA",
                ],
                "explicacion": "Omni ERP aplica exactamente los tramos progresivos 15 % / 22 % (-140 UT) / 34 % (-500 UT) sobre base convertida a UT.",
            },
            {
                "tema": "txt_iva_exento",
                "pregunta": "Una factura de compra tiene dos alícuotas gravadas (16 % y 8 %) además de un renglón Exento de 500 Bs. Al generar el TXT quincenal de Retención de IVA SENIAT, ¿cómo se reporta el Monto Exento?",
                "opciones": [
                    "Se imputan los 500 Bs de Monto Exento únicamente en la primera fila de esa factura y 0.00 en las filas siguientes de la misma factura",
                    "Se repiten los 500 Bs en todas las filas duplicando el exento total ante el SENIAT",
                    "Se elimina la alícuota reducida del 8 % del archivo TXT",
                    "Se multiplica el monto exento por 75 %",
                ],
                "explicacion": "Imputar el exento solo en la primera línea de cada factura evita inflar artificialmente el total del documento en el portal SENIAT.",
            },
            {
                "tema": "retencion_municipal",
                "pregunta": "Una distribuidora opera con Sucursal Caracas y Sucursal Maturín sujetas a ordenanzas de Patente / IAE distintas. ¿Cómo modela Omni ERP las Retenciones Municipales?",
                "opciones": [
                    "Mediante ActividadEconomicaMunicipal multi-alcaldía vinculada por municipio/Sucursal, rebajando CxP/CxC con asiento balanceado y TXT/CSV",
                    "Mezclando las retenciones municipales dentro del TXT quincenal de IVA del SENIAT",
                    "Usando una única alícuota fija nacional imposible de cambiar por municipio",
                    "Sin generar comprobante ni rebajar la cuenta por pagar",
                ],
                "explicacion": "Las retenciones municipales IAE dependen del clasificador de actividades económicas de cada alcaldía/sucursal.",
            },
            {
                "tema": "arc_anual",
                "pregunta": "¿Qué documento anual obligatorio conforme al Art. 24 del Decreto 1.808 genera Omni ERP en PDF para entregar a cada proveedor o beneficiario?",
                "opciones": [
                    "El Comprobante Anual de Retenciones Acumuladas de ISLR (ARC) con desglose mensual de bases e impuestos retenidos",
                    "La guía SADA de transporte de alimentos",
                    "El arqueo diario de caja chica",
                    "La tarjeta digital NFC de Omni Connect",
                ],
                "explicacion": "El endpoint arc-anual-pdf consolida todos los pagos y retenciones ISLR del ejercicio fiscal por sujeto retenido.",
            },
            {
                "tema": "ambitos_contables",
                "pregunta": "¿Qué garantiza la arquitectura de Contabilidad Dual (FISCAL vs. GERENCIAL) en Omni ERP?",
                "opciones": [
                    "Que los Libros de Compra/Venta SENIAT y estados financieros fiscales solo incluyan operaciones FISCAL, aislando las operaciones internas GERENCIAL con RBAC",
                    "Que cualquier operación gerencial interna modifique automáticamente la Forma 30 del IVA",
                    "Que no se requiera partida doble en los asientos fiscales",
                    "Que un vendedor sin permisos vea los bonos gerenciales confidenciales de nómina",
                ],
                "explicacion": "El ámbito contable y las políticas RBAC granulares separan rigurosamente la esfera tributaria legal de la gerencial.",
            },
            {
                "tema": "reportes_dinamicos_seguridad",
                "pregunta": "¿Cómo garantiza el Motor de Reportes Dinámicos IA de Omni ERP que ningún reporte ejecute código malicioso ni inyecte fórmulas peligrosas al abrirlo en Excel?",
                "opciones": [
                    "Usa un Query Builder ORM con whitelist + evaluador aritmético AST cerrado (sin eval/exec), RLS activo y sanitización anti-inyección CWE-1236 en XLSX/CSV",
                    "Ejecuta código Python arbitrario enviado desde el navegador con eval()",
                    "Conecta el navegador directamente al puerto 5432 de PostgreSQL como superusuario",
                    "Desactiva la validación de permisos RBAC al exportar a Excel",
                ],
                "explicacion": "La 7.ª primitiva declarativa prohíbe eval/exec, bloquea campos sensibles, respeta RLS+RBAC y neutraliza prefijos '=+-@' (CWE-1236).",
            },
        ),
    },
)

RUTAS_POR_CODIGO: dict[str, dict[str, Any]] = {ruta["codigo"]: ruta for ruta in CATALOGO_RUTAS_ACADEMIA}


def obtener_ruta_catalogo(codigo_ruta: str) -> dict[str, Any] | None:
    """Devuelve la definición inmutable de una ruta por su código canónico."""
    return RUTAS_POR_CODIGO.get(str(codigo_ruta or "").strip().upper())


def ruta_disponible_en_empresa(empresa: Any, ruta_def: dict[str, Any]) -> bool:
    """True si la ruta es general (``modulo_asociado=None``) o su micro-app está activa en la empresa."""
    mod = ruta_def.get("modulo_asociado")
    if not mod:
        return True
    return empresa_tiene_modulo_activo(empresa, str(mod))


def ruta_recomendada_para_usuario(empresa: Any, nombres_roles: list[str], ruta_def: dict[str, Any]) -> bool:
    """Determina si una ruta es prioritaria para el usuario según sus roles y ``modulos_activos``."""
    if not ruta_disponible_en_empresa(empresa, ruta_def):
        return False
    if ruta_def["codigo"] == "ESENCIAL_OMNI":
        return True
    if not nombres_roles:
        return True
    texto_roles = " ".join(r.lower() for r in nombres_roles)
    if any(adm in texto_roles for adm in ("admin", "gerente", "director", "supervisor")):
        return True
    return any(palabra in texto_roles for palabra in ruta_def.get("roles_sugeridos", ()))


def serializar_ruta_sin_respuestas(ruta_def: dict[str, Any]) -> dict[str, Any]:
    """Proyecta la definición pedagógica al frontend EXCLUYENDO el banco de preguntas del examen final."""
    return {
        "codigo": ruta_def["codigo"],
        "titulo": ruta_def["titulo"],
        "subtitulo": ruta_def["subtitulo"],
        "modulo_asociado": ruta_def["modulo_asociado"],
        "icono": ruta_def["icono"],
        "color_hex": ruta_def["color_hex"],
        "duracion_estimada_min": ruta_def["duracion_estimada_min"],
        "roles_sugeridos": list(ruta_def.get("roles_sugeridos", ())),
        "lecciones": [
            {
                "codigo": lec["codigo"],
                "titulo": lec["titulo"],
                "resumen": lec["resumen"],
                "pasos": list(lec["pasos"]),
            }
            for lec in ruta_def["lecciones"]
        ],
        "simuladores": [dict(sim) for sim in ruta_def["simuladores"]],
        "misiones": [dict(mis) for mis in ruta_def["misiones"]],
        "total_preguntas_banco": len(ruta_def["preguntas_examen"]),
    }
