import { describe, it, expect, vi, beforeEach } from 'vitest';

vi.mock('../services/api', () => ({
  get: vi.fn(),
  post: vi.fn(),
  patch: vi.fn(),
  del: vi.fn(),
  fetchBlob: vi.fn(),
}));

import { del, get, post, patch, fetchBlob } from '../services/api';
import {
  contabilidadService,
  type CrearCuentaPayload,
  type MapeoContablePayload,
} from '../services/contabilidadService';

const cuentaPayload: CrearCuentaPayload = {
  id_empresa: 'e1',
  codigo_cuenta: '6.1.01',
  nombre_cuenta: 'Servicios básicos',
  tipo_cuenta: 'GASTO',
  naturaleza: 'DEUDORA',
  id_cuenta_padre: null,
  nivel: 3,
};

const mapeoPayload: MapeoContablePayload = {
  id_empresa: 'e1',
  tipo_asiento: 'GASTO',
  cuenta_debe: 'cta-1',
  cuenta_haber: 'cta-2',
  descripcion_plantilla: 'Gasto contado',
  activo: true,
};

describe('contabilidadService — plan de cuentas', () => {
  beforeEach(() => vi.clearAllMocks());

  it('getPlanCuentas normaliza array directo', async () => {
    vi.mocked(get).mockResolvedValueOnce([{ id_cuenta_contable: 'c1' }]);
    const r = await contabilidadService.getPlanCuentas();
    expect(get).toHaveBeenCalledWith('/contabilidad/plan-cuentas/?page_size=1000');
    expect(r).toEqual([{ id_cuenta_contable: 'c1' }]);
  });

  it('getPlanCuentas normaliza respuesta paginada', async () => {
    vi.mocked(get).mockResolvedValueOnce({ count: 1, results: [{ id_cuenta_contable: 'c1' }] });
    expect((await contabilidadService.getPlanCuentas()).length).toBe(1);
  });

  it('getPlanCuentas ante respuesta inesperada devuelve []', async () => {
    vi.mocked(get).mockResolvedValueOnce(null as unknown as never);
    expect(await contabilidadService.getPlanCuentas()).toEqual([]);
  });

  it('crearCuenta postea el payload', async () => {
    vi.mocked(post).mockResolvedValue({ id_cuenta_contable: 'c2' });
    await contabilidadService.crearCuenta(cuentaPayload);
    expect(post).toHaveBeenCalledWith('/contabilidad/plan-cuentas/', cuentaPayload);
  });

  it('crearCuenta propaga el error del backend', async () => {
    vi.mocked(post).mockRejectedValueOnce(new Error('código duplicado'));
    await expect(contabilidadService.crearCuenta(cuentaPayload)).rejects.toThrow('duplicado');
  });
});

describe('contabilidadService — asientos', () => {
  beforeEach(() => vi.clearAllMocks());

  it('getAsientosPaginated sin filtros usa solo page/page_size por defecto', async () => {
    vi.mocked(get).mockResolvedValueOnce({ count: 0, results: [] });
    await contabilidadService.getAsientosPaginated();
    expect(get).toHaveBeenCalledWith('/contabilidad/asientos-contables/?page=1&page_size=20');
  });

  it('getAsientosPaginated con page/pageSize explícitos', async () => {
    vi.mocked(get).mockResolvedValueOnce({ count: 0, results: [] });
    await contabilidadService.getAsientosPaginated(3, 50);
    expect(get).toHaveBeenCalledWith('/contabilidad/asientos-contables/?page=3&page_size=50');
  });

  it('getAsientosPaginated aplica TODOS los filtros (estado + rango de fechas)', async () => {
    vi.mocked(get).mockResolvedValueOnce({ count: 0, results: [] });
    await contabilidadService.getAsientosPaginated(1, 20, {
      estado: 'APROBADO',
      fechaDesde: '2026-01-01',
      fechaHasta: '2026-12-31',
    });
    expect(get).toHaveBeenCalledWith(
      '/contabilidad/asientos-contables/?page=1&page_size=20&estado_asiento=APROBADO&fecha_asiento__gte=2026-01-01&fecha_asiento__lte=2026-12-31',
    );
  });

  it('getAsientosPaginated solo con estado', async () => {
    vi.mocked(get).mockResolvedValueOnce({ count: 0, results: [] });
    await contabilidadService.getAsientosPaginated(1, 20, { estado: 'BORRADOR' });
    expect(get).toHaveBeenCalledWith(
      '/contabilidad/asientos-contables/?page=1&page_size=20&estado_asiento=BORRADOR',
    );
  });

  it('getAsientosPaginated solo con fechaDesde', async () => {
    vi.mocked(get).mockResolvedValueOnce({ count: 0, results: [] });
    await contabilidadService.getAsientosPaginated(1, 20, { fechaDesde: '2026-06-01' });
    expect(get).toHaveBeenCalledWith(
      '/contabilidad/asientos-contables/?page=1&page_size=20&fecha_asiento__gte=2026-06-01',
    );
  });

  it('getAsientosPaginated solo con fechaHasta', async () => {
    vi.mocked(get).mockResolvedValueOnce({ count: 0, results: [] });
    await contabilidadService.getAsientosPaginated(1, 20, { fechaHasta: '2026-06-30' });
    expect(get).toHaveBeenCalledWith(
      '/contabilidad/asientos-contables/?page=1&page_size=20&fecha_asiento__lte=2026-06-30',
    );
  });

  it('getAsientosPaginated devuelve la respuesta paginada tal cual (rama with results)', async () => {
    const paginada = { count: 1, next: null, previous: null, results: [{ id_asiento: 'a1' }] };
    vi.mocked(get).mockResolvedValueOnce(paginada);
    const r = await contabilidadService.getAsientosPaginated();
    expect(r).toBe(paginada);
  });

  it('getAsientosPaginated envuelve un array directo en estructura paginada (rama sin results)', async () => {
    vi.mocked(get).mockResolvedValueOnce([{ id_asiento: 'a1' }, { id_asiento: 'a2' }]);
    const r = await contabilidadService.getAsientosPaginated();
    expect(r.count).toBe(2);
    expect(r.next).toBeNull();
    expect(r.results.map((a) => a.id_asiento)).toEqual(['a1', 'a2']);
  });

  it('getAsientosPaginated ante respuesta nula envuelve [] (paginada fallback)', async () => {
    vi.mocked(get).mockResolvedValueOnce(null as unknown as never);
    const r = await contabilidadService.getAsientosPaginated();
    expect(r.count).toBe(0);
    expect(r.results).toEqual([]);
  });

  it('getAsiento pega al detalle por id', async () => {
    vi.mocked(get).mockResolvedValueOnce({ id_asiento: 'a1' });
    await contabilidadService.getAsiento('a1');
    expect(get).toHaveBeenCalledWith('/contabilidad/asientos-contables/a1/');
  });

  it('getDetallesAsiento normaliza array directo', async () => {
    vi.mocked(get).mockResolvedValueOnce([{ id_detalle_asiento: 'd1' }]);
    const r = await contabilidadService.getDetallesAsiento('a1');
    expect(get).toHaveBeenCalledWith('/contabilidad/detalles-asiento/?id_asiento=a1');
    expect(r.length).toBe(1);
  });

  it('getDetallesAsiento normaliza respuesta paginada', async () => {
    vi.mocked(get).mockResolvedValueOnce({ results: [{ id_detalle_asiento: 'd1' }] });
    expect((await contabilidadService.getDetallesAsiento('a1')).length).toBe(1);
  });
});

describe('contabilidadService — mapeos', () => {
  beforeEach(() => vi.clearAllMocks());

  it('getMapeos normaliza array directo', async () => {
    vi.mocked(get).mockResolvedValueOnce([{ id_mapeo: 'm1' }]);
    const r = await contabilidadService.getMapeos();
    expect(get).toHaveBeenCalledWith('/contabilidad/mapeos-contables/');
    expect(r.length).toBe(1);
  });

  it('getMapeos normaliza respuesta paginada', async () => {
    vi.mocked(get).mockResolvedValueOnce({ results: [{ id_mapeo: 'm1' }] });
    expect((await contabilidadService.getMapeos()).length).toBe(1);
  });

  it('getTiposAsiento normaliza la lista', async () => {
    vi.mocked(get).mockResolvedValueOnce([{ value: 'GASTO', label: 'Gasto' }]);
    const r = await contabilidadService.getTiposAsiento();
    expect(get).toHaveBeenCalledWith('/contabilidad/mapeos-contables/tipos-asiento/');
    expect(r[0].value).toBe('GASTO');
  });

  it('getTiposAsiento ante respuesta inesperada devuelve []', async () => {
    vi.mocked(get).mockResolvedValueOnce(undefined as unknown as never);
    expect(await contabilidadService.getTiposAsiento()).toEqual([]);
  });

  it('crearMapeo postea el payload', async () => {
    vi.mocked(post).mockResolvedValue({ id_mapeo: 'm1' });
    await contabilidadService.crearMapeo(mapeoPayload);
    expect(post).toHaveBeenCalledWith('/contabilidad/mapeos-contables/', mapeoPayload);
  });

  it('crearMapeo propaga el error del backend', async () => {
    vi.mocked(post).mockRejectedValueOnce(new Error('mapeo duplicado'));
    await expect(contabilidadService.crearMapeo(mapeoPayload)).rejects.toThrow('duplicado');
  });

  it('actualizarMapeo parchea por id con payload parcial', async () => {
    vi.mocked(patch).mockResolvedValue({ id_mapeo: 'm1' });
    await contabilidadService.actualizarMapeo('m1', { activo: false });
    expect(patch).toHaveBeenCalledWith('/contabilidad/mapeos-contables/m1/', { activo: false });
  });
});

describe('contabilidadService — diarios, reversión y períodos (Ola B1)', () => {
  beforeEach(() => vi.clearAllMocks());

  it('revertirAsiento postea al endpoint de reversión', async () => {
    vi.mocked(post).mockResolvedValueOnce({ id_asiento: 'rev-1' });
    await contabilidadService.revertirAsiento('a1', { motivo: 'Error' });
    expect(post).toHaveBeenCalledWith('/contabilidad/asientos-contables/a1/revertir/', {
      motivo: 'Error',
    });
  });

  it('CRUD de diarios contables', async () => {
    vi.mocked(get).mockResolvedValueOnce({ results: [{ id_diario: 'd1' }] });
    const lista = await contabilidadService.getDiarios({ tipo: 'VENTAS' });
    expect(get).toHaveBeenCalledWith('/contabilidad/diarios/?page_size=200&tipo=VENTAS');
    expect(lista).toHaveLength(1);

    vi.mocked(post).mockResolvedValueOnce({ id_diario: 'd2' });
    await contabilidadService.crearDiario({
      id_empresa: 'e1',
      codigo: 'VTA',
      nombre: 'Ventas',
      tipo: 'VENTAS',
    });
    expect(post).toHaveBeenCalledWith('/contabilidad/diarios/', {
      id_empresa: 'e1',
      codigo: 'VTA',
      nombre: 'Ventas',
      tipo: 'VENTAS',
    });

    vi.mocked(patch).mockResolvedValueOnce({ id_diario: 'd2' });
    await contabilidadService.actualizarDiario('d2', { nombre: 'Ventas 2' });
    expect(patch).toHaveBeenCalledWith('/contabilidad/diarios/d2/', { nombre: 'Ventas 2' });
  });

  it('períodos contables y cierre de ejercicio', async () => {
    vi.mocked(get).mockResolvedValueOnce([{ id_periodo: 'p1' }]);
    const periodos = await contabilidadService.getPeriodosContables(2026);
    expect(get).toHaveBeenCalledWith('/contabilidad/periodos-contables/?page_size=200&anio=2026');
    expect(periodos).toHaveLength(1);

    vi.mocked(post).mockResolvedValueOnce({ id_periodo: 'p1', estado: 'CERRADO' });
    await contabilidadService.cerrarPeriodo({ id_empresa: 'e1', anio: 2026, mes: 5 });
    expect(post).toHaveBeenCalledWith('/contabilidad/periodos-contables/cerrar/', {
      id_empresa: 'e1',
      anio: 2026,
      mes: 5,
    });

    vi.mocked(post).mockResolvedValueOnce({ id_periodo: 'p1', estado: 'ABIERTO' });
    await contabilidadService.reabrirPeriodo('p1', 'Ajuste');
    expect(post).toHaveBeenCalledWith('/contabilidad/periodos-contables/p1/reabrir/', {
      motivo: 'Ajuste',
    });

    vi.mocked(post).mockResolvedValueOnce({ anio: 2025, resultado_ejercicio: '100.00' });
    await contabilidadService.cerrarEjercicio({
      id_empresa: 'e1',
      anio: 2025,
      cuenta_resultado_acumulado: 'cta-pat',
    });
    expect(post).toHaveBeenCalledWith('/contabilidad/periodos-contables/cerrar-ejercicio/', {
      id_empresa: 'e1',
      anio: 2025,
      cuenta_resultado_acumulado: 'cta-pat',
    });
  });
});

describe('contabilidadService — reportes canónicos (PR-14 · Ola B2)', () => {
  beforeEach(() => vi.clearAllMocks());

  it('consulta los 4 reportes con filtros y exporta CSV/PDF via fetchBlob', async () => {
    vi.mocked(get).mockResolvedValue({ ok: true });
    await contabilidadService.getBalanceComprobacion({
      empresa_id: 'e1',
      fecha_desde: '2026-01-01',
      fecha_hasta: '2026-03-31',
      id_diario: 'd1',
      incluir_equivalentes_usd: true,
    });
    expect(get).toHaveBeenCalledWith(
      '/contabilidad/reportes/balance-comprobacion/?empresa_id=e1&fecha_desde=2026-01-01&fecha_hasta=2026-03-31&id_diario=d1&incluir_equivalentes_usd=true',
    );

    await contabilidadService.getEstadoResultados({
      empresa_id: 'e1',
      fecha_desde: '2026-01-01',
      fecha_hasta: '2026-03-31',
    });
    expect(get).toHaveBeenCalledWith(
      '/contabilidad/reportes/estado-resultados/?empresa_id=e1&fecha_desde=2026-01-01&fecha_hasta=2026-03-31',
    );

    await contabilidadService.getBalanceGeneral({ empresa_id: 'e1', fecha_corte: '2026-03-31' });
    expect(get).toHaveBeenCalledWith(
      '/contabilidad/reportes/balance-general/?empresa_id=e1&fecha_corte=2026-03-31',
    );

    await contabilidadService.getLibroMayorAuxiliar({
      empresa_id: 'e1',
      id_cuenta_contable: 'cta-1',
      id_contacto: 'cnt-1',
      limit: 50,
    });
    expect(get).toHaveBeenCalledWith(
      '/contabilidad/reportes/libro-mayor-auxiliar/?empresa_id=e1&id_cuenta_contable=cta-1&id_contacto=cnt-1&limit=50',
    );

    const mockBlob = new Blob(['pdf']);
    vi.mocked(fetchBlob).mockResolvedValueOnce(mockBlob);
    const resBlob = await contabilidadService.exportarReporteBlob('balance-general', 'pdf', {
      empresa_id: 'e1',
      fecha_corte: '2026-03-31',
    });
    expect(resBlob).toBe(mockBlob);
    expect(fetchBlob).toHaveBeenCalledWith(
      '/contabilidad/reportes/balance-general/?empresa_id=e1&fecha_corte=2026-03-31&formato=pdf',
      { headers: { Accept: '*/*' } },
    );

    vi.mocked(get).mockResolvedValueOnce({ results: [{ id_contacto: 'cnt-1' }] });
    const contactos = await contabilidadService.getContactosSelector();
    expect(get).toHaveBeenCalledWith('/core/contactos/?page_size=200');
    expect(contactos).toHaveLength(1);
  });

  it('soporta ámbito dual, moneda trimonetaria, centro de costo y CRUD de centros de costo', async () => {
    vi.mocked(get).mockResolvedValueOnce({ ok: true });
    await contabilidadService.getEstadoResultados({
      empresa_id: 'e1',
      fecha_desde: '2026-01-01',
      fecha_hasta: '2026-03-31',
      ambito: 'GERENCIAL',
      moneda: 'REFERENCIA',
      id_centro_costo: 'cc-1',
    });
    expect(get).toHaveBeenCalledWith(
      '/contabilidad/reportes/estado-resultados/?empresa_id=e1&fecha_desde=2026-01-01&fecha_hasta=2026-03-31&ambito=GERENCIAL&moneda=REFERENCIA&id_centro_costo=cc-1',
    );

    vi.mocked(get).mockResolvedValueOnce({ results: [{ id_centro_costo: 'cc-1', codigo: 'CC-OPS', nombre: 'Operaciones' }] });
    const centros = await contabilidadService.listCentrosCosto();
    expect(get).toHaveBeenCalledWith('/contabilidad/centros-costo/?page_size=200');
    expect(centros).toHaveLength(1);

    vi.mocked(post).mockResolvedValueOnce({ id_centro_costo: 'cc-2', codigo: 'CC-LOG', nombre: 'Logística' });
    await contabilidadService.createCentroCosto({
      id_empresa: 'e1',
      codigo: 'CC-LOG',
      nombre: 'Logística',
      tipo: 'LOGISTICA',
    });
    expect(post).toHaveBeenCalledWith('/contabilidad/centros-costo/', {
      id_empresa: 'e1',
      codigo: 'CC-LOG',
      nombre: 'Logística',
      tipo: 'LOGISTICA',
    });

    vi.mocked(patch).mockResolvedValueOnce({ id_centro_costo: 'cc-2', nombre: 'Logística VE' });
    await contabilidadService.updateCentroCosto('cc-2', { nombre: 'Logística VE' });
    expect(patch).toHaveBeenCalledWith('/contabilidad/centros-costo/cc-2/', { nombre: 'Logística VE' });

    vi.mocked(del).mockResolvedValueOnce(undefined);
    await contabilidadService.deleteCentroCosto('cc-2');
    expect(del).toHaveBeenCalledWith('/contabilidad/centros-costo/cc-2/');
  });

  it('filtro ambito en asientos, crearAsientoManual con Idempotency-Key y export xlsx', async () => {
    vi.mocked(get).mockResolvedValueOnce({ count: 0, results: [] });
    await contabilidadService.getAsientosPaginated(1, 20, { ambito: 'GERENCIAL' });
    expect(get).toHaveBeenCalledWith(
      '/contabilidad/asientos-contables/?page=1&page_size=20&ambito=GERENCIAL',
    );

    vi.mocked(post).mockResolvedValueOnce({ id_asiento: 'man-1', numero_asiento: 'MFIS-000001' });
    await contabilidadService.crearAsientoManual(
      {
        id_empresa: 'e1',
        fecha_asiento: '2026-06-10',
        descripcion: 'Manual test',
        ambito: 'FISCAL',
        aprobar: true,
        lineas: [
          { id_cuenta_contable: 'cta-1', debe: '50.00', haber: '0.00' },
          { id_cuenta_contable: 'cta-2', debe: '0.00', haber: '50.00' },
        ],
      },
      'manual-key-1',
    );
    expect(post).toHaveBeenCalledWith(
      '/contabilidad/asientos-contables/manual/',
      expect.objectContaining({ descripcion: 'Manual test', ambito: 'FISCAL' }),
      { headers: { 'Idempotency-Key': 'manual-key-1' } },
    );

    const xlsxBlob = new Blob(['xlsx']);
    vi.mocked(fetchBlob).mockResolvedValueOnce(xlsxBlob);
    const out = await contabilidadService.exportarReporteBlob('estado-resultados', 'xlsx', {
      empresa_id: 'e1',
    });
    expect(out).toBe(xlsxBlob);
    expect(fetchBlob).toHaveBeenCalledWith(
      '/contabilidad/reportes/estado-resultados/?empresa_id=e1&formato=xlsx',
      { headers: { Accept: '*/*' } },
    );
  });

  it('activos fijos, depreciación mensual y revaluación NIC 21 (Ola 2B)', async () => {
    vi.mocked(get).mockResolvedValueOnce({ count: 1, results: [{ id_activo: 'af-1' }] });
    const activos = await contabilidadService.listActivosFijos('ACTIVO');
    expect(activos).toHaveLength(1);
    expect(get).toHaveBeenCalledWith('/contabilidad/activos-fijos/?page_size=200&estado=ACTIVO');

    vi.mocked(post).mockResolvedValueOnce({ id_activo: 'af-2' });
    await contabilidadService.createActivoFijo({
      id_empresa: 'e1',
      codigo: 'AF-2',
      nombre: 'Servidor',
      fecha_adquisicion: '2026-06-01',
      fecha_inicio_depreciacion: '2026-06-01',
      costo_adquisicion: '2400.00',
      valor_residual: '0.00',
      vida_util_meses: 24,
      cuenta_activo: 'c1',
      cuenta_depreciacion_acumulada: 'c2',
      cuenta_gasto_depreciacion: 'c3',
    });
    expect(post).toHaveBeenCalledWith('/contabilidad/activos-fijos/', expect.objectContaining({ codigo: 'AF-2' }));

    vi.mocked(post).mockResolvedValueOnce({ activos_depreciados: 1, monto_total: '100.00' });
    await contabilidadService.ejecutarDepreciacionMensual({ id_empresa: 'e1', anio: 2026, mes: 6 });
    expect(post).toHaveBeenCalledWith('/contabilidad/activos-fijos/depreciar-mensual/', {
      id_empresa: 'e1',
      anio: 2026,
      mes: 6,
    });

    vi.mocked(post).mockResolvedValueOnce({ id_activo: 'af-1', estado: 'BAJA' });
    await contabilidadService.darDeBajaActivoFijo('af-1', 'Obsolescencia');
    expect(post).toHaveBeenCalledWith('/contabilidad/activos-fijos/af-1/dar-de-baja/', {
      motivo: 'Obsolescencia',
    });

    vi.mocked(get).mockResolvedValueOnce([{ id_depreciacion: 'd1' }]);
    const deps = await contabilidadService.listDepreciacionesActivo('af-1');
    expect(deps).toHaveLength(1);
    expect(get).toHaveBeenCalledWith('/contabilidad/depreciaciones-activos/?page_size=200&id_activo=af-1');

    vi.mocked(post).mockResolvedValueOnce({ ya_existia: false });
    await contabilidadService.ejecutarRevaluacionNic21({ id_empresa: 'e1', anio: 2026, mes: 6 });
    expect(post).toHaveBeenCalledWith('/contabilidad/revaluacion-nic21/', {
      id_empresa: 'e1',
      anio: 2026,
      mes: 6,
    });
  });
});
