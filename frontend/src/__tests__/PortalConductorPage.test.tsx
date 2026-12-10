import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import PortalConductorPage from '../pages/Despacho/PortalConductorPage';
import { comprimirImagenEpod } from '../services/portalesService';
import * as apiModule from '../services/api';
import * as empresaUtil from '../utils/empresa';

function makeQC() {
  return new QueryClient({
    defaultOptions: {
      queries: { retry: false },
      mutations: { retry: false },
    },
  });
}

describe('Plan 12 Ola A — PortalConductorPage (ENTREGA_PARCIAL + compresión real ePOD)', () => {
  beforeEach(() => {
    vi.spyOn(empresaUtil, 'getEmpresaId').mockReturnValue('emp-ola-a');
    Object.defineProperty(window.navigator, 'onLine', { value: true, configurable: true });
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('comprimirImagenEpod hace fallback limpio al DataURL completo cuando canvas 2d no existe (jsdom)', async () => {
    const longDataUrl = `data:image/png;base64,${'A'.repeat(2400)}`;
    const result = await comprimirImagenEpod(longDataUrl);
    expect(result).toBe(longDataUrl);
    expect(result.length).toBeGreaterThan(2400);
  });

  it('comprimirImagenEpod redimensiona a <=1024px y exporta image/jpeg calidad 0.72 cuando canvas 2d está disponible', async () => {
    const drawImage = vi.fn();
    const compressedJpeg = `data:image/jpeg;base64,${'J'.repeat(1800)}`;
    let createdCanvas: HTMLCanvasElement | null = null;

    const origCreateElement = document.createElement.bind(document);
    vi.spyOn(document, 'createElement').mockImplementation(((tagName: string) => {
      const el = origCreateElement(tagName);
      if (tagName.toLowerCase() === 'canvas') {
        createdCanvas = el as HTMLCanvasElement;
        vi.spyOn(el as HTMLCanvasElement, 'getContext').mockReturnValue({
          drawImage,
        } as unknown as CanvasRenderingContext2D);
        vi.spyOn(el as HTMLCanvasElement, 'toDataURL').mockImplementation((type?: string, quality?: unknown) => {
          expect(type).toBe('image/jpeg');
          expect(quality).toBe(0.72);
          return compressedJpeg;
        });
      }
      return el;
    }) as typeof document.createElement);

    const OrigImage = globalThis.Image;
    class FakeImage {
      naturalWidth = 2048;
      naturalHeight = 1536;
      width = 2048;
      height = 1536;
      onload: (() => void) | null = null;
      onerror: (() => void) | null = null;
      set src(_val: string) {
        queueMicrotask(() => this.onload?.());
      }
    }
    globalThis.Image = FakeImage as unknown as typeof Image;

    try {
      const out = await comprimirImagenEpod(`data:image/png;base64,${'P'.repeat(5000)}`);
      expect(out).toBe(compressedJpeg);
      expect(createdCanvas).not.toBeNull();
      expect((createdCanvas as unknown as HTMLCanvasElement).width).toBe(1024);
      expect((createdCanvas as unknown as HTMLCanvasElement).height).toBe(768);
      expect(drawImage).toHaveBeenCalledTimes(1);
    } finally {
      globalThis.Image = OrigImage;
    }
  });

  it('renderiza lista interactiva de ítems en ENTREGA_PARCIAL, valida ajuste parcial y envía detalles_entrega + foto base64 real (>500 chars)', async () => {
    vi.spyOn(apiModule, 'get').mockImplementation(async (url: string) => {
      if (url.startsWith('/despacho/portal-conductor/mis-rutas/')) {
        return {
          empresa_id: 'emp-ola-a',
          rutas: [
            {
              id_ruta: 'ruta-parcial-1',
              codigo: 'RUTA-PARCIAL-01',
              estado: 'EN_CURSO',
              fecha_ruta: '2026-12-10',
              vehiculo_placa: 'A12BC3D',
              paradas: [
                {
                  id_parada: 'par-parcial-1',
                  secuencia: 1,
                  estado: 'EN_CAMINO',
                  despacho_numero: 'DESP-9001',
                  direccion_texto: 'Zona Industrial Valencia',
                  latitud: '10.162000',
                  longitud: '-68.007000',
                  eta_estimada: null,
                  waze_url: 'https://waze.com/ul?ll=10.162,-68.007&navigate=yes',
                  google_maps_url: 'https://www.google.com/maps/dir/?api=1&destination=10.162,-68.007',
                  items_parada: [
                    {
                      id_detalle_despacho: 'det-1',
                      id_producto: 'prod-1',
                      sku: 'LUB-20W50',
                      nombre_producto: 'Aceite Mineral 20W50',
                      cantidad_despachada: '10.0000',
                    },
                    {
                      id_detalle_despacho: 'det-2',
                      id_producto: 'prod-2',
                      sku: 'LUB-15W40',
                      nombre_producto: 'Aceite Diesel 15W40',
                      cantidad_despachada: '5.0000',
                    },
                  ],
                },
              ],
            },
          ],
        };
      }
      return [];
    });

    const postSpy = vi.spyOn(apiModule, 'post').mockResolvedValue({
      parada: { id_parada: 'par-parcial-1', estado: 'ENTREGA_PARCIAL' },
      despacho_estado: 'ENTREGA_PARCIAL',
      pago_id: null,
      ruta_completada: false,
    });

    render(
      <QueryClientProvider client={makeQC()}>
        <PortalConductorPage />
      </QueryClientProvider>,
    );

    expect(await screen.findByText(/RUTA-PARCIAL-01/)).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Registrar ePOD' }));

    fireEvent.change(screen.getByLabelText('Receptor nombre'), { target: { value: 'Carlos Pérez' } });
    fireEvent.mouseDown(screen.getByLabelText('Resultado entrega'));
    fireEvent.click(await screen.findByRole('option', { name: 'Entrega parcial' }));

    expect(await screen.findByTestId('epod-entrega-parcial-panel')).toBeInTheDocument();
    expect(screen.getByText('Aceite Mineral 20W50')).toBeInTheDocument();
    expect(screen.getByText('Aceite Diesel 15W40')).toBeInTheDocument();

    // Mientras todos los ítems estén al 100% despachado, el botón Confirmar ePOD permanece deshabilitado
    const confirmBtn = screen.getByRole('button', { name: 'Confirmar ePOD' });
    expect(confirmBtn).toBeDisabled();

    // Reducimos Aceite Mineral 20W50 de 10 -> 8 con el botón '-' dos veces y luego +1/-1 para cubrir ambos controles
    const btnMinus1 = screen.getByRole('button', { name: 'Disminuir Aceite Mineral 20W50' });
    const btnPlus1 = screen.getByRole('button', { name: 'Aumentar Aceite Mineral 20W50' });
    fireEvent.click(btnMinus1);
    fireEvent.click(btnMinus1);
    fireEvent.click(btnMinus1);
    fireEvent.click(btnPlus1); // queda en 8

    // Editamos numéricamente el segundo ítem de 5 -> 4
    fireEvent.change(screen.getByLabelText('Entregado Aceite Diesel 15W40'), {
      target: { value: '4' },
    });
    fireEvent.change(screen.getByLabelText('Motivo / observación de faltante'), {
      target: { value: 'Envases abollados en tránsito' },
    });

    // Subimos un archivo de imagen real grande (>900 bytes -> DataURL >1200 chars) y verificamos que NO se trunca a placeholder
    const bigBytes = new Uint8Array(900).fill(65);
    const fakePhoto = new File([bigBytes], 'evidencia_entrega.jpg', { type: 'image/jpeg' });
    const fileInput = screen.getByLabelText('Subir foto ePOD');
    fireEvent.change(fileInput, { target: { files: [fakePhoto] } });

    await waitFor(() => {
      const val = (screen.getByLabelText('URL Foto ePOD') as HTMLInputElement).value;
      expect(val.startsWith('data:image/jpeg;base64,')).toBe(true);
      expect(val.length).toBeGreaterThan(1000);
      expect(val).not.toContain('epod.omni.local');
    });

    expect(confirmBtn).not.toBeDisabled();
    fireEvent.click(confirmBtn);

    await waitFor(() => expect(postSpy).toHaveBeenCalledTimes(1));
    const [calledUrl, calledBody] = postSpy.mock.calls[0];
    expect(calledUrl).toBe('/despacho/portal-conductor/paradas/par-parcial-1/epod/');
    const body = calledBody as Record<string, unknown>;
    expect(body.resultado).toBe('ENTREGA_PARCIAL');
    expect(String(body.foto_url).startsWith('data:image/jpeg;base64,')).toBe(true);
    expect(String(body.foto_url).length).toBeGreaterThan(1000);
    expect(String(body.observaciones)).toContain('Faltante: Envases abollados en tránsito');
    expect(body.detalles_entrega).toEqual([
      { id_detalle_despacho: 'det-1', id_producto: 'prod-1', cantidad_entregada: '8.0000' },
      { id_detalle_despacho: 'det-2', id_producto: 'prod-2', cantidad_entregada: '4.0000' },
    ]);
  });
});
