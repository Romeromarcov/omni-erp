import { describe, it, expect, vi, beforeEach } from 'vitest';

vi.mock('../services/api', () => ({
  get: vi.fn(),
  post: vi.fn(),
  patch: vi.fn(),
  del: vi.fn(),
}));

import { get, post, patch, del } from '../services/api';
import {
  agentesDefinicionService,
  autoMejoraService,
  leccionesAgenteService,
  listarConsumoLLM,
  obtenerResumenConsumoLLM,
  prediccionesService,
  proveedoresLlmService,
  type EjecucionAgente,
} from '../services/agentesService';

const prediccion = {
  id_prediccion: 'p1',
  esta_vigente: true,
  agente: 'clasificador_gastos',
  input_texto: 'Compra de papelería',
  input_monto: '120.00',
  input_metadata: {},
  categoria_predicha: 'oficina',
  confianza: 0.91,
  razonamiento: 'Texto coincide con útiles',
  alternativas: [],
  resultado_humano: 'pendiente',
  categoria_correcta: '',
  modelo_llm: 'fallback',
  latencia_ms: 12,
  fecha_prediccion: '2026-06-23T10:00:00Z',
  id_empresa: 'e1',
};

const makeEjecucion = <T = Record<string, unknown>>(
  overrides: Partial<EjecucionAgente<T>> = {},
): EjecucionAgente<T> => ({
  id_ejecucion: 'ej-1',
  agente: 'cobranza_estratega',
  estado: 'pendiente',
  celery_task_id: 'celery-1',
  parametros: {},
  resultado: {} as T,
  mensaje_error: '',
  iniciado_por: 'u1',
  fecha_creacion: '2026-11-21T00:00:00Z',
  fecha_inicio: null,
  fecha_fin: null,
  id_empresa: 'e1',
  ...overrides,
});

describe('prediccionesService', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  // ── getAll ────────────────────────────────────────────────────────────────
  it('getAll sin filtros pide la lista base y normaliza un array directo', async () => {
    vi.mocked(get).mockResolvedValue([prediccion]);
    const res = await prediccionesService.getAll();
    expect(get).toHaveBeenCalledWith('/agentes/predicciones/');
    expect(res).toHaveLength(1);
    expect(res[0].id_prediccion).toBe('p1');
  });

  it('getAll normaliza una respuesta paginada DRF', async () => {
    vi.mocked(get).mockResolvedValue({
      count: 1,
      next: null,
      previous: null,
      results: [prediccion],
    });
    const res = await prediccionesService.getAll();
    expect(res).toEqual([prediccion]);
  });

  it('getAll devuelve [] ante una respuesta inesperada', async () => {
    vi.mocked(get).mockResolvedValue({ foo: 'bar' });
    const res = await prediccionesService.getAll();
    expect(res).toEqual([]);
  });

  it('getAll arma el querystring con agente y resultado_humano', async () => {
    vi.mocked(get).mockResolvedValue([]);
    await prediccionesService.getAll({
      agente: 'cobranza_estratega',
      resultado_humano: 'pendiente',
    });
    expect(get).toHaveBeenCalledWith(
      '/agentes/predicciones/?agente=cobranza_estratega&resultado_humano=pendiente',
    );
  });

  it('getAll solo con agente omite el resultado', async () => {
    vi.mocked(get).mockResolvedValue([]);
    await prediccionesService.getAll({ agente: 'reorden_sugeridor' });
    expect(get).toHaveBeenCalledWith('/agentes/predicciones/?agente=reorden_sugeridor');
  });

  // ── getById ─────────────────────────────────────────────────────────────────
  it('getById consulta el detalle por id', async () => {
    vi.mocked(get).mockResolvedValue(prediccion);
    const res = await prediccionesService.getById('p1');
    expect(get).toHaveBeenCalledWith('/agentes/predicciones/p1/');
    expect(res.categoria_predicha).toBe('oficina');
  });

  // ── sugerenciasActivas ────────────────────────────────────────────────────
  it('sugerenciasActivas sin límite usa el endpoint base y devuelve sugerencias', async () => {
    vi.mocked(get).mockResolvedValue({ sugerencias: [{ id: 's1' }], total: 1 });
    const res = await prediccionesService.sugerenciasActivas();
    expect(get).toHaveBeenCalledWith('/agentes/predicciones/sugerencias-activas/');
    expect(res).toEqual([{ id: 's1' }]);
  });

  it('sugerenciasActivas con límite arma el querystring', async () => {
    vi.mocked(get).mockResolvedValue({ sugerencias: [], total: 0 });
    await prediccionesService.sugerenciasActivas(5);
    expect(get).toHaveBeenCalledWith('/agentes/predicciones/sugerencias-activas/?limite=5');
  });

  it('sugerenciasActivas devuelve [] si falta el campo sugerencias', async () => {
    vi.mocked(get).mockResolvedValue({ total: 0 });
    const res = await prediccionesService.sugerenciasActivas(10);
    expect(res).toEqual([]);
  });

  // ── responder ───────────────────────────────────────────────────────────────
  it('responder postea la acción sin comentario', async () => {
    vi.mocked(post).mockResolvedValue({ id: 'p1', resultado_humano: 'aceptada' });
    const res = await prediccionesService.responder('p1', { accion: 'aceptar' });
    expect(post).toHaveBeenCalledWith('/agentes/predicciones/p1/responder/', {
      accion: 'aceptar',
    });
    expect(res.resultado_humano).toBe('aceptada');
  });

  it('responder incluye el comentario cuando se provee', async () => {
    vi.mocked(post).mockResolvedValue({ id: 'p1', resultado_humano: 'rechazada' });
    await prediccionesService.responder('p1', { accion: 'rechazar', comentario: 'No aplica' });
    expect(post).toHaveBeenCalledWith('/agentes/predicciones/p1/responder/', {
      accion: 'rechazar',
      comentario: 'No aplica',
    });
  });

  // ── evaluar ─────────────────────────────────────────────────────────────────
  it('evaluar hace PATCH solo con el resultado', async () => {
    vi.mocked(patch).mockResolvedValue(prediccion);
    await prediccionesService.evaluar('p1', { resultado_humano: 'aceptada' });
    expect(patch).toHaveBeenCalledWith('/agentes/predicciones/p1/evaluar/', {
      resultado_humano: 'aceptada',
    });
  });

  it('evaluar incluye la categoría correcta cuando se provee', async () => {
    vi.mocked(patch).mockResolvedValue(prediccion);
    await prediccionesService.evaluar('p1', {
      resultado_humano: 'rechazada',
      categoria_correcta: 'transporte',
    });
    expect(patch).toHaveBeenCalledWith('/agentes/predicciones/p1/evaluar/', {
      resultado_humano: 'rechazada',
      categoria_correcta: 'transporte',
    });
  });

  // ── análisis asíncrono (HTTP 202 → EjecucionAgente) ───────────────────────
  it('analizarCobranza encola análisis y devuelve EjecucionAgente', async () => {
    const ej = makeEjecucion({ estado: 'pendiente' });
    vi.mocked(post).mockResolvedValue(ej);
    const res = await prediccionesService.analizarCobranza();
    expect(post).toHaveBeenCalledWith('/agentes/predicciones/analizar-cobranza/', {});
    expect(res.id_ejecucion).toBe('ej-1');
    expect(res.estado).toBe('pendiente');
  });

  it('analizarReorden encola análisis con payload opcional', async () => {
    const ej = makeEjecucion({ agente: 'reorden_sugeridor' });
    vi.mocked(post).mockResolvedValue(ej);
    await prediccionesService.analizarReorden({ solo_alertas: false, persistir: true });
    expect(post).toHaveBeenCalledWith('/agentes/predicciones/analizar-reorden/', {
      solo_alertas: false,
      persistir: true,
    });
  });

  it('analizarPersonalizacion encola análisis con body vacío', async () => {
    const ej = makeEjecucion({ agente: 'personalizacion_capa2' });
    vi.mocked(post).mockResolvedValue(ej);
    const res = await prediccionesService.analizarPersonalizacion();
    expect(post).toHaveBeenCalledWith('/agentes/predicciones/analizar-personalizacion/', {});
    expect(res.agente).toBe('personalizacion_capa2');
  });

  // ── clasificarGasto ──────────────────────────────────────────────────────
  it('clasificarGasto sin aplicar omite el flag y retorna EjecucionAgente', async () => {
    const ej = makeEjecucion({ agente: 'clasificador_gastos' });
    vi.mocked(post).mockResolvedValue(ej);
    const res = await prediccionesService.clasificarGasto({ gasto_id: 'g1' });
    expect(post).toHaveBeenCalledWith('/agentes/predicciones/clasificar-gasto/', {
      gasto_id: 'g1',
    });
    expect(res.id_ejecucion).toBe('ej-1');
  });

  it('clasificarGasto con aplicar=true envía el flag', async () => {
    vi.mocked(post).mockResolvedValue(makeEjecucion({ agente: 'clasificador_gastos' }));
    await prediccionesService.clasificarGasto({ gasto_id: 'g1', aplicar: true });
    expect(post).toHaveBeenCalledWith('/agentes/predicciones/clasificar-gasto/', {
      gasto_id: 'g1',
      aplicar: true,
    });
  });

  it('clasificarGasto con aplicar=false envía el flag explícito', async () => {
    vi.mocked(post).mockResolvedValue(makeEjecucion({ agente: 'clasificador_gastos' }));
    await prediccionesService.clasificarGasto({ gasto_id: 'g1', aplicar: false });
    expect(post).toHaveBeenCalledWith('/agentes/predicciones/clasificar-gasto/', {
      gasto_id: 'g1',
      aplicar: false,
    });
  });

  // ── ejecuciones y polling ─────────────────────────────────────────────────
  it('obtenerEjecucion consulta /agentes/ejecuciones/{id}/', async () => {
    const ej = makeEjecucion({ estado: 'completado', resultado: { total: 0 } });
    vi.mocked(get).mockResolvedValue(ej);
    const res = await prediccionesService.obtenerEjecucion('ej-1');
    expect(get).toHaveBeenCalledWith('/agentes/ejecuciones/ej-1/');
    expect(res.estado).toBe('completado');
  });

  it('obtenerEjecucion reenvía AbortSignal cuando se provee', async () => {
    const controller = new AbortController();
    const ej = makeEjecucion({ estado: 'ejecutando' });
    vi.mocked(get).mockResolvedValue(ej);
    await prediccionesService.obtenerEjecucion('ej-1', controller.signal);
    expect(get).toHaveBeenCalledWith('/agentes/ejecuciones/ej-1/', { signal: controller.signal });
  });

  it('listarEjecuciones arma querystring con agente y estado', async () => {
    vi.mocked(get).mockResolvedValue({ results: [makeEjecucion()] });
    const res = await prediccionesService.listarEjecuciones({
      agente: 'cobranza_estratega',
      estado: 'completado',
    });
    expect(get).toHaveBeenCalledWith(
      '/agentes/ejecuciones/?agente=cobranza_estratega&estado=completado',
    );
    expect(res).toHaveLength(1);
  });

  it('esperarEjecucion hace polling hasta completado y reporta estados', async () => {
    const inicial = makeEjecucion({ estado: 'pendiente' });
    const ejecutando = makeEjecucion({ estado: 'ejecutando' });
    const completado = makeEjecucion({ estado: 'completado', resultado: { total: 2 } });
    vi.mocked(get).mockResolvedValueOnce(ejecutando).mockResolvedValueOnce(completado);

    const estados: string[] = [];
    const finalEj = await prediccionesService.esperarEjecucion(inicial, {
      intervalMs: 1,
      maxIntentos: 5,
      onEstado: (e) => estados.push(e.estado),
    });

    expect(finalEj.estado).toBe('completado');
    expect(estados).toEqual(['pendiente', 'ejecutando', 'completado']);
    expect(get).toHaveBeenCalledTimes(2);
  });

  it('esperarEjecucion retorna inmediatamente si ya está fallido', async () => {
    const fallido = makeEjecucion({ estado: 'fallido', mensaje_error: 'Error controlado.' });
    const res = await prediccionesService.esperarEjecucion(fallido, { intervalMs: 1 });
    expect(res.estado).toBe('fallido');
    expect(get).not.toHaveBeenCalled();
  });

  it('esperarEjecucion respeta AbortSignal cancelando el polling', async () => {
    const controller = new AbortController();
    const inicial = makeEjecucion({ estado: 'pendiente' });
    const promesa = prediccionesService.esperarEjecucion(inicial, {
      intervalMs: 5000,
      maxIntentos: 5,
      signal: controller.signal,
    });
    controller.abort();
    await expect(promesa).rejects.toThrow();
    expect(get).not.toHaveBeenCalled();
  });

  it('esperarEjecucion lanza timeout cuando excede maxIntentos', async () => {
    const pendiente = makeEjecucion({ estado: 'pendiente' });
    vi.mocked(get).mockResolvedValue(pendiente);
    await expect(
      prediccionesService.esperarEjecucion(pendiente, { intervalMs: 1, maxIntentos: 2 }),
    ).rejects.toThrow(/Tiempo de espera agotado/);
  });

  // ── metricasClasificador ────────────────────────────────────────────────
  it('metricasClasificador consulta el action y devuelve las métricas', async () => {
    const metricas = {
      total: 150,
      evaluadas: 80,
      precision: 0.923,
      confianza_promedio: 0.847,
      latencia_promedio_ms: 12,
    };
    vi.mocked(get).mockResolvedValue(metricas);
    const res = await prediccionesService.metricasClasificador();
    expect(get).toHaveBeenCalledWith('/agentes/predicciones/metricas-clasificador/');
    expect(res.precision).toBe(0.923);
  });

  // ── consumo LLM (listarConsumoLLM / obtenerResumenConsumoLLM) ─────────────
  it('listarConsumoLLM sin filtros consulta /agentes/consumo-llm/ y normaliza paginación', async () => {
    const evento = {
      id_consumo: 'c-1',
      id_empresa: 'e1',
      proveedor: 'anthropic',
      uso: 'agente',
      modelo: 'modelo-haiku-test',
      tokens_entrada: 1000,
      tokens_salida: 500,
      costo_estimado_usd: '0.003500',
      latencia_ms: 180,
      creado_en: '2026-11-21T08:00:00Z',
    };
    vi.mocked(get).mockResolvedValue({ count: 1, next: null, previous: null, results: [evento] });
    const res = await listarConsumoLLM();
    expect(get).toHaveBeenCalledWith('/agentes/consumo-llm/');
    expect(res).toEqual([evento]);
  });

  it('listarConsumoLLM arma querystring con modelo, uso y fechas', async () => {
    vi.mocked(get).mockResolvedValue([]);
    await prediccionesService.listarConsumoLLM({
      modelo: 'modelo-sonnet-test',
      uso: 'chat',
      fecha_desde: '2026-11-01',
      fecha_hasta: '2026-11-21',
    });
    expect(get).toHaveBeenCalledWith(
      '/agentes/consumo-llm/?modelo=modelo-sonnet-test&uso=chat&fecha_desde=2026-11-01&fecha_hasta=2026-11-21',
    );
  });

  it('obtenerResumenConsumoLLM consulta /agentes/consumo-llm/resumen/ con y sin filtros', async () => {
    const resumen = {
      llamadas: 4,
      tokens_entrada_total: 4000,
      tokens_salida_total: 1000,
      costo_total_usd: '0.027000',
      latencia_promedio_ms: 210,
      por_modelo: [],
      por_uso: [],
    };
    vi.mocked(get).mockResolvedValue(resumen);
    const resSin = await obtenerResumenConsumoLLM();
    expect(get).toHaveBeenCalledWith('/agentes/consumo-llm/resumen/');
    expect(resSin.costo_total_usd).toBe('0.027000');

    await prediccionesService.obtenerResumenConsumoLLM({ uso: 'analisis', fecha_desde: '2026-11-10' });
    expect(get).toHaveBeenCalledWith(
      '/agentes/consumo-llm/resumen/?uso=analisis&fecha_desde=2026-11-10',
    );
  });

  // ── propagación de errores ──────────────────────────────────────────────
  it('propaga el error del cliente HTTP', async () => {
    vi.mocked(get).mockRejectedValue(new Error('boom'));
    await expect(prediccionesService.getAll()).rejects.toThrow('boom');
  });
});

describe('Ola 6 — proveedoresLlmService / lecciones / agentes L2 / autoMejora', () => {
  beforeEach(() => vi.clearAllMocks());

  it('proveedoresLlmService CRUD, catálogo y testConexion', async () => {
    vi.mocked(get)
      .mockResolvedValueOnce({ results: [{ id_proveedor: 'pr1', nombre: 'Gem' }] })
      .mockResolvedValueOnce({ proveedores: [{ proveedor: 'gemini', nombre: 'Google Gemini' }] });
    vi.mocked(post)
      .mockResolvedValueOnce({ id_proveedor: 'pr1' })
      .mockResolvedValueOnce({ ok: true, proveedor: 'gemini', modelo: 'flash', latencia_ms: 40, mensaje: 'OK' });
    vi.mocked(patch).mockResolvedValueOnce({ id_proveedor: 'pr1', activo: false });
    vi.mocked(del).mockResolvedValueOnce(undefined);

    expect(await proveedoresLlmService.getAll()).toHaveLength(1);
    expect(await proveedoresLlmService.catalogo()).toHaveLength(1);
    await proveedoresLlmService.create({ nombre: 'Gem', proveedor: 'gemini' });
    await proveedoresLlmService.update('pr1', { activo: false });
    const tc = await proveedoresLlmService.testConexion('pr1');
    expect(tc.ok).toBe(true);
    await proveedoresLlmService.remove('pr1');

    expect(get).toHaveBeenCalledWith('/agentes/proveedores-llm/');
    expect(get).toHaveBeenCalledWith('/agentes/proveedores-llm/catalogo/');
    expect(post).toHaveBeenCalledWith('/agentes/proveedores-llm/pr1/test-conexion/', {});
    expect(del).toHaveBeenCalledWith('/agentes/proveedores-llm/pr1/');
  });

  it('leccionesAgenteService getAll/create/remove', async () => {
    vi.mocked(get).mockResolvedValueOnce([{ id_leccion: 'l1' }]);
    vi.mocked(post).mockResolvedValueOnce({ id_leccion: 'l2' });
    vi.mocked(del).mockResolvedValueOnce(undefined);

    expect(await leccionesAgenteService.getAll({ agente: 'clasificador_gastos' })).toHaveLength(1);
    expect(get).toHaveBeenCalledWith('/agentes/lecciones/?agente=clasificador_gastos');
    await leccionesAgenteService.create({
      agente: 'clasificador_gastos',
      contexto_clave: 'diesel',
      regla_aprendida: 'Asignar a Combustible',
    });
    await leccionesAgenteService.remove('l2');
    expect(del).toHaveBeenCalledWith('/agentes/lecciones/l2/');
  });

  it('agentesDefinicionService CRUD, toolsDisponibles y ejecutar', async () => {
    vi.mocked(get)
      .mockResolvedValueOnce([{ id_agente: 'a1' }])
      .mockResolvedValueOnce({ tools: [{ name: 't1', modulo: 'crm', scope: 'crm:read', description: 'T' }] });
    vi.mocked(post)
      .mockResolvedValueOnce({ id_agente: 'a1' })
      .mockResolvedValueOnce({ agente_codigo: 'auditor', empresa_id: 'e1', respuesta: 'Listo' });
    vi.mocked(del).mockResolvedValueOnce(undefined);

    expect(await agentesDefinicionService.getAll()).toHaveLength(1);
    expect(await agentesDefinicionService.toolsDisponibles('e1')).toHaveLength(1);
    expect(get).toHaveBeenCalledWith('/agentes/definiciones/tools-disponibles/?empresa_id=e1');
    await agentesDefinicionService.create({
      codigo: 'auditor',
      nombre: 'Auditor',
      instrucciones: 'Revisar CxC',
    });
    const res = await agentesDefinicionService.ejecutar('a1', 'Analiza');
    expect(res.respuesta).toBe('Listo');
    await agentesDefinicionService.remove('a1');
    expect(del).toHaveBeenCalledWith('/agentes/definiciones/a1/');
  });

  it('autoMejoraService diagnosticar, obtenerDiagnostico y aplicarAutonomia', async () => {
    vi.mocked(get).mockResolvedValueOnce({ empresa_id: 'e1', agentes: [] });
    vi.mocked(post)
      .mockResolvedValueOnce({ empresa_id: 'e1', acciones_automaticas: [] })
      .mockResolvedValueOnce({ agente: 'cobranza_estratega', nivel_autonomia: 'SUGERENCIA', activo: true, empresa_id: 'e1' });

    await autoMejoraService.obtenerDiagnostico('e1');
    expect(get).toHaveBeenCalledWith('/agentes/auto-mejora/diagnostico/?empresa_id=e1');
    await autoMejoraService.diagnosticar({ degradar_automatico: true });
    await autoMejoraService.aplicarAutonomia({
      agente: 'cobranza_estratega',
      nivel_autonomia: 'SUGERENCIA',
    });
    expect(post).toHaveBeenCalledWith('/agentes/auto-mejora/aplicar-autonomia/', {
      agente: 'cobranza_estratega',
      nivel_autonomia: 'SUGERENCIA',
    });
  });
});
