import { describe, it, expect, vi, beforeEach } from 'vitest';

vi.mock('../services/api', () => ({
  API_URL: 'http://localhost:8000/api',
  get: vi.fn(),
  post: vi.fn(),
  patch: vi.fn(),
  del: vi.fn(),
  fetchBlob: vi.fn(),
}));

vi.mock('../lib/idempotency', () => ({
  IDEMPOTENCY_HEADER: 'Idempotency-Key',
  newIdempotencyKey: vi.fn(() => 'idem-tms-1'),
}));

import { get, post, patch, del, fetchBlob } from '../services/api';
import { tmsService } from '../services/tmsService';

describe('tmsService (PR-10.10)', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('CRUD de zonas y tarifas', async () => {
    vi.mocked(get).mockResolvedValue([{ id_zona: 'z1' }]);
    await tmsService.zonas.list('Caracas');
    expect(get).toHaveBeenCalledWith('/despacho/zonas-logisticas/?search=Caracas');

    vi.mocked(post).mockResolvedValue({ id_zona: 'z2' });
    await tmsService.zonas.create({ codigo: 'Z1', nombre: 'Centro' });
    expect(post).toHaveBeenCalledWith('/despacho/zonas-logisticas/', { codigo: 'Z1', nombre: 'Centro' });

    vi.mocked(patch).mockResolvedValue({ id_zona: 'z2' });
    await tmsService.zonas.update('z2', { nombre: 'Centro Norte' });
    expect(patch).toHaveBeenCalledWith('/despacho/zonas-logisticas/z2/', { nombre: 'Centro Norte' });

    vi.mocked(del).mockResolvedValue(undefined);
    await tmsService.zonas.remove('z2');
    expect(del).toHaveBeenCalledWith('/despacho/zonas-logisticas/z2/');

    vi.mocked(get).mockResolvedValue([{ id_tarifa: 't1' }]);
    await tmsService.tarifas.list('z1');
    expect(get).toHaveBeenCalledWith('/despacho/tarifas-flete/?zona=z1');

    await tmsService.tarifas.create({
      id_zona: 'z1',
      tipo_calculo: 'FIJA',
      monto_base_usd: '10.00',
      tarifa_unidad_usd: '1.00',
      minimo_usd: '10.00',
    });
    expect(post).toHaveBeenCalledWith('/despacho/tarifas-flete/', expect.any(Object));

    await tmsService.tarifas.update('t1', { monto_base_usd: '12.00' });
    expect(patch).toHaveBeenCalledWith('/despacho/tarifas-flete/t1/', { monto_base_usd: '12.00' });

    await tmsService.tarifas.remove('t1');
    expect(del).toHaveBeenCalledWith('/despacho/tarifas-flete/t1/');
  });

  it('CRUD de vehículos y conductores + GPS idempotente', async () => {
    vi.mocked(get).mockResolvedValue([{ id_vehiculo: 'v1' }]);
    await tmsService.vehiculos.list({ estado: 'DISPONIBLE', search: 'ABC' });
    expect(get).toHaveBeenCalledWith('/despacho/vehiculos/?estado=DISPONIBLE&search=ABC');

    vi.mocked(post).mockResolvedValue({ id_vehiculo: 'v1' });
    await tmsService.vehiculos.create({
      placa: 'ABC-123',
      marca_modelo: 'NHR',
      tipo_vehiculo: 'PANEL',
      capacidad_kg: '1500.00',
    });
    expect(post).toHaveBeenCalledWith('/despacho/vehiculos/', expect.any(Object));

    await tmsService.vehiculos.update('v1', { marca_modelo: 'NPR' });
    expect(patch).toHaveBeenCalledWith('/despacho/vehiculos/v1/', { marca_modelo: 'NPR' });

    await tmsService.vehiculos.actualizarGps('v1', { latitud: '10.48', longitud: '-66.90' });
    expect(post).toHaveBeenCalledWith(
      '/despacho/vehiculos/v1/actualizar-gps/',
      { latitud: '10.48', longitud: '-66.90' },
      { headers: { 'Idempotency-Key': 'idem-tms-1' } },
    );

    await tmsService.vehiculos.remove('v1');
    expect(del).toHaveBeenCalledWith('/despacho/vehiculos/v1/');

    vi.mocked(get).mockResolvedValue([{ id_conductor: 'c1' }]);
    await tmsService.conductores.list('Pedro');
    expect(get).toHaveBeenCalledWith('/despacho/conductores/?search=Pedro');

    await tmsService.conductores.create({ nombre_completo: 'Pedro', cedula: 'V-1' });
    expect(post).toHaveBeenCalledWith('/despacho/conductores/', expect.any(Object));

    await tmsService.conductores.update('c1', { disponible: false });
    expect(patch).toHaveBeenCalledWith('/despacho/conductores/c1/', { disponible: false });

    await tmsService.conductores.remove('c1');
    expect(del).toHaveBeenCalledWith('/despacho/conductores/c1/');
  });

  it('rutas VRP, acciones idempotentes, delivery externo, guía SENIAT, paradas y tracking público', async () => {
    vi.mocked(get).mockResolvedValue({ count: 0, results: [] });
    await tmsService.rutas.list({ estado: 'PLANIFICADA', search: 'R-1' });
    expect(get).toHaveBeenCalledWith('/despacho/rutas/?estado=PLANIFICADA&search=R-1');

    vi.mocked(post).mockResolvedValue({ rutas_creadas: 1 });
    await tmsService.rutas.optimizarVrp({
      id_almacen_origen: 'alm-1',
      despachos: ['d1'],
      vehiculos: ['v1'],
      origen_lat: '10.48',
      origen_lng: '-66.90',
    });
    expect(post).toHaveBeenCalledWith(
      '/despacho/rutas/optimizar-vrp/',
      expect.any(Object),
      { headers: { 'Idempotency-Key': 'idem-tms-1' } },
    );

    await tmsService.rutas.iniciar('r1');
    expect(post).toHaveBeenCalledWith(
      '/despacho/rutas/r1/iniciar/',
      {},
      { headers: { 'Idempotency-Key': 'idem-tms-1' } },
    );

    await tmsService.rutas.cancelar('r1');
    expect(post).toHaveBeenCalledWith(
      '/despacho/rutas/r1/cancelar/',
      {},
      { headers: { 'Idempotency-Key': 'idem-tms-1' } },
    );

    await tmsService.rutas.cotizarDelivery({
      proveedor: 'SIMULADO',
      origen_lat: '10.48',
      origen_lng: '-66.90',
      destino_lat: '10.49',
      destino_lng: '-66.85',
    });
    expect(post).toHaveBeenCalledWith('/despacho/rutas/cotizar-delivery/', expect.any(Object));

    await tmsService.rutas.solicitarDelivery('r1', {
      proveedor: 'RIDERY',
      destino_lat: '10.49',
      destino_lng: '-66.85',
      direccion_destino: 'Chacao',
    });
    expect(post).toHaveBeenCalledWith(
      '/despacho/rutas/r1/solicitar-delivery/',
      expect.any(Object),
      { headers: { 'Idempotency-Key': 'idem-tms-1' } },
    );

    await tmsService.rutas.emitirGuiaSeniat('r1', 'UNIDIGITAL');
    expect(post).toHaveBeenCalledWith(
      '/despacho/rutas/r1/emitir-guia-seniat/',
      { proveedor: 'UNIDIGITAL' },
      { headers: { 'Idempotency-Key': 'idem-tms-1' } },
    );

    vi.mocked(get).mockResolvedValue({ estado: 'EN_CAMINO' });
    await tmsService.rutas.trackingDelivery('r1');
    expect(get).toHaveBeenCalledWith('/despacho/rutas/r1/tracking-delivery/');

    await tmsService.rutas.torreControl('emp-1');
    expect(get).toHaveBeenCalledWith('/despacho/rutas/torre-control/?empresa=emp-1');

    vi.mocked(get).mockResolvedValue([{ id_parada: 'p1' }]);
    await tmsService.paradas.list('r1');
    expect(get).toHaveBeenCalledWith('/despacho/paradas/?ruta=r1');

    vi.mocked(get).mockResolvedValue({ tracking_url: 'http://x' });
    await tmsService.paradas.whatsappTracking('p1', 'https://app.omni.local');
    expect(get).toHaveBeenCalledWith(
      '/despacho/paradas/p1/whatsapp-tracking/?base_url=https%3A%2F%2Fapp.omni.local',
    );

    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: () => Promise.resolve({ numero_despacho: 'DSP-1', estado: 'EN_CAMINO' }),
    });
    vi.stubGlobal('fetch', fetchMock);
    const pub = await tmsService.getTrackingPublico('tok-1');
    expect(pub.numero_despacho).toBe('DSP-1');

    fetchMock.mockResolvedValueOnce({
      ok: false,
      status: 404,
      json: () => Promise.resolve({ detail: 'No existe' }),
    });
    await expect(tmsService.getTrackingPublico('bad')).rejects.toThrow('No existe');
    vi.unstubAllGlobals();
  });

  it('Plan 12 Ola C: PIN chofer, cumplimiento vial, consolidar cliente, QR, PDFs, mapa, causales y devoluciones puerta', async () => {
    vi.mocked(post).mockResolvedValue({ id_conductor: 'c1', pin_configurado: true });
    await tmsService.conductores.configurarPin('c1', '246810');
    expect(post).toHaveBeenCalledWith(
      '/despacho/conductores/c1/configurar-pin/',
      { pin: '246810' },
      { headers: { 'Idempotency-Key': 'idem-tms-1' } },
    );

    vi.mocked(patch).mockResolvedValue({ id_ruta: 'r1' });
    await tmsService.rutas.update('r1', { ayudante_nombre: 'Juan', numeros_precinto: 'P-1,P-2' });
    expect(patch).toHaveBeenCalledWith('/despacho/rutas/r1/', {
      ayudante_nombre: 'Juan',
      numeros_precinto: 'P-1,P-2',
    });

    await tmsService.rutas.iniciar('r1', undefined, true);
    expect(post).toHaveBeenCalledWith(
      '/despacho/rutas/r1/iniciar/',
      { bloquear_si_vencido: true },
      { headers: { 'Idempotency-Key': 'idem-tms-1' } },
    );

    vi.mocked(get).mockResolvedValue({ cumple: true, alertas: [] });
    await tmsService.rutas.verificarCumplimiento('r1');
    expect(get).toHaveBeenCalledWith('/despacho/rutas/r1/verificar-cumplimiento/');

    await tmsService.rutas.consolidarParadasCliente('r1');
    expect(post).toHaveBeenCalledWith(
      '/despacho/rutas/r1/consolidar-paradas-cliente/',
      {},
      { headers: { 'Idempotency-Key': 'idem-tms-1' } },
    );

    await tmsService.rutas.generarAccesoQr('r1', { ttl_horas: 48, base_url: 'https://app.omni.local' });
    expect(post).toHaveBeenCalledWith(
      '/despacho/rutas/r1/generar-acceso-qr/',
      { ttl_horas: 48, base_url: 'https://app.omni.local' },
      { headers: { 'Idempotency-Key': 'idem-tms-1' } },
    );

    vi.mocked(fetchBlob).mockResolvedValue(new Blob(['%PDF-1.4']));
    await tmsService.rutas.descargarManifiestoPdf('r1', 'https://app.omni.local');
    expect(fetchBlob).toHaveBeenCalledWith(
      '/despacho/rutas/r1/manifiesto-pdf/?base_url=https%3A%2F%2Fapp.omni.local',
    );
    await tmsService.rutas.descargarConsolidadoCargaPdf('r1');
    expect(fetchBlob).toHaveBeenCalledWith('/despacho/rutas/r1/consolidado-carga-pdf/');

    await tmsService.rutas.mapaRuta('r1', true);
    expect(get).toHaveBeenCalledWith('/despacho/rutas/r1/mapa-ruta/?usar_osrm=1');
    await tmsService.rutas.mapaRuta('r1', false);
    expect(get).toHaveBeenCalledWith('/despacho/rutas/r1/mapa-ruta/');

    await tmsService.rutas.cerrar('r1', { kilometraje_final: '12500' });
    expect(post).toHaveBeenCalledWith(
      '/despacho/rutas/r1/cerrar/',
      { kilometraje_final: '12500' },
      { headers: { 'Idempotency-Key': 'idem-tms-1' } },
    );

    vi.mocked(get).mockResolvedValue([{ id_causal: 'cau-1', codigo: 'CLIENTE_CERRADO' }]);
    await tmsService.causales.list('ENTREGA_FALLIDA');
    expect(get).toHaveBeenCalledWith('/despacho/causales-novedad/?tipo=ENTREGA_FALLIDA');

    await tmsService.causales.cargarCatalogo();
    expect(post).toHaveBeenCalledWith(
      '/despacho/causales-novedad/cargar-catalogo/',
      {},
      { headers: { 'Idempotency-Key': 'idem-tms-1' } },
    );

    vi.mocked(get).mockResolvedValue([{ id_devolucion_puerta: 'dev-1', estado: 'REGISTRADA_CHOFER' }]);
    await tmsService.devolucionesPuerta.list({ ruta: 'r1', estado: 'REGISTRADA_CHOFER' });
    expect(get).toHaveBeenCalledWith('/despacho/devoluciones-puerta/?ruta=r1&estado=REGISTRADA_CHOFER');

    await tmsService.devolucionesPuerta.confirmarRecepcion('dev-1', {
      decision: 'RECIBIDA_GALPON',
      ingresar_inventario: true,
    });
    expect(post).toHaveBeenCalledWith(
      '/despacho/devoluciones-puerta/dev-1/confirmar-recepcion/',
      { decision: 'RECIBIDA_GALPON', ingresar_inventario: true },
      { headers: { 'Idempotency-Key': 'idem-tms-1' } },
    );
  });
});
