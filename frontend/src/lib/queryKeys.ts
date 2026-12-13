/**
 * Fábrica central de query keys para TanStack Query.
 *
 * Mantener las keys aquí evita strings opacos (endpoint + querystring) y keys
 * hardcoded duplicadas dispersas por las páginas. Cada grupo expone factories
 * que devuelven tuplas `readonly` estables; los prefijos (p. ej. `notasVenta.all`)
 * permiten invalidar familias completas con `invalidateQueries`.
 */

export const inventarioKeys = {
  stockActualAll: () => ['stock-actual-all'] as const,
  productosInventario: () => ['productos-inventario'] as const,
  producto: (productoId: string) => ['producto', productoId] as const,
  categoriasProducto: () => ['inv-categorias-producto'] as const,
  unidadesMedida: () => ['inv-unidades-medida'] as const,
  kardex: (productoId?: string, fechaDesde?: string, fechaHasta?: string) =>
    ['kardex', productoId, fechaDesde, fechaHasta] as const,
  kardexAll: () => ['kardex'] as const,
  recepciones: () => ['inv-recepciones'] as const,
  entregas: () => ['inv-entregas'] as const,
  valoracion: () => ['inv-valoracion'] as const,
  requisicionesInternas: (estado?: string | null) =>
    ['inv-requisiciones-internas', estado ?? null] as const,
  pasosOperacion: (almacen: string, tipo: string) =>
    ['inv-pasos-operacion', almacen, tipo] as const,
  conteosInventarioAll: () => ['inventario', 'conteos-inventario'] as const,
  conteosInventario: (params?: { estado?: string; ambito?: string; search?: string; page?: number }) =>
    [
      'inventario',
      'conteos-inventario',
      'list',
      params?.page ?? 1,
      params?.estado ?? null,
      params?.ambito ?? null,
      params?.search ?? null,
    ] as const,
};

// ── Inventario: Datos Maestros (variantes, conversiones UM, consignación) ─────
// Prefijo compartido `['inventario-maestros', <recurso>]` para que invalidar la
// familia de un recurso refresque su lista y variantes (filtros) a la vez.
export const inventarioMaestrosKeys = {
  all: () => ['inventario-maestros'] as const,
  variantesAll: () => ['inventario-maestros', 'variantes'] as const,
  variantes: (producto?: string | null) =>
    ['inventario-maestros', 'variantes', 'list', producto ?? null] as const,
  conversionesAll: () => ['inventario-maestros', 'conversiones'] as const,
  conversiones: (producto?: string | null) =>
    ['inventario-maestros', 'conversiones', 'list', producto ?? null] as const,
  consignacionClienteAll: () => ['inventario-maestros', 'consignacion-cliente'] as const,
  consignacionCliente: (cliente?: string | null, estado?: string | null) =>
    ['inventario-maestros', 'consignacion-cliente', 'list', cliente ?? null, estado ?? null] as const,
  consignacionProveedorAll: () => ['inventario-maestros', 'consignacion-proveedor'] as const,
  consignacionProveedor: (proveedor?: string | null, estado?: string | null) =>
    ['inventario-maestros', 'consignacion-proveedor', 'list', proveedor ?? null, estado ?? null] as const,
  reglasAll: () => ['inventario-maestros', 'reglas'] as const,
  reglas: (almacen?: string | null, producto?: string | null) =>
    ['inventario-maestros', 'reglas', 'list', almacen ?? null, producto ?? null] as const,
  evaluacionReabastecimiento: (almacen?: string | null) =>
    ['inventario-maestros', 'reglas', 'evaluacion', almacen ?? null] as const,
  lotesAll: () => ['inventario-maestros', 'lotes'] as const,
  lotes: (filtros?: {
    almacen?: string | null;
    producto?: string | null;
    por_vencer_dias?: number | null;
    solo_con_stock?: boolean | null;
  }) =>
    [
      'inventario-maestros',
      'lotes',
      'list',
      filtros?.almacen ?? null,
      filtros?.producto ?? null,
      filtros?.por_vencer_dias ?? null,
      filtros?.solo_con_stock ?? null,
    ] as const,
};

export const notasVentaKeys = {
  all: () => ['notas-venta'] as const,
  detail: (id: string) => ['notas-venta', id] as const,
};

export const pagosKeys = {
  all: () => ['pagos'] as const,
  porDocumento: (tipoDocumento: string, idDocumento: string) =>
    ['pagos', tipoDocumento, idDocumento] as const,
};

export const pedidosKeys = {
  // Prefijo compartido con la lista paginada (`['pedidos', page]`) para que
  // `invalidateQueries({queryKey: all()})` refresque lista y detalle a la vez.
  all: () => ['pedidos'] as const,
  detail: (id: string) => ['pedidos', 'detail', id] as const,
};

export const almacenesKeys = {
  all: () => ['almacenes'] as const,
  stockUbicacionesAll: () => ['almacenes', 'stock-ubicaciones'] as const,
  stockUbicaciones: (almacen?: string | null, ubicacion?: string | null, producto?: string | null) =>
    ['almacenes', 'stock-ubicaciones', 'list', almacen ?? null, ubicacion ?? null, producto ?? null] as const,
  transferenciasTransitoAll: () => ['almacenes', 'transferencias-transito'] as const,
  transferenciasTransito: (params?: { estado?: string; ambito?: string; search?: string; page?: number }) =>
    [
      'almacenes',
      'transferencias-transito',
      'list',
      params?.page ?? 1,
      params?.estado ?? null,
      params?.ambito ?? null,
      params?.search ?? null,
    ] as const,
};

export const productosKeys = {
  all: () => ['productos'] as const,
  porEmpresa: (empresaId: string) => ['productos', empresaId] as const,
};

// ── Ventas ────────────────────────────────────────────────────────────────────
// Factory jerárquica para los documentos de venta. Cada familia comparte un
// prefijo estable (`['ventas', <recurso>]`) para que `invalidateQueries` sobre el
// prefijo siga afectando a todas las queries hijas (lista, detalle, etc.).
export const ventasKeys = {
  clientes: (empresaId?: string | null) => ['ventas', 'clientes', empresaId ?? null] as const,
  productos: (empresaId?: string | null) => ['ventas', 'productos', empresaId ?? null] as const,
  devoluciones: {
    all: () => ['ventas', 'devoluciones-venta'] as const,
    detail: (id: string) => ['ventas', 'devoluciones-venta', id] as const,
  },
  notasCreditoVenta: {
    all: () => ['ventas', 'notas-credito-venta'] as const,
    detail: (id: string) => ['ventas', 'notas-credito-venta', id] as const,
  },
  notasCreditoFiscal: {
    all: () => ['ventas', 'notas-credito-fiscal'] as const,
    detail: (id: string) => ['ventas', 'notas-credito-fiscal', id] as const,
  },
  notasDebitoFiscal: {
    all: () => ['ventas', 'notas-debito-fiscal'] as const,
    list: (page = 1, estado?: string | null, motivo?: string | null) =>
      ['ventas', 'notas-debito-fiscal', 'list', page, estado ?? null, motivo ?? null] as const,
    detail: (id: string) => ['ventas', 'notas-debito-fiscal', 'detail', id] as const,
  },
  cotizaciones: {
    all: () => ['ventas', 'cotizaciones'] as const,
    detail: (id: string) => ['ventas', 'cotizaciones', id] as const,
  },
  reglasPrecio: {
    all: () => ['ventas', 'reglas-precio-dinamico'] as const,
    list: (
      empresaId?: string | null,
      filtros?: { tipo_factor?: string; modo_calculo?: string; activo?: string; search?: string; page?: number },
    ) =>
      [
        'ventas',
        'reglas-precio-dinamico',
        'list',
        empresaId ?? null,
        filtros?.tipo_factor ?? null,
        filtros?.modo_calculo ?? null,
        filtros?.activo ?? null,
        filtros?.search ?? null,
        filtros?.page ?? 1,
      ] as const,
  },
};

// ── Listas de Precio (ventas) ─────────────────────────────────────────────────
// Prefijo compartido `['listas-precio', ...]` para que invalidar la familia
// refresque la lista de listas y los detalles (precios) de cada una a la vez.
export const listasPrecioKeys = {
  all: () => ['listas-precio'] as const,
  list: (search?: string | null) => ['listas-precio', 'list', search ?? null] as const,
  detalles: (listaId: string) => ['listas-precio', 'detalles', listaId] as const,
};

// ── Comisiones de ventas ──────────────────────────────────────────────────────
// Prefijo compartido `['comisiones', ...]` para que invalidar la familia
// refresque esquemas, overrides por categoría, devengadas y el resumen a la vez.
export const comisionesKeys = {
  all: () => ['comisiones'] as const,
  esquemas: () => ['comisiones', 'esquemas'] as const,
  categorias: (esquemaId: string) => ['comisiones', 'categorias', esquemaId] as const,
  devengadas: (params?: Record<string, string | undefined>) =>
    ['comisiones', 'devengadas', params ?? null] as const,
  resumen: (params?: Record<string, string | undefined>) =>
    ['comisiones', 'resumen', params ?? null] as const,
};

// ── CxC (Cuentas por Cobrar) ──────────────────────────────────────────────────
export const cxcKeys = {
  carteraDashboard: () => ['cxc', 'cartera', 'dashboard'] as const,
  carteraAll: () => ['cxc', 'cartera'] as const,
  tasasHoy: () => ['cxc', 'tasas', 'hoy'] as const,
  tasasAll: () => ['cxc', 'tasas'] as const,
  acuerdos: (estado?: string | null) => ['cxc', 'acuerdos', estado ?? null] as const,
  acuerdosAll: () => ['cxc', 'acuerdos'] as const,
  cuentas: (page?: number) => ['cxc', 'cuentas', page ?? 1] as const,
  cuentasAll: () => ['cxc', 'cuentas'] as const,
};

// ── CRM (maestro de Clientes) ─────────────────────────────────────────────────
// Prefijo compartido `['crm', 'clientes']` para que invalidar la familia refresque
// la lista y los detalles (contactos, direcciones, crédito, historial) a la vez.
export const crmKeys = {
  clientesAll: () => ['crm', 'clientes'] as const,
  clientes: (empresaId?: string | null, search?: string | null) =>
    ['crm', 'clientes', 'list', empresaId ?? null, search ?? null] as const,
  cliente: (id: string) => ['crm', 'clientes', 'detail', id] as const,
  contactos: (clienteId: string) => ['crm', 'clientes', 'contactos', clienteId] as const,
  direcciones: (clienteId: string) => ['crm', 'clientes', 'direcciones', clienteId] as const,
  creditoDisponible: (clienteId: string) =>
    ['crm', 'clientes', 'credito-disponible', clienteId] as const,
  historialVentas: (clienteId: string) =>
    ['crm', 'clientes', 'historial-ventas', clienteId] as const,
  pipelinesAll: (empresaId?: string | null) => ['crm', 'pipelines', empresaId ?? null] as const,
  etapas: (empresaId?: string | null, pipelineId?: string | null) =>
    ['crm', 'etapas', empresaId ?? null, pipelineId ?? null] as const,
  leadsAll: (empresaId?: string | null) => ['crm', 'leads', empresaId ?? null] as const,
  leads: (
    empresaId?: string | null,
    filtros?: {
      pipeline?: string | null;
      etapa?: string | null;
      fuente?: string | null;
      search?: string | null;
    },
  ) =>
    [
      'crm',
      'leads',
      empresaId ?? null,
      'list',
      filtros?.pipeline ?? null,
      filtros?.etapa ?? null,
      filtros?.fuente ?? null,
      filtros?.search ?? null,
    ] as const,
  actividades: (empresaId?: string | null, leadId?: string | null) =>
    ['crm', 'actividades', empresaId ?? null, leadId ?? null] as const,
};

// ── Gestión documental (carpetas, documentos, vínculos, permisos) ─────────────
// Prefijo compartido `['gestion-documental']` para invalidar la familia completa.
export const gestionDocumentalKeys = {
  all: () => ['gestion-documental'] as const,
  carpetas: (empresaId?: string | null, padre?: string | null, search?: string | null) =>
    ['gestion-documental', 'carpetas', empresaId ?? null, padre ?? null, search ?? null] as const,
  documentos: (empresaId?: string | null, carpeta?: string | null, search?: string | null) =>
    ['gestion-documental', 'documentos', empresaId ?? null, carpeta ?? null, search ?? null] as const,
  vinculos: (documentoId: string) => ['gestion-documental', 'vinculos', documentoId] as const,
  permisos: (documentoId: string) => ['gestion-documental', 'permisos', documentoId] as const,
};

// ── Proveedores (maestro de Proveedores) ──────────────────────────────────────
// Prefijo compartido `['proveedores', 'maestro']` para que invalidar la familia
// refresque la lista y los detalles (contactos, cuentas bancarias) a la vez.
export const proveedoresKeys = {
  proveedoresAll: () => ['proveedores', 'maestro'] as const,
  proveedores: (empresaId?: string | null, search?: string | null) =>
    ['proveedores', 'maestro', 'list', empresaId ?? null, search ?? null] as const,
  proveedor: (id: string) => ['proveedores', 'maestro', 'detail', id] as const,
  contactos: (proveedorId: string) =>
    ['proveedores', 'maestro', 'contactos', proveedorId] as const,
  cuentasBancarias: (proveedorId: string) =>
    ['proveedores', 'maestro', 'cuentas-bancarias', proveedorId] as const,
};

// ── Gastos (workflow de aprobación + asiento contable) ────────────────────────
// Prefijo compartido `['gastos', <recurso>]` para que invalidar la familia
// refresque lista, detalle y pendientes a la vez tras aprobar/rechazar.
export const gastosKeys = {
  gastosAll: () => ['gastos', 'gastos'] as const,
  gastos: (empresaId?: string | null, estado?: string | null, search?: string | null) =>
    ['gastos', 'gastos', 'list', empresaId ?? null, estado ?? null, search ?? null] as const,
  gasto: (id: string) => ['gastos', 'gastos', 'detail', id] as const,
  detalles: (gastoId: string) => ['gastos', 'gastos', 'detalles', gastoId] as const,
  categoriasAll: () => ['gastos', 'categorias'] as const,
  categorias: (empresaId?: string | null, search?: string | null) =>
    ['gastos', 'categorias', 'list', empresaId ?? null, search ?? null] as const,
  categoriasActivas: () => ['gastos', 'categorias', 'activas'] as const,
  reembolsosAll: () => ['gastos', 'reembolsos'] as const,
  reembolsos: (empresaId?: string | null, estado?: string | null) =>
    ['gastos', 'reembolsos', 'list', empresaId ?? null, estado ?? null] as const,
};

// ── Despacho (logística de salida con máquina de estados) ─────────────────────
// Prefijo compartido `['despacho', 'despachos']` para que invalidar la familia
// refresque lista, detalle y líneas a la vez tras cada transición de estado.
export const despachoKeys = {
  despachosAll: () => ['despacho', 'despachos'] as const,
  despachos: (empresaId?: string | null, estado?: string | null) =>
    ['despacho', 'despachos', 'list', empresaId ?? null, estado ?? null] as const,
  despacho: (id: string) => ['despacho', 'despachos', 'detail', id] as const,
  detalles: (despachoId: string) => ['despacho', 'despachos', 'detalles', despachoId] as const,
};

// ── Finanzas ──────────────────────────────────────────────────────────────────
export const finanzasKeys = {
  monedas: {
    all: () => ['finanzas', 'monedas'] as const,
    detail: (id: string) => ['finanzas', 'monedas', id] as const,
    activas: () => ['finanzas', 'monedas', 'activas'] as const,
    // Variante "list completa" (?limit=1000) usada por selectores de formularios.
    listFull: () => ['finanzas', 'monedas', 'list-full'] as const,
    empresaActivas: (empresaId?: string | null) =>
      ['finanzas', 'monedas-empresa-activas', empresaId ?? null] as const,
  },
  pagos: {
    porDocumento: (tipoDocumento: string, idDocumento: string) =>
      ['finanzas', 'pagos', tipoDocumento, idDocumento] as const,
  },
  cajasFisicas: {
    all: () => ['finanzas', 'cajas-fisicas'] as const,
    list: (empresaId?: string | null) => ['finanzas', 'cajas-fisicas', empresaId ?? null] as const,
    detail: (id: string) => ['finanzas', 'cajas-fisicas', id] as const,
    virtuales: (id: string) => ['finanzas', 'cajas-fisicas', id, 'cajas-virtuales'] as const,
    datafonos: (id: string) => ['finanzas', 'cajas-fisicas', id, 'datafonos'] as const,
    // Catálogo estático de tipos de caja: fuera del prefijo `cajas-fisicas` para
    // que las invalidaciones por familia no lo refresquen innecesariamente.
    tipoChoices: () => ['finanzas', 'cajas-fisicas-tipo-choices'] as const,
  },
  overridesMetodosPago: {
    all: () => ['finanzas', 'overrides-metodos-pago'] as const,
    list: (empresaId?: string | null) =>
      ['finanzas', 'overrides-metodos-pago', empresaId ?? null] as const,
  },
  metodosPagoEmpresaActivas: (empresaId?: string | null) =>
    ['finanzas', 'metodos-pago-empresa-activas', empresaId ?? null] as const,
  conciliacionContactoAll: () => ['finanzas', 'conciliacion-contacto'] as const,
  conciliacionContacto: (
    contactoId: string,
    tipoOperacion?: 'INGRESO' | 'EGRESO' | '' | null,
  ) =>
    [
      'finanzas',
      'conciliacion-contacto',
      contactoId,
      tipoOperacion || null,
    ] as const,
  asignacionesPagoAll: () => ['finanzas', 'asignaciones-pago'] as const,
};

// ── Compras (workstream F) ────────────────────────────────────────────────────
// Prefijo compartido `['compras', 'ordenes']` para invalidar lista, detalle,
// líneas y recepciones de una OC a la vez tras aprobar/recepcionar/facturar.
export const comprasKeys = {
  ordenesAll: () => ['compras', 'ordenes'] as const,
  ordenes: (page?: number, ambito?: string | null) =>
    ambito
      ? (['compras', 'ordenes', 'list', page ?? 1, ambito] as const)
      : (['compras', 'ordenes', 'list', page ?? 1] as const),
  orden: (id: string) => ['compras', 'ordenes', 'detail', id] as const,
  detalles: (ordenId: string) => ['compras', 'ordenes', 'detalles', ordenId] as const,
  recepciones: (ordenId: string) => ['compras', 'ordenes', 'recepciones', ordenId] as const,
  proveedores: () => ['compras', 'proveedores'] as const,
  costosDestinoAll: () => ['compras', 'costos-destino'] as const,
  costosDestino: (params?: { estado?: string; ambito?: string; search?: string; page?: number }) =>
    [
      'compras',
      'costos-destino',
      'list',
      params?.page ?? 1,
      params?.estado ?? null,
      params?.ambito ?? null,
      params?.search ?? null,
    ] as const,
  facturasCompraAll: () => ['compras', 'facturas-compra'] as const,
  recepcionesMercanciaAll: () => ['compras', 'recepciones-mercancia'] as const,
};

// ── Aprovisionamiento (source-to-PO: requisiciones, RFQ, ofertas) ─────────────
// Prefijo compartido `['aprovisionamiento', <recurso>]` para que invalidar la
// familia de un recurso refresque su lista y los detalles (líneas) a la vez.
export const aprovisionamientoKeys = {
  all: () => ['aprovisionamiento'] as const,
  requisicionesAll: () => ['aprovisionamiento', 'requisiciones'] as const,
  requisiciones: (estado?: string | null) =>
    ['aprovisionamiento', 'requisiciones', 'list', estado ?? null] as const,
  detallesRequisicion: (requisicionId: string) =>
    ['aprovisionamiento', 'requisiciones', 'detalles', requisicionId] as const,
  solicitudesAll: () => ['aprovisionamiento', 'solicitudes'] as const,
  solicitudes: (estado?: string | null) =>
    ['aprovisionamiento', 'solicitudes', 'list', estado ?? null] as const,
  detallesSolicitud: (solicitudId: string) =>
    ['aprovisionamiento', 'solicitudes', 'detalles', solicitudId] as const,
  compararOfertas: (solicitudId: string) =>
    ['aprovisionamiento', 'solicitudes', 'comparar', solicitudId] as const,
  ofertasAll: () => ['aprovisionamiento', 'ofertas'] as const,
  ofertas: (solicitud?: string | null, estado?: string | null) =>
    ['aprovisionamiento', 'ofertas', 'list', solicitud ?? null, estado ?? null] as const,
  detallesOferta: (ofertaId: string) =>
    ['aprovisionamiento', 'ofertas', 'detalles', ofertaId] as const,
};

// ── CxP (Cuentas por Pagar) ───────────────────────────────────────────────────
export const cxpKeys = {
  cuentasAll: () => ['cxp', 'cuentas'] as const,
  cuentas: (page?: number, estado?: string | null) =>
    ['cxp', 'cuentas', page ?? 1, estado ?? null] as const,
  agingAll: () => ['cxp', 'aging'] as const,
  aging: (empresaId?: string | null) => ['cxp', 'aging', empresaId ?? null] as const,
};

// ── RRHH (workstream F) ───────────────────────────────────────────────────────
// Prefijo compartido `['rrhh', 'empleados']` para invalidar lista, detalle y
// la variante por-empresa de una vez tras crear/editar un empleado.
export const rrhhKeys = {
  empleadosAll: () => ['rrhh', 'empleados'] as const,
  empleados: (page?: number) => ['rrhh', 'empleados', 'list', page ?? 1] as const,
  empleado: (id: string) => ['rrhh', 'empleados', 'detail', id] as const,
  empleadosDeEmpresa: (empresaId?: string | null) =>
    ['rrhh', 'empleados', 'empresa', empresaId ?? null] as const,
  cargos: () => ['rrhh', 'cargos'] as const,
};

// ── RRHH: Beneficios y Licencias (catálogo + asignaciones + tipos + licencias) ─
// Prefijo compartido `['beneficios-licencias', <recurso>]` para que invalidar la
// familia de un recurso refresque su lista y variantes (por empleado/estado).
export const beneficiosLicenciasKeys = {
  all: () => ['beneficios-licencias'] as const,
  beneficiosAll: () => ['beneficios-licencias', 'beneficios'] as const,
  beneficios: () => ['beneficios-licencias', 'beneficios', 'list'] as const,
  asignacionesAll: () => ['beneficios-licencias', 'asignaciones'] as const,
  asignaciones: (empleadoId?: number | string | null) =>
    ['beneficios-licencias', 'asignaciones', 'list', empleadoId ?? null] as const,
  tiposAll: () => ['beneficios-licencias', 'tipos-licencia'] as const,
  tipos: () => ['beneficios-licencias', 'tipos-licencia', 'list'] as const,
  licenciasAll: () => ['beneficios-licencias', 'licencias'] as const,
  licencias: (empleadoId?: number | string | null, estado?: string | null) =>
    ['beneficios-licencias', 'licencias', 'list', empleadoId ?? null, estado ?? null] as const,
};

// ── Control de Asistencia (horarios, asignaciones, marcaje, resúmenes) ────────
// Prefijo compartido `['control-asistencia', <recurso>]` para que invalidar la
// familia de un recurso refresque su lista y variantes (activos/hoy) a la vez.
export const controlAsistenciaKeys = {
  horariosAll: () => ['control-asistencia', 'horarios'] as const,
  horarios: (empresaId?: string | null, search?: string | null) =>
    ['control-asistencia', 'horarios', 'list', empresaId ?? null, search ?? null] as const,
  horariosActivos: () => ['control-asistencia', 'horarios', 'activos'] as const,
  asignacionesAll: () => ['control-asistencia', 'asignaciones'] as const,
  asignaciones: (empleadoId?: number | string | null) =>
    ['control-asistencia', 'asignaciones', 'list', empleadoId ?? null] as const,
  registrosAll: () => ['control-asistencia', 'registros'] as const,
  registros: (empleadoId?: number | string | null, fechaInicio?: string | null, fechaFin?: string | null) =>
    [
      'control-asistencia',
      'registros',
      'list',
      empleadoId ?? null,
      fechaInicio ?? null,
      fechaFin ?? null,
    ] as const,
  registrosHoy: (empleadoId?: number | string | null) =>
    ['control-asistencia', 'registros', 'hoy', empleadoId ?? null] as const,
  resumenesAll: () => ['control-asistencia', 'resumenes'] as const,
  resumenes: (empleadoId?: number | string | null, fecha?: string | null, estado?: string | null) =>
    [
      'control-asistencia',
      'resumenes',
      'list',
      empleadoId ?? null,
      fecha ?? null,
      estado ?? null,
    ] as const,
  feriadosAll: () => ['control-asistencia', 'feriados'] as const,
  feriados: (empresaId?: string | null) =>
    ['control-asistencia', 'feriados', 'list', empresaId ?? null] as const,
};

// ── Nómina (workstream F) ─────────────────────────────────────────────────────
// Prefijo compartido `['nomina', 'procesos']` para que procesar invalide lista,
// detalle y recibos del proceso a la vez.
export const nominaKeys = {
  procesosAll: () => ['nomina', 'procesos'] as const,
  procesos: (page?: number) => ['nomina', 'procesos', 'list', page ?? 1] as const,
  proceso: (id: string) => ['nomina', 'procesos', 'detail', id] as const,
  recibos: (procesoId: string) => ['nomina', 'procesos', 'recibos', procesoId] as const,
  periodos: () => ['nomina', 'periodos'] as const,
};

// ── Nómina Extrasalarial + Conceptos (catálogo) ──────────────────────────────
// Prefijo compartido `['nomina-extras', <recurso>]` para que invalidar la familia
// de un recurso refresque su lista y variantes (filtro por tipo / recibos) a la vez.
export const nominaExtrasKeys = {
  all: () => ['nomina-extras'] as const,
  conceptosAll: () => ['nomina-extras', 'conceptos'] as const,
  conceptos: (tipo?: string | null) =>
    ['nomina-extras', 'conceptos', 'list', tipo ?? null] as const,
  procesosAll: () => ['nomina-extras', 'procesos'] as const,
  procesos: () => ['nomina-extras', 'procesos', 'list'] as const,
  recibos: (procesoId: string) => ['nomina-extras', 'procesos', 'recibos', procesoId] as const,
};

// ── Nómina Dual VE (fichas duales, préstamos, dispersiones, arqueo USD) ───────
export const nominaDualKeys = {
  all: () => ['nomina-dual'] as const,
  fichasAll: () => ['nomina-dual', 'fichas'] as const,
  fichas: (params?: { canal?: string; search?: string }) =>
    ['nomina-dual', 'fichas', params?.canal ?? null, params?.search ?? null] as const,
  prestamosAll: () => ['nomina-dual', 'prestamos'] as const,
  prestamos: (params?: { estado?: string; ambito?: string; search?: string }) =>
    ['nomina-dual', 'prestamos', params?.estado ?? null, params?.ambito ?? null, params?.search ?? null] as const,
  dispersionesAll: () => ['nomina-dual', 'dispersiones'] as const,
  dispersiones: (params?: { proceso?: string; canal?: string; estado?: string }) =>
    ['nomina-dual', 'dispersiones', params?.proceso ?? null, params?.canal ?? null, params?.estado ?? null] as const,
  arqueo: (procesoId?: string) => ['nomina-dual', 'arqueo', procesoId ?? null] as const,
  cuotasAll: () => ['nomina-dual', 'cuotas'] as const,
  vacacionesAll: () => ['nomina-dual', 'vacaciones'] as const,
  liquidacionesAll: () => ['nomina-dual', 'liquidaciones'] as const,
};

// ── Manufactura (1.I) ─────────────────────────────────────────────────────────
// Prefijo compartido `['manufactura', 'ordenes']` para que la invalidación por
// familia refresque lista, detalle, etapas y costeo de una OF a la vez.
export const manufacturaKeys = {
  ordenesAll: () => ['manufactura', 'ordenes'] as const,
  ordenes: (page?: number) => ['manufactura', 'ordenes', 'list', page ?? 1] as const,
  orden: (id: string) => ['manufactura', 'ordenes', 'detail', id] as const,
  etapas: (ordenId: string) => ['manufactura', 'ordenes', 'etapas', ordenId] as const,
  costeo: (ordenId: string) => ['manufactura', 'ordenes', 'costeo', ordenId] as const,
  mrp: (ordenId: string, almacenId?: string | null) =>
    ['manufactura', 'ordenes', 'mrp', ordenId, almacenId ?? null] as const,
  listasMateriales: () => ['manufactura', 'listas-materiales'] as const,
};

// ── Manufactura: Datos Maestros (BOM, rutas, centros de trabajo, operaciones) ─
// Prefijo compartido `['manufactura-maestros', <recurso>]` para que invalidar la
// familia de un recurso refresque su lista y los detalles (componentes/pasos).
export const manufacturaMaestrosKeys = {
  all: () => ['manufactura-maestros'] as const,
  bomsAll: () => ['manufactura-maestros', 'boms'] as const,
  componentes: (bomId: string) => ['manufactura-maestros', 'boms', 'componentes', bomId] as const,
  rutasAll: () => ['manufactura-maestros', 'rutas'] as const,
  pasos: (rutaId: string) => ['manufactura-maestros', 'rutas', 'pasos', rutaId] as const,
  centrosAll: () => ['manufactura-maestros', 'centros'] as const,
  operacionesAll: () => ['manufactura-maestros', 'operaciones'] as const,
};

// ── Costos (costeo de producción — complementa Manufactura) ───────────────────
// Prefijo compartido `['costos', <recurso>]` para que invalidar la familia
// refresque lista y detalle de cada entidad a la vez.
export const costosKeys = {
  produccionAll: () => ['costos', 'produccion'] as const,
  produccion: (empresaId?: string | null, ordenId?: string | null) =>
    ['costos', 'produccion', 'list', empresaId ?? null, ordenId ?? null] as const,
  estandarAll: () => ['costos', 'estandar'] as const,
  estandar: (empresaId?: string | null, productoId?: string | null) =>
    ['costos', 'estandar', 'list', empresaId ?? null, productoId ?? null] as const,
  variacionAll: () => ['costos', 'variacion'] as const,
  variacion: (empresaId?: string | null, productoId?: string | null) =>
    ['costos', 'variacion', 'list', empresaId ?? null, productoId ?? null] as const,
};

// ── Contabilidad (workstream F) ───────────────────────────────────────────────
// Prefijo `['contabilidad', …]` por recurso; `asientosAll`/`mapeosAll` permiten
// invalidar la familia completa tras crear cuentas, asientos o mapeos.
export const contabilidadKeys = {
  planCuentas: () => ['contabilidad', 'plan-cuentas'] as const,
  centrosCosto: () => ['contabilidad', 'centros-costo'] as const,
  diariosAll: () => ['contabilidad', 'diarios'] as const,
  diarios: (tipo?: string | null) => ['contabilidad', 'diarios', 'list', tipo ?? null] as const,
  periodosAll: () => ['contabilidad', 'periodos'] as const,
  periodos: (anio?: number | null) => ['contabilidad', 'periodos', 'list', anio ?? null] as const,
  asientosAll: () => ['contabilidad', 'asientos'] as const,
  asientos: (page?: number, filtros?: { estado?: string; ambito?: string; fechaDesde?: string; fechaHasta?: string }) =>
    [
      'contabilidad',
      'asientos',
      'list',
      page ?? 1,
      filtros?.estado ?? null,
      filtros?.fechaDesde ?? null,
      filtros?.fechaHasta ?? null,
      ...(filtros?.ambito ? [filtros.ambito] : []),
    ] as const,
  asiento: (id: string) => ['contabilidad', 'asientos', 'detail', id] as const,
  detallesAsiento: (asientoId: string) => ['contabilidad', 'asientos', 'detalles', asientoId] as const,
  mapeosAll: () => ['contabilidad', 'mapeos'] as const,
  tiposAsiento: () => ['contabilidad', 'tipos-asiento'] as const,
  reportesAll: () => ['contabilidad', 'reportes'] as const,
  balanceComprobacion: (filtros: {
    empresaId: string;
    fechaDesde?: string;
    fechaHasta?: string;
    idDiario?: string;
    incluirUsd?: boolean;
    ambito?: string;
    moneda?: string;
    idCentroCosto?: string;
  }) =>
    [
      'contabilidad',
      'reportes',
      'balance-comprobacion',
      filtros.empresaId,
      filtros.fechaDesde ?? '',
      filtros.fechaHasta ?? '',
      filtros.idDiario ?? '',
      Boolean(filtros.incluirUsd),
      filtros.ambito ?? 'CONSOLIDADO',
      filtros.moneda ?? 'BASE',
      filtros.idCentroCosto ?? '',
    ] as const,
  estadoResultados: (filtros: {
    empresaId: string;
    fechaDesde?: string;
    fechaHasta?: string;
    incluirUsd?: boolean;
    ambito?: string;
    moneda?: string;
    idCentroCosto?: string;
  }) =>
    [
      'contabilidad',
      'reportes',
      'estado-resultados',
      filtros.empresaId,
      filtros.fechaDesde ?? '',
      filtros.fechaHasta ?? '',
      Boolean(filtros.incluirUsd),
      filtros.ambito ?? 'CONSOLIDADO',
      filtros.moneda ?? 'BASE',
      filtros.idCentroCosto ?? '',
    ] as const,
  balanceGeneral: (filtros: {
    empresaId: string;
    fechaCorte?: string;
    incluirUsd?: boolean;
    ambito?: string;
    moneda?: string;
    idCentroCosto?: string;
  }) =>
    [
      'contabilidad',
      'reportes',
      'balance-general',
      filtros.empresaId,
      filtros.fechaCorte ?? '',
      Boolean(filtros.incluirUsd),
      filtros.ambito ?? 'CONSOLIDADO',
      filtros.moneda ?? 'BASE',
      filtros.idCentroCosto ?? '',
    ] as const,
  libroMayorAuxiliar: (filtros: {
    empresaId: string;
    idCuenta?: string;
    idContacto?: string;
    idDiario?: string;
    fechaDesde?: string;
    fechaHasta?: string;
    incluirUsd?: boolean;
    ambito?: string;
    moneda?: string;
    idCentroCosto?: string;
  }) =>
    [
      'contabilidad',
      'reportes',
      'libro-mayor-auxiliar',
      filtros.empresaId,
      filtros.idCuenta ?? '',
      filtros.idContacto ?? '',
      filtros.idDiario ?? '',
      filtros.fechaDesde ?? '',
      filtros.fechaHasta ?? '',
      Boolean(filtros.incluirUsd),
      filtros.ambito ?? 'CONSOLIDADO',
      filtros.moneda ?? 'BASE',
      filtros.idCentroCosto ?? '',
    ] as const,
  contactosSelector: (empresaId?: string | null) =>
    ['contabilidad', 'reportes', 'contactos', empresaId ?? null] as const,
  activosFijosAll: () => ['contabilidad', 'activos-fijos'] as const,
  activosFijos: (empresaId?: string | null, estado?: string) =>
    ['contabilidad', 'activos-fijos', 'list', empresaId ?? null, estado ?? ''] as const,
  depreciacionesAll: () => ['contabilidad', 'depreciaciones-activos'] as const,
};

// ── Tesorería (workstream F) ──────────────────────────────────────────────────
export const tesoreriaKeys = {
  movimientosAll: () => ['tesoreria', 'movimientos-bancarios'] as const,
  movimientos: (page?: number, filtros?: { cuenta?: string; estado?: string }) =>
    [
      'tesoreria',
      'movimientos-bancarios',
      'list',
      page ?? 1,
      filtros?.cuenta ?? null,
      filtros?.estado ?? null,
    ] as const,
  conciliacionesAll: () => ['tesoreria', 'conciliaciones'] as const,
  conciliaciones: (page?: number) => ['tesoreria', 'conciliaciones', 'list', page ?? 1] as const,
  conciliacion: (id: string) => ['tesoreria', 'conciliaciones', 'detail', id] as const,
  operacionesCambioAll: () => ['tesoreria', 'operaciones-cambio'] as const,
  operacionesCambio: (page?: number) => ['tesoreria', 'operaciones-cambio', 'list', page ?? 1] as const,
  cuentasBancarias: (empresaId?: string | null) =>
    ['tesoreria', 'cuentas-bancarias', empresaId ?? null] as const,
  cajas: (empresaId?: string | null) => ['tesoreria', 'cajas', empresaId ?? null] as const,
  extractosAll: () => ['tesoreria', 'extractos-bancarios'] as const,
  extractos: (params?: { empresa?: string | null; cuenta?: string; page?: number }) =>
    [
      'tesoreria',
      'extractos-bancarios',
      'list',
      params?.empresa ?? null,
      params?.page ?? 1,
      params?.cuenta ?? null,
    ] as const,
  saldosConsolidados: (empresaId?: string | null, cuenta?: string | null) =>
    ['tesoreria', 'saldos-consolidados', empresaId ?? null, cuenta ?? null] as const,
  propuestasAll: () => ['tesoreria', 'propuestas-conciliacion'] as const,
  propuestas: (params?: { empresa?: string | null; cuenta?: string; estado?: string; page?: number }) =>
    [
      'tesoreria',
      'propuestas-conciliacion',
      'list',
      params?.empresa ?? null,
      params?.page ?? 1,
      params?.cuenta ?? null,
      params?.estado ?? null,
    ] as const,
  bitacoraPreconciliacion: (params?: { propuesta?: string; accion?: string }) =>
    ['tesoreria', 'propuestas-conciliacion', 'bitacora', params?.propuesta ?? null, params?.accion ?? null] as const,
};

// ── Servicio al Cliente (mesa de ayuda: tickets, interacciones, KB, feedback) ─
// Prefijo compartido `['servicio-cliente', <recurso>]` para que invalidar la
// familia de un recurso refresque su lista y variantes a la vez tras cada acción.
export const servicioClienteKeys = {
  ticketsAll: () => ['servicio-cliente', 'tickets'] as const,
  tickets: (
    empresaId?: string | null,
    estado?: string | null,
    prioridad?: string | null,
    search?: string | null,
  ) =>
    [
      'servicio-cliente',
      'tickets',
      'list',
      empresaId ?? null,
      estado ?? null,
      prioridad ?? null,
      search ?? null,
    ] as const,
  ticket: (id: string) => ['servicio-cliente', 'tickets', 'detail', id] as const,
  interacciones: (ticketId: string) =>
    ['servicio-cliente', 'tickets', 'interacciones', ticketId] as const,
  dashboard: (agenteId?: string | null) =>
    ['servicio-cliente', 'tickets', 'dashboard', agenteId ?? null] as const,
  categoriasAll: () => ['servicio-cliente', 'categorias'] as const,
  categorias: (empresaId?: string | null, search?: string | null) =>
    ['servicio-cliente', 'categorias', 'list', empresaId ?? null, search ?? null] as const,
  categoriasActivas: () => ['servicio-cliente', 'categorias', 'activas'] as const,
  articulosAll: () => ['servicio-cliente', 'articulos'] as const,
  articulos: (empresaId?: string | null, visibilidad?: string | null, search?: string | null) =>
    [
      'servicio-cliente',
      'articulos',
      'list',
      empresaId ?? null,
      visibilidad ?? null,
      search ?? null,
    ] as const,
  feedbackAll: () => ['servicio-cliente', 'feedback'] as const,
  feedback: (empresaId?: string | null, tipo?: string | null) =>
    ['servicio-cliente', 'feedback', 'list', empresaId ?? null, tipo ?? null] as const,
};

// ── Gestión de Aprobaciones (motor configurable: tipos, flujos, solicitudes) ──
// Prefijo compartido `['aprobaciones', <recurso>]`; los `*All` invalidan la
// familia completa de un recurso tras crear/editar/decidir.
export const aprobacionesKeys = {
  tiposAll: () => ['aprobaciones', 'tipos'] as const,
  tipos: (empresaId?: string | null, modulo?: string | null) =>
    ['aprobaciones', 'tipos', 'list', empresaId ?? null, modulo ?? null] as const,
  flujosAll: () => ['aprobaciones', 'flujos'] as const,
  flujos: (tipoId?: string | null) => ['aprobaciones', 'flujos', 'list', tipoId ?? null] as const,
  solicitudesAll: () => ['aprobaciones', 'solicitudes'] as const,
  solicitudes: (tipoId?: string | null, estado?: string | null) =>
    ['aprobaciones', 'solicitudes', 'list', tipoId ?? null, estado ?? null] as const,
  registros: (solicitudId: string) =>
    ['aprobaciones', 'solicitudes', 'registros', solicitudId] as const,
};

// ── Banca Electrónica (cuentas bancarias y lotes de pago VE) ──────────────────
// Prefijos compartidos por familia para invalidar listas y detalles a la vez.
export const bancaElectronicaKeys = {
  cuentasAll: () => ['banca-electronica', 'cuentas'] as const,
  cuentas: (empresaId?: string | null) =>
    ['banca-electronica', 'cuentas', 'list', empresaId ?? null] as const,
  cuenta: (id: string) => ['banca-electronica', 'cuentas', 'detail', id] as const,
  lotesAll: () => ['banca-electronica', 'lotes'] as const,
  lotes: (empresaId?: string | null, tipoLote?: string | null, estado?: string | null) =>
    [
      'banca-electronica',
      'lotes',
      'list',
      empresaId ?? null,
      tipoLote ?? null,
      estado ?? null,
    ] as const,
  lote: (id: string) => ['banca-electronica', 'lotes', 'detail', id] as const,
};

// ── Migración de Datos (plantillas globales + procesos + errores) ─────────────
// Prefijo compartido `['migracion-datos', <recurso>]`; los `*All` invalidan la
// familia completa de un recurso tras crear/editar/eliminar.
export const migracionDatosKeys = {
  plantillasAll: () => ['migracion-datos', 'plantillas'] as const,
  plantillas: (activo?: boolean | null) =>
    ['migracion-datos', 'plantillas', 'list', activo ?? null] as const,
  procesosAll: () => ['migracion-datos', 'procesos'] as const,
  procesos: (empresaId?: string | null, estado?: string | null) =>
    ['migracion-datos', 'procesos', 'list', empresaId ?? null, estado ?? null] as const,
  erroresAll: () => ['migracion-datos', 'errores'] as const,
  errores: (procesoId?: string | null) =>
    ['migracion-datos', 'errores', 'list', procesoId ?? null] as const,
  migrador1ClickFormatos: () => ['migracion-datos', 'migrador-1click', 'formatos'] as const,
};

// ── Personalización (versiones del DSL de personalización por empresa) ────────
// Prefijo compartido `['personalizacion', <recurso>]`; los `*All` invalidan la
// familia completa (activa + historial + lista) tras crear/activar/eliminar.
export const personalizacionKeys = {
  all: () => ['personalizacion'] as const,
  activa: (empresaId?: string | null) =>
    ['personalizacion', 'activa', empresaId ?? null] as const,
  historial: (empresaId?: string | null) =>
    ['personalizacion', 'historial', empresaId ?? null] as const,
  propuestasAll: () => ['personalizacion', 'propuestas'] as const,
  propuestas: (empresaId?: string | null) =>
    ['personalizacion', 'propuestas', empresaId ?? null] as const,
  instanciasAll: () => ['personalizacion', 'instancias'] as const,
  instancias: (empresaId?: string | null, entidad?: string | null) =>
    ['personalizacion', 'instancias', empresaId ?? null, entidad ?? null] as const,
  reportesAll: () => ['personalizacion', 'reportes-dinamicos'] as const,
  reportes: (empresaId?: string | null) =>
    ['personalizacion', 'reportes-dinamicos', 'list', empresaId ?? null] as const,
  catalogoReportes: (empresaId?: string | null) =>
    ['personalizacion', 'reportes-dinamicos', 'catalogo', empresaId ?? null] as const,
  suscripcionesReportesAll: () => ['personalizacion', 'suscripciones-reportes'] as const,
  suscripcionesReportes: (empresaId?: string | null, reporteId?: string | null) =>
    ['personalizacion', 'suscripciones-reportes', empresaId ?? null, reporteId ?? null] as const,
};

// ── Agentes IA (predicciones, sugerencias, métricas del clasificador) ─────────
// Prefijo compartido `['agentes', <recurso>]` para que invalidar una familia
// refresque lista y variantes (sugerencias, métricas) a la vez tras responder/evaluar.
export const agentesKeys = {
  all: () => ['agentes'] as const,
  predicciones: (agente?: string | null, resultado?: string | null) =>
    ['agentes', 'predicciones', 'list', agente ?? null, resultado ?? null] as const,
  prediccionesAll: () => ['agentes', 'predicciones'] as const,
  ejecuciones: (agente?: string | null, estado?: string | null) =>
    ['agentes', 'ejecuciones', 'list', agente ?? null, estado ?? null] as const,
  ejecucionesAll: () => ['agentes', 'ejecuciones'] as const,
  ejecucion: (id: string) => ['agentes', 'ejecuciones', 'detail', id] as const,
  sugerenciasActivas: (limite?: number | null) =>
    ['agentes', 'sugerencias-activas', limite ?? null] as const,
  metricasClasificador: () => ['agentes', 'metricas-clasificador'] as const,
  consumoLlmAll: () => ['agentes', 'consumo-llm'] as const,
  consumoLlm: (filtros?: {
    modelo?: string | null;
    uso?: string | null;
    fecha_desde?: string | null;
    fecha_hasta?: string | null;
  }) =>
    [
      'agentes',
      'consumo-llm',
      'list',
      filtros?.modelo ?? null,
      filtros?.uso ?? null,
      filtros?.fecha_desde ?? null,
      filtros?.fecha_hasta ?? null,
    ] as const,
  consumoLlmResumen: (filtros?: {
    modelo?: string | null;
    uso?: string | null;
    fecha_desde?: string | null;
    fecha_hasta?: string | null;
  }) =>
    [
      'agentes',
      'consumo-llm',
      'resumen',
      filtros?.modelo ?? null,
      filtros?.uso ?? null,
      filtros?.fecha_desde ?? null,
      filtros?.fecha_hasta ?? null,
    ] as const,
  proveedoresLlmAll: () => ['agentes', 'proveedores-llm'] as const,
  proveedoresLlm: (empresaId?: string | null) =>
    ['agentes', 'proveedores-llm', 'list', empresaId ?? null] as const,
  proveedoresCatalogo: () => ['agentes', 'proveedores-llm', 'catalogo'] as const,
  leccionesAll: () => ['agentes', 'lecciones'] as const,
  lecciones: (agente?: string | null) =>
    ['agentes', 'lecciones', 'list', agente ?? null] as const,
  definicionesAll: () => ['agentes', 'definiciones'] as const,
  definiciones: (empresaId?: string | null) =>
    ['agentes', 'definiciones', 'list', empresaId ?? null] as const,
  toolsDisponibles: (empresaId?: string | null) =>
    ['agentes', 'definiciones', 'tools-disponibles', empresaId ?? null] as const,
  autoMejoraDiagnostico: (empresaId?: string | null) =>
    ['agentes', 'auto-mejora', 'diagnostico', empresaId ?? null] as const,
};

// ── Activaciones (eventos en puntos de venta) ────────────────────────────────
export const activacionesKeys = {
  all: () => ['activaciones'] as const,
  calendarios: () => ['activaciones', 'calendarios'] as const,
  recursos: () => ['activaciones', 'recursos'] as const,
  eventos: (estado?: string | null, desde?: string | null, hasta?: string | null) =>
    ['activaciones', 'eventos', estado ?? null, desde ?? null, hasta ?? null] as const,
  eventosAll: () => ['activaciones', 'eventos'] as const,
  disponibilidad: (calendario?: string | null, inicio?: string | null, fin?: string | null) =>
    ['activaciones', 'disponibilidad', calendario ?? null, inicio ?? null, fin ?? null] as const,
};

// ── Bots de Telegram (ingestas, plano de control, usuarios y bitácora) ───────
export const botsKeys = {
  all: () => ['bots'] as const,
  ingestas: (estado?: string | null, kind?: string | null) =>
    ['bots', 'ingestas', estado ?? null, kind ?? null] as const,
  ingestasAll: () => ['bots', 'ingestas'] as const,
  usuarios: () => ['bots', 'usuarios'] as const,
  flota: () => ['bots', 'flota'] as const,
  botDetalle: (codigo: string) => ['bots', 'flota', codigo] as const,
  destinos: () => ['bots', 'destinos'] as const,
  bitacoraAll: () => ['bots', 'bitacora'] as const,
  bitacora: (entidad?: string | null, limite?: number | null) =>
    ['bots', 'bitacora', entidad ?? null, limite ?? null] as const,
};

// ── TMS Logística y Despacho Inteligente (Plan 10 PR-10.10) ──────────────────
export const tmsKeys = {
  all: () => ['tms'] as const,
  zonasAll: () => ['tms', 'zonas'] as const,
  zonas: (search?: string) => ['tms', 'zonas', search ?? null] as const,
  tarifasAll: () => ['tms', 'tarifas'] as const,
  tarifas: (zonaId?: string) => ['tms', 'tarifas', zonaId ?? null] as const,
  vehiculosAll: () => ['tms', 'vehiculos'] as const,
  vehiculos: (estado?: string, search?: string) =>
    ['tms', 'vehiculos', estado ?? null, search ?? null] as const,
  conductoresAll: () => ['tms', 'conductores'] as const,
  conductores: (search?: string) => ['tms', 'conductores', search ?? null] as const,
  rutasAll: () => ['tms', 'rutas'] as const,
  rutas: (estado?: string, search?: string) =>
    ['tms', 'rutas', estado ?? null, search ?? null] as const,
  paradasAll: () => ['tms', 'paradas'] as const,
  paradas: (rutaId?: string) => ['tms', 'paradas', rutaId ?? null] as const,
  torreControl: (empresaId?: string | null) =>
    ['tms', 'torre-control', empresaId ?? null] as const,
  almacenes: (empresaId?: string | null) => ['tms', 'almacenes', empresaId ?? null] as const,
  despachosPendientes: (empresaId?: string | null) =>
    ['tms', 'despachos-pendientes', empresaId ?? null] as const,
  trackingPublico: (token: string) => ['tms', 'tracking-publico', token] as const,
};

// ── Gaps menores (entidades con backend operativo, pantalla nueva) ────────────
// Ubicaciones de almacén · Movimientos internos de fondo · Pagos de terceros ·
// Pagos parafiscales. Prefijo `['gaps-menores', <recurso>]` para invalidar por
// familia tras cada alta/edición/transición.
export const gapsMenoresKeys = {
  all: () => ['gaps-menores'] as const,
  ubicacionesAll: () => ['gaps-menores', 'ubicaciones'] as const,
  ubicaciones: (almacen?: string | null) =>
    ['gaps-menores', 'ubicaciones', 'list', almacen ?? null] as const,
  movimientosInternosAll: () => ['gaps-menores', 'movimientos-internos'] as const,
  movimientosInternos: () => ['gaps-menores', 'movimientos-internos', 'list'] as const,
  pagosTercerosAll: () => ['gaps-menores', 'pagos-terceros'] as const,
  pagosTerceros: (estado?: string | null) =>
    ['gaps-menores', 'pagos-terceros', 'list', estado ?? null] as const,
  pagosParafiscalesAll: () => ['gaps-menores', 'pagos-parafiscales'] as const,
  pagosParafiscales: (estado?: string | null) =>
    ['gaps-menores', 'pagos-parafiscales', 'list', estado ?? null] as const,
};

// ── CxC Lubrikca (subproyecto, perfil 'cobranza') ─────────────────────────────
// Prefijo compartido `['cxc-lubrikca', <recurso>]` para invalidar por familia.
// Los `*All` invalidan la familia completa de un recurso tras crear/editar/borrar.
export const cxcLubrikcaKeys = {
  all: () => ['cxc-lubrikca'] as const,
  descuentosMarcaAll: () => ['cxc-lubrikca', 'descuentos-marca'] as const,
  descuentosBcvAll: () => ['cxc-lubrikca', 'descuentos-bcv'] as const,
  promocionesAll: () => ['cxc-lubrikca', 'promociones'] as const,
  recurrenciaAll: () => ['cxc-lubrikca', 'recurrencia'] as const,
  feriadosAll: () => ['cxc-lubrikca', 'feriados'] as const,
  metodosPagoAll: () => ['cxc-lubrikca', 'metodos-pago'] as const,
  configConciliacionAll: () => ['cxc-lubrikca', 'config-conciliacion'] as const,
  pedidosAll: () => ['cxc-lubrikca', 'pedidos'] as const,
  vinculacionesAll: () => ['cxc-lubrikca', 'vinculaciones'] as const,
  bandejaAll: () => ['cxc-lubrikca', 'bandeja'] as const,
  conciliacionesAll: () => ['cxc-lubrikca', 'conciliaciones'] as const,
  resumen: () => ['cxc-lubrikca', 'conciliaciones', 'resumen'] as const,
};

// ── Notificaciones (centro de notificaciones del usuario) ─────────────────────
// Prefijo compartido `['notificaciones', ...]` para invalidar lista e indicador
// (campana) a la vez tras marcar como leída. El parámetro distingue la vista de
// "solo no leídas" de la vista completa.
export const notificacionesKeys = {
  all: () => ['notificaciones'] as const,
  mis: (soloNoLeidas: boolean) => ['notificaciones', 'mis', soloNoLeidas] as const,
};

// ── Tareas y Proyectos Operativos (Fase B — reemplazo nativo de Asana) ────────
// Todas las keys incluyen `empresaId` en el segundo segmento para aislar el
// caché persistido entre tenants (R-CODE-1) y permitir invalidación jerárquica.
export interface FiltroTareasKey {
  proyecto?: string | null;
  estado?: string | null;
  prioridad?: string | null;
  area?: string | null;
  asignado_a?: string | null;
  vencidas?: boolean | null;
  search?: string | null;
}

export const tareasKeys = {
  all: () => ['tareas'] as const,
  porEmpresa: (empresaId?: string | null) => ['tareas', empresaId ?? null] as const,
  areas: (empresaId?: string | null) => ['tareas', empresaId ?? null, 'areas'] as const,
  proyectos: (empresaId?: string | null, archivado?: boolean | null) =>
    ['tareas', empresaId ?? null, 'proyectos', archivado ?? null] as const,
  miTablero: (empresaId?: string | null) => ['tareas', empresaId ?? null, 'mi-tablero'] as const,
  secciones: (empresaId?: string | null, proyectoId?: string | null) =>
    ['tareas', empresaId ?? null, 'secciones', proyectoId ?? null] as const,
  itemsAll: (empresaId?: string | null) => ['tareas', empresaId ?? null, 'items'] as const,
  items: (empresaId?: string | null, filtros?: FiltroTareasKey) =>
    [
      'tareas',
      empresaId ?? null,
      'items',
      'list',
      filtros?.proyecto ?? null,
      filtros?.estado ?? null,
      filtros?.prioridad ?? null,
      filtros?.area ?? null,
      filtros?.asignado_a ?? null,
      filtros?.vencidas ?? null,
      filtros?.search ?? null,
    ] as const,
  item: (empresaId: string | null | undefined, id: string) =>
    ['tareas', empresaId ?? null, 'items', 'detail', id] as const,
  comentarios: (empresaId: string | null | undefined, tareaId: string) =>
    ['tareas', empresaId ?? null, 'items', 'comentarios', tareaId] as const,
  dependencias: (empresaId: string | null | undefined, tareaId: string) =>
    ['tareas', empresaId ?? null, 'items', 'dependencias', tareaId] as const,
  recurrentes: (empresaId?: string | null) =>
    ['tareas', empresaId ?? null, 'recurrentes'] as const,
  minutas: (empresaId?: string | null) => ['tareas', empresaId ?? null, 'minutas'] as const,
  configuracion: (empresaId?: string | null) =>
    ['tareas', empresaId ?? null, 'configuracion'] as const,
  resumen: (empresaId?: string | null, fecha?: string | null) =>
    ['tareas', empresaId ?? null, 'resumen', fecha ?? null] as const,
  alertas: (empresaId?: string | null) => ['tareas', empresaId ?? null, 'alertas'] as const,
};

export const connectKeys = {
  all: ['connect'] as const,
  publicProfile: (slug: string, uid?: string | null) =>
    ['connect', 'public', slug, uid ?? null] as const,
  miPerfil: (empresaId?: string | null) =>
    ['connect', empresaId ?? null, 'mi-perfil'] as const,
  perfiles: (empresaId?: string | null) =>
    ['connect', empresaId ?? null, 'perfiles'] as const,
  analiticas: (
    empresaId?: string | null,
    filtros?: {
      dias?: number;
      desde?: string | null;
      hasta?: string | null;
      perfilId?: string | null;
    },
  ) =>
    [
      'connect',
      empresaId ?? null,
      'analiticas',
      filtros?.dias ?? 30,
      filtros?.desde ?? null,
      filtros?.hasta ?? null,
      filtros?.perfilId ?? null,
    ] as const,
  tarjetasAll: (empresaId?: string | null) =>
    ['connect', empresaId ?? null, 'tarjetas'] as const,
  tarjetas: (empresaId?: string | null, estado?: string | null, incluirInactivos?: boolean) =>
    ['connect', empresaId ?? null, 'tarjetas', 'list', estado ?? null, Boolean(incluirInactivos)] as const,
};

export const fiscalKeys = {
  all: () => ['fiscal'] as const,
  conceptosIslr: () => ['fiscal', 'conceptos-islr'] as const,
  retencionesIvaAll: () => ['fiscal', 'retenciones-iva'] as const,
  retencionesIva: (
    empresaId?: string | null,
    filtros?: { periodo?: string; estado?: string; tipo_operacion?: string; page?: number },
  ) =>
    [
      'fiscal',
      'retenciones-iva',
      empresaId ?? null,
      filtros?.periodo ?? null,
      filtros?.estado ?? null,
      filtros?.tipo_operacion ?? null,
      filtros?.page ?? 1,
    ] as const,
  retencionesIslrAll: () => ['fiscal', 'retenciones-islr'] as const,
  retencionesIslr: (
    empresaId?: string | null,
    filtros?: { periodo?: string; estado?: string; page?: number },
  ) =>
    [
      'fiscal',
      'retenciones-islr',
      empresaId ?? null,
      filtros?.periodo ?? null,
      filtros?.estado ?? null,
      filtros?.page ?? 1,
    ] as const,
  actividadesMunicipalesAll: () => ['fiscal', 'actividades-municipales'] as const,
  actividadesMunicipales: (empresaId?: string | null, municipio?: string | null) =>
    ['fiscal', 'actividades-municipales', empresaId ?? null, municipio ?? null] as const,
  retencionesMunicipalesAll: () => ['fiscal', 'retenciones-municipales'] as const,
  retencionesMunicipales: (
    empresaId?: string | null,
    filtros?: {
      periodo?: string;
      estado?: string;
      tipo_operacion?: string;
      municipio?: string;
      page?: number;
    },
  ) =>
    [
      'fiscal',
      'retenciones-municipales',
      empresaId ?? null,
      filtros?.periodo ?? null,
      filtros?.estado ?? null,
      filtros?.tipo_operacion ?? null,
      filtros?.municipio ?? null,
      filtros?.page ?? 1,
    ] as const,
  libroArt177: (empresaId?: string | null, periodo?: string | null, desde?: string | null, hasta?: string | null) =>
    ['fiscal', 'libro-art177', empresaId ?? null, periodo ?? null, desde ?? null, hasta ?? null] as const,
  periodos: (empresaId?: string | null) => ['fiscal', 'periodos', empresaId ?? null] as const,
  imprentaDigitalAll: () => ['fiscal', 'imprenta-digital'] as const,
  imprentaDigital: (
    empresaId?: string | null,
    tipoDocumento?: string | null,
    search?: string | null,
    page?: number,
  ) => ['fiscal', 'imprenta-digital', empresaId ?? null, tipoDocumento ?? null, search ?? null, page ?? 1] as const,
};

export const chatterKeys = {
  all: () => ['notificaciones', 'chatter'] as const,
  porDocumento: (tipoDocumento: string, documentoId: string, empresaId?: string | null) =>
    ['notificaciones', 'chatter', tipoDocumento, documentoId, empresaId ?? null] as const,
};

// ── Micro-app Flota Patrimonial (Plan 10 PR-10.11) ────────────────────────────
export const flotaKeys = {
  all: () => ['flota'] as const,
  unidadesAll: (empresaId?: string | null) => ['flota', 'unidades', empresaId ?? null] as const,
  unidades: (empresaId?: string | null, estado?: string | null, search?: string | null) =>
    ['flota', 'unidades', empresaId ?? null, estado ?? null, search ?? null] as const,
  tcoResumen: (empresaId?: string | null, desde?: string | null, hasta?: string | null) =>
    ['flota', 'tco-resumen', empresaId ?? null, desde ?? null, hasta ?? null] as const,
  tcoUnidad: (empresaId?: string | null, unidadId?: string | null) =>
    ['flota', 'tco-unidad', empresaId ?? null, unidadId ?? null] as const,
  combustibleAll: (empresaId?: string | null) => ['flota', 'combustible', empresaId ?? null] as const,
  combustible: (empresaId?: string | null, unidadId?: string | null, soloAlertas?: boolean) =>
    ['flota', 'combustible', empresaId ?? null, unidadId ?? null, Boolean(soloAlertas)] as const,
  mantenimientosAll: (empresaId?: string | null) =>
    ['flota', 'mantenimientos', empresaId ?? null] as const,
  mantenimientos: (empresaId?: string | null, unidadId?: string | null, estado?: string | null) =>
    ['flota', 'mantenimientos', empresaId ?? null, unidadId ?? null, estado ?? null] as const,
  documentosAll: (empresaId?: string | null) => ['flota', 'documentos', empresaId ?? null] as const,
  documentos: (empresaId?: string | null, unidadId?: string | null, estado?: string | null) =>
    ['flota', 'documentos', empresaId ?? null, unidadId ?? null, estado ?? null] as const,
  asignaciones: (empresaId?: string | null, unidadId?: string | null) =>
    ['flota', 'asignaciones', empresaId ?? null, unidadId ?? null] as const,
  odometro: (empresaId?: string | null, unidadId?: string | null) =>
    ['flota', 'odometro', empresaId ?? null, unidadId ?? null] as const,
};

// ── Micro-app Academia Omni 360 (Plan 12 · Ola E) ─────────────────────────────
export const academiaKeys = {
  all: () => ['academia'] as const,
  catalogo: (empresaId?: string | null, incluirInactivas?: boolean) =>
    ['academia', 'catalogo', empresaId ?? null, Boolean(incluirInactivas)] as const,
  tableroEquipo: (empresaId?: string | null) =>
    ['academia', 'tablero-equipo', empresaId ?? null] as const,
  configuracion: (empresaId?: string | null) =>
    ['academia', 'configuracion', empresaId ?? null] as const,
};
