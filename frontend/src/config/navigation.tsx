import type { ReactNode } from 'react';
import { isPaisVE } from '../utils/localizacion';
import SpaceDashboardOutlined from '@mui/icons-material/SpaceDashboardOutlined';
import PointOfSaleOutlined from '@mui/icons-material/PointOfSaleOutlined';
import PeopleAltOutlined from '@mui/icons-material/PeopleAltOutlined';
import Inventory2Outlined from '@mui/icons-material/Inventory2Outlined';
import AccountBalanceWalletOutlined from '@mui/icons-material/AccountBalanceWalletOutlined';
import PrecisionManufacturingOutlined from '@mui/icons-material/PrecisionManufacturingOutlined';
import CalculateOutlined from '@mui/icons-material/CalculateOutlined';
import ShoppingCartOutlined from '@mui/icons-material/ShoppingCartOutlined';
import LocalShippingOutlined from '@mui/icons-material/LocalShippingOutlined';
import DirectionsCarOutlined from '@mui/icons-material/DirectionsCarOutlined';
import PaymentsOutlined from '@mui/icons-material/PaymentsOutlined';
import RequestQuoteOutlined from '@mui/icons-material/RequestQuoteOutlined';
import LocalGasStationOutlined from '@mui/icons-material/LocalGasStationOutlined';
import MenuBookOutlined from '@mui/icons-material/MenuBookOutlined';
import SavingsOutlined from '@mui/icons-material/SavingsOutlined';
import AccountBalanceOutlined from '@mui/icons-material/AccountBalanceOutlined';
import ReceiptLongOutlined from '@mui/icons-material/ReceiptLongOutlined';
import BadgeOutlined from '@mui/icons-material/BadgeOutlined';
import FingerprintOutlined from '@mui/icons-material/FingerprintOutlined';
import BusinessOutlined from '@mui/icons-material/BusinessOutlined';
import GroupOutlined from '@mui/icons-material/GroupOutlined';
import SettingsOutlined from '@mui/icons-material/SettingsOutlined';
import TuneOutlined from '@mui/icons-material/TuneOutlined';
import HubOutlined from '@mui/icons-material/HubOutlined';
import CloudUploadOutlined from '@mui/icons-material/CloudUploadOutlined';
import QrCodeScannerOutlined from '@mui/icons-material/QrCodeScannerOutlined';
import AppsOutlined from '@mui/icons-material/AppsOutlined';
import WorkspacePremiumOutlined from '@mui/icons-material/WorkspacePremiumOutlined';
import SupportAgentOutlined from '@mui/icons-material/SupportAgentOutlined';
import FactCheckOutlined from '@mui/icons-material/FactCheckOutlined';
import FolderOutlined from '@mui/icons-material/FolderOutlined';
import NotificationsOutlined from '@mui/icons-material/NotificationsOutlined';
import AutoAwesomeOutlined from '@mui/icons-material/AutoAwesomeOutlined';
import EventAvailableOutlined from '@mui/icons-material/EventAvailableOutlined';
import AssignmentTurnedInOutlined from '@mui/icons-material/AssignmentTurnedInOutlined';
import ContactPageOutlined from '@mui/icons-material/ContactPageOutlined';
import SchoolOutlined from '@mui/icons-material/SchoolOutlined';
import { isModuleEnabled, isCxcLubrikcaVisible } from './appProfile';

export interface NavItem {
  label: string;
  path: string;
}

export interface NavSection {
  id: string;
  label: string;
  icon: ReactNode;
  /** Ruta directa para secciones sin sub-items (p. ej. Dashboard). */
  path?: string;
  items?: NavItem[];
}

export interface NavOptions {
  /** Si el usuario es el dueño del software (Omni), se muestra el Panel SaaS. */
  esSuperusuarioOmni?: boolean;
  /** Lista de micro-apps activas en la empresa (vacío/null = todas habilitadas). */
  modulosActivos?: string[] | null;
  /** Código ISO del país de la empresa activa (por defecto 'VE'). */
  paisCodigo?: string | null;
  /** Función de traducción opcional (i18next). */
  t?: (key: string, defaultValue: string) => string;
}

/** Secciones base del shell que nunca se ocultan por configuración modular. */
export const CORE_SHELL_MODULES = new Set([
  'core',
  'inicio',
  'dashboard',
  'empresas',
  'usuarios',
  'configuracion',
  'integraciones',
  'notificaciones',
  'admin-saas',
]);

/**
 * Fuente única de verdad de la navegación del ERP.
 * Algunas rutas dependen de la empresa activa, por eso se construye con su id.
 * El Panel SaaS solo se incluye para el proveedor (es_superusuario_omni).
 */
export function buildNavigation(empresaId: string, options: NavOptions = {}): NavSection[] {
  const emp = empresaId || '_';
  const esVE = isPaisVE(options.paisCodigo);
  const tr = options.t ?? ((_key: string, defaultValue: string) => defaultValue);
  const sections: NavSection[] = [
    {
      id: 'inicio',
      label: tr('topbar.aplicaciones', 'Aplicaciones'),
      icon: <AppsOutlined />,
      path: '/inicio',
    },
    {
      id: 'dashboard',
      label: tr('nav.inicio', 'Inicio'),
      icon: <SpaceDashboardOutlined />,
      path: '/dashboard',
    },
    {
      id: 'ventas',
      label: tr('nav.ventas', 'Ventas'),
      icon: <PointOfSaleOutlined />,
      items: [
        { label: 'Punto de Venta (POS)', path: '/pos' },
        { label: 'Cotizaciones', path: '/ventas/cotizaciones' },
        { label: 'Pedidos', path: '/ventas/pedidos' },
        { label: 'Notas de Venta', path: '/ventas/notas-venta' },
        { label: 'Notas de Crédito', path: '/ventas/notas-credito-venta' },
        { label: 'Notas de Crédito Fiscal', path: '/ventas/notas-credito-fiscal' },
        { label: 'Notas de Débito Fiscal', path: '/ventas/notas-debito-fiscal' },
        { label: 'Devoluciones', path: '/ventas/devoluciones-venta' },
        { label: 'Facturas Fiscales', path: '/ventas/facturas-fiscales' },
        { label: 'Listas de Precio', path: '/ventas/listas-precio' },
        { label: 'Precios Dinámicos / Brecha', path: '/ventas/reglas-precio-dinamico' },
        { label: 'Comisiones', path: '/ventas/comisiones' },
        { label: 'Portal Vendedores (SFA)', path: '/ventas/portal-vendedor' },
      ],
    },
    {
      id: 'crm',
      label: 'Clientes (CRM)',
      icon: <PeopleAltOutlined />,
      items: [
        { label: 'Clientes', path: '/crm/clientes' },
        { label: 'Pipeline Kanban', path: '/crm/pipeline' },
      ],
    },
    {
      id: 'connect',
      label: 'Omni Connect',
      icon: <ContactPageOutlined />,
      items: [
        { label: 'Mi perfil digital', path: '/connect/perfil' },
        { label: 'Tarjetas NFC y QR', path: '/connect/tarjetas' },
        { label: 'Analíticas', path: '/connect/analiticas' },
      ],
    },
    {
      id: 'servicio-cliente',
      label: 'Servicio al Cliente',
      icon: <SupportAgentOutlined />,
      items: [
        { label: 'Tickets', path: '/servicio-cliente/tickets' },
        { label: 'Categorías', path: '/servicio-cliente/categorias' },
        { label: 'Base de Conocimiento', path: '/servicio-cliente/base-conocimiento' },
        { label: 'Feedback', path: '/servicio-cliente/feedback' },
      ],
    },
    {
      id: 'escaner',
      label: 'Escáner',
      icon: <QrCodeScannerOutlined />,
      path: '/escaner',
    },
    {
      id: 'inventario',
      label: 'Inventario',
      icon: <Inventory2Outlined />,
      items: [
        { label: 'Dashboard', path: '/inventario' },
        { label: 'Productos', path: '/inventario/productos' },
        { label: 'Stock Actual', path: '/inventario/stock' },
        { label: 'Almacenes', path: '/inventario/almacenes' },
        { label: 'Ubicaciones', path: '/inventario/ubicaciones' },
        { label: 'Recepciones', path: '/inventario/recepciones' },
        { label: 'Entregas', path: '/inventario/entregas' },
        { label: 'Requisiciones Internas', path: '/inventario/requisiciones' },
        { label: 'Transferencias en Tránsito', path: '/inventario/transferencias-transito' },
        { label: 'Conteo Cíclico Dual', path: '/inventario/conteos' },
        { label: 'Ajuste Manual', path: '/inventario/ajustes' },
        { label: 'Valoración', path: '/inventario/valoracion' },
        { label: 'Pasos de Operación', path: '/inventario/pasos-operacion' },
        { label: 'Datos Maestros', path: '/inventario/maestros' },
      ],
    },
    {
      id: 'despacho',
      label: 'Despacho',
      icon: <LocalShippingOutlined />,
      items: [
        { label: 'Despachos', path: '/despacho' },
        { label: 'Torre TMS y Rutas VRP', path: '/despacho/tms' },
        { label: 'Portal Conductores', path: '/despacho/portal-conductor' },
      ],
    },
    {
      id: 'flota',
      label: 'Flota Patrimonial',
      icon: <DirectionsCarOutlined />,
      path: '/flota',
    },
    {
      id: 'manufactura',
      label: 'Manufactura',
      icon: <PrecisionManufacturingOutlined />,
      items: [
        { label: 'Datos Maestros', path: '/manufactura/maestros' },
        { label: 'Órdenes de Producción', path: '/manufactura/ordenes' },
      ],
    },
    {
      id: 'costos',
      label: 'Costos',
      icon: <CalculateOutlined />,
      items: [{ label: 'Costeo de Producción', path: '/costos' }],
    },
    {
      id: 'compras',
      label: 'Compras',
      icon: <ShoppingCartOutlined />,
      items: [
        { label: 'Aprovisionamiento', path: '/compras/aprovisionamiento' },
        { label: 'Órdenes de Compra', path: '/compras/ordenes' },
        { label: 'Costos en Destino y 3-Way', path: '/compras/costos-destino' },
        { label: 'Cuentas por Pagar', path: '/compras/cuentas-por-pagar' },
      ],
    },
    {
      id: 'proveedores',
      label: 'Proveedores',
      icon: <LocalShippingOutlined />,
      items: [{ label: 'Proveedores', path: '/proveedores/proveedores' }],
    },
    {
      id: 'gastos',
      label: 'Gastos',
      icon: <PaymentsOutlined />,
      items: [
        { label: 'Gastos', path: '/gastos' },
        { label: 'Categorías', path: '/gastos/categorias' },
        { label: 'Reembolsos', path: '/gastos/reembolsos' },
      ],
    },
    {
      id: 'finanzas',
      label: 'Finanzas',
      icon: <AccountBalanceWalletOutlined />,
      items: [
        { label: 'Monedas', path: '/finanzas/monedas' },
        { label: 'Tasas de Cambio', path: `/empresas/${emp}/tasas-cambio` },
        { label: 'Métodos de Pago', path: `/empresas/${emp}/metodos-pago` },
        { label: 'Cajas Virtuales', path: `/empresas/${emp}/cajas` },
        { label: 'Cajas Físicas', path: '/finanzas/cajas-fisicas' },
        { label: 'Cuentas Bancarias', path: `/empresas/${emp}/cuentas-bancarias` },
        { label: 'Transacciones', path: `/empresas/${emp}/transacciones-financieras` },
        { label: 'Pagos de Terceros', path: '/finanzas/pagos-terceros' },
        { label: 'Plantillas Maestro', path: '/finanzas/plantillas-maestro' },
        { label: 'Overrides por Sucursal', path: '/finanzas/overrides-metodos-pago' },
      ],
    },
    {
      id: 'contabilidad',
      label: 'Contabilidad',
      icon: <MenuBookOutlined />,
      items: [
        { label: 'Plan de Cuentas', path: '/contabilidad/plan-cuentas' },
        { label: 'Diarios Contables', path: '/contabilidad/diarios' },
        { label: 'Asientos Contables', path: '/contabilidad/asientos' },
        { label: 'Centros de Costo', path: '/contabilidad/centros-costo' },
        { label: 'Activos Fijos', path: '/contabilidad/activos-fijos' },
        { label: 'Períodos y Cierre', path: '/contabilidad/periodos' },
        { label: 'Reportes Financieros', path: '/contabilidad/reportes' },
        { label: 'Mapeos Contables', path: '/contabilidad/mapeos' },
      ],
    },
    {
      id: 'tesoreria',
      label: tr('nav.finanzasTesoreria', 'Tesorería'),
      icon: <SavingsOutlined />,
      items: [
        { label: 'Movimientos Bancarios', path: '/tesoreria/movimientos-bancarios' },
        { label: 'Conciliación Bancaria', path: '/tesoreria/conciliaciones' },
        ...(esVE
          ? [{ label: 'Extractos VE y Pre-conciliación', path: '/tesoreria/extractos-preconciliacion' }]
          : []),
        { label: 'Cambio de Divisa', path: '/tesoreria/cambio-divisa' },
        { label: 'Movimientos Internos', path: '/tesoreria/movimientos-internos' },
      ],
    },
    {
      id: 'banca-electronica',
      label: 'Banca Electrónica',
      icon: <AccountBalanceOutlined />,
      items: [{ label: 'Cuentas Bancarias', path: '/banca-electronica' }],
    },
    {
      id: 'cobranza',
      label: 'Cobranza (CxC)',
      icon: <RequestQuoteOutlined />,
      items: [
        { label: 'Dashboard Cartera', path: '/cobranza/dashboard' },
        { label: 'Cuentas por Cobrar', path: '/cobranza/cuentas' },
        { label: 'Gestiones', path: '/cobranza/gestiones' },
        { label: 'Acuerdos de Pago', path: '/cobranza/acuerdos' },
        { label: 'Agente IA', path: '/cobranza/agente' },
      ],
    },
    {
      id: 'cxc-lubrikca',
      label: 'CxC Lubrikca',
      icon: <LocalGasStationOutlined />,
      items: [
        { label: 'Dashboard', path: '/cxc-lubrikca/dashboard' },
        { label: 'Config del Motor', path: '/cxc-lubrikca/config' },
        { label: 'Captura', path: '/cxc-lubrikca/captura' },
        { label: 'Bandeja', path: '/cxc-lubrikca/bandeja' },
        { label: 'Conciliación', path: '/cxc-lubrikca/conciliacion' },
        { label: 'Cartera', path: '/cxc-lubrikca/cartera' },
      ],
    },
    {
      id: 'rrhh',
      label: tr('nav.rrhh', 'RRHH'),
      icon: <BadgeOutlined />,
      items: [
        { label: 'Empleados', path: '/rrhh/empleados' },
        { label: 'Beneficios y Licencias', path: '/rrhh/beneficios' },
        { label: 'Nómina', path: '/nomina/procesos' },
        ...(esVE ? [{ label: 'Nómina Dual VE', path: '/nomina/dual' }] : []),
        { label: 'Conceptos de Nómina', path: '/nomina/conceptos' },
        { label: 'Nómina Extrasalarial', path: '/nomina/extrasalarial' },
      ],
    },
    {
      id: 'control-asistencia',
      label: 'Control de Asistencia',
      icon: <FingerprintOutlined />,
      items: [{ label: 'Asistencia', path: '/control-asistencia' }],
    },
    {
      id: 'fiscal',
      label: tr('nav.fiscal', 'Fiscal'),
      icon: <ReceiptLongOutlined />,
      items: [
        { label: tr('nav.configuracion', 'Configuración'), path: '/configuracion/fiscal' },
        ...(esVE
          ? [
              { label: 'Libro de Ventas', path: '/fiscal/libro-ventas' },
              { label: 'Libro de Compras', path: '/fiscal/libro-compras' },
              { label: 'Libro Inventario Art. 177', path: '/fiscal/libro-inventario-art177' },
              { label: 'Retenciones IVA / ISLR', path: '/fiscal/retenciones' },
            ]
          : []),
        { label: 'Períodos Fiscales', path: '/fiscal/periodos' },
        ...(esVE
          ? [
              { label: 'Imprenta Digital SENIAT', path: '/fiscal/imprenta-digital' },
              { label: 'Pagos Parafiscales', path: '/fiscal/pagos-parafiscales' },
            ]
          : []),
      ],
    },
    {
      id: 'empresas',
      label: tr('nav.empresas', 'Empresas'),
      icon: <BusinessOutlined />,
      items: [
        { label: 'Listado de Empresas', path: '/empresas' },
        { label: tr('nav.sucursales', 'Sucursales'), path: `/empresas/${emp}/sucursales` },
        { label: 'Departamentos', path: '/departamentos' },
      ],
    },
    {
      id: 'usuarios',
      label: tr('nav.usuarios', 'Usuarios'),
      icon: <GroupOutlined />,
      items: [
        { label: 'Listado de Usuarios', path: `/empresas/${emp}/usuarios` },
        { label: 'Roles', path: '/roles' },
        { label: 'Permisos', path: '/permisos' },
        { label: 'Auditoría', path: '/auditoria' },
      ],
    },
    {
      id: 'gestion-aprobaciones',
      label: 'Aprobaciones',
      icon: <FactCheckOutlined />,
      items: [
        { label: 'Solicitudes', path: '/aprobaciones/solicitudes' },
        { label: 'Configuración', path: '/aprobaciones/configuracion' },
      ],
    },
    {
      id: 'gestion-documental',
      label: 'Documentos',
      icon: <FolderOutlined />,
      items: [{ label: 'Documentos', path: '/gestion-documental/documentos' }],
    },
    {
      id: 'configuracion',
      label: tr('nav.configuracion', 'Configuración'),
      icon: <SettingsOutlined />,
      items: [
        { label: tr('nav.onboardingIa', 'Asistente IA (Día 1)'), path: '/onboarding' },
        { label: 'Tipos de Documento', path: '/configuracion/tipos-documento' },
        { label: 'Parámetros del Sistema', path: '/configuracion/parametros-sistema' },
        { label: 'Catálogos de Valor', path: '/configuracion/catalogos-valor' },
      ],
    },
    {
      id: 'personalizacion',
      label: 'Personalización',
      icon: <TuneOutlined />,
      items: [
        { label: 'Omni Studio IA y DSL', path: '/personalizacion' },
        { label: 'Reportes Dinámicos IA', path: '/reportes-dinamicos' },
      ],
    },
    {
      id: 'integraciones',
      label: 'Integraciones',
      icon: <HubOutlined />,
      items: [{ label: 'Hub de Integraciones', path: '/integraciones' }],
    },
    {
      id: 'migracion-datos',
      label: 'Migración de Datos',
      icon: <CloudUploadOutlined />,
      items: [{ label: 'Migración de Datos', path: '/migracion-datos' }],
    },
    {
      id: 'notificaciones',
      label: 'Notificaciones',
      icon: <NotificationsOutlined />,
      path: '/notificaciones',
    },
    {
      id: 'agentes',
      label: 'Agentes IA',
      icon: <AutoAwesomeOutlined />,
      path: '/agentes',
    },
    {
      id: 'activaciones',
      label: 'Activaciones',
      icon: <EventAvailableOutlined />,
      items: [
        { label: 'Eventos y capacidad', path: '/activaciones' },
        { label: 'Bots de Telegram', path: '/bots' },
      ],
    },
    {
      id: 'tareas',
      label: 'Tareas y Proyectos',
      icon: <AssignmentTurnedInOutlined />,
      path: '/tareas',
    },
    {
      id: 'academia',
      label: tr('nav.academia', 'Academia Omni 360'),
      icon: <SchoolOutlined />,
      path: '/academia',
    },
  ];

  if (options.esSuperusuarioOmni) {
    sections.push({
      id: 'admin-saas',
      label: 'Panel SaaS',
      icon: <WorkspacePremiumOutlined />,
      items: [
        { label: 'Dashboard', path: '/admin-saas' },
        { label: 'Tenants', path: '/admin-saas/tenants' },
        { label: 'Planes', path: '/admin-saas/planes' },
        { label: 'Suscripciones', path: '/admin-saas/suscripciones' },
        { label: 'Proveedores de integración', path: '/admin-saas/proveedores' },
      ],
    });
  }

  // Perfil de build (D4): el standalone de cobranza oculta los módulos no
  // imprescindibles (ventas, inventario, fiscal, escáner). En 'full' pasa todo.
  // Además, CxC Lubrikca (subproyecto de un cliente) solo se ve para las empresas
  // habilitadas o el admin del sistema (no para toda empresa en el build 'full').
  const activosList = (options.modulosActivos ?? [])
    .map((m) => String(m ?? '').trim().toLowerCase().replace(/_/g, '-'))
    .filter(Boolean);
  const activos = activosList.length > 0 ? new Set(activosList) : null;

  return sections.filter((s) => {
    if (!isModuleEnabled(s.id)) return false;
    if (s.id === 'cxc-lubrikca') {
      return isCxcLubrikcaVisible(empresaId, options.esSuperusuarioOmni ?? false, options.modulosActivos);
    }
    if (activos && !CORE_SHELL_MODULES.has(s.id) && !activos.has(s.id)) {
      return false;
    }
    return true;
  });
}
