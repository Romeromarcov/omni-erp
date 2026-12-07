import React from 'react';
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, fireEvent, cleanup } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter } from 'react-router-dom';
import i18n from '../i18n';

const mockNavigate = vi.fn();
const mockToggleAssistant = vi.fn();
const mockLogout = vi.fn();

const mockEmpresaVE = {
  id_empresa: 'emp-ve-1',
  nombre_legal: 'Distribuidora Venezuela C.A.',
  nombre_comercial: 'Venezuela CA',
  pais_codigo_iso: 'VE',
  modulos_activos: [],
};

const mockEmpresaCO = {
  id_empresa: 'emp-co-1',
  nombre_legal: 'Distribuidora Colombia S.A.S.',
  nombre_comercial: 'Colombia SAS',
  pais_codigo_iso: 'CO',
  modulos_activos: [],
};

const mockAuthState = {
  user: {
    id: 1,
    username: 'admin',
    email: 'admin@omni.test',
    first_name: 'Ana',
    last_name: 'Pérez',
    es_superusuario_omni: false,
    empresas: [mockEmpresaVE],
  },
  token: 'tok-ola5',
  isLoading: false,
  isOfflineSession: false,
  cajaFisica: null,
  dispositivoInfo: null,
  login: vi.fn(),
  verifyMfaLogin: vi.fn(),
  logout: mockLogout,
  refreshUser: vi.fn(),
  setDispositivoInfo: vi.fn(),
};

vi.mock('react-router-dom', async () => {
  const actual = await vi.importActual<typeof import('react-router-dom')>('react-router-dom');
  return {
    ...actual,
    useNavigate: () => mockNavigate,
  };
});

vi.mock('../contexts/AuthContext', () => ({
  useAuth: () => mockAuthState,
  AuthProvider: ({ children }: { children: React.ReactNode }) => <>{children}</>,
}));

vi.mock('../contexts/AssistantContext', () => ({
  useAssistant: () => ({
    open: false,
    setOpen: vi.fn(),
    toggle: mockToggleAssistant,
  }),
}));

vi.mock('../components/NotificationBell', () => ({
  default: () => <span data-testid="notification-bell" />,
}));

vi.mock('../services/clientesService', () => ({
  clientesService: {
    getAll: vi.fn().mockResolvedValue([]),
    create: vi.fn().mockResolvedValue({}),
    update: vi.fn().mockResolvedValue({}),
    remove: vi.fn().mockResolvedValue(undefined),
  },
  contactosClienteService: { create: vi.fn(), update: vi.fn(), remove: vi.fn() },
  direccionesClienteService: { create: vi.fn(), update: vi.fn(), remove: vi.fn() },
}));

vi.mock('../services/proveedoresService', () => ({
  proveedoresService: {
    getAll: vi.fn().mockResolvedValue([]),
    create: vi.fn().mockResolvedValue({}),
    update: vi.fn().mockResolvedValue({}),
    remove: vi.fn().mockResolvedValue(undefined),
  },
  contactosProveedorService: { create: vi.fn(), update: vi.fn(), remove: vi.fn() },
  cuentasBancariasProveedorService: { create: vi.fn(), update: vi.fn(), remove: vi.fn() },
}));

vi.mock('../services/fiscalService', () => ({
  configuracionFiscalService: {
    get: vi.fn().mockResolvedValue({ contribuyente_iva: true, aplica_igtf: false, tasa_igtf: '0.03' }),
    update: vi.fn().mockResolvedValue({}),
  },
  tasaIVAService: {
    getAll: vi.fn().mockResolvedValue([]),
    create: vi.fn(),
    update: vi.fn(),
    remove: vi.fn(),
  },
  libroService: {
    fetchLibroVentasTxt: vi.fn().mockResolvedValue([]),
    downloadLibroVentasTxt: vi.fn(),
    downloadLibroVentasPdf: vi.fn(),
  },
  imprentaDigitalService: {
    getAll: vi.fn().mockResolvedValue({ results: [], count: 0 }),
    emitir: vi.fn(),
    anular: vi.fn(),
  },
}));

vi.mock('../services/nominaDualService', () => ({
  fichasSalarialesDualService: { list: vi.fn().mockResolvedValue([]) },
  prestamosEmpleadosService: { list: vi.fn().mockResolvedValue([]) },
  nominaDualService: {
    listarDispersiones: vi.fn().mockResolvedValue([]),
    obtenerArqueoEfectivo: vi.fn().mockResolvedValue({ total_usd: '0', desglose: {} }),
  },
  vacacionesIndividualesService: { list: vi.fn().mockResolvedValue([]) },
  liquidacionesEmpleadosService: { list: vi.fn().mockResolvedValue([]) },
}));

vi.mock('../services/nominaService', () => ({
  nominaService: {
    getPeriodos: vi.fn().mockResolvedValue([]),
    getProcesosPaginated: vi.fn().mockResolvedValue({ results: [], count: 0 }),
  },
}));

vi.mock('../services/rrhhService', () => ({
  rrhhService: { getEmpleadosDeEmpresa: vi.fn().mockResolvedValue([]) },
}));

vi.mock('../services/bancaElectronicaService', () => ({
  cuentasBancariasEmpresaService: { getAll: vi.fn().mockResolvedValue([]) },
}));

vi.mock('../services/bancosExtractosService', () => ({
  bancosExtractosService: {
    saldosConsolidados: vi.fn().mockResolvedValue({ total_usd: '0', total_ves: '0', cuentas: [] }),
    listarExtractos: vi.fn().mockResolvedValue({ results: [], count: 0 }),
    listarPropuestas: vi.fn().mockResolvedValue({ results: [], count: 0 }),
  },
}));

vi.mock('../services/tesoreriaService', () => ({
  tesoreriaService: { getCuentasBancarias: vi.fn().mockResolvedValue([]) },
}));

import { buildNavigation } from '../config/navigation';
import { getFiscalProfile, isPaisVE, normalizarPaisCodigo } from '../utils/localizacion';
import { get } from '../services/api';
import { setAppLanguage } from '../i18n/language';
import { FeedbackProvider } from '../contexts/FeedbackContext';
import { fichasSalarialesDualService } from '../services/nominaDualService';
import { bancosExtractosService } from '../services/bancosExtractosService';
import Topbar from '../components/layout/Topbar';
import LoginPage from '../pages/Core/Login/LoginPage';
import ClientesPage from '../pages/CRM/ClientesPage';
import ProveedoresPage from '../pages/Proveedores/ProveedoresPage';
import ConfiguracionFiscalPage from '../pages/Fiscal/ConfiguracionFiscalPage';
import LibroVentasPage from '../pages/Fiscal/LibroVentasPage';
import ImprentaDigitalPage from '../pages/Fiscal/ImprentaDigitalPage';
import NominaDualPage from '../pages/Nomina/NominaDualPage';
import ExtractosPreconciliacionPage from '../pages/Tesoreria/ExtractosPreconciliacionPage';

function renderWithProviders(ui: React.ReactElement) {
  const qc = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={qc}>
      <FeedbackProvider>
        <MemoryRouter>{ui}</MemoryRouter>
      </FeedbackProvider>
    </QueryClientProvider>,
  );
}

describe('Plan 11 Ola 5 — Multi-País (GENERIC/CO/MX/ES/US/VE) e i18n (ES/EN)', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    localStorage.clear();
    setAppLanguage('es', i18n);
    mockAuthState.user.empresas = [mockEmpresaVE];
    localStorage.setItem('id_empresa', mockEmpresaVE.id_empresa);
  });

  afterEach(() => {
    cleanup();
    setAppLanguage('es', i18n);
  });

  it('normaliza códigos de país y valida identificadores fiscales para VE, CO, MX, ES, US y GENERIC', () => {
    expect(normalizarPaisCodigo(undefined)).toBe('VE');
    expect(normalizarPaisCodigo('GEN')).toBe('GENERIC');
    expect(normalizarPaisCodigo('GENERIC')).toBe('GENERIC');
    expect(isPaisVE('VE')).toBe(true);
    expect(isPaisVE('CO')).toBe(false);
    expect(isPaisVE('GENERIC')).toBe(false);

    const ve = getFiscalProfile('VE');
    expect(ve.etiquetaFiscal).toBe('RIF');
    expect(ve.validarFiscal('J-30543012-5')).toBe(true);
    expect(ve.validarFiscal('X-123')).toBe(false);

    const co = getFiscalProfile('CO');
    expect(co.etiquetaFiscal).toBe('NIT');
    expect(co.validarFiscal('899999068-1')).toBe(true);
    expect(co.validarFiscal('899999068-9')).toBe(false);

    const mx = getFiscalProfile('MX');
    expect(mx.etiquetaFiscal).toBe('RFC');
    expect(mx.validarFiscal('XAXX010101000')).toBe(true);
    expect(mx.validarFiscal('INVALIDO')).toBe(false);

    const es = getFiscalProfile('ES');
    expect(es.etiquetaFiscal).toBe('NIF/CIF');
    expect(es.validarFiscal('A58818501')).toBe(true);
    expect(es.validarFiscal('12345678Z')).toBe(true);
    expect(es.validarFiscal('12345678A')).toBe(false);

    const us = getFiscalProfile('US');
    expect(us.etiquetaFiscal).toBe('EIN/Tax ID');
    expect(us.validarFiscal('12-3456789')).toBe(true);
    expect(us.validarFiscal('00-1234567')).toBe(false);

    const gen = getFiscalProfile('GENERIC');
    expect(gen.etiquetaFiscal).toBe('ID Fiscal');
    expect(gen.validarFiscal('TAX-INTL-2026')).toBe(true);
    expect(gen.validarFiscal('AB')).toBe(false);
  });

  it('filtra menú VE-only (SENIAT, Imprenta Digital, Nómina Dual VE, Extractos VE) fuera de VE y los mantiene en VE', () => {
    const navVe = buildNavigation('emp-ve-1', { paisCodigo: 'VE' });
    const fiscalVe = navVe.find((s) => s.id === 'fiscal')?.items ?? [];
    expect(fiscalVe.some((i) => i.path === '/fiscal/libro-ventas')).toBe(true);
    expect(fiscalVe.some((i) => i.path === '/fiscal/imprenta-digital')).toBe(true);
    expect(navVe.find((s) => s.id === 'rrhh')?.items?.some((i) => i.path === '/nomina/dual')).toBe(true);
    expect(
      navVe.find((s) => s.id === 'tesoreria')?.items?.some((i) => i.path === '/tesoreria/extractos-preconciliacion'),
    ).toBe(true);

    for (const pais of ['CO', 'MX', 'ES', 'US', 'GENERIC', 'GEN']) {
      const navIntl = buildNavigation('emp-intl', { paisCodigo: pais });
      const fiscalIntl = navIntl.find((s) => s.id === 'fiscal')?.items ?? [];
      expect(fiscalIntl.some((i) => i.path === '/configuracion/fiscal')).toBe(true);
      expect(fiscalIntl.some((i) => i.path === '/fiscal/periodos')).toBe(true);
      expect(fiscalIntl.some((i) => i.path === '/fiscal/libro-ventas')).toBe(false);
      expect(fiscalIntl.some((i) => i.path === '/fiscal/libro-compras')).toBe(false);
      expect(fiscalIntl.some((i) => i.path === '/fiscal/libro-inventario-art177')).toBe(false);
      expect(fiscalIntl.some((i) => i.path === '/fiscal/retenciones')).toBe(false);
      expect(fiscalIntl.some((i) => i.path === '/fiscal/imprenta-digital')).toBe(false);
      expect(fiscalIntl.some((i) => i.path === '/fiscal/pagos-parafiscales')).toBe(false);
      expect(navIntl.find((s) => s.id === 'rrhh')?.items?.some((i) => i.path === '/nomina/dual')).toBe(false);
      expect(
        navIntl
          .find((s) => s.id === 'tesoreria')
          ?.items?.some((i) => i.path === '/tesoreria/extractos-preconciliacion'),
      ).toBe(false);
    }
  });

  it('usa etiqueta fiscal dinámica (NIT) en ClientesPage y ProveedoresPage cuando la empresa es CO', async () => {
    mockAuthState.user.empresas = [mockEmpresaCO];
    localStorage.setItem('id_empresa', mockEmpresaCO.id_empresa);

    renderWithProviders(<ClientesPage />);
    expect(await screen.findByText('NIT')).toBeInTheDocument();
    expect(screen.getByPlaceholderText('Razón social o NIT…')).toBeInTheDocument();
    cleanup();

    renderWithProviders(<ProveedoresPage />);
    expect(await screen.findByText('NIT')).toBeInTheDocument();
    expect(screen.getByPlaceholderText('Razón social o NIT…')).toBeInTheDocument();
  });

  it('oculta IGTF en ConfiguracionFiscalPage y bloquea LibroVentasPage/ImprentaDigitalPage para empresas no-VE', async () => {
    mockAuthState.user.empresas = [mockEmpresaCO];
    localStorage.setItem('id_empresa', mockEmpresaCO.id_empresa);

    renderWithProviders(<ConfiguracionFiscalPage />);
    expect(await screen.findByText('Configuración Fiscal')).toBeInTheDocument();
    expect(screen.queryByTestId('fiscal-igtf-section')).not.toBeInTheDocument();
    expect(screen.queryByText(/SENIAT/i)).not.toBeInTheDocument();
    cleanup();

    renderWithProviders(<LibroVentasPage />);
    expect(await screen.findByTestId('ve-only-guard-alert')).toBeInTheDocument();
    cleanup();

    renderWithProviders(<ImprentaDigitalPage />);
    expect(await screen.findByTestId('ve-only-guard-alert')).toBeInTheDocument();
    cleanup();

    renderWithProviders(<NominaDualPage />);
    expect(await screen.findByTestId('ve-only-guard-alert')).toBeInTheDocument();
    expect(fichasSalarialesDualService.list).not.toHaveBeenCalled();
    cleanup();

    renderWithProviders(<ExtractosPreconciliacionPage />);
    expect(await screen.findByTestId('ve-only-guard-alert')).toBeInTheDocument();
    expect(bancosExtractosService.listarExtractos).not.toHaveBeenCalled();
    cleanup();

    // Restaurando VE vuelve a mostrar IGTF y vistas VE-only
    mockAuthState.user.empresas = [mockEmpresaVE];
    localStorage.setItem('id_empresa', mockEmpresaVE.id_empresa);
    renderWithProviders(<ConfiguracionFiscalPage />);
    expect(await screen.findByTestId('fiscal-igtf-section')).toBeInTheDocument();
    cleanup();

    renderWithProviders(<NominaDualPage />);
    expect(await screen.findByText('Nómina Dual VE & Simulador LOTTT')).toBeInTheDocument();
    expect(screen.queryByTestId('ve-only-guard-alert')).not.toBeInTheDocument();
    cleanup();

    renderWithProviders(<ExtractosPreconciliacionPage />);
    expect(await screen.findByText('Extractos Bancos VE y Pre-conciliación')).toBeInTheDocument();
    expect(screen.queryByTestId('ve-only-guard-alert')).not.toBeInTheDocument();
  });

  it('cambia idioma ES <-> EN desde LanguageSwitcher en Topbar y LoginPage sincronizando <html lang> y Accept-Language', async () => {
    const fetchSpy = vi.spyOn(globalThis, 'fetch').mockImplementation(
      async () =>
        new Response(JSON.stringify({ idioma: 'ok' }), {
          status: 200,
          headers: { 'Content-Type': 'application/json' },
        }),
    );
    try {
      renderWithProviders(
        <>
          <Topbar onMenuClick={vi.fn()} sidebarWidth={240} isMobile={false} />
          <LoginPage />
        </>,
      );

      expect(document.documentElement.lang).toBe('es');
      expect(screen.getByPlaceholderText('Buscar módulo…')).toBeInTheDocument();
      expect(screen.getByRole('heading', { name: 'Iniciar sesión' })).toBeInTheDocument();

      await get('/core/i18n/estado/');
      expect((fetchSpy.mock.calls[0][1]?.headers as Record<string, string>)['Accept-Language']).toBe('es');

      // Cambiar a inglés usando el primer switcher visible en Topbar
      const enButtons = screen.getAllByTestId('lang-option-en');
      fireEvent.click(enButtons[0]);

      expect(localStorage.getItem('lang')).toBe('en');
      expect(document.documentElement.lang).toBe('en');
      expect(await screen.findByPlaceholderText('Search module…')).toBeInTheDocument();
      expect(screen.getByRole('heading', { name: 'Sign in' })).toBeInTheDocument();

      await get('/core/i18n/estado/');
      expect((fetchSpy.mock.calls[1][1]?.headers as Record<string, string>)['Accept-Language']).toBe('en');

      // Volver a español desde el switcher en LoginPage
      const esButtons = screen.getAllByTestId('lang-option-es');
      fireEvent.click(esButtons[1]);

      expect(localStorage.getItem('lang')).toBe('es');
      expect(document.documentElement.lang).toBe('es');
      expect(await screen.findByPlaceholderText('Buscar módulo…')).toBeInTheDocument();
      expect(screen.getByRole('heading', { name: 'Iniciar sesión' })).toBeInTheDocument();

      await get('/core/i18n/estado/');
      expect((fetchSpy.mock.calls[2][1]?.headers as Record<string, string>)['Accept-Language']).toBe('es');
    } finally {
      fetchSpy.mockRestore();
    }
  });
});
