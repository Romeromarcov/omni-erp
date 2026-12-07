import React, { useState, useEffect } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
  Alert,
  Box,
  Button,
  Checkbox,
  Chip,
  CircularProgress,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  FormControlLabel,
  MenuItem,
  Paper,
  Stack,
  Switch,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  TextField,
  Typography,
} from '@mui/material';
import { useTranslation } from 'react-i18next';
import { useEmpresaActiva } from '../../hooks/useEmpresaActiva';
import { D } from '../../lib/decimal';
import { mensajeDeError } from '../../utils/api';
import { PageContainer, PageHeader } from '../../components/ui';
import {
  configuracionFiscalService,
  tasaIVAService,
  type ConfiguracionFiscalEmpresa,
  type TasaIVAEmpresa,
} from '../../services/fiscalService';

interface FiscalForm {
  contribuyente_iva: boolean;
  aplica_igtf: boolean;
  tasa_igtf: string;
}

const TIPOS_IVA = ['GENERAL', 'REDUCIDO', 'EXENTO', 'ADICIONAL'] as const;

const ConfiguracionFiscalPage: React.FC = () => {
  const { t } = useTranslation();
  const { empresaId, esVenezuela } = useEmpresaActiva();
  const queryClient = useQueryClient();

  const [form, setForm] = useState<FiscalForm>({
    contribuyente_iva: true,
    aplica_igtf: true,
    tasa_igtf: '0.03',
  });
  const [successMsg, setSuccessMsg] = useState('');
  const [errorMsg, setErrorMsg] = useState('');

  // CRUD Tasas IVA
  const [tasaDialogOpen, setTasaDialogOpen] = useState(false);
  const [tasaEditando, setTasaEditando] = useState<TasaIVAEmpresa | null>(null);
  const [tasaTipo, setTasaTipo] = useState<TasaIVAEmpresa['tipo']>('GENERAL');
  const [tasaNombre, setTasaNombre] = useState('');
  const [tasaValor, setTasaValor] = useState('0.16');
  const [tasaActivo, setTasaActivo] = useState(true);
  const [tasaError, setTasaError] = useState('');
  const [tasaEliminar, setTasaEliminar] = useState<TasaIVAEmpresa | null>(null);

  // ── Load existing config ──────────────────────────────────────────────────

  const { data: config, isLoading } = useQuery<ConfiguracionFiscalEmpresa | null>({
    queryKey: ['configuracion-fiscal', empresaId],
    queryFn: () => configuracionFiscalService.getByEmpresa(empresaId),
    enabled: !!empresaId,
  });

  const { data: tasas = [] } = useQuery<TasaIVAEmpresa[]>({
    queryKey: ['tasas-iva', empresaId],
    queryFn: () => tasaIVAService.getByEmpresa(empresaId),
    enabled: !!empresaId,
  });

  useEffect(() => {
    if (config) {
      setForm({
        contribuyente_iva: config.contribuyente_iva,
        aplica_igtf: config.aplica_igtf,
        tasa_igtf: config.tasa_igtf,
      });
    }
  }, [config]);

  // ── Mutations ─────────────────────────────────────────────────────────────

  const saveMutation = useMutation({
    mutationFn: async () => {
      if (!empresaId) throw new Error('No hay empresa activa.');
      const payload = {
        ...form,
        tasa_igtf: D(form.tasa_igtf).toFixed(4),
        id_empresa: empresaId,
      };
      if (config) {
        return configuracionFiscalService.update(config.id, payload);
      }
      return configuracionFiscalService.create(payload);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['configuracion-fiscal', empresaId] });
      setSuccessMsg('Configuración fiscal guardada correctamente.');
      setErrorMsg('');
    },
    onError: (err: Error) => {
      setErrorMsg(err.message);
      setSuccessMsg('');
    },
  });

  const tasaGuardarMutation = useMutation({
    mutationFn: async () => {
      if (!empresaId) throw new Error('No hay empresa activa.');
      const payload = {
        id_empresa: empresaId,
        tipo: tasaTipo,
        nombre: tasaNombre.trim(),
        tasa: D(tasaValor || '0').toFixed(4),
        activo: tasaActivo,
      };
      if (tasaEditando) {
        return tasaIVAService.update(tasaEditando.id, payload);
      }
      return tasaIVAService.create(payload);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['tasas-iva', empresaId] });
      setTasaDialogOpen(false);
      setSuccessMsg(tasaEditando ? 'Tasa de IVA actualizada.' : 'Tasa de IVA creada.');
      setErrorMsg('');
    },
    onError: (err) => setTasaError(mensajeDeError(err, 'No se pudo guardar la tasa de IVA.')),
  });

  const tasaToggleMutation = useMutation({
    mutationFn: (tasa: TasaIVAEmpresa) =>
      tasaIVAService.update(tasa.id, {
        id_empresa: empresaId,
        tipo: tasa.tipo,
        nombre: tasa.nombre,
        tasa: tasa.tasa,
        activo: !tasa.activo,
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['tasas-iva', empresaId] });
    },
    onError: (err) => setErrorMsg(mensajeDeError(err, 'No se pudo actualizar el estado de la tasa.')),
  });

  const tasaEliminarMutation = useMutation({
    mutationFn: (id: string) => tasaIVAService.delete(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['tasas-iva', empresaId] });
      setTasaEliminar(null);
      setSuccessMsg('Tasa de IVA eliminada.');
    },
    onError: (err) => {
      setTasaEliminar(null);
      setErrorMsg(mensajeDeError(err, 'No se pudo eliminar la tasa de IVA.'));
    },
  });

  function abrirNuevaTasa() {
    setTasaEditando(null);
    setTasaTipo('GENERAL');
    setTasaNombre('');
    setTasaValor('0.16');
    setTasaActivo(true);
    setTasaError('');
    setTasaDialogOpen(true);
  }

  function abrirEditarTasa(t: TasaIVAEmpresa) {
    setTasaEditando(t);
    setTasaTipo(t.tipo);
    setTasaNombre(t.nombre);
    setTasaValor(String(t.tasa));
    setTasaActivo(t.activo);
    setTasaError('');
    setTasaDialogOpen(true);
  }

  // ── Render ────────────────────────────────────────────────────────────────

  return (
    <PageContainer maxWidth={700}>
      <PageHeader
        title={t('fiscal.titulo', 'Configuración Fiscal')}
        subtitle={
          esVenezuela
            ? 'Parámetros de IVA e IGTF para la empresa.'
            : t('fiscal.subtitulo', 'Parámetros fiscales, impuestos y opciones tributarias de la empresa')
        }
      />

      {successMsg && <Alert severity="success" sx={{ mb: 2 }}>{successMsg}</Alert>}
      {errorMsg && <Alert severity="error" sx={{ mb: 2 }}>{errorMsg}</Alert>}

      {isLoading ? (
        <Box display="flex" justifyContent="center" py={4}><CircularProgress /></Box>
      ) : (
        <Box component="form" onSubmit={(e) => { e.preventDefault(); saveMutation.mutate(); }}>
          <Stack spacing={3}>
            {/* Section: IVA */}
            <Paper variant="outlined" sx={{ p: 2.5 }}>
              <Typography variant="h6" color="primary" mb={2}>Impuesto al Valor Agregado (IVA)</Typography>
              <FormControlLabel
                control={
                  <Checkbox
                    checked={form.contribuyente_iva}
                    onChange={(e) => setForm((f) => ({ ...f, contribuyente_iva: e.target.checked }))}
                  />
                }
                label={
                  <Box>
                    <Typography component="span" fontWeight={600}>
                      {t('fiscal.contribuyenteIva', 'Contribuyente ordinario de IVA')}
                    </Typography>
                    <Typography variant="body2" color="text.secondary">
                      {esVenezuela
                        ? t(
                            'fiscal.contribuyenteIvaVeDesc',
                            'La empresa está inscrita como contribuyente del IVA ante el SENIAT.',
                          )
                        : t(
                            'fiscal.contribuyenteIvaIntlDesc',
                            'La empresa opera como contribuyente de impuestos indirectos (IVA/VAT/Tax) según su país.',
                          )}
                    </Typography>
                  </Box>
                }
              />
            </Paper>

            {/* Section: IGTF (VE-only) */}
            {esVenezuela && (
              <Paper variant="outlined" sx={{ p: 2.5 }} data-testid="fiscal-igtf-section">
                <Typography variant="h6" sx={{ color: 'warning.dark' }} mb={2}>
                  {t('fiscal.igtfTitulo', 'Impuesto a las Grandes Transacciones Financieras (IGTF)')}
                </Typography>
                <FormControlLabel
                  sx={{ mb: 2 }}
                  control={
                    <Checkbox
                      checked={form.aplica_igtf}
                      onChange={(e) => setForm((f) => ({ ...f, aplica_igtf: e.target.checked }))}
                    />
                  }
                  label={
                    <Box>
                      <Typography component="span" fontWeight={600}>Aplicar IGTF en pagos en divisas/crypto</Typography>
                      <Typography variant="body2" color="text.secondary">
                        Se aplica IGTF cuando el cliente paga en moneda extranjera o criptomoneda.
                      </Typography>
                    </Box>
                  }
                />
                {form.aplica_igtf && (
                  <Stack direction="row" spacing={1} alignItems="center">
                    <TextField
                      label="Alícuota IGTF (decimal, ej: 0.03 = 3%)"
                      type="number"
                      inputProps={{ min: 0, max: 1, step: 0.001 }}
                      value={form.tasa_igtf}
                      onChange={(e) => setForm((f) => ({ ...f, tasa_igtf: e.target.value }))}
                      sx={{ maxWidth: 280 }}
                    />
                    <Typography variant="body2" color="text.secondary">
                      = {D(form.tasa_igtf || '0').times(100).toFixed(1)}%
                    </Typography>
                  </Stack>
                )}
              </Paper>
            )}

            {/* Section: Tasas IVA (CRUD completo) */}
            <Paper variant="outlined" sx={{ p: 2.5 }}>
              <Stack direction="row" justifyContent="space-between" alignItems="center" mb={1.5}>
                <Typography variant="h6" sx={{ color: 'success.dark' }}>Tasas de IVA configuradas</Typography>
                <Button size="small" variant="outlined" onClick={abrirNuevaTasa} disabled={!empresaId}>
                  Nueva tasa IVA
                </Button>
              </Stack>
              {tasas.length === 0 ? (
                <Typography variant="body2" color="text.secondary">
                  No hay tasas de IVA registradas aún.
                </Typography>
              ) : (
                <TableContainer sx={{ width: '100%', overflowX: 'auto' }}>
                  <Table size="small" sx={{ minWidth: 460 }}>
                    <TableHead>
                      <TableRow>
                        <TableCell>Tipo</TableCell>
                        <TableCell>Nombre</TableCell>
                        <TableCell>Tasa</TableCell>
                        <TableCell>Estado</TableCell>
                        <TableCell align="right">Acciones</TableCell>
                      </TableRow>
                    </TableHead>
                    <TableBody>
                      {tasas.map((t) => (
                        <TableRow key={t.id}>
                          <TableCell>
                            <Chip
                              size="small"
                              label={t.tipo}
                              color={TIPOS_IVA.indexOf(t.tipo) === 0 ? 'primary' : 'default'}
                            />
                          </TableCell>
                          <TableCell>{t.nombre}</TableCell>
                          <TableCell sx={{ fontWeight: 700 }}>{D(t.tasa).times(100).toFixed(0)}%</TableCell>
                          <TableCell>
                            <Chip size="small" label={t.activo ? 'Activo' : 'Inactivo'} color={t.activo ? 'success' : 'error'} variant="outlined" />
                          </TableCell>
                          <TableCell align="right">
                            <Stack direction="row" spacing={0.5} justifyContent="flex-end">
                              <Button size="small" onClick={() => abrirEditarTasa(t)}>Editar</Button>
                              <Button
                                size="small"
                                onClick={() => tasaToggleMutation.mutate(t)}
                                disabled={tasaToggleMutation.isPending}
                              >
                                {t.activo ? 'Desactivar' : 'Activar'}
                              </Button>
                              <Button
                                size="small"
                                color="error"
                                onClick={() => setTasaEliminar(t)}
                              >
                                Eliminar
                              </Button>
                            </Stack>
                          </TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                </TableContainer>
              )}
            </Paper>

            <Stack direction="row" justifyContent="flex-start">
              <Button type="submit" variant="contained" disabled={saveMutation.isPending || !empresaId}>
                {saveMutation.isPending ? 'Guardando…' : 'Guardar configuración'}
              </Button>
            </Stack>
          </Stack>
        </Box>
      )}

      <Dialog open={tasaDialogOpen} onClose={() => !tasaGuardarMutation.isPending && setTasaDialogOpen(false)} fullWidth maxWidth="xs">
        <DialogTitle>{tasaEditando ? 'Editar tasa de IVA' : 'Nueva tasa de IVA'}</DialogTitle>
        <DialogContent>
          {tasaError && <Alert severity="error" sx={{ mb: 2, mt: 1 }}>{tasaError}</Alert>}
          <Stack spacing={2} sx={{ mt: 1 }}>
            <TextField
              select
              label="Tipo de tasa"
              size="small"
              fullWidth
              value={tasaTipo}
              onChange={(e) => setTasaTipo(e.target.value as TasaIVAEmpresa['tipo'])}
            >
              {TIPOS_IVA.map((tp) => (
                <MenuItem key={tp} value={tp}>{tp}</MenuItem>
              ))}
            </TextField>
            <TextField
              label="Nombre"
              size="small"
              required
              fullWidth
              placeholder="Ej. IVA General 16%"
              value={tasaNombre}
              onChange={(e) => setTasaNombre(e.target.value)}
            />
            <TextField
              label="Alícuota (decimal, ej: 0.16 = 16%)"
              type="number"
              size="small"
              required
              fullWidth
              inputProps={{ min: 0, max: 1, step: 0.01 }}
              value={tasaValor}
              onChange={(e) => setTasaValor(e.target.value)}
              helperText={`Equivalente: ${D(tasaValor || '0').times(100).toFixed(2)}%`}
            />
            <FormControlLabel
              control={<Switch checked={tasaActivo} onChange={(e) => setTasaActivo(e.target.checked)} />}
              label="Activa"
            />
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setTasaDialogOpen(false)} disabled={tasaGuardarMutation.isPending}>Cancelar</Button>
          <Button
            variant="contained"
            disabled={tasaGuardarMutation.isPending}
            onClick={() => {
              if (!tasaNombre.trim()) {
                setTasaError('El nombre de la tasa es requerido.');
                return;
              }
              setTasaError('');
              tasaGuardarMutation.mutate();
            }}
          >
            {tasaGuardarMutation.isPending ? 'Guardando…' : 'Guardar'}
          </Button>
        </DialogActions>
      </Dialog>

      <Dialog open={Boolean(tasaEliminar)} onClose={() => setTasaEliminar(null)} maxWidth="xs" fullWidth>
        <DialogTitle>Eliminar tasa de IVA</DialogTitle>
        <DialogContent>
          <Typography variant="body2">
            ¿Confirma eliminar la tasa <strong>{tasaEliminar?.nombre}</strong> ({tasaEliminar?.tipo})?
          </Typography>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setTasaEliminar(null)} disabled={tasaEliminarMutation.isPending}>Cancelar</Button>
          <Button
            color="error"
            variant="contained"
            disabled={tasaEliminarMutation.isPending}
            onClick={() => tasaEliminar && tasaEliminarMutation.mutate(tasaEliminar.id)}
          >
            Eliminar
          </Button>
        </DialogActions>
      </Dialog>
    </PageContainer>
  );
};

export default ConfiguracionFiscalPage;
