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

import { get, post, patch, del } from '../services/api';
import AgentesPage from '../pages/Agentes/AgentesPage';

const prediccionPendiente = {
  id_prediccion: 'p1',
  esta_vigente: true,
  agente: 'clasificador_gastos',
  input_texto: 'Compra de papelería',
  input_monto: '120.00',
  input_metadata: {},
  categoria_predicha: 'oficina',
  confianza: 0.91,
  razonamiento: 'Coincide con útiles',
  alternativas: [],
  resultado_humano: 'pendiente',
  categoria_correcta: '',
  modelo_llm: 'fallback',
  latencia_ms: 12,
  fecha_prediccion: '2026-06-23T10:00:00Z',
  id_empresa: 'e1',
};

const prediccionAceptada = {
  ...prediccionPendiente,
  id_prediccion: 'p2',
  agente: 'cobranza_estratega',
  categoria_predicha: 'contactar',
  resultado_humano: 'aceptada',
  esta_vigente: false,
};

const metricas = {
  total: 150,
  evaluadas: 80,
  precision: 0.923,
  confianza_promedio: 0.847,
  latencia_promedio_ms: 12,
};

const ejecucionBase = {
  id_ejecucion: 'ej-1',
  agente: 'cobranza_estratega',
  estado: 'pendiente' as const,
  celery_task_id: 'celery-1',
  parametros: {},
  resultado: {},
  mensaje_error: '',
  iniciado_por: 'u1',
  fecha_creacion: '2026-11-21T00:00:00Z',
  fecha_inicio: null,
  fecha_fin: null,
  id_empresa: 'e1',
};

const resumenConsumoDefault = {
  llamadas: 3,
  tokens_entrada_total: 1500,
  tokens_salida_total: 600,
  costo_total_usd: '0.013500',
  latencia_promedio_ms: 245,
  por_modelo: [
    {
      modelo: 'modelo-sonnet-test',
      llamadas: 2,
      tokens_entrada_total: 1000,
      tokens_salida_total: 400,
      costo_total_usd: '0.009000',
    },
    {
      modelo: 'modelo-haiku-test',
      llamadas: 1,
      tokens_entrada_total: 500,
      tokens_salida_total: 200,
      costo_total_usd: '0.004500',
    },
  ],
  por_uso: [
    {
      uso: 'chat',
      llamadas: 2,
      tokens_entrada_total: 1000,
      tokens_salida_total: 400,
      costo_total_usd: '0.009000',
    },
    {
      uso: 'agente',
      llamadas: 1,
      tokens_entrada_total: 500,
      tokens_salida_total: 200,
      costo_total_usd: '0.004500',
    },
  ],
};

function setupGet(predicciones = [prediccionPendiente, prediccionAceptada]) {
  vi.mocked(get).mockImplementation((url: string) => {
    if (url.startsWith('/agentes/consumo-llm/resumen'))
      return Promise.resolve(resumenConsumoDefault);
    if (url.startsWith('/agentes/predicciones/metricas-clasificador'))
      return Promise.resolve(metricas);
    if (url.startsWith('/agentes/predicciones')) return Promise.resolve(predicciones);
    return Promise.resolve([]);
  });
}

function renderPage(pollIntervalMs = 5) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>
        <AgentesPage pollIntervalMs={pollIntervalMs} />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

describe('AgentesPage', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    setupGet();
  });

  it('lista las predicciones con agente, predicción y resultado', async () => {
    renderPage();
    expect(await screen.findByText('oficina')).toBeInTheDocument();
    expect(screen.getAllByText('Clasificador de Gastos').length).toBeGreaterThan(0);
    expect(screen.getByText('Pendiente')).toBeInTheDocument();
    expect(screen.getByText('Aceptada')).toBeInTheDocument();
    expect(screen.getAllByText('91%').length).toBeGreaterThan(0);
  });

  it('muestra las métricas del clasificador', async () => {
    renderPage();
    expect(await screen.findByText('150')).toBeInTheDocument(); // total
    expect(screen.getByText('92%')).toBeInTheDocument(); // precisión redondeada
    expect(screen.getByText('12 ms')).toBeInTheDocument();
  });

  it('filtra por agente y arma el querystring', async () => {
    renderPage();
    await screen.findByText('oficina');
    fireEvent.mouseDown(screen.getByLabelText('Agente'));
    fireEvent.click(await screen.findByRole('option', { name: 'Estratega de Cobranza' }));
    await waitFor(() =>
      expect(get).toHaveBeenCalledWith('/agentes/predicciones/?agente=cobranza_estratega'),
    );
  });

  it('filtra por resultado y arma el querystring', async () => {
    renderPage();
    await screen.findByText('oficina');
    fireEvent.mouseDown(screen.getByLabelText('Resultado'));
    fireEvent.click(await screen.findByRole('option', { name: 'Pendiente' }));
    await waitFor(() =>
      expect(get).toHaveBeenCalledWith('/agentes/predicciones/?resultado_humano=pendiente'),
    );
  });

  it('responde (aceptar) una predicción pendiente', async () => {
    vi.mocked(post).mockResolvedValue({ id: 'p1', resultado_humano: 'aceptada' });
    renderPage();
    await screen.findByText('oficina');
    const fila = screen.getByText('oficina').closest('tr')!;
    fireEvent.click(within(fila).getByRole('button', { name: 'Aceptar' }));
    await waitFor(() =>
      expect(post).toHaveBeenCalledWith('/agentes/predicciones/p1/responder/', {
        accion: 'aceptar',
      }),
    );
  });

  it('re-evalúa una predicción ya respondida vía PATCH', async () => {
    vi.mocked(patch).mockResolvedValue(prediccionAceptada);
    renderPage();
    await screen.findByText('contactar');
    const fila = screen.getByText('contactar').closest('tr')!;
    // Ya aceptada → el botón ofrece marcarla Rechazada.
    fireEvent.click(within(fila).getByRole('button', { name: /Rechazada/ }));
    await waitFor(() =>
      expect(patch).toHaveBeenCalledWith('/agentes/predicciones/p2/evaluar/', {
        resultado_humano: 'rechazada',
      }),
    );
  });

  it('dispara análisis de cobranza (202), hace polling y muestra el resultado completado', async () => {
    vi.mocked(post).mockResolvedValue({ ...ejecucionBase, estado: 'pendiente' });
    let pollCount = 0;
    vi.mocked(get).mockImplementation((url: string) => {
      if (url === '/agentes/ejecuciones/ej-1/') {
        pollCount += 1;
        if (pollCount === 1) {
          return Promise.resolve({ ...ejecucionBase, estado: 'ejecutando' });
        }
        return Promise.resolve({
          ...ejecucionBase,
          estado: 'completado',
          resultado: { sugerencias: [], total: 0 },
        });
      }
      if (url.startsWith('/agentes/predicciones/metricas-clasificador'))
        return Promise.resolve(metricas);
      if (url.startsWith('/agentes/predicciones'))
        return Promise.resolve([prediccionPendiente, prediccionAceptada]);
      return Promise.resolve([]);
    });

    renderPage(5);
    await screen.findByText('oficina');
    fireEvent.click(screen.getByRole('button', { name: 'Analizar cobranza' }));

    await waitFor(() =>
      expect(post).toHaveBeenCalledWith('/agentes/predicciones/analizar-cobranza/', {}),
    );
    expect(await screen.findByText(/Análisis de cobranza/)).toBeInTheDocument();
    expect(screen.getByText('Completado')).toBeInTheDocument();
    expect(get).toHaveBeenCalledWith('/agentes/ejecuciones/ej-1/', {
      signal: expect.any(AbortSignal),
    });
  });

  it('muestra error limpio cuando la ejecución termina en estado fallido', async () => {
    vi.mocked(post).mockResolvedValue({ ...ejecucionBase, estado: 'pendiente' });
    vi.mocked(get).mockImplementation((url: string) => {
      if (url === '/agentes/ejecuciones/ej-1/') {
        return Promise.resolve({
          ...ejecucionBase,
          estado: 'fallido',
          mensaje_error: 'No se pudo completar el análisis del agente.',
        });
      }
      if (url.startsWith('/agentes/predicciones/metricas-clasificador'))
        return Promise.resolve(metricas);
      if (url.startsWith('/agentes/predicciones'))
        return Promise.resolve([prediccionPendiente, prediccionAceptada]);
      return Promise.resolve([]);
    });

    renderPage(5);
    await screen.findByText('oficina');
    fireEvent.click(screen.getByRole('button', { name: 'Analizar cobranza' }));

    expect(
      await screen.findByText('No se pudo completar el análisis del agente.'),
    ).toBeInTheDocument();
    expect(screen.getByText('Fallido')).toBeInTheDocument();
  });

  it('cancela el polling limpiamente al desmontar sin llamadas posteriores', async () => {
    vi.mocked(post).mockResolvedValue({ ...ejecucionBase, estado: 'pendiente' });
    const { unmount } = renderPage(500);
    await screen.findByText('oficina');
    fireEvent.click(screen.getByRole('button', { name: 'Analizar cobranza' }));

    await waitFor(() =>
      expect(post).toHaveBeenCalledWith('/agentes/predicciones/analizar-cobranza/', {}),
    );
    unmount();

    await new Promise((r) => setTimeout(r, 40));
    expect(get).not.toHaveBeenCalledWith('/agentes/ejecuciones/ej-1/');
  });

  it('valida el ID del gasto antes de clasificar', async () => {
    renderPage();
    await screen.findByText('oficina');
    fireEvent.click(screen.getByRole('button', { name: 'Clasificar' }));
    expect(await screen.findByText(/Indique el ID del gasto/)).toBeInTheDocument();
    expect(post).not.toHaveBeenCalled();
  });

  it('clasifica un gasto enviando el payload y espera ejecución completada', async () => {
    vi.mocked(post).mockResolvedValue({
      ...ejecucionBase,
      agente: 'clasificador_gastos',
      estado: 'completado',
      resultado: { categoria: 'oficina', aplicado: false },
    });
    renderPage();
    await screen.findByText('oficina');
    fireEvent.change(screen.getByLabelText('ID del gasto'), { target: { value: 'g1' } });
    fireEvent.click(screen.getByRole('button', { name: 'Clasificar' }));
    await waitFor(() =>
      expect(post).toHaveBeenCalledWith('/agentes/predicciones/clasificar-gasto/', {
        gasto_id: 'g1',
        aplicar: false,
      }),
    );
    expect(await screen.findByText(/Clasificación de gasto/)).toBeInTheDocument();
  });

  it('muestra un error cuando el análisis de reorden falla al encolar', async () => {
    vi.mocked(post).mockRejectedValue(new Error('{"detail":"falló"}'));
    renderPage();
    await screen.findByText('oficina');
    fireEvent.click(screen.getByRole('button', { name: 'Analizar reorden' }));
    expect(await screen.findByText(/falló/)).toBeInTheDocument();
  });

  it('muestra el estado vacío cuando no hay predicciones y tolera precision null', async () => {
    vi.mocked(get).mockImplementation((url: string) => {
      if (url.startsWith('/agentes/predicciones/metricas-clasificador')) {
        return Promise.resolve({
          total: 0,
          precision: null,
          confianza_promedio: null,
        });
      }
      if (url.startsWith('/agentes/predicciones')) return Promise.resolve([]);
      return Promise.resolve([]);
    });
    renderPage();
    expect(
      await screen.findByText('Sin predicciones registradas todavía.'),
    ).toBeInTheDocument();
    expect(screen.getAllByText('—').length).toBeGreaterThanOrEqual(2);
  });

  it('muestra la tarjeta de Consumo LLM con totales Decimal USD y desglose por uso y modelo', async () => {
    renderPage();
    const seccion = await screen.findByTestId('consumo-llm-section');
    expect(within(seccion).getByText('Consumo LLM (Tokens y Costo USD)')).toBeInTheDocument();
    expect(await within(seccion).findByText('$0.013500 USD')).toBeInTheDocument();
    expect(within(seccion).getByText('1,500')).toBeInTheDocument();
    expect(within(seccion).getByText('600')).toBeInTheDocument();
    expect(within(seccion).getByText('245 ms')).toBeInTheDocument();
    expect(within(seccion).getByText(/Asistente Chat: 2/)).toBeInTheDocument();
    expect(within(seccion).getByText(/modelo-sonnet-test: 2/)).toBeInTheDocument();
  });

  it('muestra estado vacío cuando no hay consumo LLM registrado', async () => {
    vi.mocked(get).mockImplementation((url: string) => {
      if (url.startsWith('/agentes/consumo-llm/resumen')) {
        return Promise.resolve({
          llamadas: 0,
          tokens_entrada_total: 0,
          tokens_salida_total: 0,
          costo_total_usd: '0.000000',
          latencia_promedio_ms: 0,
          por_modelo: [],
          por_uso: [],
        });
      }
      if (url.startsWith('/agentes/predicciones/metricas-clasificador'))
        return Promise.resolve(metricas);
      if (url.startsWith('/agentes/predicciones'))
        return Promise.resolve([prediccionPendiente]);
      return Promise.resolve([]);
    });

    renderPage();
    expect(await screen.findByText('Sin consumo LLM registrado todavía.')).toBeInTheDocument();
  });

  it('muestra mensaje limpio si falla la carga de consumo LLM sin romper la página', async () => {
    vi.mocked(get).mockImplementation((url: string) => {
      if (url.startsWith('/agentes/consumo-llm/resumen')) {
        return Promise.reject(new Error('500'));
      }
      if (url.startsWith('/agentes/predicciones/metricas-clasificador'))
        return Promise.resolve(metricas);
      if (url.startsWith('/agentes/predicciones'))
        return Promise.resolve([prediccionPendiente]);
      return Promise.resolve([]);
    });

    renderPage();
    expect(await screen.findByText('oficina')).toBeInTheDocument();
    expect(
      await screen.findByText('No se pudo cargar el resumen de consumo LLM.'),
    ).toBeInTheDocument();
  });

  it('permite gestionar proveedores LLM (BYO-Key), test-conexión y eliminar sin exponer claves', async () => {
    vi.mocked(get).mockImplementation((url: string) => {
      if (url.startsWith('/agentes/proveedores-llm/catalogo')) {
        return Promise.resolve({
          proveedores: [
            {
              proveedor: 'anthropic',
              nombre: 'Anthropic',
              requiere_api_key: true,
              pago: true,
              base_url_default: '',
              modelos_default: { agente: 'modelo-haiku-test' },
              modelo_fallback_default: 'modelo-haiku-test',
            },
            {
              proveedor: 'gemini',
              nombre: 'Google Gemini',
              requiere_api_key: true,
              pago: true,
              base_url_default: 'https://generativelanguage.googleapis.com/v1beta/openai/',
              modelos_default: { agente: 'gemini-2.5-flash' },
              modelo_fallback_default: 'gemini-2.5-flash',
            },
          ],
        });
      }
      if (url.startsWith('/agentes/proveedores-llm')) {
        return Promise.resolve([
          {
            id_proveedor: 'prov-1',
            id_empresa: 'e1',
            nombre: 'Gemini Principal',
            proveedor: 'gemini',
            modelo_defecto: 'gemini-2.5-flash',
            modelo_fallback: '',
            base_url: '',
            tiene_api_key: true,
            api_key_enmascarada: '••••9999',
            modo_facturacion: 'BYO_KEY',
            usos_permitidos: ['agente'],
            prioridad: 1,
            presupuesto_mensual_usd: '50.00',
            consumo_mes_usd: '1.250000',
            activo: true,
            ultimo_test_ok: true,
            ultimo_test_fecha: null,
            ultimo_test_mensaje: 'OK',
          },
        ]);
      }
      return Promise.resolve([]);
    });
    vi.mocked(post)
      .mockResolvedValueOnce({
        ok: true,
        proveedor: 'gemini',
        modelo: 'gemini-2.5-flash',
        latencia_ms: 55,
        mensaje: 'Conexión OK',
      })
      .mockResolvedValueOnce({ id_proveedor: 'prov-2' });
    vi.mocked(del).mockResolvedValueOnce(undefined);

    renderPage();
    fireEvent.click(screen.getByRole('tab', { name: 'Proveedores LLM (BYO-Key)' }));
    expect(await screen.findByText('Gemini Principal')).toBeInTheDocument();
    expect(screen.getByText('••••9999')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Probar conexión' }));
    expect(await screen.findByText(/Conexión OK/)).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Configurar proveedor LLM' }));
    const dialog = await screen.findByRole('dialog');
    fireEvent.change(within(dialog).getByLabelText('Nombre'), {
      target: { value: 'Proveedor Prueba' },
    });
    fireEvent.change(within(dialog).getByLabelText('API Key (nunca visible tras guardar)'), {
      target: { value: 'ci-only-dummy-key-001' },
    });
    fireEvent.click(within(dialog).getByRole('button', { name: 'Guardar proveedor' }));
    await waitFor(() =>
      expect(post).toHaveBeenCalledWith(
        '/agentes/proveedores-llm/',
        expect.objectContaining({ nombre: 'Proveedor Prueba' }),
      ),
    );
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());

    fireEvent.click(screen.getByRole('button', { name: 'Eliminar' }));
    await waitFor(() =>
      expect(del).toHaveBeenCalledWith('/agentes/proveedores-llm/prov-1/'),
    );
  });

  it('permite crear y ejecutar agentes L2 declarativos con tools MCP', async () => {
    vi.mocked(get).mockImplementation((url: string) => {
      if (url.startsWith('/agentes/definiciones/tools-disponibles')) {
        return Promise.resolve({
          tools: [
            {
              name: 'crm_listar_clientes',
              modulo: 'crm',
              scope: 'crm:read',
              description: 'Lista clientes',
            },
          ],
        });
      }
      if (url.startsWith('/agentes/definiciones')) {
        return Promise.resolve([
          {
            id_agente: 'ag-l2-1',
            id_empresa: 'e1',
            codigo: 'cazador_mora',
            nombre: 'Cazador de Mora',
            descripcion: '',
            instrucciones: 'Revisar facturas',
            tools_mcp_permitidas: ['crm_listar_clientes'],
            modelo_preferido: '',
            nivel_autonomia: 'SUGERENCIA',
            trigger_tipo: 'CONVERSACIONAL',
            presupuesto_tokens_max: 2048,
            rate_limit_por_hora: 20,
            activo: true,
          },
        ]);
      }
      return Promise.resolve([]);
    });
    vi.mocked(post)
      .mockResolvedValueOnce({
        agente_codigo: 'cazador_mora',
        empresa_id: 'e1',
        modelo: 'determinista',
        respuesta: 'Se detectaron 2 clientes con saldo vencido.',
      })
      .mockResolvedValueOnce({ id_agente: 'ag-l2-2' });

    renderPage();
    fireEvent.click(screen.getByRole('tab', { name: 'Agentes L2 (MCP)' }));
    expect(await screen.findByText('Cazador de Mora')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Ejecutar' }));
    const execDialog = await screen.findByRole('dialog');
    fireEvent.change(within(execDialog).getByLabelText('Prompt de entrada'), {
      target: { value: 'Resume mora' },
    });
    fireEvent.click(within(execDialog).getByRole('button', { name: 'Ejecutar ahora' }));
    expect(
      await screen.findByText('Se detectaron 2 clientes con saldo vencido.'),
    ).toBeInTheDocument();
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());

    fireEvent.click(screen.getByRole('button', { name: 'Nuevo agente L2' }));
    const createDialog = await screen.findByRole('dialog');
    fireEvent.change(within(createDialog).getByLabelText('Código'), {
      target: { value: 'auditor_l2' },
    });
    fireEvent.change(within(createDialog).getByLabelText('Nombre'), {
      target: { value: 'Auditor L2' },
    });
    fireEvent.change(within(createDialog).getByLabelText('Instrucciones'), {
      target: { value: 'Auditar' },
    });
    fireEvent.mouseDown(within(createDialog).getByLabelText('Trigger'));
    fireEvent.click(await screen.findByRole('option', { name: 'PROGRAMADO' }));
    fireEvent.click(within(createDialog).getByLabelText('crm_listar_clientes'));
    fireEvent.click(within(createDialog).getByRole('button', { name: 'Crear agente L2' }));
    await waitFor(() =>
      expect(post).toHaveBeenCalledWith(
        '/agentes/definiciones/',
        expect.objectContaining({
          codigo: 'auditor_l2',
          trigger_tipo: 'PROGRAMADO',
          tools_mcp_permitidas: ['crm_listar_clientes'],
        }),
      ),
    );
  });

  it('muestra diagnóstico de auto-mejora, aplica promoción y registra lecciones', async () => {
    vi.mocked(get).mockImplementation((url: string) => {
      if (url.startsWith('/agentes/auto-mejora/diagnostico')) {
        return Promise.resolve({
          empresa_id: 'e1',
          umbral_degradacion: 0.75,
          min_muestras: 5,
          agentes: [
            {
              agente: 'clasificador_gastos',
              nivel_autonomia: 'SOMBRA',
              total_predicciones: 10,
              evaluadas: 10,
              aceptadas: 9,
              precision: 0.9,
              lecciones_activas: 1,
              modelos_evaluados: [],
            },
          ],
          modelos_consumo: [],
          recomendaciones: [
            {
              tipo: 'PROMOCION_AUTONOMIA',
              agente: 'clasificador_gastos',
              nivel_actual: 'SOMBRA',
              nivel_sugerido: 'SUGERENCIA',
              motivo: 'Precisión 90%',
            },
          ],
          acciones_automaticas: [
            {
              tipo: 'DEGRADACION_PREVENTIVA',
              agente: 'cobranza_estratega',
              nivel_anterior: 'AUTONOMO',
              nivel_nuevo: 'SUGERENCIA',
              precision: 0.6,
              evaluadas: 10,
              motivo: 'Precisión baja',
            },
          ],
        });
      }
      if (url.startsWith('/agentes/lecciones')) {
        return Promise.resolve([
          {
            id_leccion: 'lec-1',
            id_empresa: 'e1',
            agente: 'clasificador_gastos',
            prediccion: null,
            contexto_clave: 'gasolina',
            categoria_predicha: 'otros',
            categoria_correcta: 'combustible',
            tipo_feedback: 'corregida',
            regla_aprendida: 'Clasificar gasolina como combustible',
            es_obligatoria: true,
            veces_aplicada: 2,
            activo: true,
          },
        ]);
      }
      return Promise.resolve([]);
    });
    vi.mocked(post).mockResolvedValue({ ok: true });
    vi.mocked(del).mockResolvedValue(undefined);

    renderPage();
    fireEvent.click(screen.getByRole('tab', { name: 'Auto-Mejora y Lecciones' }));
    expect(await screen.findByText(/Degradación preventiva en cobranza_estratega/)).toBeInTheDocument();
    expect(screen.getByText('Clasificar gasolina como combustible')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Aplicar SUGERENCIA' }));
    await waitFor(() =>
      expect(post).toHaveBeenCalledWith('/agentes/auto-mejora/aplicar-autonomia/', {
        agente: 'clasificador_gastos',
        nivel_autonomia: 'SUGERENCIA',
      }),
    );

    fireEvent.click(screen.getByRole('button', { name: 'Ejecutar diagnóstico' }));
    await waitFor(() =>
      expect(post).toHaveBeenCalledWith('/agentes/auto-mejora/diagnostico/', {
        degradar_automatico: true,
      }),
    );

    fireEvent.click(screen.getByRole('button', { name: 'Registrar lección' }));
    const dialog = await screen.findByRole('dialog');
    fireEvent.mouseDown(within(dialog).getByLabelText('Tipo de feedback'));
    fireEvent.click(await screen.findByRole('option', { name: 'rechazada' }));
    fireEvent.change(within(dialog).getByLabelText('Contexto clave'), {
      target: { value: 'peaje' },
    });
    fireEvent.change(within(dialog).getByLabelText('Regla aprendida'), {
      target: { value: 'Usar cuenta viáticos' },
    });
    fireEvent.click(within(dialog).getByRole('button', { name: 'Guardar lección' }));
    await waitFor(() =>
      expect(post).toHaveBeenCalledWith(
        '/agentes/lecciones/',
        expect.objectContaining({ contexto_clave: 'peaje', tipo_feedback: 'rechazada' }),
      ),
    );
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());

    fireEvent.click(screen.getByRole('button', { name: 'Eliminar' }));
    await waitFor(() =>
      expect(del).toHaveBeenCalledWith('/agentes/lecciones/lec-1/'),
    );
  });

  it('cubre campos avanzados y propagación de errores en Proveedores LLM y Agentes L2', async () => {
    vi.mocked(get).mockImplementation((url: string) => {
      if (url.startsWith('/agentes/proveedores-llm/catalogo')) {
        return Promise.resolve({
          proveedores: [
            {
              proveedor: 'anthropic',
              nombre: 'Anthropic',
              requiere_api_key: true,
              pago: true,
              base_url_default: '',
              modelos_default: { agente: 'modelo-haiku-test' },
              modelo_fallback_default: 'modelo-haiku-test',
            },
            {
              proveedor: 'ollama',
              nombre: 'Ollama (Local)',
              requiere_api_key: false,
              pago: false,
              base_url_default: 'http://localhost:11434/v1',
              modelos_default: { agente: 'llama3.2' },
              modelo_fallback_default: 'llama3.2',
            },
          ],
        });
      }
      if (url.startsWith('/agentes/proveedores-llm')) {
        return Promise.resolve([
          {
            id_proveedor: 'prov-err',
            id_empresa: 'e1',
            nombre: 'Ollama Local',
            proveedor: 'ollama',
            modelo_defecto: '',
            modelo_fallback: '',
            base_url: 'http://localhost:11434/v1',
            tiene_api_key: false,
            api_key_enmascarada: '',
            modo_facturacion: 'BYO_KEY',
            usos_permitidos: ['agente'],
            prioridad: 5,
            presupuesto_mensual_usd: null,
            consumo_mes_usd: '0.000000',
            activo: true,
            ultimo_test_ok: null,
            ultimo_test_fecha: null,
            ultimo_test_mensaje: '',
          },
        ]);
      }
      if (url.startsWith('/agentes/definiciones/tools-disponibles')) {
        return Promise.resolve({ tools: [] });
      }
      if (url.startsWith('/agentes/definiciones')) {
        return Promise.resolve([
          {
            id_agente: 'ag-err',
            id_empresa: 'e1',
            codigo: 'bot_test',
            nombre: 'Bot Test',
            descripcion: '',
            instrucciones: 'Test',
            tools_mcp_permitidas: [],
            modelo_preferido: '',
            nivel_autonomia: 'SOMBRA',
            trigger_tipo: 'CONVERSACIONAL',
            presupuesto_tokens_max: 1024,
            rate_limit_por_hora: 10,
            activo: true,
          },
        ]);
      }
      return Promise.resolve([]);
    });

    renderPage();
    fireEvent.click(screen.getByRole('tab', { name: 'Proveedores LLM (BYO-Key)' }));
    expect(await screen.findByText('Ollama Local')).toBeInTheDocument();

    // Error al probar conexión
    vi.mocked(post).mockRejectedValueOnce(new Error('fallo-test'));
    fireEvent.click(screen.getByRole('button', { name: 'Probar conexión' }));
    expect(await screen.findByText(/fallo-test/)).toBeInTheDocument();

    // Cambiar selects y campos del modal y cancelar
    fireEvent.click(screen.getByRole('button', { name: 'Configurar proveedor LLM' }));
    const dlg = await screen.findByRole('dialog');
    fireEvent.mouseDown(within(dlg).getByLabelText('Proveedor'));
    fireEvent.click(await screen.findByRole('option', { name: 'Ollama (Local)' }));
    fireEvent.mouseDown(within(dlg).getByLabelText('Modo de facturación'));
    fireEvent.click(await screen.findByRole('option', { name: 'BYO_KEY' }));
    fireEvent.change(within(dlg).getByLabelText('Modelo por defecto'), {
      target: { value: 'llama3.2' },
    });
    fireEvent.change(within(dlg).getByLabelText('Base URL (opcional)'), {
      target: { value: 'https://ollama.example.com/v1' },
    });
    fireEvent.change(within(dlg).getByLabelText('Prioridad'), {
      target: { value: '2' },
    });
    fireEvent.change(within(dlg).getByLabelText('Presupuesto mensual (USD)'), {
      target: { value: '15.00' },
    });
    fireEvent.click(within(dlg).getByRole('button', { name: 'Cancelar' }));
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());

    // Tab Agentes L2: eliminar + cancelar diálogos
    fireEvent.click(screen.getByRole('tab', { name: 'Agentes L2 (MCP)' }));
    expect(await screen.findByText('Bot Test')).toBeInTheDocument();
    vi.mocked(del).mockRejectedValueOnce(new Error('fallo-del-l2'));
    fireEvent.click(screen.getByRole('button', { name: 'Eliminar' }));
    expect(await screen.findByText(/fallo-del-l2/)).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Nuevo agente L2' }));
    const l2Dlg = await screen.findByRole('dialog');
    fireEvent.mouseDown(within(l2Dlg).getByLabelText('Autonomía'));
    fireEvent.click(await screen.findByRole('option', { name: 'AUTONOMO' }));
    fireEvent.click(within(l2Dlg).getByRole('button', { name: 'Cancelar' }));
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());
  });
});
