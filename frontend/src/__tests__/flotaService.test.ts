import { describe, it, expect, vi, beforeEach } from 'vitest';

vi.mock('../services/api', () => ({
  get: vi.fn(),
  post: vi.fn(),
  patch: vi.fn(),
  del: vi.fn(),
}));

vi.mock('../lib/idempotency', () => ({
  IDEMPOTENCY_HEADER: 'Idempotency-Key',
  newIdempotencyKey: vi.fn(() => 'idem-flota-1'),
}));

import { get, post, patch, del } from '../services/api';
import { flotaService } from '../services/flotaService';

describe('flotaService (PR-10.11)', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('CRUD unidades, TCO y acciones idempotentes', async () => {
    vi.mocked(get).mockResolvedValue({ results: [{ id_unidad: 'u1', codigo: 'FL-1', placa: 'AA11' }] });
    const list = await flotaService.listUnidades({ estado: 'ACTIVA', search: 'FL' });
    expect(list).toHaveLength(1);
    expect(get).toHaveBeenCalledWith('/flota/unidades/?estado=ACTIVA&search=FL');

    vi.mocked(post).mockResolvedValue({ id_unidad: 'u1' });
    await flotaService.createUnidad({
      codigo: 'FL-1',
      placa: 'AA11',
      marca: 'Toyota',
      modelo: 'Hilux',
      tipo_unidad: 'PICKUP',
      tipo_combustible: 'GASOLINA',
    });
    expect(post).toHaveBeenCalledWith('/flota/unidades/', expect.objectContaining({ placa: 'AA11' }));

    vi.mocked(patch).mockResolvedValue({ id_unidad: 'u1' });
    await flotaService.updateUnidad('u1', { marca: 'Ford' });
    expect(patch).toHaveBeenCalledWith('/flota/unidades/u1/', { marca: 'Ford' });

    vi.mocked(del).mockResolvedValue(undefined);
    await flotaService.deleteUnidad('u1');
    expect(del).toHaveBeenCalledWith('/flota/unidades/u1/');

    await flotaService.getTcoResumen({ fecha_desde: '2026-01-01', fecha_hasta: '2026-12-31' });
    expect(get).toHaveBeenCalledWith('/flota/unidades/tco-resumen/?fecha_desde=2026-01-01&fecha_hasta=2026-12-31');

    await flotaService.getTcoUnidad('u1');
    expect(get).toHaveBeenCalledWith('/flota/unidades/u1/tco/');

    await flotaService.registrarOdometro('u1', { odometro_km: '1500.00' }, 'custom-odo-key');
    expect(post).toHaveBeenCalledWith(
      '/flota/unidades/u1/registrar-odometro/',
      { odometro_km: '1500.00' },
      { headers: { 'Idempotency-Key': 'custom-odo-key' } },
    );

    await flotaService.asignarConductor('u1', { conductor_nombre: 'Pedro' });
    expect(post).toHaveBeenCalledWith(
      '/flota/unidades/u1/asignar-conductor/',
      { conductor_nombre: 'Pedro' },
      { headers: { 'Idempotency-Key': 'idem-flota-1' } },
    );
  });

  it('combustible, mantenimientos, documentos, lecturas y asignaciones', async () => {
    vi.mocked(get).mockResolvedValue([]);
    vi.mocked(post).mockResolvedValue({});

    await flotaService.listLecturasOdometro({ id_unidad: 'u1' });
    expect(get).toHaveBeenCalledWith('/flota/lecturas-odometro/?id_unidad=u1');

    await flotaService.listCargasCombustible({ alerta_consumo: 'true' });
    expect(get).toHaveBeenCalledWith('/flota/cargas-combustible/?alerta_consumo=true');

    await flotaService.createCargaCombustible({
      id_unidad: 'u1',
      fecha_carga: '2026-12-01',
      litros: '40.00',
      monto_total_usd: '20.00',
      odometro_km: '1500.00',
    });
    expect(post).toHaveBeenCalledWith('/flota/cargas-combustible/', expect.objectContaining({ litros: '40.00' }));

    await flotaService.listMantenimientos({ estado: 'EN_TALLER' });
    expect(get).toHaveBeenCalledWith('/flota/mantenimientos/?estado=EN_TALLER');

    await flotaService.createMantenimiento({
      id_unidad: 'u1',
      tipo: 'PREVENTIVO',
      titulo: 'Aceite',
      fecha_programada: '2026-12-01',
    });
    expect(post).toHaveBeenCalledWith('/flota/mantenimientos/', expect.objectContaining({ titulo: 'Aceite' }));

    await flotaService.iniciarMantenimiento('m1', 'ini-key');
    expect(post).toHaveBeenCalledWith('/flota/mantenimientos/m1/iniciar/', {}, { headers: { 'Idempotency-Key': 'ini-key' } });

    await flotaService.completarMantenimiento('m1', { costo_mano_obra_usd: '50.00', idempotencyKey: 'cmp-key' });
    expect(post).toHaveBeenCalledWith(
      '/flota/mantenimientos/m1/completar/',
      { costo_mano_obra_usd: '50.00' },
      { headers: { 'Idempotency-Key': 'cmp-key' } },
    );

    await flotaService.cancelarMantenimiento('m1');
    expect(post).toHaveBeenCalledWith('/flota/mantenimientos/m1/cancelar/', {}, { headers: { 'Idempotency-Key': 'idem-flota-1' } });

    await flotaService.listDocumentos({ estado: 'VENCIDO' });
    expect(get).toHaveBeenCalledWith('/flota/documentos/?estado=VENCIDO');

    await flotaService.createDocumento({
      id_unidad: 'u1',
      tipo_documento: 'RCV',
      numero_documento: 'RCV-1',
      fecha_vencimiento: '2026-12-31',
    });
    expect(post).toHaveBeenCalledWith('/flota/documentos/', expect.objectContaining({ numero_documento: 'RCV-1' }));

    await flotaService.evaluarVencimientos('2026-12-02', 'ev-key');
    expect(post).toHaveBeenCalledWith(
      '/flota/documentos/evaluar-vencimientos/',
      { fecha_referencia: '2026-12-02' },
      { headers: { 'Idempotency-Key': 'ev-key' } },
    );

    await flotaService.listAsignaciones({ vigente: 'true' });
    expect(get).toHaveBeenCalledWith('/flota/asignaciones/?vigente=true');

    // Ramas sin parámetros opcionales
    await flotaService.listUnidades();
    expect(get).toHaveBeenCalledWith('/flota/unidades/');
    await flotaService.getTcoResumen();
    expect(get).toHaveBeenCalledWith('/flota/unidades/tco-resumen/');
    await flotaService.listLecturasOdometro();
    expect(get).toHaveBeenCalledWith('/flota/lecturas-odometro/');
    await flotaService.listCargasCombustible();
    expect(get).toHaveBeenCalledWith('/flota/cargas-combustible/');
    await flotaService.listMantenimientos();
    expect(get).toHaveBeenCalledWith('/flota/mantenimientos/');
    await flotaService.listDocumentos();
    expect(get).toHaveBeenCalledWith('/flota/documentos/');
    await flotaService.evaluarVencimientos();
    expect(post).toHaveBeenCalledWith(
      '/flota/documentos/evaluar-vencimientos/',
      {},
      { headers: { 'Idempotency-Key': 'idem-flota-1' } },
    );
    await flotaService.listAsignaciones();
    expect(get).toHaveBeenCalledWith('/flota/asignaciones/');
  });
});
