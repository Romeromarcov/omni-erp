import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor, fireEvent, within } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';

vi.mock('../services/api', () => ({
  get: vi.fn(),
  post: vi.fn(),
  patch: vi.fn(),
  del: vi.fn(),
  fetchBlob: vi.fn(),
}));
vi.mock('../utils/empresa', () => ({ getEmpresaId: () => 'emp-1' }));

import { del, fetchBlob, get, patch, post } from '../services/api';
import ReportesDinamicosPage from '../pages/Personalizacion/ReportesDinamicosPage';
import {
  reportesDinamicosService,
  suscripcionesReportesService,
} from '../services/reportesDinamicosService';

const catalogoMock = {
  modelos: [
    {
      modelo_base: 'ventas.FacturaFiscal',
      etiqueta: 'Facturas Fiscales de Venta',
      categoria: 'VENTAS' as const,
      modulo_requerido: 'ventas',
      campo_fecha_defecto: 'fecha_emision',
      campos: [
        { campo: 'numero_factura', etiqueta: 'Número Factura', tipo_formato: 'texto' as const },
        { campo: 'id_cliente__razon_social', etiqueta: 'Cliente', tipo_formato: 'texto' as const },
        { campo: 'monto_iva', etiqueta: 'Monto IVA', tipo_formato: 'moneda' as const },
        { campo: 'monto_total', etiqueta: 'Monto Total', tipo_formato: 'moneda' as const },
      ],
    },
  ],
  presets_fecha: [
    { codigo: 'mes_a_la_fecha', etiqueta: 'Mes a la fecha (MTD)' },
    { codigo: 'semana_anterior', etiqueta: 'Semana anterior' },
  ],
  formatos: ['XLSX', 'PDF', 'CSV', 'XML'] as const,
};

const reporteMock = {
  id_reporte: 'rep-1',
  id_empresa: 'emp-1',
  codigo: 'ventas_fiscales_cliente_vendedor',
  nombre: 'Ventas Fiscales por Cliente y Vendedor',
  descripcion: 'Facturación fiscal agrupada por cliente.',
  categoria: 'VENTAS' as const,
  modelo_base: 'ventas.FacturaFiscal',
  formato_defecto: 'XLSX' as const,
  orientacion_pdf: 'AUTO' as const,
  es_plantilla_sistema: true,
  activo: true,
  definicion_json: {
    columnas: [
      {
        campo: 'numero_factura',
        etiqueta: 'N° Factura',
        tipo_formato: 'texto' as const,
        agregacion: 'conteo' as const,
      },
      {
        campo: 'monto_total',
        etiqueta: 'Total Facturado',
        tipo_formato: 'moneda' as const,
        agregacion: 'suma' as const,
      },
    ],
    parametros: [
      {
        nombre: 'periodo',
        etiqueta: 'Período',
        tipo: 'preset_fecha' as const,
        campo_destino: 'fecha_emision',
        operador: 'between' as const,
        valor_defecto: 'mes_a_la_fecha',
      },
    ],
    agrupaciones: ['id_cliente__razon_social'],
  },
};

const suscripcionMock = {
  id_suscripcion: 'susc-1',
  id_empresa: 'emp-1',
  reporte: 'rep-1',
  reporte_nombre: 'Ventas Fiscales por Cliente y Vendedor',
  nombre: 'Envío Lunes 8am',
  frecuencia: 'SEMANAL' as const,
  hora_envio: 8,
  minuto_envio: 0,
  dia_semana: 0,
  dia_mes: null,
  formato: 'XLSX' as const,
  parametros_valores: { periodo: 'semana_anterior' },
  destinatarios_emails: ['gerencia@lubrikca.test'],
  enviar_si_vacio: false,
  ultimo_estado: 'ENVIADO',
  activo: true,
};

const previewMock = {
  columnas: reporteMock.definicion_json.columnas,
  filas: [{ numero_factura: 'F-001', monto_total: '116.00' }],
  filas_estructuradas: [
    { estilo: 'grupo' as const, nivel: 1, valores: ['Cliente: Lubrikca Oriente (1)', ''] },
    { estilo: 'normal' as const, valores: ['F-001', '116.00'] },
    { estilo: 'subtotal' as const, nivel: 1, valores: ['Subtotal Lubrikca Oriente', '116.00'] },
    { estilo: 'total' as const, valores: ['TOTAL GENERAL', '116.00'] },
  ],
  grupos: [],
  subtotales: [{ grupo: 'Lubrikca Oriente', nivel: 1, totales: { monto_total: '116.00' } }],
  totales_generales: { monto_total: '116.00' },
  total_filas: 1,
  truncado: false,
  metadatos: {
    empresa_id: 'emp-1',
    empresa_nombre: 'Lubrikca C.A.',
    reporte_id: 'rep-1',
    reporte_codigo: 'ventas_fiscales_cliente_vendedor',
    reporte_nombre: 'Ventas Fiscales por Cliente y Vendedor',
    modelo_base: 'ventas.FacturaFiscal',
    modulo_requerido: 'ventas',
    generado_en: '2026-12-10 08:00:00',
    zona_horaria: 'America/Caracas',
    parametros_aplicados: [{ nombre: 'periodo', etiqueta: 'Período', valor: 'mes_a_la_fecha' }],
    agrupaciones: ['id_cliente__razon_social'],
  },
};

function renderPage(embedded = false) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>
        <ReportesDinamicosPage embedded={embedded} />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

describe('reportesDinamicosService & suscripcionesReportesService', () => {
  beforeEach(() => vi.clearAllMocks());

  it('invoca endpoints CRUD, previsualizar, exportar y suscripciones', async () => {
    vi.mocked(get).mockResolvedValue([reporteMock]);
    expect((await reportesDinamicosService.getAll()).length).toBe(1);
    await reportesDinamicosService.getById('rep-1');
    expect(get).toHaveBeenCalledWith('/personalizacion/reportes-dinamicos/rep-1/');

    vi.mocked(patch).mockResolvedValue(reporteMock);
    await reportesDinamicosService.update('rep-1', { nombre: 'Actualizado' });
    expect(patch).toHaveBeenCalledWith('/personalizacion/reportes-dinamicos/rep-1/', {
      nombre: 'Actualizado',
    });

    vi.mocked(del).mockResolvedValue(undefined);
    await reportesDinamicosService.remove('rep-1');
    expect(del).toHaveBeenCalledWith('/personalizacion/reportes-dinamicos/rep-1/');

    vi.mocked(post).mockResolvedValue(previewMock);
    await reportesDinamicosService.previsualizarDefinicion({
      modelo_base: 'ventas.FacturaFiscal',
      definicion_json: reporteMock.definicion_json,
    });
    expect(post).toHaveBeenCalledWith(
      '/personalizacion/reportes-dinamicos/previsualizar-definicion/',
      expect.objectContaining({ modelo_base: 'ventas.FacturaFiscal' }),
    );

    vi.mocked(get).mockResolvedValue([suscripcionMock]);
    await suscripcionesReportesService.getAll();
    expect(get).toHaveBeenCalledWith('/personalizacion/suscripciones-reportes/');
    await suscripcionesReportesService.update('susc-1', { activo: false });
    await suscripcionesReportesService.remove('susc-1');
    expect(del).toHaveBeenCalledWith('/personalizacion/suscripciones-reportes/susc-1/');
  });
});

describe('ReportesDinamicosPage — flujos completos Ola D', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    Object.defineProperty(URL, 'createObjectURL', {
      writable: true,
      value: vi.fn(() => 'blob:mock-reporte'),
    });
    Object.defineProperty(URL, 'revokeObjectURL', {
      writable: true,
      value: vi.fn(),
    });
    vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(() => {});

    vi.mocked(get).mockImplementation((url: string) => {
      if (url.includes('/catalogo-modelos/')) return Promise.resolve(catalogoMock);
      if (url.includes('/reportes-dinamicos/')) return Promise.resolve([reporteMock]);
      if (url.includes('/suscripciones-reportes/')) return Promise.resolve([suscripcionMock]);
      return Promise.resolve([]);
    });
  });

  it('ejecuta vista previa agrupada, descarga XLSX/PDF/CSV/XML, exporta/importa JSON y carga plantillas', async () => {
    vi.mocked(post).mockImplementation((url: string) => {
      if (url.includes('/cargar-plantillas/')) {
        return Promise.resolve({ creados: ['a'], actualizados: [], total_disponibles: 6 });
      }
      if (url.includes('/ejecutar/')) return Promise.resolve(previewMock);
      if (url.includes('/importar-definicion/')) return Promise.resolve(reporteMock);
      return Promise.resolve({});
    });
    vi.mocked(fetchBlob).mockResolvedValue(new Blob(['contenido-binario']));

    renderPage();
    expect(
      await screen.findByRole('heading', { name: 'Centro de Reportes Dinámicos IA' }),
    ).toBeInTheDocument();
    expect(await screen.findByText('Ventas Fiscales por Cliente y Vendedor')).toBeInTheDocument();

    // Cargar plantillas ejecutivas en 1 clic
    fireEvent.click(screen.getByRole('button', { name: 'Cargar Plantillas Ejecutivas' }));
    await waitFor(() =>
      expect(post).toHaveBeenCalledWith(
        '/personalizacion/reportes-dinamicos/cargar-plantillas/',
        {},
      ),
    );

    // Vista previa en vivo (con grupo, subtotal y total general)
    fireEvent.click(screen.getByRole('button', { name: 'Vista previa en vivo' }));
    expect(await screen.findByText('TOTAL GENERAL')).toBeInTheDocument();
    expect(screen.getByText('Subtotal Lubrikca Oriente')).toBeInTheDocument();

    // Descarga en los 4 formatos binarios + Exportar JSON
    for (const fmt of ['XLSX', 'PDF', 'CSV', 'XML']) {
      fireEvent.click(screen.getByRole('button', { name: fmt }));
      await waitFor(() =>
        expect(fetchBlob).toHaveBeenCalledWith(
          '/personalizacion/reportes-dinamicos/rep-1/exportar/',
          expect.objectContaining({ method: 'POST' }),
        ),
      );
    }
    fireEvent.click(screen.getByRole('button', { name: 'Exportar JSON' }));
    await waitFor(() =>
      expect(fetchBlob).toHaveBeenCalledWith(
        '/personalizacion/reportes-dinamicos/rep-1/exportar-definicion/',
      ),
    );

    // Importar JSON (primero inválido -> error, luego válido -> importa)
    fireEvent.click(screen.getByRole('button', { name: 'Importar JSON' }));
    const impDlg = await screen.findByRole('dialog');
    fireEvent.change(
      within(impDlg).getByLabelText('Pega el JSON exportado de un Reporte Dinámico'),
      { target: { value: '{json-roto' } },
    );
    fireEvent.click(within(impDlg).getByRole('button', { name: 'Validar e importar' }));
    expect(
      await screen.findByText('El texto pegado no es un documento JSON válido.'),
    ).toBeInTheDocument();

    fireEvent.change(
      within(impDlg).getByLabelText('Pega el JSON exportado de un Reporte Dinámico'),
      { target: { value: '{"codigo":"rep_portado","nombre":"Reporte Portado"}' } },
    );
    fireEvent.click(within(impDlg).getByRole('button', { name: 'Validar e importar' }));
    await waitFor(() =>
      expect(post).toHaveBeenCalledWith('/personalizacion/reportes-dinamicos/importar-definicion/', {
        definicion: { codigo: 'rep_portado', nombre: 'Reporte Portado' },
        sobrescribir: false,
      }),
    );
  });

  it('genera reporte con Omni Studio IA, construye reporte visual con fórmula AST y programa/despacha suscripción', async () => {
    vi.mocked(post).mockImplementation((url: string) => {
      if (url.includes('/propuestas/generar/')) {
        return Promise.resolve({ id_propuesta: 'p-rep-1', titulo: 'Reporte IA Ventas' });
      }
      if (url.includes('/propuestas/p-rep-1/aprobar/')) {
        return Promise.resolve({ id_propuesta: 'p-rep-1', titulo: 'Reporte IA Ventas' });
      }
      if (url.includes('/propuestas/p-rep-1/aplicar/')) {
        return Promise.resolve({ id_propuesta: 'p-rep-1', titulo: 'Reporte IA Ventas' });
      }
      if (url.includes('/enviar-ahora/')) {
        return Promise.resolve({
          estado: 'ENVIADO',
          enviado: true,
          total_filas: 4,
          filename: 'ventas.xlsx',
        });
      }
      if (url.includes('/suscripciones-reportes/')) {
        return Promise.resolve(suscripcionMock);
      }
      return Promise.resolve(reporteMock);
    });

    renderPage(true);
    expect(await screen.findByText('Ventas Fiscales por Cliente y Vendedor')).toBeInTheDocument();

    // Generación asistida por Omni Studio IA
    fireEvent.change(
      screen.getByLabelText('Pide un reporte dinámico y su programación en lenguaje natural'),
      {
        target: {
          value: 'Créame un reporte de facturas del mes a la fecha agrupado por cliente',
        },
      },
    );
    fireEvent.click(screen.getByRole('button', { name: 'Crear con Studio IA' }));
    await waitFor(() =>
      expect(post).toHaveBeenCalledWith('/personalizacion/propuestas/p-rep-1/aplicar/', {}),
    );

    // Constructor visual con fórmula AST
    fireEvent.click(screen.getByRole('button', { name: 'Nuevo Reporte Visual' }));
    const dlg = await screen.findByRole('dialog');
    fireEvent.change(within(dlg).getByLabelText('Código único (slug)'), {
      target: { value: 'ventas_netas' },
    });
    fireEvent.change(within(dlg).getByLabelText('Nombre del reporte'), {
      target: { value: 'Ventas Netas sin IVA' },
    });
    fireEvent.change(within(dlg).getByLabelText('Columna calculada (opcional)'), {
      target: { value: 'Neto sin IVA' },
    });
    fireEvent.change(within(dlg).getByLabelText('Fórmula AST segura (opcional)'), {
      target: { value: 'monto_total - monto_iva' },
    });
    fireEvent.click(within(dlg).getByRole('button', { name: 'Guardar reporte' }));
    await waitFor(() =>
      expect(post).toHaveBeenCalledWith(
        '/personalizacion/reportes-dinamicos/',
        expect.objectContaining({
          codigo: 'ventas_netas',
          nombre: 'Ventas Netas sin IVA',
        }),
      ),
    );
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());

    // Suscripción por correo + Enviar ahora
    fireEvent.change(screen.getByLabelText('Nombre de suscripción'), {
      target: { value: 'Cierre Semanal' },
    });
    fireEvent.change(screen.getByLabelText('Destinatarios (correos separados por coma)'), {
      target: { value: 'finanzas@lubrikca.test, direccion@lubrikca.test' },
    });
    fireEvent.click(screen.getByRole('button', { name: 'Programar envío' }));
    await waitFor(() =>
      expect(post).toHaveBeenCalledWith(
        '/personalizacion/suscripciones-reportes/',
        expect.objectContaining({
          reporte: 'rep-1',
          destinatarios_emails: ['finanzas@lubrikca.test', 'direccion@lubrikca.test'],
        }),
      ),
    );

    fireEvent.click(screen.getByRole('button', { name: 'Enviar ahora' }));
    await waitFor(() =>
      expect(post).toHaveBeenCalledWith(
        '/personalizacion/suscripciones-reportes/susc-1/enviar-ahora/',
        {},
      ),
    );
  });
});
