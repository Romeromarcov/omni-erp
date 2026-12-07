import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  Alert,
  Box,
  Button,
  Card,
  CardContent,
  Checkbox,
  Chip,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  FormControlLabel,
  MenuItem,
  Stack,
  TextField,
  Typography,
} from '@mui/material';
import { DataTable, StatusChip } from '../../components/ui';
import type { Column } from '../../components/ui';
import {
  AGENTES,
  agentesDefinicionService,
  autoMejoraService,
  leccionesAgenteService,
  proveedoresLlmService,
  type AgenteDefinicion,
  type AgenteDefinicionPayload,
  type LeccionAgenteEmpresa,
  type LeccionAgentePayload,
  type ProveedorLLMEmpresa,
  type ProveedorLLMPayload,
  type ResultadoEjecucionAgenteL2,
  type ResultadoTestConexionLLM,
} from '../../services/agentesService';
import { agentesKeys } from '../../lib/queryKeys';
import { mensajeDeError } from '../../utils/api';

const MODO_FACTURACION_OPCIONES: Array<'BYO_KEY' | 'OMNI_METERED'> = [
  'BYO_KEY',
  'OMNI_METERED',
];

const TRIGGER_TIPO_OPCIONES: Array<'CONVERSACIONAL' | 'PROGRAMADO' | 'EVENTO'> = [
  'CONVERSACIONAL',
  'PROGRAMADO',
  'EVENTO',
];

const TIPO_FEEDBACK_OPCIONES: Array<'aceptada' | 'rechazada' | 'corregida'> = [
  'aceptada',
  'rechazada',
  'corregida',
];

const NIVEL_AUTONOMIA_OPCIONES: Array<'SOMBRA' | 'SUGERENCIA' | 'AUTONOMO'> = [
  'SOMBRA',
  'SUGERENCIA',
  'AUTONOMO',
];

const TEST_OK_COLOR: Record<string, 'success' | 'error' | 'default'> = {
  sí: 'success',
  si: 'success',
  no: 'error',
};

// ── Panel 1: Proveedores LLM (BYO-Key, Presupuesto, Test Conexión) ────────────

export const ProveedoresLlmPanel: React.FC<{ onError: (msg: string) => void }> = ({
  onError,
}) => {
  const queryClient = useQueryClient();
  const [dialogOpen, setDialogOpen] = useState(false);
  const [testResultado, setTestResultado] = useState<ResultadoTestConexionLLM | null>(null);
  const [form, setForm] = useState<ProveedorLLMPayload>({
    nombre: '',
    proveedor: 'anthropic',
    modelo_defecto: '',
    modelo_fallback: '',
    base_url: '',
    api_key: '',
    modo_facturacion: 'BYO_KEY',
    usos_permitidos: ['agente', 'chat', 'analisis', 'constructor'],
    prioridad: 10,
    presupuesto_mensual_usd: '25.00',
    activo: true,
  });

  const { data: proveedores = [], isLoading } = useQuery({
    queryKey: agentesKeys.proveedoresLlm(),
    queryFn: () => proveedoresLlmService.getAll(),
  });

  const { data: catalogo = [] } = useQuery({
    queryKey: agentesKeys.proveedoresCatalogo(),
    queryFn: () => proveedoresLlmService.catalogo(),
  });

  const invalidar = () =>
    queryClient.invalidateQueries({ queryKey: agentesKeys.proveedoresLlmAll() });

  const crear = useMutation({
    mutationFn: (payload: ProveedorLLMPayload) => proveedoresLlmService.create(payload),
    onSuccess: () => {
      setDialogOpen(false);
      setForm((prev) => ({ ...prev, nombre: '', api_key: '' }));
      invalidar();
    },
    onError: (e: unknown) => onError(mensajeDeError(e, 'No se pudo guardar el proveedor LLM.')),
  });

  const eliminar = useMutation({
    mutationFn: (id: string) => proveedoresLlmService.remove(id),
    onSuccess: invalidar,
    onError: (e: unknown) => onError(mensajeDeError(e, 'No se pudo eliminar el proveedor LLM.')),
  });

  const probarConexion = useMutation({
    mutationFn: (id: string) => proveedoresLlmService.testConexion(id),
    onSuccess: (res) => {
      setTestResultado(res);
      invalidar();
    },
    onError: (e: unknown) => onError(mensajeDeError(e, 'Error al probar conexión con el proveedor.')),
  });

  const handleProveedorChange = (prov: string) => {
    const meta = catalogo.find((c) => c.proveedor === prov);
    const modeloDef = meta?.modelos_default?.agente || '';
    setForm((prev) => ({
      ...prev,
      proveedor: prov,
      modelo_defecto: modeloDef,
      modelo_fallback: meta?.modelo_fallback_default || '',
      base_url: meta?.base_url_default || '',
      modo_facturacion: meta?.pago === false ? 'BYO_KEY' : prev.modo_facturacion,
    }));
  };

  const columns: Column<ProveedorLLMEmpresa>[] = [
    { key: 'nombre', header: 'Nombre', render: (p) => p.nombre },
    { key: 'proveedor', header: 'Proveedor', render: (p) => p.proveedor },
    { key: 'modelo', header: 'Modelo', render: (p) => p.modelo_defecto || 'Por defecto' },
    {
      key: 'credencial',
      header: 'Credencial',
      render: (p) => (
        <Typography variant="body2">
          {p.tiene_api_key ? p.api_key_enmascarada || '••••' : 'Sin clave propia'}
        </Typography>
      ),
    },
    {
      key: 'presupuesto',
      header: 'Consumo / Tope USD',
      render: (p) =>
        `$${p.consumo_mes_usd} / ${p.presupuesto_mensual_usd ? `$${p.presupuesto_mensual_usd}` : 'Sin límite'}`,
    },
    {
      key: 'test',
      header: 'Último test',
      render: (p) =>
        p.ultimo_test_ok === null ? (
          <Chip size="small" label="Pendiente" />
        ) : (
          <StatusChip value={p.ultimo_test_ok} colorMap={TEST_OK_COLOR} />
        ),
    },
    {
      key: 'acciones',
      header: 'Acciones',
      render: (p) => (
        <Stack direction="row" spacing={1}>
          <Button
            size="small"
            variant="outlined"
            disabled={probarConexion.isPending}
            onClick={() => {
              onError('');
              probarConexion.mutate(p.id_proveedor);
            }}
          >
            Probar conexión
          </Button>
          <Button
            size="small"
            color="error"
            disabled={eliminar.isPending}
            onClick={() => eliminar.mutate(p.id_proveedor)}
          >
            Eliminar
          </Button>
        </Stack>
      ),
    },
  ];

  return (
    <Box data-testid="proveedores-llm-panel">
      <Stack direction="row" justifyContent="space-between" alignItems="center" sx={{ mb: 2 }}>
        <Typography variant="h6">Proveedores LLM (BYO-Key y Presupuesto)</Typography>
        <Button
          variant="contained"
          onClick={() => {
            onError('');
            setDialogOpen(true);
          }}
        >
          Configurar proveedor LLM
        </Button>
      </Stack>

      {testResultado && (
        <Alert
          severity={testResultado.ok ? 'success' : 'warning'}
          sx={{ mb: 2 }}
          onClose={() => setTestResultado(null)}
        >
          {testResultado.proveedor} ({testResultado.modelo}): {testResultado.mensaje} (
          {testResultado.latencia_ms} ms)
        </Alert>
      )}

      <DataTable
        columns={columns}
        rows={proveedores}
        getRowKey={(p) => p.id_proveedor}
        loading={isLoading}
        emptyMessage="No hay proveedores LLM configurados. Omni usa el pool global por defecto."
      />

      <Dialog open={dialogOpen} onClose={() => setDialogOpen(false)} fullWidth maxWidth="sm">
        <DialogTitle>Configurar proveedor LLM</DialogTitle>
        <DialogContent>
          <Stack spacing={2} sx={{ mt: 1 }}>
            <TextField
              label="Nombre"
              value={form.nombre}
              onChange={(e) => setForm((f) => ({ ...f, nombre: e.target.value }))}
              fullWidth
            />
            <TextField
              select
              label="Proveedor"
              value={form.proveedor}
              onChange={(e) => handleProveedorChange(e.target.value)}
              fullWidth
            >
              {(catalogo.length > 0
                ? catalogo
                : [
                    { proveedor: 'anthropic', nombre: 'Anthropic' },
                    { proveedor: 'gemini', nombre: 'Google Gemini' },
                    { proveedor: 'openai', nombre: 'OpenAI' },
                    { proveedor: 'openrouter', nombre: 'OpenRouter' },
                    { proveedor: 'ollama', nombre: 'Ollama (Local)' },
                  ]
              ).map((c) => (
                <MenuItem key={c.proveedor} value={c.proveedor}>
                  {c.nombre}
                </MenuItem>
              ))}
            </TextField>
            <TextField
              select
              label="Modo de facturación"
              value={form.modo_facturacion}
              onChange={(e) =>
                setForm((f) => ({
                  ...f,
                  modo_facturacion: e.target.value as 'BYO_KEY' | 'OMNI_METERED',
                }))
              }
              fullWidth
            >
              {MODO_FACTURACION_OPCIONES.map((m) => (
                <MenuItem key={m} value={m}>
                  {m}
                </MenuItem>
              ))}
            </TextField>
            <TextField
              label="API Key (nunca visible tras guardar)"
              type="password"
              value={form.api_key ?? ''}
              onChange={(e) => setForm((f) => ({ ...f, api_key: e.target.value }))}
              fullWidth
            />
            <TextField
              label="Modelo por defecto"
              value={form.modelo_defecto ?? ''}
              onChange={(e) => setForm((f) => ({ ...f, modelo_defecto: e.target.value }))}
              fullWidth
            />
            <TextField
              label="Base URL (opcional)"
              value={form.base_url ?? ''}
              onChange={(e) => setForm((f) => ({ ...f, base_url: e.target.value }))}
              fullWidth
            />
            <Stack direction="row" spacing={2}>
              <TextField
                label="Prioridad"
                type="number"
                value={form.prioridad ?? 10}
                onChange={(e) =>
                  setForm((f) => ({ ...f, prioridad: Number(e.target.value) || 10 }))
                }
                fullWidth
              />
              <TextField
                label="Presupuesto mensual (USD)"
                value={form.presupuesto_mensual_usd ?? ''}
                onChange={(e) =>
                  setForm((f) => ({ ...f, presupuesto_mensual_usd: e.target.value }))
                }
                fullWidth
              />
            </Stack>
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setDialogOpen(false)}>Cancelar</Button>
          <Button
            variant="contained"
            disabled={crear.isPending || !form.nombre.trim()}
            onClick={() => crear.mutate(form)}
          >
            Guardar proveedor
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
};

// ── Panel 2: Agentes Declarativos L2 sobre Tools MCP ──────────────────────────

export const AgentesL2Panel: React.FC<{ onError: (msg: string) => void }> = ({ onError }) => {
  const queryClient = useQueryClient();
  const [dialogOpen, setDialogOpen] = useState(false);
  const [ejecutarAgente, setEjecutarAgente] = useState<AgenteDefinicion | null>(null);
  const [promptL2, setPromptL2] = useState('');
  const [ultimoResultado, setUltimoResultado] = useState<ResultadoEjecucionAgenteL2 | null>(
    null,
  );
  const [form, setForm] = useState<AgenteDefinicionPayload>({
    codigo: '',
    nombre: '',
    descripcion: '',
    instrucciones: '',
    tools_mcp_permitidas: [],
    nivel_autonomia: 'SUGERENCIA',
    trigger_tipo: 'CONVERSACIONAL',
    presupuesto_tokens_max: 4096,
    activo: true,
  });

  const { data: definiciones = [], isLoading } = useQuery({
    queryKey: agentesKeys.definiciones(),
    queryFn: () => agentesDefinicionService.getAll(),
  });

  const { data: tools = [] } = useQuery({
    queryKey: agentesKeys.toolsDisponibles(),
    queryFn: () => agentesDefinicionService.toolsDisponibles(),
  });

  const invalidar = () =>
    queryClient.invalidateQueries({ queryKey: agentesKeys.definicionesAll() });

  const crear = useMutation({
    mutationFn: (payload: AgenteDefinicionPayload) => agentesDefinicionService.create(payload),
    onSuccess: () => {
      setDialogOpen(false);
      setForm({
        codigo: '',
        nombre: '',
        descripcion: '',
        instrucciones: '',
        tools_mcp_permitidas: [],
        nivel_autonomia: 'SUGERENCIA',
        trigger_tipo: 'CONVERSACIONAL',
        presupuesto_tokens_max: 4096,
        activo: true,
      });
      invalidar();
    },
    onError: (e: unknown) => onError(mensajeDeError(e, 'No se pudo crear el agente L2.')),
  });

  const eliminar = useMutation({
    mutationFn: (id: string) => agentesDefinicionService.remove(id),
    onSuccess: invalidar,
    onError: (e: unknown) => onError(mensajeDeError(e, 'No se pudo eliminar el agente L2.')),
  });

  const ejecutar = useMutation({
    mutationFn: ({ id, prompt }: { id: string; prompt: string }) =>
      agentesDefinicionService.ejecutar(id, prompt),
    onSuccess: (res) => {
      setUltimoResultado(res);
      setEjecutarAgente(null);
      setPromptL2('');
    },
    onError: (e: unknown) => onError(mensajeDeError(e, 'Error al ejecutar agente L2.')),
  });

  const toggleTool = (name: string) => {
    setForm((prev) => {
      const actuales = prev.tools_mcp_permitidas ?? [];
      const siguiente = actuales.includes(name)
        ? actuales.filter((t) => t !== name)
        : [...actuales, name];
      return { ...prev, tools_mcp_permitidas: siguiente };
    });
  };

  const columns: Column<AgenteDefinicion>[] = [
    { key: 'codigo', header: 'Código', render: (a) => a.codigo },
    { key: 'nombre', header: 'Nombre', render: (a) => a.nombre },
    {
      key: 'autonomia',
      header: 'Autonomía',
      render: (a) => <Chip size="small" label={a.nivel_autonomia} />,
    },
    {
      key: 'tools',
      header: 'Tools MCP',
      render: (a) =>
        a.tools_mcp_permitidas.length > 0 ? a.tools_mcp_permitidas.join(', ') : 'Sin tools',
    },
    {
      key: 'acciones',
      header: 'Acciones',
      render: (a) => (
        <Stack direction="row" spacing={1}>
          <Button
            size="small"
            variant="outlined"
            onClick={() => {
              setEjecutarAgente(a);
              setPromptL2('');
            }}
          >
            Ejecutar
          </Button>
          <Button
            size="small"
            color="error"
            onClick={() => eliminar.mutate(a.id_agente)}
          >
            Eliminar
          </Button>
        </Stack>
      ),
    },
  ];

  return (
    <Box data-testid="agentes-l2-panel">
      <Stack direction="row" justifyContent="space-between" alignItems="center" sx={{ mb: 2 }}>
        <Typography variant="h6">Agentes Declarativos L2 (Tools MCP)</Typography>
        <Button variant="contained" onClick={() => setDialogOpen(true)}>
          Nuevo agente L2
        </Button>
      </Stack>

      {ultimoResultado && (
        <Card variant="outlined" sx={{ mb: 2 }}>
          <CardContent>
            <Typography variant="subtitle2" gutterBottom>
              Resultado agente {ultimoResultado.agente_codigo} ({ultimoResultado.modelo ?? 'determinista'})
            </Typography>
            <Typography variant="body2" sx={{ whiteSpace: 'pre-wrap' }}>
              {ultimoResultado.respuesta}
            </Typography>
          </CardContent>
        </Card>
      )}

      <DataTable
        columns={columns}
        rows={definiciones}
        getRowKey={(a) => a.id_agente}
        loading={isLoading}
        emptyMessage="No hay agentes declarativos L2 configurados."
      />

      <Dialog open={dialogOpen} onClose={() => setDialogOpen(false)} fullWidth maxWidth="sm">
        <DialogTitle>Nuevo agente L2</DialogTitle>
        <DialogContent>
          <Stack spacing={2} sx={{ mt: 1 }}>
            <TextField
              label="Código"
              value={form.codigo}
              onChange={(e) => setForm((f) => ({ ...f, codigo: e.target.value }))}
              fullWidth
            />
            <TextField
              label="Nombre"
              value={form.nombre}
              onChange={(e) => setForm((f) => ({ ...f, nombre: e.target.value }))}
              fullWidth
            />
            <TextField
              label="Instrucciones"
              multiline
              minRows={3}
              value={form.instrucciones}
              onChange={(e) => setForm((f) => ({ ...f, instrucciones: e.target.value }))}
              fullWidth
            />
            <TextField
              select
              label="Autonomía"
              value={form.nivel_autonomia}
              onChange={(e) =>
                setForm((f) => ({
                  ...f,
                  nivel_autonomia: e.target.value as 'SOMBRA' | 'SUGERENCIA' | 'AUTONOMO',
                }))
              }
              fullWidth
            >
              {NIVEL_AUTONOMIA_OPCIONES.map((n) => (
                <MenuItem key={n} value={n}>
                  {n}
                </MenuItem>
              ))}
            </TextField>
            <TextField
              select
              label="Trigger"
              value={form.trigger_tipo ?? 'CONVERSACIONAL'}
              onChange={(e) =>
                setForm((f) => ({
                  ...f,
                  trigger_tipo: e.target.value as 'CONVERSACIONAL' | 'PROGRAMADO' | 'EVENTO',
                }))
              }
              fullWidth
            >
              {TRIGGER_TIPO_OPCIONES.map((tr) => (
                <MenuItem key={tr} value={tr}>
                  {tr}
                </MenuItem>
              ))}
            </TextField>
            {tools.length > 0 && (
              <Box>
                <Typography variant="caption" color="text.secondary" display="block">
                  Tools MCP permitidas
                </Typography>
                <Stack direction="row" flexWrap="wrap" gap={1}>
                  {tools.slice(0, 12).map((tool) => (
                    <FormControlLabel
                      key={tool.name}
                      control={
                        <Checkbox
                          size="small"
                          checked={(form.tools_mcp_permitidas ?? []).includes(tool.name)}
                          onChange={() => toggleTool(tool.name)}
                        />
                      }
                      label={tool.name}
                    />
                  ))}
                </Stack>
              </Box>
            )}
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setDialogOpen(false)}>Cancelar</Button>
          <Button
            variant="contained"
            disabled={crear.isPending || !form.codigo.trim() || !form.nombre.trim()}
            onClick={() => crear.mutate(form)}
          >
            Crear agente L2
          </Button>
        </DialogActions>
      </Dialog>

      <Dialog open={!!ejecutarAgente} onClose={() => setEjecutarAgente(null)} fullWidth maxWidth="sm">
        <DialogTitle>
          Ejecutar {ejecutarAgente?.nombre ?? 'agente L2'}
        </DialogTitle>
        <DialogContent>
          <TextField
            label="Prompt de entrada"
            multiline
            minRows={3}
            value={promptL2}
            onChange={(e) => setPromptL2(e.target.value)}
            fullWidth
            sx={{ mt: 1 }}
          />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setEjecutarAgente(null)}>Cancelar</Button>
          <Button
            variant="contained"
            disabled={ejecutar.isPending || !promptL2.trim() || !ejecutarAgente}
            onClick={() =>
              ejecutarAgente && ejecutar.mutate({ id: ejecutarAgente.id_agente, prompt: promptL2 })
            }
          >
            Ejecutar ahora
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
};

// ── Panel 3: Auto-Mejora y Lecciones Aprendidas por Empresa ───────────────────

export const AutoMejoraPanel: React.FC<{ onError: (msg: string) => void }> = ({ onError }) => {
  const queryClient = useQueryClient();
  const [leccionDialog, setLeccionDialog] = useState(false);
  const [leccionForm, setLeccionForm] = useState<LeccionAgentePayload>({
    agente: 'clasificador_gastos',
    contexto_clave: '',
    categoria_correcta: '',
    regla_aprendida: '',
    tipo_feedback: 'corregida',
    es_obligatoria: false,
  });

  const { data: diagnostico } = useQuery({
    queryKey: agentesKeys.autoMejoraDiagnostico(),
    queryFn: () => autoMejoraService.obtenerDiagnostico(),
  });

  const { data: lecciones = [], isLoading: loadingLecciones } = useQuery({
    queryKey: agentesKeys.lecciones(),
    queryFn: () => leccionesAgenteService.getAll(),
  });

  const ejecutarDiagnostico = useMutation({
    mutationFn: () => autoMejoraService.diagnosticar({ degradar_automatico: true }),
    onSuccess: () =>
      queryClient.invalidateQueries({ queryKey: agentesKeys.autoMejoraDiagnostico() }),
    onError: (e: unknown) => onError(mensajeDeError(e, 'No se pudo ejecutar el diagnóstico.')),
  });

  const aplicarAutonomia = useMutation({
    mutationFn: (payload: {
      agente: string;
      nivel_autonomia: 'SOMBRA' | 'SUGERENCIA' | 'AUTONOMO';
    }) => autoMejoraService.aplicarAutonomia(payload),
    onSuccess: () =>
      queryClient.invalidateQueries({ queryKey: agentesKeys.autoMejoraDiagnostico() }),
    onError: (e: unknown) => onError(mensajeDeError(e, 'No se pudo actualizar la autonomía.')),
  });

  const crearLeccion = useMutation({
    mutationFn: (payload: LeccionAgentePayload) => leccionesAgenteService.create(payload),
    onSuccess: () => {
      setLeccionDialog(false);
      setLeccionForm((f) => ({
        ...f,
        contexto_clave: '',
        categoria_correcta: '',
        regla_aprendida: '',
      }));
      queryClient.invalidateQueries({ queryKey: agentesKeys.leccionesAll() });
    },
    onError: (e: unknown) => onError(mensajeDeError(e, 'No se pudo guardar la lección.')),
  });

  const eliminarLeccion = useMutation({
    mutationFn: (id: string) => leccionesAgenteService.remove(id),
    onSuccess: () =>
      queryClient.invalidateQueries({ queryKey: agentesKeys.leccionesAll() }),
    onError: (e: unknown) => onError(mensajeDeError(e, 'No se pudo eliminar la lección.')),
  });

  const leccionColumns: Column<LeccionAgenteEmpresa>[] = [
    { key: 'agente', header: 'Agente', render: (l) => l.agente },
    { key: 'contexto', header: 'Contexto', render: (l) => l.contexto_clave },
    { key: 'regla', header: 'Regla aprendida', render: (l) => l.regla_aprendida },
    { key: 'feedback', header: 'Feedback', render: (l) => l.tipo_feedback },
    {
      key: 'acciones',
      header: 'Acciones',
      render: (l) => (
        <Button size="small" color="error" onClick={() => eliminarLeccion.mutate(l.id_leccion)}>
          Eliminar
        </Button>
      ),
    },
  ];

  return (
    <Box data-testid="auto-mejora-panel">
      <Card variant="outlined" sx={{ mb: 3 }}>
        <CardContent>
          <Stack direction="row" justifyContent="space-between" alignItems="center" sx={{ mb: 2 }}>
            <Typography variant="h6">Diagnóstico de Auto-Mejora (Precisión vs Costo)</Typography>
            <Button
              variant="contained"
              disabled={ejecutarDiagnostico.isPending}
              onClick={() => ejecutarDiagnostico.mutate()}
            >
              Ejecutar diagnóstico
            </Button>
          </Stack>

          {(diagnostico?.acciones_automaticas ?? []).map((acc, idx) => (
            <Alert severity="warning" sx={{ mb: 1.5 }} key={`${acc.agente}-${idx}`}>
              Degradación preventiva en {acc.agente}: {acc.nivel_anterior} → {acc.nivel_nuevo}.{' '}
              {acc.motivo}
            </Alert>
          ))}

          {(diagnostico?.recomendaciones ?? []).map((rec, idx) => (
            <Alert
              severity="info"
              sx={{ mb: 1.5 }}
              key={`${rec.agente}-rec-${idx}`}
              action={
                rec.nivel_sugerido ? (
                  <Button
                    size="small"
                    onClick={() =>
                      aplicarAutonomia.mutate({
                        agente: rec.agente,
                        nivel_autonomia: rec.nivel_sugerido as
                          | 'SOMBRA'
                          | 'SUGERENCIA'
                          | 'AUTONOMO',
                      })
                    }
                  >
                    Aplicar {rec.nivel_sugerido}
                  </Button>
                ) : undefined
              }
            >
              {rec.agente}: {rec.motivo}
            </Alert>
          ))}

          {(diagnostico?.agentes ?? []).length === 0 ? (
            <Typography variant="body2" color="text.secondary">
              Sin evaluaciones suficientes para diagnóstico todavía.
            </Typography>
          ) : (
            <Stack direction="row" spacing={1} flexWrap="wrap" useFlexGap>
              {(diagnostico?.agentes ?? []).map((ag) => (
                <Chip
                  key={ag.agente}
                  variant="outlined"
                  label={`${ag.agente} (${ag.nivel_autonomia}): ${
                    ag.precision !== null ? `${Math.round(ag.precision * 100)}%` : 'N/A'
                  } · ${ag.lecciones_activas} lecciones`}
                />
              ))}
            </Stack>
          )}
        </CardContent>
      </Card>

      <Stack direction="row" justifyContent="space-between" alignItems="center" sx={{ mb: 2 }}>
        <Typography variant="h6">Lecciones Aprendidas por Tenant</Typography>
        <Button variant="outlined" onClick={() => setLeccionDialog(true)}>
          Registrar lección
        </Button>
      </Stack>

      <DataTable
        columns={leccionColumns}
        rows={lecciones}
        getRowKey={(l) => l.id_leccion}
        loading={loadingLecciones}
        emptyMessage="No hay lecciones registradas para esta empresa."
      />

      <Dialog open={leccionDialog} onClose={() => setLeccionDialog(false)} fullWidth maxWidth="sm">
        <DialogTitle>Registrar lección</DialogTitle>
        <DialogContent>
          <Stack spacing={2} sx={{ mt: 1 }}>
            <TextField
              select
              label="Agente"
              value={leccionForm.agente}
              onChange={(e) => setLeccionForm((f) => ({ ...f, agente: e.target.value }))}
              fullWidth
            >
              {AGENTES.map((a) => (
                <MenuItem key={a} value={a}>
                  {a}
                </MenuItem>
              ))}
            </TextField>
            <TextField
              select
              label="Tipo de feedback"
              value={leccionForm.tipo_feedback ?? 'corregida'}
              onChange={(e) =>
                setLeccionForm((f) => ({
                  ...f,
                  tipo_feedback: e.target.value as 'aceptada' | 'rechazada' | 'corregida',
                }))
              }
              fullWidth
            >
              {TIPO_FEEDBACK_OPCIONES.map((tf) => (
                <MenuItem key={tf} value={tf}>
                  {tf}
                </MenuItem>
              ))}
            </TextField>
            <TextField
              label="Contexto clave"
              value={leccionForm.contexto_clave}
              onChange={(e) => setLeccionForm((f) => ({ ...f, contexto_clave: e.target.value }))}
              fullWidth
            />
            <TextField
              label="Categoría correcta"
              value={leccionForm.categoria_correcta ?? ''}
              onChange={(e) =>
                setLeccionForm((f) => ({ ...f, categoria_correcta: e.target.value }))
              }
              fullWidth
            />
            <TextField
              label="Regla aprendida"
              multiline
              minRows={2}
              value={leccionForm.regla_aprendida}
              onChange={(e) => setLeccionForm((f) => ({ ...f, regla_aprendida: e.target.value }))}
              fullWidth
            />
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setLeccionDialog(false)}>Cancelar</Button>
          <Button
            variant="contained"
            disabled={
              crearLeccion.isPending ||
              !leccionForm.contexto_clave.trim() ||
              !leccionForm.regla_aprendida.trim()
            }
            onClick={() => crearLeccion.mutate(leccionForm)}
          >
            Guardar lección
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
};
