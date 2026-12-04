import { describe, it, expect, vi, beforeEach } from 'vitest';

vi.mock('../services/api', () => ({
  get: vi.fn(),
  post: vi.fn(),
  patch: vi.fn(),
  del: vi.fn(),
}));

vi.mock('../lib/idempotency', () => ({
  IDEMPOTENCY_HEADER: 'Idempotency-Key',
  newIdempotencyKey: vi.fn(() => 'idem-key-123'),
}));

vi.mock('../utils/descarga', () => ({
  descargarArchivoAutenticado: vi.fn(),
}));

import { get, post, patch, del } from '../services/api';
import { descargarArchivoAutenticado } from '../utils/descarga';
import {
  fichasSalarialesDualService,
  prestamosEmpleadosService,
  nominaDualService,
  vacacionesIndividualesService,
  liquidacionesEmpleadosService,
} from '../services/nominaDualService';

describe('nominaDualService (PR-10.9)', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('crud de fichasSalarialesDualService con filtros y paginación', async () => {
    vi.mocked(get).mockResolvedValue({ count: 1, results: [{ id_ficha: 'f1' }] });
    const list = await fichasSalarialesDualService.list({
      canal_pago_gerencial: 'ZELLE',
      search: 'Ana',
    });
    expect(list).toEqual([{ id_ficha: 'f1' }]);
    expect(get).toHaveBeenCalledWith(
      '/nomina/fichas-salariales-dual/?canal_pago_gerencial=ZELLE&search=Ana',
    );

    vi.mocked(post).mockResolvedValue({ id_ficha: 'f2' });
    await fichasSalarialesDualService.create({
      id_empresa: 'e1',
      id_empleado: 1,
      salario_base_formal_ves: '130.00',
      cestaticket_mensual_ves: '1600.00',
      porcentaje_ari: '0.00',
      cargas_familiares: 0,
      banco_formal: 'Banesco',
      cuenta_bancaria_formal: '01340000112233445566',
      tipo_cuenta_formal: 'CORRIENTE',
      paquete_objetivo_mensual: '300.00',
      bono_fijo_gerencial: '0.00',
      canal_pago_gerencial: 'EFECTIVO_USD',
      referencia_pago_gerencial: '',
      activo: true,
    });
    expect(post).toHaveBeenCalledWith('/nomina/fichas-salariales-dual/', expect.any(Object));

    vi.mocked(patch).mockResolvedValue({ id_ficha: 'f2' });
    await fichasSalarialesDualService.update('f2', { paquete_objetivo_mensual: '350.00' });
    expect(patch).toHaveBeenCalledWith('/nomina/fichas-salariales-dual/f2/', {
      paquete_objetivo_mensual: '350.00',
    });

    vi.mocked(del).mockResolvedValue(undefined);
    await fichasSalarialesDualService.remove('f2');
    expect(del).toHaveBeenCalledWith('/nomina/fichas-salariales-dual/f2/');
  });

  it('crud y anulación de prestamosEmpleadosService', async () => {
    vi.mocked(get).mockResolvedValue([{ id_prestamo: 'pr1' }]);
    const res = await prestamosEmpleadosService.list({ estado: 'ACTIVO', ambito_descuento: 'GERENCIAL' });
    expect(res).toHaveLength(1);
    expect(get).toHaveBeenCalledWith(
      '/nomina/prestamos-empleados/?estado=ACTIVO&ambito_descuento=GERENCIAL',
    );

    vi.mocked(post).mockResolvedValue({ id_prestamo: 'pr2' });
    await prestamosEmpleadosService.create({
      id_empresa: 'e1',
      id_empleado: 1,
      ambito_descuento: 'GERENCIAL',
      monto_principal: '100.00',
      cuotas_totales: 2,
      monto_cuota: '50.00',
      saldo_pendiente: '100.00',
      fecha_otorgamiento: '2026-06-01',
    });
    expect(post).toHaveBeenCalledWith('/nomina/prestamos-empleados/', expect.any(Object));

    vi.mocked(patch).mockResolvedValue({ id_prestamo: 'pr2' });
    await prestamosEmpleadosService.update('pr2', { observaciones: 'Editado' });
    expect(patch).toHaveBeenCalledWith('/nomina/prestamos-empleados/pr2/', {
      observaciones: 'Editado',
    });

    await prestamosEmpleadosService.anular('pr2');
    expect(post).toHaveBeenCalledWith('/nomina/prestamos-empleados/pr2/anular/', {});
  });

  it('procesarDual envía Idempotency-Key y cubre dispersiones, arqueo, simulador y exportadores', async () => {
    vi.mocked(post).mockResolvedValue({ total_dispersiones: 1 });
    await nominaDualService.procesarDual({ id_periodo_nomina: 'per-1', tasa_bcv: '45.00' });
    expect(post).toHaveBeenCalledWith(
      '/nomina/procesos-nomina/procesar-dual/',
      { id_periodo_nomina: 'per-1', tasa_bcv: '45.00' },
      { headers: { 'Idempotency-Key': 'idem-key-123' } },
    );

    vi.mocked(get).mockResolvedValue([{ id_dispersion: 'd1' }]);
    await nominaDualService.listarDispersiones({
      id_proceso_nomina: 'proc-1',
      canal_pago: 'EFECTIVO_USD',
      estado: 'PENDIENTE',
    });
    expect(get).toHaveBeenCalledWith(
      '/nomina/dispersiones-nomina/?id_proceso_nomina=proc-1&canal_pago=EFECTIVO_USD&estado=PENDIENTE',
    );

    await nominaDualService.marcarDispersionPagada('d1');
    expect(post).toHaveBeenCalledWith('/nomina/dispersiones-nomina/d1/marcar-pagado/', {});

    vi.mocked(get).mockResolvedValue({ total_efectivo_usd: '125.00', boveda_billetes: {} });
    await nominaDualService.obtenerArqueoEfectivo('proc-1');
    expect(get).toHaveBeenCalledWith('/nomina/dispersiones-nomina/arqueo-efectivo/?id_proceso_nomina=proc-1');
    await nominaDualService.obtenerArqueoEfectivo();
    expect(get).toHaveBeenCalledWith('/nomina/dispersiones-nomina/arqueo-efectivo/');

    await nominaDualService.simularLiquidacion({
      id_empleado: 1,
      salario_mensual_integral: '500.00',
      fecha_egreso: '2026-06-30',
      despido_injustificado: true,
    });
    expect(post).toHaveBeenCalledWith('/nomina/simulador-liquidacion/', expect.any(Object));

    await nominaDualService.exportarTxtBanco('proc-12345678', 'BANESCO_TXT');
    expect(descargarArchivoAutenticado).toHaveBeenCalledWith(
      '/nomina/procesos-nomina/proc-12345678/exportar-banco/?banco=BANESCO_TXT',
      'nomina_banesco_txt_proc-123.txt',
    );

    await nominaDualService.exportarTxtParafiscal('proc-12345678', 'FAOV');
    expect(descargarArchivoAutenticado).toHaveBeenCalledWith(
      '/nomina/procesos-nomina/proc-12345678/exportar-parafiscal/?ente=FAOV',
      'parafiscal_faov_proc-123.txt',
    );

    await nominaDualService.descargarReciboPdf('nom-12345678', 'CONSOLIDADO');
    expect(descargarArchivoAutenticado).toHaveBeenCalledWith(
      '/nomina/nominas/nom-12345678/recibo-pdf/?modo=CONSOLIDADO',
      'recibo_nomina_consolidado_nom-1234.pdf',
    );
  });

  it('cubre vacacionesIndividualesService y liquidacionesEmpleadosService completos', async () => {
    vi.mocked(get).mockResolvedValueOnce([{ id_vacacion: 'vac-1' }]);
    const vacs = await vacacionesIndividualesService.list({ estado: 'BORRADOR' });
    expect(vacs).toHaveLength(1);
    expect(get).toHaveBeenCalledWith('/nomina/vacaciones-individuales/?estado=BORRADOR');

    vi.mocked(post).mockResolvedValue({ id_vacacion: 'vac-2' });
    await vacacionesIndividualesService.create({
      id_empresa: 'e1',
      id_empleado: 1,
      fecha_inicio: '2026-07-01',
      fecha_fin: '2026-07-15',
      dias_disfrute: '15',
    });
    expect(post).toHaveBeenCalledWith('/nomina/vacaciones-individuales/', expect.any(Object));
    await vacacionesIndividualesService.aprobar('vac-2');
    expect(post).toHaveBeenCalledWith('/nomina/vacaciones-individuales/vac-2/aprobar/', {});
    await vacacionesIndividualesService.pagar('vac-2', { id_cuenta_bancaria: 'cta-1', referencia: 'PAG-1' });
    expect(post).toHaveBeenCalledWith('/nomina/vacaciones-individuales/vac-2/pagar/', {
      id_cuenta_bancaria: 'cta-1',
      referencia: 'PAG-1',
    });
    await vacacionesIndividualesService.anular('vac-2');
    expect(post).toHaveBeenCalledWith('/nomina/vacaciones-individuales/vac-2/anular/', {});

    vi.mocked(get).mockResolvedValueOnce({ results: [{ id_liquidacion: 'liq-1' }] });
    const liqs = await liquidacionesEmpleadosService.list({ estado: 'APROBADA' });
    expect(liqs).toHaveLength(1);
    expect(get).toHaveBeenCalledWith('/nomina/liquidaciones-empleados/?estado=APROBADA');

    vi.mocked(post).mockResolvedValue({ id_liquidacion: 'liq-2' });
    await liquidacionesEmpleadosService.create({
      id_empresa: 'e1',
      id_empleado: 1,
      fecha_egreso: '2026-07-31',
      motivo_egreso: 'RENUNCIA',
    });
    expect(post).toHaveBeenCalledWith('/nomina/liquidaciones-empleados/', expect.any(Object));
    await liquidacionesEmpleadosService.aprobar('liq-2');
    expect(post).toHaveBeenCalledWith('/nomina/liquidaciones-empleados/liq-2/aprobar/', {});
    await liquidacionesEmpleadosService.pagar('liq-2', { id_cuenta_bancaria: 'cta-1', fecha_pago: '2026-08-01' });
    expect(post).toHaveBeenCalledWith('/nomina/liquidaciones-empleados/liq-2/pagar/', {
      id_cuenta_bancaria: 'cta-1',
      fecha_pago: '2026-08-01',
    });
    await liquidacionesEmpleadosService.anular('liq-2');
    expect(post).toHaveBeenCalledWith('/nomina/liquidaciones-empleados/liq-2/anular/', {});
  });
});
