import { beforeEach, describe, expect, it, vi } from 'vitest';
import { fireEvent, render, renderHook, screen } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import * as api from '../services/api';
import {
  enviarOnboardingChat,
  getEstadoOnboarding,
  inicializarOperacion,
} from '../services/onboardingService';
import {
  changeUserPassword,
  createUsuario,
  fetchUsuarios,
  updateUsuario,
} from '../services/users';
import {
  createProveedor,
  deactivateProveedor,
  getProveedor,
  getProveedoresAdmin,
  updateProveedor,
} from '../services/integrationHubService';
import { createRol, fetchRol, fetchRoles, updateRol } from '../services/roles';
import {
  createCaja,
  getCajaDetail,
  getCajas,
  getCajaTipoChoices,
  getMovimientosCaja,
  toggleCajaActiva,
  updateCaja,
} from '../services/cajaService';
import {
  aplicarPlantillaRol,
  asignarPermisosRol,
  fetchCatalogoRbac,
  fetchMatrizRol,
  fetchMiMatrizRbac,
  guardarMatrizRol,
} from '../services/accessStudio';
import { fetchDepartamentos } from '../services/departamentos';
import {
  clearSession,
  getSessionCajaFisica,
  getSessionDispositivoInfo,
  getSessionPermisos,
  getSessionRoles,
  getSessionUser,
  getSessionUsuarioId,
  setSessionCajaFisica,
  setSessionDispositivoInfo,
  setSessionPermisos,
  setSessionRoles,
  setSessionUser,
} from '../services/session';
import ModuleGuard from '../components/ModuleGuard';
import Topbar from '../components/layout/Topbar';
import MobileBottomNav from '../components/layout/MobileBottomNav';
import Sidebar from '../components/layout/Sidebar';
import AppBreadcrumbs from '../components/layout/AppBreadcrumbs';
import HomePage from '../pages/Core/Home/HomePage';
import AuthenticatedApp from '../AuthenticatedApp';
import { isCxcLubrikcaVisible } from '../config/appProfile';
import { buildNavigation } from '../config/navigation';
import { normalizarSlugModulo, useEmpresaActiva } from '../hooks/useEmpresaActiva';

const mockNavigate = vi.fn();

vi.mock('react-router-dom', async () => {
  const actual = await vi.importActual<typeof import('react-router-dom')>('react-router-dom');
  return {
    ...actual,
    useNavigate: () => mockNavigate,
  };
});

const mockState: {
  token: string | null;
  isLoading: boolean;
  user: {
    id: string;
    username: string;
    first_name: string;
    last_name: string;
    es_superusuario_omni: boolean;
    empresas: Array<{
      id_empresa: string;
      nombre: string;
      nombre_comercial?: string;
      modulos_activos?: string[];
    }>;
  } | null;
} = {
  token: 'tok-test',
  isLoading: false,
  user: {
    id: 'u-1',
    username: 'demo',
    first_name: 'Ana',
    last_name: 'Gómez',
    es_superusuario_omni: false,
    empresas: [
      {
        id_empresa: 'emp-1',
        nombre: 'Distribuidora Uno',
        modulos_activos: [],
      },
    ],
  },
};

const mockLogout = vi.fn();
const mockToggleAssistant = vi.fn();
const mockSetAssistantOpen = vi.fn();

vi.mock('../contexts/AuthContext', () => ({
  useAuth: () => ({
    ...mockState,
    logout: mockLogout,
    refreshUser: vi.fn(),
  }),
}));

vi.mock('../contexts/AssistantContext', () => ({
  useAssistant: () => ({
    open: false,
    toggle: mockToggleAssistant,
    setOpen: mockSetAssistantOpen,
  }),
}));

vi.mock('../components/NotificationBell', () => ({
  default: () => <div data-testid="notif-bell" />,
}));

vi.mock('../components/layout/AppLayout', async () => {
  const { Outlet } = await import('react-router-dom');
  return {
    default: () => (
      <div data-testid="app-layout-mock">
        <Outlet />
      </div>
    ),
  };
});

vi.mock('../pages/Core/Login/LoginPage', () => ({
  default: () => <div data-testid="login-page" />,
}));
vi.mock('../pages/Core/Signup/SignupPage', () => ({
  default: () => <div data-testid="signup-page" />,
}));
vi.mock('../pages/Ventas/POS/PosPage', () => ({
  default: () => <div data-testid="pos-page" />,
}));

vi.mock('../routes/coreRoutes', async () => {
  const { Route } = await import('react-router-dom');
  return { coreRoutes: () => <Route path="/onboarding" element={<div data-testid="route-onboarding" />} /> };
});
vi.mock('../routes/configuracionRoutes', async () => {
  const { Route } = await import('react-router-dom');
  return { configuracionRoutes: () => <Route path="/configuracion" element={<div data-testid="route-config" />} /> };
});
vi.mock('../routes/integracionesRoutes', async () => {
  const { Route } = await import('react-router-dom');
  return { integracionesRoutes: () => <Route path="/integraciones" element={<div data-testid="route-integraciones" />} /> };
});
vi.mock('../routes/saasRoutes', async () => {
  const { Route } = await import('react-router-dom');
  return { saasRoutes: () => <Route path="/admin-saas" element={<div data-testid="route-saas" />} /> };
});
vi.mock('../routes/notificacionesRoutes', async () => {
  const { Route } = await import('react-router-dom');
  return { notificacionesRoutes: () => <Route path="/notificaciones" element={<div data-testid="route-notifs" />} /> };
});
vi.mock('../routes/ventasRoutes', async () => {
  const { Route } = await import('react-router-dom');
  return { ventasRoutes: () => <Route path="/ventas/pedidos" element={<div data-testid="route-ventas" />} /> };
});
vi.mock('../routes/finanzasRoutes', async () => {
  const { Route } = await import('react-router-dom');
  return { finanzasRoutes: () => <Route path="/finanzas" element={<div data-testid="route-finanzas" />} /> };
});
vi.mock('../routes/inventarioRoutes', async () => {
  const { Route } = await import('react-router-dom');
  return { inventarioRoutes: () => <Route path="/inventario/productos" element={<div data-testid="route-inventario" />} /> };
});
vi.mock('../routes/fiscalRoutes', async () => {
  const { Route } = await import('react-router-dom');
  return { fiscalRoutes: () => <Route path="/fiscal" element={<div data-testid="route-fiscal" />} /> };
});
vi.mock('../routes/cxcRoutes', async () => {
  const { Route } = await import('react-router-dom');
  return { cxcRoutes: () => <Route path="/cobranza/dashboard" element={<div data-testid="route-cobranza" />} /> };
});
vi.mock('../routes/cxcLubrikcaRoutes', async () => {
  const { Route } = await import('react-router-dom');
  return { cxcLubrikcaRoutes: () => <Route path="/cxc-lubrikca/dashboard" element={<div data-testid="route-cxc-lubrikca" />} /> };
});
vi.mock('../routes/crmRoutes', async () => {
  const { Route } = await import('react-router-dom');
  return { crmRoutes: () => <Route path="/crm" element={<div data-testid="route-crm" />} /> };
});
vi.mock('../routes/connectRoutes', async () => {
  const { Route } = await import('react-router-dom');
  return { connectRoutes: () => <Route path="/connect" element={<div data-testid="route-connect" />} /> };
});
vi.mock('../routes/servicioClienteRoutes', async () => {
  const { Route } = await import('react-router-dom');
  return { servicioClienteRoutes: () => <Route path="/servicio-cliente" element={<div data-testid="route-servicio-cliente" />} /> };
});
vi.mock('../routes/gestionDocumentalRoutes', async () => {
  const { Route } = await import('react-router-dom');
  return { gestionDocumentalRoutes: () => <Route path="/gestion-documental" element={<div data-testid="route-gestion-documental" />} /> };
});
vi.mock('../routes/proveedoresRoutes', async () => {
  const { Route } = await import('react-router-dom');
  return { proveedoresRoutes: () => <Route path="/proveedores" element={<div data-testid="route-proveedores" />} /> };
});
vi.mock('../routes/gastosRoutes', async () => {
  const { Route } = await import('react-router-dom');
  return { gastosRoutes: () => <Route path="/gastos" element={<div data-testid="route-gastos" />} /> };
});
vi.mock('../routes/despachoRoutes', async () => {
  const { Route } = await import('react-router-dom');
  return { despachoRoutes: () => <Route path="/despacho/rutas" element={<div data-testid="route-despacho" />} /> };
});
vi.mock('../routes/flotaRoutes', async () => {
  const { Route } = await import('react-router-dom');
  return { flotaRoutes: () => <Route path="/flota" element={<div data-testid="route-flota" />} /> };
});
vi.mock('../routes/manufacturaRoutes', async () => {
  const { Route } = await import('react-router-dom');
  return { manufacturaRoutes: () => <Route path="/manufactura" element={<div data-testid="route-manufactura" />} /> };
});
vi.mock('../routes/costosRoutes', async () => {
  const { Route } = await import('react-router-dom');
  return { costosRoutes: () => <Route path="/costos" element={<div data-testid="route-costos" />} /> };
});
vi.mock('../routes/comprasRoutes', async () => {
  const { Route } = await import('react-router-dom');
  return { comprasRoutes: () => <Route path="/compras" element={<div data-testid="route-compras" />} /> };
});
vi.mock('../routes/rrhhRoutes', async () => {
  const { Route } = await import('react-router-dom');
  return { rrhhRoutes: () => <Route path="/rrhh" element={<div data-testid="route-rrhh" />} /> };
});
vi.mock('../routes/controlAsistenciaRoutes', async () => {
  const { Route } = await import('react-router-dom');
  return { controlAsistenciaRoutes: () => <Route path="/control-asistencia" element={<div data-testid="route-control-asistencia" />} /> };
});
vi.mock('../routes/contabilidadRoutes', async () => {
  const { Route } = await import('react-router-dom');
  return { contabilidadRoutes: () => <Route path="/contabilidad/asientos" element={<div data-testid="route-contabilidad" />} /> };
});
vi.mock('../routes/tesoreriaRoutes', async () => {
  const { Route } = await import('react-router-dom');
  return { tesoreriaRoutes: () => <Route path="/tesoreria" element={<div data-testid="route-tesoreria" />} /> };
});
vi.mock('../routes/escanerRoutes', async () => {
  const { Route } = await import('react-router-dom');
  return { escanerRoutes: () => <Route path="/escaner" element={<div data-testid="route-escaner" />} /> };
});
vi.mock('../routes/aprobacionesRoutes', async () => {
  const { Route } = await import('react-router-dom');
  return { aprobacionesRoutes: () => <Route path="/aprobaciones" element={<div data-testid="route-aprobaciones" />} /> };
});
vi.mock('../routes/bancaElectronicaRoutes', async () => {
  const { Route } = await import('react-router-dom');
  return { bancaElectronicaRoutes: () => <Route path="/banca-electronica" element={<div data-testid="route-banca-electronica" />} /> };
});
vi.mock('../routes/migracionDatosRoutes', async () => {
  const { Route } = await import('react-router-dom');
  return { migracionDatosRoutes: () => <Route path="/migracion-datos" element={<div data-testid="route-migracion-datos" />} /> };
});
vi.mock('../routes/integracionB2bRoutes', async () => {
  const { Route } = await import('react-router-dom');
  return { integracionB2bRoutes: () => <Route path="/integracion-b2b" element={<div data-testid="route-integracion-b2b" />} /> };
});
vi.mock('../routes/agentesRoutes', async () => {
  const { Route } = await import('react-router-dom');
  return { agentesRoutes: () => <Route path="/agentes" element={<div data-testid="route-agentes" />} /> };
});
vi.mock('../routes/activacionesRoutes', async () => {
  const { Route } = await import('react-router-dom');
  return { activacionesRoutes: () => <Route path="/activaciones" element={<div data-testid="route-activaciones" />} /> };
});
vi.mock('../routes/tareasRoutes', async () => {
  const { Route } = await import('react-router-dom');
  return { tareasRoutes: () => <Route path="/tareas" element={<div data-testid="route-tareas" />} /> };
});
vi.mock('../routes/personalizacionRoutes', async () => {
  const { Route } = await import('react-router-dom');
  return { personalizacionRoutes: () => <Route path="/personalizacion" element={<div data-testid="route-personalizacion" />} /> };
});

describe('Plan 11 Ola 3 — Frontend Module Gating', () => {
  beforeEach(() => {
    window.localStorage.clear();
    mockNavigate.mockReset();
    mockLogout.mockReset();
    mockToggleAssistant.mockReset();
    mockSetAssistantOpen.mockReset();
    mockState.token = 'tok-test';
    mockState.isLoading = false;
    mockState.user = {
      id: 'u-1',
      username: 'demo',
      first_name: 'Ana',
      last_name: 'Gómez',
      es_superusuario_omni: false,
      empresas: [
        {
          id_empresa: 'emp-1',
          nombre: 'Distribuidora Uno',
          modulos_activos: [],
        },
      ],
    };
  });

  it('normaliza slugs y resuelve modulos_activos desde useEmpresaActiva', () => {
    expect(normalizarSlugModulo(' cxc_lubrikca ')).toBe('cxc-lubrikca');
    expect(normalizarSlugModulo(null)).toBe('');

    const { result, rerender } = renderHook(() => useEmpresaActiva());
    expect(result.current.empresaId).toBe('emp-1');
    expect(result.current.modulosActivos).toEqual([]);
    expect(result.current.isModuloActivo('ventas')).toBe(true);
    expect(result.current.isModuloActivo('core')).toBe(true);
    expect(result.current.isModuloActivo('cxc-lubrikca')).toBe(false);

    mockState.user = {
      id: 'u-1',
      username: 'demo',
      first_name: 'Ana',
      last_name: 'Gómez',
      es_superusuario_omni: false,
      empresas: [
        {
          id_empresa: 'emp-1',
          nombre: 'Empresa 1',
          modulos_activos: ['pos'],
        },
        {
          id_empresa: 'emp-2',
          nombre: 'Empresa 2',
          nombre_comercial: 'Comercial Dos',
          modulos_activos: ['despacho', 'cxc_lubrikca'],
        },
      ],
    };
    window.localStorage.setItem('id_empresa', 'emp-2');
    rerender();

    expect(result.current.empresaId).toBe('emp-2');
    expect(result.current.empresaNombre).toBe('Comercial Dos');
    expect(result.current.modulosActivos).toEqual(['despacho', 'cxc-lubrikca']);
    expect(result.current.isModuloActivo('despacho')).toBe(true);
    expect(result.current.isModuloActivo('cxc_lubrikca')).toBe(true);
    expect(result.current.isModuloActivo('ventas')).toBe(false);
    expect(result.current.isModuloActivo('configuracion')).toBe(true);
  });

  it('isCxcLubrikcaVisible y buildNavigation respetan opt-in y restricciones de modulosActivos', () => {
    expect(isCxcLubrikcaVisible('emp-1', false, ['cxc_lubrikca'])).toBe(true);
    expect(isCxcLubrikcaVisible('emp-1', false, ['despacho'])).toBe(false);
    expect(isCxcLubrikcaVisible('emp-1', true, ['despacho'])).toBe(false);

    const sections = buildNavigation('emp-1', {
      esSuperusuarioOmni: false,
      modulosActivos: ['despacho', 'cxc_lubrikca'],
    });
    const ids = sections.map((s) => s.id);
    expect(ids).toContain('despacho');
    expect(ids).toContain('cxc-lubrikca');
    expect(ids).toContain('integraciones');
    expect(ids).toContain('configuracion');
    expect(ids).not.toContain('ventas');
    expect(ids).not.toContain('contabilidad');
  });

  it('ModuleGuard permite hijos activos y bloquea módulo inactivo sin montar componente hijo', () => {
    const childMount = vi.fn();
    function DummyProtected() {
      childMount();
      return <div data-testid="protected-ok">Contenido Ventas</div>;
    }

    mockState.user!.empresas[0].modulos_activos = ['despacho'];

    const { rerender } = render(
      <MemoryRouter>
        <ModuleGuard modulo="ventas" nombreModulo="Ventas y POS">
          <DummyProtected />
        </ModuleGuard>
      </MemoryRouter>,
    );

    expect(childMount).not.toHaveBeenCalled();
    expect(screen.getByText('Módulo no activado')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /Activar módulos/i })).toHaveAttribute('href', '/onboarding');
    expect(screen.getByRole('link', { name: /Ir a configuración/i })).toHaveAttribute(
      'href',
      '/configuracion',
    );

    mockState.user = {
      ...mockState.user!,
      empresas: [
        {
          ...mockState.user!.empresas[0],
          modulos_activos: ['ventas'],
        },
      ],
    };
    rerender(
      <MemoryRouter>
        <ModuleGuard modulo="ventas" nombreModulo="Ventas y POS">
          <DummyProtected />
        </ModuleGuard>
      </MemoryRouter>,
    );
    expect(childMount).toHaveBeenCalledTimes(1);
    expect(screen.getByTestId('protected-ok')).toBeInTheDocument();
  });

  it('ModuleGuard soporta rutas Outlet anidadas cuando el módulo está inactivo', () => {
    mockState.user!.empresas[0].modulos_activos = ['inventario'];
    render(
      <MemoryRouter initialEntries={['/contabilidad/asientos']}>
        <Routes>
          <Route element={<ModuleGuard modulo="contabilidad" nombreModulo="Contabilidad" />}>
            <Route path="/contabilidad/asientos" element={<div>Asientos</div>} />
          </Route>
        </Routes>
      </MemoryRouter>,
    );
    expect(screen.getByTestId('module-guard-blocked-contabilidad')).toBeInTheDocument();
    expect(screen.queryByText('Asientos')).not.toBeInTheDocument();
  });

  it('Topbar, MobileBottomNav, Sidebar, AppBreadcrumbs y HomePage filtran y responden acciones', () => {
    mockState.user!.empresas[0].modulos_activos = ['despacho'];
    const onMore = vi.fn();

    render(
      <MemoryRouter initialEntries={['/despacho/rutas']}>
        <Topbar onMenuClick={vi.fn()} sidebarWidth={240} isMobile={false} />
        <Sidebar collapsed={false} />
        <AppBreadcrumbs />
        <HomePage />
        <MobileBottomNav onMore={onMore} />
      </MemoryRouter>,
    );

    expect(screen.queryByLabelText('Escáner')).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Ventas' })).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'CxC' })).not.toBeInTheDocument();

    fireEvent.click(screen.getByLabelText('Aplicaciones'));
    expect(mockNavigate).toHaveBeenCalledWith('/inicio');

    fireEvent.click(screen.getByRole('button', { name: 'Más' }));
    expect(onMore).toHaveBeenCalledTimes(1);
    fireEvent.click(screen.getByRole('button', { name: 'IA' }));
    expect(mockToggleAssistant).toHaveBeenCalled();

    // Menú de usuario en Topbar (perfil / cambiar / logout)
    fireEvent.click(screen.getByLabelText('Cuenta'));
    fireEvent.click(screen.getByText('Mi perfil'));
    expect(mockNavigate).toHaveBeenCalledWith('/empresas/emp-1/usuarios/u-1');
    fireEvent.click(screen.getByLabelText('Cuenta'));
    fireEvent.click(screen.getByText('Cambiar empresa/sucursal'));
    expect(mockLogout).toHaveBeenCalledTimes(1);
    fireEvent.click(screen.getByLabelText('Cuenta'));
    fireEvent.click(screen.getByText('Cerrar sesión'));
    expect(mockLogout).toHaveBeenCalledTimes(2);

    // Autocomplete búsqueda global en Topbar
    const searchInput = screen.getByPlaceholderText('Buscar módulo…');
    fireEvent.change(searchInput, { target: { value: 'Hub' } });
    fireEvent.click(screen.getByText('Hub de Integraciones'));
    expect(mockNavigate).toHaveBeenCalledWith('/integraciones');

    // HomePage tiles y Asistente IA
    fireEvent.click(screen.getByText(/Pregúntale a Omni/i));
    expect(mockSetAssistantOpen).toHaveBeenCalledWith(true);
  });

  it('Sidebar colapsado navega al primer item y expandido alterna grupos', () => {
    mockState.user!.empresas[0].modulos_activos = ['despacho'];
    const onNav = vi.fn();
    const { unmount } = render(
      <MemoryRouter initialEntries={['/dashboard']}>
        <Sidebar collapsed={true} onNavigate={onNav} />
      </MemoryRouter>,
    );
    const buttons = screen.getAllByRole('button');
    fireEvent.click(buttons[0]);
    expect(mockNavigate).toHaveBeenCalled();
    unmount();

    render(
      <MemoryRouter initialEntries={['/dashboard']}>
        <Sidebar collapsed={false} onNavigate={onNav} />
      </MemoryRouter>,
    );
    fireEvent.click(screen.getByText('Configuración'));
    fireEvent.click(screen.getByText('Asistente IA (Día 1)'));
    expect(mockNavigate).toHaveBeenCalledWith('/onboarding');
  });

  it('Topbar muestra Escáner cuando está activo y MobileBottomNav navega por pestañas activas', () => {
    mockState.user!.empresas[0].modulos_activos = ['escaner', 'ventas', 'cobranza'];
    render(
      <MemoryRouter initialEntries={['/ventas/pedidos']}>
        <Topbar onMenuClick={vi.fn()} sidebarWidth={240} isMobile={false} />
        <MobileBottomNav onMore={vi.fn()} />
      </MemoryRouter>,
    );

    fireEvent.click(screen.getByLabelText('Escáner'));
    expect(mockNavigate).toHaveBeenCalledWith('/escaner');

    fireEvent.click(screen.getByRole('button', { name: 'Ventas' }));
    expect(mockNavigate).toHaveBeenCalledWith('/ventas/pedidos');
  });

  it('AuthenticatedApp bloquea módulos inactivos, permite activos y mantiene accesibles integraciones/onboarding', () => {
    mockState.isLoading = true;
    const { rerender } = render(
      <MemoryRouter initialEntries={['/ventas/pedidos']}>
        <AuthenticatedApp />
      </MemoryRouter>,
    );
    expect(screen.getByText('Cargando…')).toBeInTheDocument();

    mockState.isLoading = false;
    mockState.user!.empresas[0].modulos_activos = ['despacho'];

    rerender(
      <MemoryRouter initialEntries={['/ventas/pedidos']}>
        <AuthenticatedApp />
      </MemoryRouter>,
    );
    expect(screen.getByTestId('module-guard-blocked-ventas')).toBeInTheDocument();

    render(
      <MemoryRouter initialEntries={['/pos']}>
        <AuthenticatedApp />
      </MemoryRouter>,
    );
    expect(screen.getAllByTestId('module-guard-blocked-ventas').length).toBeGreaterThan(0);

    render(
      <MemoryRouter initialEntries={['/integraciones']}>
        <AuthenticatedApp />
      </MemoryRouter>,
    );
    expect(screen.getByTestId('route-integraciones')).toBeInTheDocument();

    render(
      <MemoryRouter initialEntries={['/despacho/rutas']}>
        <AuthenticatedApp />
      </MemoryRouter>,
    );
    expect(screen.getByTestId('route-despacho')).toBeInTheDocument();
  });

  it('onboardingService llama los endpoints correctos', async () => {
    const getSpy = vi.spyOn(api, 'get').mockResolvedValueOnce({ empresa_id: 'emp-1' });
    const postSpy = vi.spyOn(api, 'post').mockResolvedValue({ ok: true });

    await getEstadoOnboarding('emp-1');
    expect(getSpy).toHaveBeenCalledWith('/core/empresas/emp-1/estado-onboarding/');

    await inicializarOperacion('emp-1', { modulos_activos: ['ventas'] });
    expect(postSpy).toHaveBeenCalledWith('/core/empresas/emp-1/inicializar-operacion/', {
      modulos_activos: ['ventas'],
    });

    await enviarOnboardingChat('emp-1', { mensajes: [{ role: 'user', content: 'solo pos' }] });
    expect(postSpy).toHaveBeenCalledWith('/core/empresas/emp-1/onboarding-chat/', {
      mensajes: [{ role: 'user', content: 'solo pos' }],
    });
  });

  it('users y integrationHubService admin cubren endpoints restantes', async () => {
    const getSpy = vi.spyOn(api, 'get').mockResolvedValueOnce([]).mockResolvedValueOnce({ results: [] }).mockResolvedValueOnce({ id_proveedor: 'p1' });
    const postSpy = vi.spyOn(api, 'post').mockResolvedValue({ ok: true });
    const putSpy = vi.spyOn(api, 'put').mockResolvedValue({ ok: true });
    const patchSpy = vi.spyOn(api, 'patch').mockResolvedValue({ ok: true });
    const fetchTextSpy = vi.spyOn(api, 'fetchText').mockResolvedValue('');

    await fetchUsuarios('emp-1');
    await createUsuario({ username: 'u2', email: 'u2@test.local' });
    await updateUsuario('u-1', { first_name: 'Ana' });
    await changeUserPassword('old', 'new');
    expect(getSpy).toHaveBeenCalledWith('/core/usuarios/?id_empresa=emp-1');
    expect(postSpy).toHaveBeenCalledWith('/core/usuarios/', { username: 'u2', email: 'u2@test.local' });
    expect(putSpy).toHaveBeenCalledWith('/core/usuarios/u-1/', { first_name: 'Ana' });
    expect(postSpy).toHaveBeenCalledWith('/core/usuarios/change_password/', {
      old_password: 'old',
      new_password: 'new',
    });

    await getProveedoresAdmin(true);
    await getProveedor('p1');
    await createProveedor({ codigo: 'rest', nombre: 'REST', capacidades: [] } as never);
    await updateProveedor('p1', { nombre: 'REST 2' });
    await deactivateProveedor('p1');
    expect(patchSpy).toHaveBeenCalledWith('/integration-hub/proveedores/p1/', { nombre: 'REST 2' });
    expect(fetchTextSpy).toHaveBeenCalledWith('/integration-hub/proveedores/p1/', { method: 'DELETE' });
  });

  it('roles, cajaService y accessStudio llaman endpoints esperados', async () => {
    const getSpy = vi.spyOn(api, 'get').mockResolvedValue({});
    const postSpy = vi.spyOn(api, 'post').mockResolvedValue({});
    const putSpy = vi.spyOn(api, 'put').mockResolvedValue({});
    const patchSpy = vi.spyOn(api, 'patch').mockResolvedValue({});

    await fetchRoles();
    await fetchRol('r1');
    await createRol({ nombre_rol: 'Vendedor' });
    await updateRol('r1', { nombre_rol: 'Supervisor' });

    await getCajaTipoChoices();
    await getCajas('emp-1', { estado: 'ACTIVA' });
    await createCaja('emp-1', { nombre: 'Caja 1' });
    await updateCaja('c1', { nombre: 'Caja 1B' });
    await toggleCajaActiva('c1', false);
    await getCajaDetail('c1');
    await getMovimientosCaja('c1', { tipo: 'INGRESO' });

    await fetchCatalogoRbac();
    await fetchMiMatrizRbac('emp-1');
    await fetchMatrizRol('r1', 'emp-1');
    await guardarMatrizRol('r1', { id_empresa: 'emp-1', politicas: [] });
    await aplicarPlantillaRol('r1', 'VENTAS', 'emp-1');
    await asignarPermisosRol('r1', ['p1']);
    await fetchDepartamentos();

    expect(getSpy).toHaveBeenCalledWith('/core/departamentos/');
    expect(postSpy).toHaveBeenCalledWith('/core/roles/r1/asignar-permisos/', { permisos_ids: ['p1'] });
    expect(putSpy).toHaveBeenCalled();
    expect(patchSpy).toHaveBeenCalledWith('/finanzas/cajas/c1/', { activo: false });
  });

  it('AppBreadcrumbs renderiza /dashboard como inicio simple y AuthenticatedApp permite cxc-lubrikca si está activo', () => {
    mockState.user = {
      ...mockState.user!,
      empresas: [
        {
          ...mockState.user!.empresas[0],
          modulos_activos: ['cxc-lubrikca'],
        },
      ],
    };
    render(
      <MemoryRouter initialEntries={['/dashboard']}>
        <AppBreadcrumbs />
      </MemoryRouter>,
    );
    expect(screen.getByText('Inicio')).toBeInTheDocument();

    render(
      <MemoryRouter initialEntries={['/cxc-lubrikca/dashboard']}>
        <AuthenticatedApp />
      </MemoryRouter>,
    );
    expect(screen.getByTestId('route-cxc-lubrikca')).toBeInTheDocument();

    // session getters/setters
    setSessionUser({ id: 'u-99' } as never);
    setSessionRoles([{ id: 1, name: 'Admin' }]);
    setSessionPermisos(['ventas.ver']);
    setSessionCajaFisica({ id_caja_fisica: 'c1', nombre: 'Caja 1', tipo_caja: 'VENTA' });
    setSessionDispositivoInfo({ id_dispositivo: 'd1' } as never);
    expect(getSessionUser()?.id).toBe('u-99');
    expect(getSessionUsuarioId()).toBe('u-99');
    expect(getSessionRoles()).toHaveLength(1);
    expect(getSessionPermisos()).toEqual(['ventas.ver']);
    expect(getSessionCajaFisica()?.id_caja_fisica).toBe('c1');
    expect(getSessionDispositivoInfo()).not.toBeNull();
    clearSession();
    expect(getSessionUsuarioId()).toBe('');
  });
});
