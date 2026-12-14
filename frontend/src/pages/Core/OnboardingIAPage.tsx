import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { useTranslation } from 'react-i18next';
import {
  Alert,
  Box,
  Button,
  Card,
  CardContent,
  Checkbox,
  Chip,
  CircularProgress,
  Divider,
  FormControlLabel,
  Grid,
  LinearProgress,
  Stack,
  Switch,
  TextField,
  Typography,
} from '@mui/material';
import AutoAwesomeOutlined from '@mui/icons-material/AutoAwesomeOutlined';
import CheckCircleOutlined from '@mui/icons-material/CheckCircleOutlined';
import RadioButtonUncheckedOutlined from '@mui/icons-material/RadioButtonUncheckedOutlined';
import SendOutlined from '@mui/icons-material/SendOutlined';
import RocketLaunchOutlined from '@mui/icons-material/RocketLaunchOutlined';
import { PageContainer, SectionTitle } from '../../components/ui';
import { useAuth } from '../../contexts/AuthContext';
import { isPaisVE } from '../../utils/localizacion';
import {
  enviarOnboardingChat,
  getEstadoOnboarding,
  inicializarOperacion,
  type EstadoOnboarding,
  type InicializarOperacionPayload,
  type MicroAppCatalogo,
  type OnboardingMensaje,
} from '../../services/onboardingService';

const CHECKLIST_LABELS: Array<{ key: string; label: string }> = [
  { key: 'monedas_configuradas', label: 'Monedas activas' },
  { key: 'sucursal_creada', label: 'Sucursal inicial' },
  { key: 'almacen_creado', label: 'Almacén principal' },
  { key: 'caja_creada', label: 'Caja operativa' },
  { key: 'plan_cuentas_creado', label: 'Plan de cuentas VEN-NIF' },
  { key: 'diarios_creados', label: 'Diarios contables' },
  { key: 'mapeos_completos', label: 'Mapeos automáticos (27)' },
  { key: 'configuracion_fiscal_creada', label: 'Configuración fiscal / IVA' },
  { key: 'periodos_abiertos', label: 'Períodos abiertos' },
];

const PRESETS: Array<{ label: string; prompt: string }> = [
  {
    label: 'Comercializadora Venezuela (Completa)',
    prompt:
      'Somos una comercializadora en Venezuela con ventas, inventario, compras, cuentas por cobrar y pagar, contabilidad VEN-NIF, libros fiscales IVA e IGTF.',
  },
  {
    label: 'Solo Flota y Despacho (Modular)',
    prompt:
      'Queremos iniciar únicamente con gestión de flota, despacho y combustible integrados por API a nuestro ERP actual en USD.',
  },
  {
    label: 'Empresa de Servicios (USD + VES)',
    prompt:
      'Somos una empresa de servicios en Venezuela, facturamos en USD y bolívares con bancos, gastos y nómina sin almacén físico complejo.',
  },
];

const DEFAULT_DRAFT: InicializarOperacionPayload = {
  pais_codigo_iso: 'VE',
  moneda_base_iso: 'USD',
  moneda_pais_iso: 'VES',
  moneda_referencia_iso: 'USDT',
  nombre_sucursal: 'Sede Principal',
  nombre_almacen: 'Almacén Principal',
  nombre_caja: 'Caja Principal USD',
  activar_contabilidad: true,
  crear_plan_cuentas: true,
  contribuyente_iva: true,
  aplica_igtf: true,
  modulos_activos: [],
};

function groupCatalogByCategory(
  catalogo: MicroAppCatalogo[],
): Array<{ categoria: string; items: MicroAppCatalogo[] }> {
  const map = new Map<string, MicroAppCatalogo[]>();
  for (const item of catalogo) {
    const existing = map.get(item.categoria);
    if (existing) {
      existing.push(item);
    } else {
      map.set(item.categoria, [item]);
    }
  }
  return Array.from(map.entries()).map(([categoria, items]) => ({ categoria, items }));
}

function getChecklistLabel(key: string, defaultLabel: string, esVe: boolean, t: (k: string, d: string) => string): string {
  if (key === 'plan_cuentas_creado') {
    return esVe
      ? t('onboarding.planCuentasVe', 'Plan de cuentas VEN-NIF')
      : t('onboarding.planCuentasGenerico', 'Plan de cuentas contables (IFRS)');
  }
  if (key === 'mapeos_completos' && !esVe) {
    return 'Mapeos contables automáticos';
  }
  return defaultLabel;
}

export default function OnboardingIAPage() {
  const { t } = useTranslation();
  const { user, refreshUser } = useAuth();
  const storedId = typeof window !== 'undefined' ? window.localStorage.getItem('id_empresa') : null;
  const empresa = user?.empresas?.find((e) => e.id_empresa === storedId) ?? user?.empresas?.[0];
  const empresaId = empresa?.id_empresa || '';

  const [estado, setEstado] = useState<EstadoOnboarding | null>(null);
  const [draft, setDraft] = useState<InicializarOperacionPayload>(DEFAULT_DRAFT);
  const [mensajes, setMensajes] = useState<OnboardingMensaje[]>([
    {
      role: 'assistant',
      content:
        'Hola, soy el asistente de configuración Día 1 de Omni ERP. Cuéntame a qué se dedica tu empresa, en qué país opera y qué módulos quieres activar (uno solo o todo el ERP), y preparo la parametrización por ti.',
    },
  ]);
  const [input, setInput] = useState('');
  const [modoIA, setModoIA] = useState<'LLM' | 'DETERMINISTICO' | null>(null);
  const [preguntasPendientes, setPreguntasPendientes] = useState<string[]>([]);
  const [loading, setLoading] = useState(true);
  const [chatLoading, setChatLoading] = useState(false);
  const [applying, setApplying] = useState(false);
  const [error, setError] = useState('');
  const [successMsg, setSuccessMsg] = useState('');

  const cargarEstado = useCallback(async () => {
    if (!empresaId) {
      setLoading(false);
      return;
    }
    setLoading(true);
    setError('');
    try {
      const data = await getEstadoOnboarding(empresaId);
      setEstado(data);
      setDraft((prev) => ({
        ...prev,
        pais_codigo_iso: data.pais_codigo_iso || prev.pais_codigo_iso,
        activar_contabilidad: data.onboarding_completado ? (data.contabilidad_activa ?? true) : true,
        modulos_activos: data.modulos_activos ?? [],
      }));
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo cargar el estado de onboarding.');
    } finally {
      setLoading(false);
    }
  }, [empresaId]);

  useEffect(() => {
    void cargarEstado();
  }, [cargarEstado]);

  const checklistMap = useMemo(
    () => new Map(Object.entries(estado?.checklist ?? {})),
    [estado?.checklist],
  );

  const categorias = useMemo(
    () => groupCatalogByCategory(estado?.catalogo_micro_apps_publicas ?? estado?.catalogo_micro_apps ?? []),
    [estado?.catalogo_micro_apps_publicas, estado?.catalogo_micro_apps],
  );

  const enviarMensaje = async (texto?: string) => {
    const contenido = (texto ?? input).trim();
    if (!contenido || !empresaId || chatLoading) return;

    const nuevoHistorial: OnboardingMensaje[] = [...mensajes, { role: 'user', content: contenido }];
    setMensajes(nuevoHistorial);
    if (!texto) setInput('');
    setChatLoading(true);
    setError('');

    try {
      const resp = await enviarOnboardingChat(empresaId, {
        mensajes: nuevoHistorial,
        borrador_actual: draft as Record<string, unknown>,
      });
      setMensajes([...nuevoHistorial, { role: 'assistant', content: resp.respuesta }]);
      setModoIA(resp.modo_ia);
      setPreguntasPendientes(resp.preguntas_pendientes ?? []);
      if (resp.configuracion_propuesta) {
        setDraft((prev) => ({
          ...prev,
          ...resp.configuracion_propuesta,
        }));
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Error consultando al asistente de onboarding.');
    } finally {
      setChatLoading(false);
    }
  };

  const toggleModulo = (moduloId: string) => {
    setDraft((prev) => {
      const actual = new Set(prev.modulos_activos ?? []);
      if (actual.has(moduloId)) {
        actual.delete(moduloId);
      } else {
        actual.add(moduloId);
      }
      return { ...prev, modulos_activos: Array.from(actual) };
    });
  };

  const handleAplicar = async () => {
    if (!empresaId || applying) return;
    setApplying(true);
    setError('');
    setSuccessMsg('');
    try {
      const actualizado = await inicializarOperacion(empresaId, draft);
      setEstado(actualizado);
      await refreshUser();
      setSuccessMsg(
        `Configuración aplicada correctamente (${actualizado.porcentaje_completado}% completado). Ya puedes operar en ${actualizado.nombre_empresa}.`,
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo aplicar la configuración.');
    } finally {
      setApplying(false);
    }
  };

  if (!empresaId) {
    return (
      <PageContainer>
        <Alert severity="warning">Selecciona una empresa activa para iniciar el asistente Día 1.</Alert>
      </PageContainer>
    );
  }

  return (
    <PageContainer>
      <Stack direction={{ xs: 'column', sm: 'row' }} justifyContent="space-between" alignItems={{ sm: 'center' }} gap={2} mb={2}>
        <Box>
          <Stack direction="row" alignItems="center" gap={1}>
            <AutoAwesomeOutlined color="primary" />
            <Typography variant="h5">{t('onboarding.titulo', 'Asistente IA de Onboarding · Día 1')}</Typography>
          </Stack>
          <Typography variant="body2" color="text.secondary">
            {t(
              'onboarding.subtitulo',
              'Configura monedas, contabilidad, sucursal/almacén/caja y micro-apps activas mediante chat o manualmente.',
            )}
          </Typography>
        </Box>
        {estado && (
          <Chip
            color={estado.onboarding_completado ? 'success' : 'primary'}
            label={`Listo para operar: ${estado.porcentaje_completado}%`}
          />
        )}
      </Stack>

      {loading && <LinearProgress sx={{ mb: 2 }} />}
      {error && (
        <Alert severity="error" sx={{ mb: 2 }} onClose={() => setError('')}>
          {error}
        </Alert>
      )}
      {successMsg && (
        <Alert severity="success" sx={{ mb: 2 }} onClose={() => setSuccessMsg('')}>
          {successMsg}
        </Alert>
      )}

      {estado && (
        <Card variant="outlined" sx={{ mb: 3 }}>
          <CardContent>
            <SectionTitle>Checklist operativo · {estado.nombre_empresa}</SectionTitle>
            <LinearProgress
              variant="determinate"
              value={estado.porcentaje_completado}
              sx={{ height: 8, borderRadius: 4, mb: 2 }}
            />
            <Stack direction="row" flexWrap="wrap" gap={1}>
              {CHECKLIST_LABELS.map((item) => {
                const ok = Boolean(checklistMap.get(item.key));
                const draftEsVe = isPaisVE(draft.pais_codigo_iso || empresa?.pais_codigo_iso);
                return (
                  <Chip
                    key={item.key}
                    size="small"
                    icon={ok ? <CheckCircleOutlined /> : <RadioButtonUncheckedOutlined />}
                    color={ok ? 'success' : 'default'}
                    variant={ok ? 'filled' : 'outlined'}
                    label={getChecklistLabel(item.key, item.label, draftEsVe, t)}
                  />
                );
              })}
            </Stack>
          </CardContent>
        </Card>
      )}

      <Grid container spacing={3}>
        <Grid size={{ xs: 12, md: 5 }}>
          <Card variant="outlined" sx={{ height: '100%', display: 'flex', flexDirection: 'column' }}>
            <CardContent sx={{ flex: 1, display: 'flex', flexDirection: 'column', gap: 1.5 }}>
              <Stack direction="row" justifyContent="space-between" alignItems="center">
                <Typography variant="subtitle1" fontWeight={600}>
                  Chat de Parametrización IA
                </Typography>
                {modoIA && <Chip size="small" label={`Modo: ${modoIA}`} variant="outlined" />}
              </Stack>

              <Stack direction="row" flexWrap="wrap" gap={0.75}>
                {PRESETS.map((preset) => (
                  <Chip
                    key={preset.label}
                    label={preset.label}
                    size="small"
                    clickable
                    onClick={() => void enviarMensaje(preset.prompt)}
                    color="primary"
                    variant="outlined"
                  />
                ))}
              </Stack>

              <Divider />

              <Box
                sx={{
                  flex: 1,
                  minHeight: 280,
                  maxHeight: 420,
                  overflowY: 'auto',
                  display: 'flex',
                  flexDirection: 'column',
                  gap: 1.25,
                  pr: 0.5,
                }}
              >
                {mensajes.map((m, idx) => (
                  <Box
                    key={`${m.role}-${idx}`}
                    sx={{
                      alignSelf: m.role === 'user' ? 'flex-end' : 'flex-start',
                      maxWidth: '88%',
                      px: 1.5,
                      py: 1,
                      borderRadius: 2,
                      bgcolor: m.role === 'user' ? 'primary.main' : 'action.hover',
                      color: m.role === 'user' ? 'primary.contrastText' : 'text.primary',
                    }}
                  >
                    <Typography variant="body2" sx={{ whiteSpace: 'pre-wrap' }}>
                      {m.content}
                    </Typography>
                  </Box>
                ))}
                {chatLoading && (
                  <Stack direction="row" alignItems="center" gap={1}>
                    <CircularProgress size={16} />
                    <Typography variant="caption" color="text.secondary">
                      Analizando requerimientos...
                    </Typography>
                  </Stack>
                )}
              </Box>

              {preguntasPendientes.length > 0 && (
                <Alert severity="info" sx={{ py: 0.5 }}>
                  <Typography variant="caption" display="block" fontWeight={600}>
                    Por confirmar:
                  </Typography>
                  {preguntasPendientes.map((q) => (
                    <Typography key={q} variant="caption" display="block">
                      • {q}
                    </Typography>
                  ))}
                </Alert>
              )}

              <Box
                component="form"
                onSubmit={(e: React.FormEvent) => {
                  e.preventDefault();
                  void enviarMensaje();
                }}
                sx={{ display: 'flex', gap: 1, pt: 1 }}
              >
                <TextField
                  fullWidth
                  size="small"
                  placeholder="Describe tu negocio, país, monedas o módulos..."
                  value={input}
                  onChange={(e) => setInput(e.target.value)}
                  disabled={chatLoading}
                />
                <Button
                  type="submit"
                  variant="contained"
                  disabled={chatLoading || !input.trim()}
                  endIcon={<SendOutlined />}
                >
                  Enviar
                </Button>
              </Box>
            </CardContent>
          </Card>
        </Grid>

        <Grid size={{ xs: 12, md: 7 }}>
          <Card variant="outlined">
            <CardContent sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
              <Typography variant="subtitle1" fontWeight={600}>
                Parámetros y Micro-Apps a Activar
              </Typography>

              <Grid container spacing={2}>
                <Grid size={{ xs: 12, sm: 3 }}>
                  <TextField
                    fullWidth
                    size="small"
                    label="País (ISO)"
                    value={draft.pais_codigo_iso ?? 'VE'}
                    onChange={(e) => setDraft((p) => ({ ...p, pais_codigo_iso: e.target.value.toUpperCase() }))}
                  />
                </Grid>
                <Grid size={{ xs: 12, sm: 3 }}>
                  <TextField
                    fullWidth
                    size="small"
                    label="Moneda Base"
                    value={draft.moneda_base_iso ?? 'USD'}
                    onChange={(e) => setDraft((p) => ({ ...p, moneda_base_iso: e.target.value.toUpperCase() }))}
                  />
                </Grid>
                <Grid size={{ xs: 12, sm: 3 }}>
                  <TextField
                    fullWidth
                    size="small"
                    label="Moneda País"
                    value={draft.moneda_pais_iso ?? 'VES'}
                    onChange={(e) => setDraft((p) => ({ ...p, moneda_pais_iso: e.target.value.toUpperCase() }))}
                  />
                </Grid>
                <Grid size={{ xs: 12, sm: 3 }}>
                  <TextField
                    fullWidth
                    size="small"
                    label="Moneda Referencia"
                    value={draft.moneda_referencia_iso ?? ''}
                    onChange={(e) =>
                      setDraft((p) => ({
                        ...p,
                        moneda_referencia_iso: e.target.value ? e.target.value.toUpperCase() : null,
                      }))
                    }
                  />
                </Grid>

                <Grid size={{ xs: 12, sm: 4 }}>
                  <TextField
                    fullWidth
                    size="small"
                    label="Sucursal inicial"
                    value={draft.nombre_sucursal ?? ''}
                    onChange={(e) => setDraft((p) => ({ ...p, nombre_sucursal: e.target.value }))}
                  />
                </Grid>
                <Grid size={{ xs: 12, sm: 4 }}>
                  <TextField
                    fullWidth
                    size="small"
                    label="Almacén inicial"
                    value={draft.nombre_almacen ?? ''}
                    onChange={(e) => setDraft((p) => ({ ...p, nombre_almacen: e.target.value }))}
                  />
                </Grid>
                <Grid size={{ xs: 12, sm: 4 }}>
                  <TextField
                    fullWidth
                    size="small"
                    label="Caja operativa"
                    value={draft.nombre_caja ?? ''}
                    onChange={(e) => setDraft((p) => ({ ...p, nombre_caja: e.target.value }))}
                  />
                </Grid>
              </Grid>

              <Stack direction="row" flexWrap="wrap" gap={2}>
                <FormControlLabel
                  control={
                    <Switch
                      checked={Boolean(draft.activar_contabilidad)}
                      onChange={(e) => setDraft((p) => ({ ...p, activar_contabilidad: e.target.checked }))}
                    />
                  }
                  label="Contabilidad automática"
                />
                <FormControlLabel
                  control={
                    <Switch
                      checked={Boolean(draft.crear_plan_cuentas)}
                      onChange={(e) => setDraft((p) => ({ ...p, crear_plan_cuentas: e.target.checked }))}
                    />
                  }
                  label={
                    isPaisVE(draft.pais_codigo_iso || empresa?.pais_codigo_iso)
                      ? 'Crear plan VEN-NIF + 27 mapeos'
                      : 'Crear plan IFRS + mapeos automáticos'
                  }
                />
                <FormControlLabel
                  control={
                    <Switch
                      checked={Boolean(draft.contribuyente_iva)}
                      onChange={(e) => setDraft((p) => ({ ...p, contribuyente_iva: e.target.checked }))}
                    />
                  }
                  label="Contribuyente IVA / Tax"
                />
                {isPaisVE(draft.pais_codigo_iso || empresa?.pais_codigo_iso) && (
                  <FormControlLabel
                    control={
                      <Switch
                        checked={Boolean(draft.aplica_igtf)}
                        onChange={(e) => setDraft((p) => ({ ...p, aplica_igtf: e.target.checked }))}
                      />
                    }
                    label="Aplica IGTF 3%"
                  />
                )}
              </Stack>

              <Divider />

              <Stack direction="row" justifyContent="space-between" alignItems="center">
                <Box>
                  <Typography variant="subtitle2" fontWeight={600}>
                    Micro-Apps activas (ERP Modular)
                  </Typography>
                  <Typography variant="caption" color="text.secondary">
                    Sin marcas = suite completa visible; selecciona módulos específicos para operar como app independiente.
                  </Typography>
                </Box>
                <Button size="small" onClick={() => setDraft((p) => ({ ...p, modulos_activos: [] }))}>
                  Mostrar suite completa
                </Button>
              </Stack>

              {categorias.map((grupo) => (
                <Box key={grupo.categoria}>
                  <Typography variant="caption" color="text.secondary" fontWeight={600}>
                    {grupo.categoria}
                  </Typography>
                  <Stack direction="row" flexWrap="wrap" gap={0.5} mt={0.5}>
                    {grupo.items.map((mod) => {
                      const checked = (draft.modulos_activos ?? []).includes(mod.id);
                      return (
                        <FormControlLabel
                          key={mod.id}
                          sx={{ mr: 1.5 }}
                          control={
                            <Checkbox
                              size="small"
                              checked={checked}
                              onChange={() => toggleModulo(mod.id)}
                            />
                          }
                          label={<Typography variant="body2">{mod.nombre}</Typography>}
                        />
                      );
                    })}
                  </Stack>
                </Box>
              ))}

              <Divider />

              <Stack direction="row" justifyContent="flex-end" gap={1.5}>
                <Button variant="outlined" onClick={() => void cargarEstado()} disabled={loading || applying}>
                  Recargar estado
                </Button>
                <Button
                  variant="contained"
                  size="large"
                  startIcon={applying ? <CircularProgress size={18} color="inherit" /> : <RocketLaunchOutlined />}
                  onClick={() => void handleAplicar()}
                  disabled={applying}
                >
                  {applying ? 'Aplicando configuración...' : 'Aplicar configuración e inicializar'}
                </Button>
              </Stack>
            </CardContent>
          </Card>
        </Grid>
      </Grid>
    </PageContainer>
  );
}
