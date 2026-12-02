import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, waitFor, fireEvent, cleanup } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { FeedbackProvider } from '../contexts/FeedbackContext';

const navigateMock = vi.fn();

vi.mock('react-router-dom', async () => {
  const actual = await vi.importActual<typeof import('react-router-dom')>('react-router-dom');
  return {
    ...actual,
    useNavigate: () => navigateMock,
  };
});

vi.mock('../services/api', () => ({
  get: vi.fn(),
  put: vi.fn(),
}));

vi.mock('../utils/descarga', () => ({
  descargarArchivoAutenticado: vi.fn(),
}));

import { get, put } from '../services/api';
import { descargarArchivoAutenticado } from '../utils/descarga';
import CompanyDetailPage from '../pages/Core/Empresas/CompanyDetailPage';

const empresaMock = {
  id_empresa: 'emp-1',
  nombre_legal: 'Distribuidora Omni C.A.',
  nombre_comercial: 'Omni Distribuidora',
  identificador_fiscal: 'J-30123456-7',
  email_contacto: 'admin@omni.ve',
  activo: true,
  fecha_registro: '2026-01-15',
  id_moneda_base: 'mon-usd',
  direccion_fiscal: 'Av. Principal, Caracas',
  telefono: '+58 212 555-0100',
  web_url: 'https://omni.ve',
  logo_url: 'https://cdn.omni.ve/logo.png',
  color_primario_pdf: '#1B365D',
  slogan_pdf: 'Soluciones de clase mundial',
  pie_pagina_pdf: 'Gracias por su preferencia',
};

function renderPage(route = '/empresas/emp-1') {
  const qc = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  });
  return render(
    <QueryClientProvider client={qc}>
      <FeedbackProvider>
        <MemoryRouter initialEntries={[route]}>
          <Routes>
            <Route path="/empresas/:id_empresa" element={<CompanyDetailPage />} />
          </Routes>
        </MemoryRouter>
      </FeedbackProvider>
    </QueryClientProvider>,
  );
}

describe('CompanyDetailPage (Identidad Visual y Membrete PDF)', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(get).mockImplementation(async (path: string) => {
      if (path === '/core/empresas/emp-1/') return empresaMock;
      if (path === '/finanzas/monedas/activas/') {
        return [{ id_moneda: 'mon-usd', nombre: 'Dólar', codigo_iso: 'USD' }];
      }
      return null;
    });
    vi.mocked(put).mockResolvedValue(empresaMock);
    vi.mocked(descargarArchivoAutenticado).mockResolvedValue(undefined);
  });

  afterEach(() => {
    cleanup();
  });

  it('renderiza sección de identidad visual, vista previa en vivo y permite guardar cambios', async () => {
    renderPage();

    expect(await screen.findByText('Identidad Visual y Membrete PDF')).toBeInTheDocument();
    const previewCard = screen.getByTestId('membrete-live-preview');
    expect(previewCard).toHaveTextContent('Omni Distribuidora');
    expect(previewCard).toHaveTextContent('Soluciones de clase mundial');
    expect(previewCard).toHaveTextContent('Gracias por su preferencia');

    const sloganInput = screen.getByLabelText('Eslogan para reportes PDF');
    fireEvent.change(sloganInput, { target: { value: 'Energía e Industria 24/7', name: 'slogan_pdf' } });

    const colorInput = screen.getByLabelText('Selector color primario PDF');
    fireEvent.change(colorInput, { target: { value: '#0f766e' } });

    const hexInput = screen.getByLabelText('Color primario PDF (#RRGGBB)');
    expect((hexInput as HTMLInputElement).value).toBe('#0F766E');

    const pieInput = screen.getByLabelText('Pie de página institucional PDF');
    fireEvent.change(pieInput, { target: { value: 'Nuevo pie institucional', name: 'pie_pagina_pdf' } });

    fireEvent.click(screen.getByRole('button', { name: 'Guardar cambios' }));

    await waitFor(() => {
      expect(put).toHaveBeenCalledWith(
        '/core/empresas/emp-1/',
        expect.objectContaining({
          color_primario_pdf: '#0F766E',
          slogan_pdf: 'Energía e Industria 24/7',
          pie_pagina_pdf: 'Nuevo pie institucional',
          activo: true,
        }),
      );
    });
    expect(await screen.findByText('Empresa actualizada')).toBeInTheDocument();
  });

  it('muestra error al fallar guardado y descarga vista previa PDF o reporta error', async () => {
    renderPage();
    await screen.findByText('Identidad Visual y Membrete PDF');

    // Error al guardar
    vi.mocked(put).mockRejectedValueOnce(new Error('500'));
    fireEvent.click(screen.getByRole('button', { name: 'Guardar cambios' }));
    expect(await screen.findByText('Error al actualizar')).toBeInTheDocument();

    // Vista previa PDF exitosa
    fireEvent.click(screen.getByRole('button', { name: 'Vista previa PDF' }));
    await waitFor(() => {
      expect(descargarArchivoAutenticado).toHaveBeenCalledWith(
        '/core/empresas/emp-1/preview-membrete-pdf/',
        'membrete-emp-1.pdf',
      );
    });
    expect(await screen.findByText('Vista previa PDF descargada')).toBeInTheDocument();

    // Error en Vista previa PDF
    vi.mocked(descargarArchivoAutenticado).mockRejectedValueOnce(new Error('network'));
    fireEvent.click(screen.getByRole('button', { name: 'Vista previa PDF' }));
    expect(await screen.findByText('No se pudo generar la vista previa PDF')).toBeInTheDocument();

    // Navegación de regreso
    fireEvent.click(screen.getByRole('button', { name: 'Volver a la lista' }));
    expect(navigateMock).toHaveBeenCalledWith('/empresas');
  });

  it('muestra aviso cuando la empresa no existe y respalda hex inválido en vista previa', async () => {
    vi.mocked(get).mockImplementationOnce(async () => ({
      ...empresaMock,
      color_primario_pdf: 'invalido',
    }));
    renderPage();
    expect(await screen.findByText('Identidad Visual y Membrete PDF')).toBeInTheDocument();
    const hexField = screen.getByLabelText('Selector color primario PDF') as HTMLInputElement;
    expect(hexField.value.toUpperCase()).toBe('#1B365D');

    cleanup();
    vi.mocked(get).mockImplementation(async (path: string) => {
      if (path === '/finanzas/monedas/activas/') return [];
      return null;
    });
    renderPage('/empresas/missing');
    expect(await screen.findByText('Empresa no encontrada.')).toBeInTheDocument();
  });
});
