import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor, fireEvent, within } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';

vi.mock('../services/api', () => ({
  get: vi.fn(),
  post: vi.fn(),
  patch: vi.fn(),
  del: vi.fn(),
}));
vi.mock('../utils/empresa', () => ({ getEmpresaId: () => 'e1' }));

import { get, post } from '../services/api';
import PersonalizacionPage from '../pages/Personalizacion/PersonalizacionPage';

const activaApi = {
  id_config: 'c2',
  id_empresa: 'e1',
  version: 2,
  descripcion: 'Versión vigente',
  config_yaml: 'entidades:\n  - Equipo',
  config_dict: { entidades: ['Equipo'] },
  activo: true,
  fecha_creacion: '2026-06-20T10:00:00Z',
};

const historialApi = [
  activaApi,
  {
    id_config: 'c1',
    id_empresa: 'e1',
    version: 1,
    descripcion: 'Versión inicial',
    config_yaml: 'entidades: []',
    config_dict: {},
    activo: false,
    fecha_creacion: '2026-06-10T10:00:00Z',
  },
];

/** Por defecto: hay config activa + historial con dos versiones. */
function setupGet(opts?: { sinActiva?: boolean }) {
  vi.mocked(get).mockImplementation((url: string) => {
    if (url.includes('/configuraciones/activa/')) {
      if (opts?.sinActiva) {
        const e = new Error('{"error":"No hay configuración activa"}') as Error & {
          status?: number;
        };
        e.status = 404;
        return Promise.reject(e);
      }
      return Promise.resolve(activaApi);
    }
    if (url.includes('/configuraciones/historial/')) return Promise.resolve(historialApi);
    return Promise.resolve([]);
  });
}

function renderPage() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>
        <PersonalizacionPage />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

describe('PersonalizacionPage — configuración activa', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    setupGet();
  });

  it('renderiza el encabezado', async () => {
    renderPage();
    expect(
      await screen.findByRole('heading', { name: 'Personalización' }),
    ).toBeInTheDocument();
  });

  it('muestra la configuración activa cuando existe', async () => {
    renderPage();
    expect(await screen.findByText('Versión 2')).toBeInTheDocument();
    // "Versión vigente" aparece en el panel activo y en su fila del historial.
    expect(screen.getAllByText('Versión vigente').length).toBeGreaterThanOrEqual(1);
  });

  it('muestra un mensaje claro cuando NO hay configuración activa', async () => {
    setupGet({ sinActiva: true });
    renderPage();
    expect(
      await screen.findByText(/No hay ninguna configuración activa/),
    ).toBeInTheDocument();
  });
});

describe('PersonalizacionPage — historial', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    setupGet();
  });

  it('lista las versiones del historial', async () => {
    renderPage();
    expect(await screen.findByText('v1')).toBeInTheDocument();
    expect(screen.getByText('v2')).toBeInTheDocument();
    expect(screen.getByText('Versión inicial')).toBeInTheDocument();
  });

  it('muestra el estado vacío cuando no hay versiones', async () => {
    vi.mocked(get).mockImplementation((url: string) => {
      if (url.includes('/configuraciones/activa/')) {
        const e = new Error('404') as Error & { status?: number };
        e.status = 404;
        return Promise.reject(e);
      }
      return Promise.resolve([]);
    });
    renderPage();
    expect(
      await screen.findByText(/Sin versiones de configuración/),
    ).toBeInTheDocument();
  });

  it('solo la versión no activa muestra el botón Activar', async () => {
    renderPage();
    await screen.findByText('v1');
    // Una sola versión inactiva (v1) → un solo botón Activar.
    expect(screen.getAllByRole('button', { name: 'Activar' })).toHaveLength(1);
  });
});

describe('PersonalizacionPage — activar (rollback)', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    setupGet();
  });

  it('activa una versión con confirmación', async () => {
    const confirmSpy = vi.spyOn(window, 'confirm').mockReturnValue(true);
    vi.mocked(post).mockResolvedValue({ id_config: 'c1', activo: true });
    renderPage();
    await screen.findByText('v1');
    fireEvent.click(screen.getByRole('button', { name: 'Activar' }));
    await waitFor(() =>
      expect(post).toHaveBeenCalledWith('/personalizacion/configuraciones/c1/activar/', {}),
    );
    confirmSpy.mockRestore();
  });

  it('no activa si se cancela la confirmación', async () => {
    const confirmSpy = vi.spyOn(window, 'confirm').mockReturnValue(false);
    renderPage();
    await screen.findByText('v1');
    fireEvent.click(screen.getByRole('button', { name: 'Activar' }));
    expect(post).not.toHaveBeenCalled();
    confirmSpy.mockRestore();
  });

  it('muestra el error del backend al fallar la activación', async () => {
    const confirmSpy = vi.spyOn(window, 'confirm').mockReturnValue(true);
    vi.mocked(post).mockRejectedValue(new Error('boom'));
    renderPage();
    await screen.findByText('v1');
    fireEvent.click(screen.getByRole('button', { name: 'Activar' }));
    expect(await screen.findByText(/boom/)).toBeInTheDocument();
    confirmSpy.mockRestore();
  });
});

describe('PersonalizacionPage — crear versión', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    setupGet();
  });

  it('crea una versión con el payload whitelisted', async () => {
    vi.mocked(post).mockResolvedValue({ id_config: 'c3' });
    renderPage();
    await screen.findByText('v1');
    fireEvent.click(screen.getByRole('button', { name: 'Nueva versión' }));
    const dialog = await screen.findByRole('dialog');
    fireEvent.change(within(dialog).getByLabelText(/Descripción/), {
      target: { value: 'v3 nueva' },
    });
    fireEvent.change(within(dialog).getByLabelText(/config_yaml/), {
      target: { value: 'entidades:\n  - Contrato' },
    });
    fireEvent.change(within(dialog).getByLabelText(/config_dict/), {
      target: { value: '{"entidades":["Contrato"]}' },
    });
    fireEvent.click(within(dialog).getByRole('button', { name: 'Guardar' }));
    await waitFor(() =>
      expect(post).toHaveBeenCalledWith(
        '/personalizacion/configuraciones/',
        expect.objectContaining({
          id_empresa: 'e1',
          descripcion: 'v3 nueva',
          config_yaml: 'entidades:\n  - Contrato',
          config_dict: { entidades: ['Contrato'] },
        }),
      ),
    );
  });

  it('valida que el config_dict sea JSON válido', async () => {
    renderPage();
    await screen.findByText('v1');
    fireEvent.click(screen.getByRole('button', { name: 'Nueva versión' }));
    const dialog = await screen.findByRole('dialog');
    fireEvent.change(within(dialog).getByLabelText(/config_dict/), {
      target: { value: '{ no es json' },
    });
    fireEvent.click(within(dialog).getByRole('button', { name: 'Guardar' }));
    expect(await screen.findByText(/config_dict \(JSON\) no es válido/)).toBeInTheDocument();
    expect(post).not.toHaveBeenCalled();
  });

  it('muestra el error del backend sin cerrar el diálogo', async () => {
    vi.mocked(post).mockRejectedValue(new Error('boom-crear'));
    renderPage();
    await screen.findByText('v1');
    fireEvent.click(screen.getByRole('button', { name: 'Nueva versión' }));
    const dialog = await screen.findByRole('dialog');
    fireEvent.change(within(dialog).getByLabelText(/Descripción/), {
      target: { value: 'falla' },
    });
    fireEvent.click(within(dialog).getByRole('button', { name: 'Guardar' }));
    expect(await screen.findByText(/boom-crear/)).toBeInTheDocument();
    expect(screen.getByRole('dialog')).toBeInTheDocument();
  });
});

describe('PersonalizacionPage — detalle', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    setupGet();
  });

  it('abre el detalle de una versión con yaml y json', async () => {
    renderPage();
    await screen.findByText('v1');
    const botonesDetalle = screen.getAllByRole('button', { name: 'Ver detalle' });
    fireEvent.click(botonesDetalle[botonesDetalle.length - 1]); // v1 (última fila)
    const dialog = await screen.findByRole('dialog');
    expect(within(dialog).getByText('Versión 1')).toBeInTheDocument();
    expect(within(dialog).getByText('config_yaml')).toBeInTheDocument();
    expect(within(dialog).getByText('config_dict')).toBeInTheDocument();
  });
});

describe('PersonalizacionPage — Omni Studio IA y Entidades Custom', () => {
  beforeEach(() => vi.clearAllMocks());

  it('genera propuesta, aprueba, aplica, revierte en 1 clic y muestra spec L4', async () => {
    const propuestaBorrador = {
      id_propuesta: 'prop-1',
      id_empresa: 'e1',
      nivel: 'L1',
      riesgo: 'LOW',
      estado: 'BORRADOR',
      prompt_usuario: 'Agregar campo placa a Vehículo',
      titulo: 'Campo placa en Vehículo',
      resumen_preview: 'Agrega campo texto placa',
      propuesta_json: { campos: [{ nombre: 'placa' }] },
      diff_estructurado: { antes: [], despues: ['placa'] },
      snapshot_previo: {},
      l4_spec: {},
      l4_dispatch_info: {},
    };
    const propuestaL4 = {
      ...propuestaBorrador,
      id_propuesta: 'prop-2',
      nivel: 'L4',
      riesgo: 'HIGH',
      estado: 'APLICADA',
      titulo: 'Módulo vertical Aduanas',
      l4_spec: { project_name: 'aduanas-l4', firma_hmac: 'ok' },
      l4_dispatch_info: { despachado: true },
    };

    vi.mocked(get).mockImplementation((url: string) => {
      if (url.includes('/configuraciones/activa/')) return Promise.resolve(activaApi);
      if (url.includes('/configuraciones/historial/')) return Promise.resolve(historialApi);
      if (url.includes('/personalizacion/propuestas/')) {
        return Promise.resolve([propuestaBorrador, propuestaL4]);
      }
      if (url.includes('/personalizacion/instancias/')) {
        return Promise.resolve([
          {
            id_instancia: 'inst-1',
            id_empresa: 'e1',
            nombre_entidad: 'Equipo',
            datos: { serial: 'EQ-01' },
            activo: true,
          },
        ]);
      }
      return Promise.resolve([]);
    });

    vi.mocked(post).mockResolvedValue({ ...propuestaBorrador, estado: 'APROBADA' });

    renderPage();
    expect(await screen.findByText('Campo placa en Vehículo')).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText('Describe el cambio que necesitas en el ERP'), {
      target: { value: 'Agregar campo peso a Equipo' },
    });
    fireEvent.click(screen.getByRole('button', { name: 'Generar propuesta' }));
    await waitFor(() =>
      expect(post).toHaveBeenCalledWith('/personalizacion/propuestas/generar/', {
        prompt: 'Agregar campo peso a Equipo',
      }),
    );

    // Cerrar dialog de preview recién generado si se abrió
    const cerrarBtn = screen.queryByRole('button', { name: 'Cerrar' });
    if (cerrarBtn) {
      fireEvent.click(cerrarBtn);
      await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());
    }

    fireEvent.click(screen.getByRole('button', { name: 'Aprobar' }));
    await waitFor(() =>
      expect(post).toHaveBeenCalledWith('/personalizacion/propuestas/prop-1/aprobar/', {}),
    );

    fireEvent.click(screen.getByRole('button', { name: 'Revertir (1 clic)' }));
    await waitFor(() =>
      expect(post).toHaveBeenCalledWith('/personalizacion/propuestas/prop-2/revertir/', {}),
    );

    const verDiffBtns = screen.getAllByRole('button', { name: 'Ver diff / L4' });
    fireEvent.click(verDiffBtns[1]);
    expect(await screen.findByText('L4_SPEC & Puente fábrica-software')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Cerrar' }));
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());

    // Tab Entidades Custom (L1–L3)
    fireEvent.click(screen.getByRole('tab', { name: 'Entidades Custom (L1–L3)' }));
    expect(await screen.findByText('Equipo')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Desactivar' }));
    await waitFor(() =>
      expect(post).toHaveBeenCalledWith('/personalizacion/instancias/inst-1/desactivar/', {}),
    );

    fireEvent.click(screen.getByRole('button', { name: 'Nuevo registro custom' }));
    const entDialog = await screen.findByRole('dialog');
    fireEvent.change(within(entDialog).getByLabelText('Nombre de entidad'), {
      target: { value: 'Vehiculo' },
    });
    fireEvent.change(within(entDialog).getByLabelText('Datos (JSON)'), {
      target: { value: '{"placa":"XYZ"}' },
    });
    fireEvent.click(within(entDialog).getByRole('button', { name: 'Guardar registro' }));
    await waitFor(() =>
      expect(post).toHaveBeenCalledWith('/personalizacion/instancias/', {
        nombre_entidad: 'Vehiculo',
        datos: { placa: 'XYZ' },
      }),
    );
  });

  it('cubre rechazar, aplicar, activar registro custom y validación de JSON inválido', async () => {
    const props = [
      {
        id_propuesta: 'p-borr',
        id_empresa: 'e1',
        nivel: 'L0',
        riesgo: 'MEDIUM',
        estado: 'BORRADOR',
        prompt_usuario: 'Activar flag',
        titulo: 'Flag L0',
        resumen_preview: 'Flag',
        propuesta_json: {},
        diff_estructurado: {},
        snapshot_previo: {},
        l4_spec: {},
        l4_dispatch_info: {},
      },
      {
        id_propuesta: 'p-aprob',
        id_empresa: 'e1',
        nivel: 'L1',
        riesgo: 'LOW',
        estado: 'APROBADA',
        prompt_usuario: 'Campo extra',
        titulo: 'Campo extra',
        resumen_preview: 'Campo',
        propuesta_json: {},
        diff_estructurado: {},
        snapshot_previo: {},
        l4_spec: {},
        l4_dispatch_info: {},
      },
    ];
    vi.mocked(get).mockImplementation((url: string) => {
      if (url.includes('/configuraciones/activa/')) return Promise.resolve(activaApi);
      if (url.includes('/configuraciones/historial/')) return Promise.resolve(historialApi);
      if (url.includes('/personalizacion/propuestas/')) return Promise.resolve(props);
      if (url.includes('/personalizacion/instancias/')) {
        return Promise.resolve([
          {
            id_instancia: 'inst-off',
            id_empresa: 'e1',
            nombre_entidad: 'Equipo',
            datos: { serial: 'EQ-02' },
            activo: false,
          },
        ]);
      }
      return Promise.resolve([]);
    });
    vi.mocked(post).mockResolvedValue({ ok: true });

    renderPage();
    expect(await screen.findByText('Flag L0')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Rechazar' }));
    await waitFor(() =>
      expect(post).toHaveBeenCalledWith('/personalizacion/propuestas/p-borr/rechazar/', {}),
    );

    fireEvent.click(screen.getByRole('button', { name: 'Aplicar' }));
    await waitFor(() =>
      expect(post).toHaveBeenCalledWith('/personalizacion/propuestas/p-aprob/aplicar/', {}),
    );

    // Ir a Entidades Custom: activar registro inactivo y validar JSON inválido
    fireEvent.click(screen.getByRole('tab', { name: 'Entidades Custom (L1–L3)' }));
    expect(await screen.findByText('Equipo')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Activar registro' }));
    await waitFor(() =>
      expect(post).toHaveBeenCalledWith('/personalizacion/instancias/inst-off/activar/', {}),
    );

    fireEvent.click(screen.getByRole('button', { name: 'Nuevo registro custom' }));
    const dlg = await screen.findByRole('dialog');
    fireEvent.change(within(dlg).getByLabelText('Nombre de entidad'), {
      target: { value: 'Equipo' },
    });
    fireEvent.change(within(dlg).getByLabelText('Datos (JSON)'), {
      target: { value: '{invalido' },
    });
    fireEvent.click(within(dlg).getByRole('button', { name: 'Guardar registro' }));
    expect(await screen.findByText('El JSON de datos no es válido.')).toBeInTheDocument();
    fireEvent.click(within(dlg).getByRole('button', { name: 'Cancelar' }));
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());
  });
});
