import { describe, expect, it, vi, beforeEach } from 'vitest';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import OnboardingIAPage from '../pages/Core/OnboardingIAPage';
import { buildNavigation } from '../config/navigation';
import * as onboardingService from '../services/onboardingService';

const mockRefreshUser = vi.fn().mockResolvedValue(undefined);

vi.mock('../contexts/AuthContext', () => ({
  useAuth: () => ({
    user: {
      id: '1',
      username: 'admin_test',
      email: 'admin@test.com',
      first_name: 'Admin',
      last_name: 'Test',
      es_superusuario_omni: false,
      empresas: [
        {
          id_empresa: '11111111-1111-1111-1111-111111111111',
          nombre: 'Empresa Demo C.A.',
          modulos_activos: [],
          onboarding_completado: false,
        },
      ],
    },
    refreshUser: mockRefreshUser,
  }),
}));

const BASE_ESTADO: onboardingService.EstadoOnboarding = {
  empresa_id: '11111111-1111-1111-1111-111111111111',
  nombre_empresa: 'Empresa Demo C.A.',
  pais_codigo_iso: 'VE',
  contabilidad_activa: false,
  localizacion_legal_activa: true,
  localizacion_mercado_activa: true,
  onboarding_completado: false,
  modulos_activos: [],
  checklist: {
    monedas_configuradas: true,
    sucursal_creada: false,
    almacen_creado: false,
    caja_creada: false,
    plan_cuentas_creado: false,
    diarios_creados: false,
    mapeos_completos: false,
    configuracion_fiscal_creada: false,
    periodos_abiertos: false,
  },
  porcentaje_completado: 13,
  conteos: { cuentas_contables: 0, diarios: 0, mapeos: 0 },
  catalogo_micro_apps: [
    { id: 'ventas', nombre: 'Ventas y Facturación', categoria: 'ERP Core' },
    { id: 'flota', nombre: 'Flota y Despacho', categoria: 'Verticales' },
    { id: 'contabilidad', nombre: 'Contabilidad VEN-NIF', categoria: 'Finanzas y Fiscal' },
  ],
};

describe('OnboardingIAPage', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    window.localStorage.clear();
  });

  it('carga el estado de onboarding y aplica preset vía chat IA', async () => {
    vi.spyOn(onboardingService, 'getEstadoOnboarding').mockResolvedValue(BASE_ESTADO);
    const chatSpy = vi.spyOn(onboardingService, 'enviarOnboardingChat').mockResolvedValue({
      respuesta: 'Listo: propongo activar solo Flota y Despacho en USD.',
      configuracion_propuesta: {
        pais_codigo_iso: 'VE',
        moneda_base_iso: 'USD',
        moneda_pais_iso: 'VES',
        activar_contabilidad: false,
        modulos_activos: ['flota'],
      },
      preguntas_pendientes: ['¿Confirmas nombre del almacén?'],
      listo_para_aplicar: true,
      modo_ia: 'DETERMINISTICO',
    });
    const initSpy = vi.spyOn(onboardingService, 'inicializarOperacion').mockResolvedValue({
      ...BASE_ESTADO,
      onboarding_completado: true,
      modulos_activos: ['flota'],
      porcentaje_completado: 100,
    });

    render(
      <MemoryRouter>
        <OnboardingIAPage />
      </MemoryRouter>,
    );

    expect(await screen.findByText(/Listo para operar: 13%/i)).toBeInTheDocument();

    fireEvent.click(screen.getByText('Solo Flota y Despacho (Modular)'));

    await waitFor(() => expect(chatSpy).toHaveBeenCalledTimes(1));
    expect(await screen.findByText(/propongo activar solo Flota/i)).toBeInTheDocument();
    expect(screen.getByText(/Modo: DETERMINISTICO/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: /Aplicar configuración e inicializar/i }));

    await waitFor(() => expect(initSpy).toHaveBeenCalledTimes(1));
    expect(initSpy.mock.calls[0]?.[1]).toMatchObject({
      modulos_activos: ['flota'],
    });
    expect(mockRefreshUser).toHaveBeenCalledTimes(1);
    expect(await screen.findByText(/Listo para operar: 100%/i)).toBeInTheDocument();
  });

  it('mantiene activar_contabilidad en true por defecto en onboarding Día 1 no completado', async () => {
    vi.spyOn(onboardingService, 'getEstadoOnboarding').mockResolvedValue(BASE_ESTADO);
    const initSpy = vi.spyOn(onboardingService, 'inicializarOperacion').mockResolvedValue({
      ...BASE_ESTADO,
      onboarding_completado: true,
      contabilidad_activa: true,
      porcentaje_completado: 100,
    });

    render(
      <MemoryRouter>
        <OnboardingIAPage />
      </MemoryRouter>,
    );

    expect(await screen.findByText(/Listo para operar: 13%/i)).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: /Aplicar configuración e inicializar/i }));

    await waitFor(() => expect(initSpy).toHaveBeenCalledTimes(1));
    expect(initSpy.mock.calls[0]?.[1]).toMatchObject({
      activar_contabilidad: true,
    });
  });

  it('filtra la navegación modular respetando el núcleo shell y expone /onboarding', () => {
    const modulosSoloDespacho = buildNavigation('emp-1', {
      modulosActivos: ['despacho', 'cobranza'],
    });
    const idsFiltrados = modulosSoloDespacho.map((s) => s.id);
    expect(idsFiltrados).toContain('inicio');
    expect(idsFiltrados).toContain('configuracion');
    expect(idsFiltrados).toContain('despacho');
    expect(idsFiltrados).toContain('cobranza');
    expect(idsFiltrados).not.toContain('ventas');
    expect(idsFiltrados).not.toContain('inventario');
    expect(idsFiltrados).not.toContain('escaner');

    const fullSuite = buildNavigation('emp-1', { modulosActivos: [] });
    const configSection = fullSuite.find((s) => s.id === 'configuracion');
    expect(configSection?.items?.some((i) => i.path === '/onboarding')).toBe(true);
    expect(fullSuite.some((s) => s.id === 'ventas')).toBe(true);
  });
});
