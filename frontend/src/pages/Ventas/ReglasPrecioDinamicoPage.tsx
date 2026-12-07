import { useContext, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  Alert,
  Box,
  Button,
  Card,
  Checkbox,
  Chip,
  Dialog,
  DialogActions,
  DialogContent,
  DialogContentText,
  DialogTitle,
  FormControl,
  FormControlLabel,
  InputLabel,
  MenuItem,
  Select,
  Stack,
  Tab,
  Tabs,
  TextField,
  Typography,
} from '@mui/material';
import AddIcon from '@mui/icons-material/Add';
import CalculateOutlined from '@mui/icons-material/CalculateOutlined';
import AttachMoneyOutlined from '@mui/icons-material/AttachMoneyOutlined';
import CurrencyExchangeOutlined from '@mui/icons-material/CurrencyExchangeOutlined';
import PercentOutlined from '@mui/icons-material/PercentOutlined';
import { useAuth } from '../../contexts/AuthContext';
import { FeedbackContext } from '../../contexts/feedbackTypes';
import { getEmpresaId } from '../../utils/empresa';
import { mensajeDeError, toList } from '../../utils/api';
import { D, formatoDecimal } from '../../lib/decimal';
import { productosKeys, ventasKeys } from '../../lib/queryKeys';
import { fetchProductos, type Producto } from '../../services/productosService';
import {
  reglasPrecioService,
  type CotizarPrecioDinamicoResponse,
  type ModoCalculoPrecio,
  type ReglaPrecioDinamico,
  type ReglaPrecioDinamicoPayload,
  type TipoFactorPrecio,
} from '../../services/reglasPrecioService';
import Pagination from '../../components/Pagination';
import {
  DataTable,
  KpiCard,
  PageContainer,
  PageHeader,
  SectionTitle,
  StatusChip,
  type Column,
} from '../../components/ui';

const TIPOS_FACTOR: Array<{ value: TipoFactorPrecio; label: string }> = [
  { value: 'MONEDA_PAGO', label: 'Moneda / Medio de Pago' },
  { value: 'BRECHA_CAMBIARIA', label: 'Brecha Cambiaria' },
  { value: 'ZONA', label: 'Zona / Ruta' },
  { value: 'SEGMENTO', label: 'Segmento / Canal' },
  { value: 'VOLUMEN', label: 'Volumen / Cantidad' },
];

const MODOS_CALCULO: Array<{ value: ModoCalculoPrecio; label: string }> = [
  { value: 'PORCENTAJE', label: 'Ajuste Porcentual (+/- %)' },
  { value: 'MULTIPLICADOR', label: 'Multiplicador Directo' },
  { value: 'BRECHA_TASA', label: 'Brecha Automática (Tasa Ref. vs BCV)' },
];

export default function ReglasPrecioDinamicoPage() {
  const { user } = useAuth();
  const feedback = useContext(FeedbackContext);
  const queryClient = useQueryClient();
  const empresaId = getEmpresaId() || user?.empresas?.[0]?.id_empresa || '';

  const [tab, setTab] = useState<'REGLAS' | 'SIMULADOR'>('REGLAS');
  const [page, setPage] = useState(1);
  const [tipoFactorFiltro, setTipoFactorFiltro] = useState('');
  const [modoFiltro, setModoFiltro] = useState('');
  const [searchFiltro, setSearchFiltro] = useState('');
  const [bannerErr, setBannerErr] = useState('');

  // Form Dialog Regla
  const [dialogOpen, setDialogOpen] = useState(false);
  const [editando, setEditando] = useState<ReglaPrecioDinamico | null>(null);
  const [nombre, setNombre] = useState('');
  const [codigo, setCodigo] = useState('');
  const [tipoFactor, setTipoFactor] = useState<TipoFactorPrecio>('BRECHA_CAMBIARIA');
  const [claveCondicion, setClaveCondicion] = useState('');
  const [modoCalculo, setModoCalculo] = useState<ModoCalculoPrecio>('BRECHA_TASA');
  const [valorFactor, setValorFactor] = useState('1.000000');
  const [codigoTasaRef, setCodigoTasaRef] = useState('PARALELA');
  const [cantidadMinima, setCantidadMinima] = useState('0');
  const [prioridad, setPrioridad] = useState('10');
  const [acumulable, setAcumulable] = useState(true);
  const [vigenteDesde, setVigenteDesde] = useState('');
  const [vigenteHasta, setVigenteHasta] = useState('');
  const [activo, setActivo] = useState(true);
  const [dialogErr, setDialogErr] = useState('');

  // Confirm Delete
  const [confirmEliminar, setConfirmEliminar] = useState<ReglaPrecioDinamico | null>(null);

  // Simulador Brecha Cambiaria
  const [simProductoId, setSimProductoId] = useState('');
  const [simCantidad, setSimCantidad] = useState('1');
  const [simMonedaPago, setSimMonedaPago] = useState('VES');
  const [simTipoTasaRef, setSimTipoTasaRef] = useState('PARALELA');
  const [simZona, setSimZona] = useState('');
  const [simSegmento, setSimSegmento] = useState('');
  const [simFecha, setSimFecha] = useState(() => new Date().toISOString().slice(0, 10));
  const [simResult, setSimResult] = useState<CotizarPrecioDinamicoResponse | null>(null);
  const [simErr, setSimErr] = useState('');

  const { data: reglasPage, isLoading } = useQuery({
    queryKey: ventasKeys.reglasPrecio.list(empresaId, {
      tipo_factor: tipoFactorFiltro || undefined,
      modo_calculo: modoFiltro || undefined,
      search: searchFiltro || undefined,
      page,
    }),
    queryFn: () =>
      reglasPrecioService.listPaginated({
        tipo_factor: tipoFactorFiltro || undefined,
        modo_calculo: modoFiltro || undefined,
        search: searchFiltro.trim() || undefined,
        page,
        page_size: 20,
      }),
  });
  const reglas = reglasPage?.results ?? [];
  const count = reglasPage?.count ?? 0;

  const { data: productosRaw } = useQuery({
    queryKey: productosKeys.porEmpresa(empresaId),
    queryFn: () => fetchProductos(empresaId),
    enabled: Boolean(empresaId) && tab === 'SIMULADOR',
  });
  const productos = toList<Producto>(productosRaw);

  function abrirCrear() {
    setEditando(null);
    setNombre('');
    setCodigo('');
    setTipoFactor('BRECHA_CAMBIARIA');
    setClaveCondicion('VES');
    setModoCalculo('BRECHA_TASA');
    setValorFactor('1.000000');
    setCodigoTasaRef('PARALELA');
    setCantidadMinima('0');
    setPrioridad('10');
    setAcumulable(true);
    setVigenteDesde('');
    setVigenteHasta('');
    setActivo(true);
    setDialogErr('');
    setDialogOpen(true);
  }

  function abrirEditar(r: ReglaPrecioDinamico) {
    setEditando(r);
    setNombre(r.nombre);
    setCodigo(r.codigo);
    setTipoFactor(r.tipo_factor);
    setClaveCondicion(r.clave_condicion || '');
    setModoCalculo(r.modo_calculo);
    setValorFactor(r.valor_factor || '0');
    setCodigoTasaRef(r.codigo_tipo_tasa_referencia || '');
    setCantidadMinima(r.cantidad_minima || '0');
    setPrioridad(String(r.prioridad ?? 10));
    setAcumulable(Boolean(r.acumulable));
    setVigenteDesde(r.vigente_desde || '');
    setVigenteHasta(r.vigente_hasta || '');
    setActivo(Boolean(r.activo));
    setDialogErr('');
    setDialogOpen(true);
  }

  const guardarMutation = useMutation({
    mutationFn: () => {
      if (!nombre.trim() || !codigo.trim()) {
        throw new Error('Código y nombre de la regla son obligatorios.');
      }
      if (D(cantidadMinima).lt(D(0))) {
        throw new Error('La cantidad mínima no puede ser negativa.');
      }
      if (modoCalculo === 'MULTIPLICADOR' && D(valorFactor).lte(D(0))) {
        throw new Error('El multiplicador debe ser mayor que cero.');
      }
      if (vigenteDesde && vigenteHasta && vigenteDesde > vigenteHasta) {
        throw new Error('La fecha de vigencia hasta no puede ser anterior a desde.');
      }
      const payload: ReglaPrecioDinamicoPayload = {
        nombre: nombre.trim(),
        codigo: codigo.trim(),
        tipo_factor: tipoFactor,
        clave_condicion: claveCondicion.trim(),
        cantidad_minima: D(cantidadMinima || '0').toFixed(4),
        modo_calculo: modoCalculo,
        valor_factor: D(valorFactor || '0').toFixed(6),
        codigo_tipo_tasa_referencia: codigoTasaRef.trim(),
        prioridad: Math.max(0, parseInt(prioridad, 10) || 10),
        acumulable,
        vigente_desde: vigenteDesde || null,
        vigente_hasta: vigenteHasta || null,
        activo,
      };
      return editando
        ? reglasPrecioService.update(editando.id_regla, payload)
        : reglasPrecioService.create(payload);
    },
    onSuccess: (saved) => {
      setDialogOpen(false);
      setDialogErr('');
      void queryClient.invalidateQueries({ queryKey: ventasKeys.reglasPrecio.all() });
      feedback?.snackbar.success(
        editando ? `Regla ${saved.codigo} actualizada.` : `Regla ${saved.codigo} creada.`,
      );
    },
    onError: (err: unknown) => {
      setDialogErr(mensajeDeError(err, 'No se pudo guardar la regla de precio dinámico.'));
    },
  });

  const eliminarMutation = useMutation({
    mutationFn: (id: string) => reglasPrecioService.delete(id),
    onSuccess: () => {
      const cod = confirmEliminar?.codigo ?? '';
      setConfirmEliminar(null);
      void queryClient.invalidateQueries({ queryKey: ventasKeys.reglasPrecio.all() });
      feedback?.snackbar.success(`Regla ${cod} eliminada.`);
    },
    onError: (err: unknown) => {
      setConfirmEliminar(null);
      setBannerErr(mensajeDeError(err, 'No se pudo eliminar la regla.'));
    },
  });

  const cotizarMutation = useMutation({
    mutationFn: () => {
      if (!simProductoId) {
        throw new Error('Seleccione un producto para simular la cotización.');
      }
      if (D(simCantidad).lte(D(0))) {
        throw new Error('La cantidad debe ser mayor que cero.');
      }
      return reglasPrecioService.cotizar({
        id_producto: simProductoId,
        cantidad: D(simCantidad).toFixed(4),
        moneda_pago: simMonedaPago.trim() || 'USD',
        tipo_tasa_referencia: simTipoTasaRef.trim(),
        zona: simZona.trim(),
        segmento: simSegmento.trim(),
        fecha: simFecha || null,
      });
    },
    onSuccess: (res) => {
      setSimErr('');
      setSimResult(res);
    },
    onError: (err: unknown) => {
      setSimErr(mensajeDeError(err, 'No se pudo simular el precio dinámico.'));
    },
  });

  const columns: Column<ReglaPrecioDinamico>[] = [
    { key: 'codigo', header: 'Código', render: (r) => r.codigo },
    { key: 'nombre', header: 'Nombre', render: (r) => r.nombre },
    { key: 'factor', header: 'Factor', render: (r) => r.tipo_factor_display || r.tipo_factor },
    { key: 'condicion', header: 'Condición', render: (r) => r.clave_condicion || 'Todos' },
    { key: 'modo', header: 'Cálculo', render: (r) => r.modo_calculo_display || r.modo_calculo },
    { key: 'valor', header: 'Valor / Factor', align: 'right', render: (r) => formatoDecimal(r.valor_factor, 2, 4) },
    { key: 'tasa', header: 'Tasa Ref.', render: (r) => r.codigo_tipo_tasa_referencia || '—' },
    { key: 'prio', header: 'Prio.', align: 'right', render: (r) => String(r.prioridad) },
    { key: 'estado', header: 'Estado', render: (r) => <StatusChip value={r.activo} /> },
    {
      key: 'acciones',
      header: 'Acciones',
      align: 'right',
      render: (r) => (
        <Stack direction="row" spacing={1} justifyContent="flex-end">
          <Button size="small" variant="outlined" onClick={() => abrirEditar(r)}>
            Editar
          </Button>
          <Button size="small" variant="outlined" color="error" onClick={() => setConfirmEliminar(r)}>
            Eliminar
          </Button>
        </Stack>
      ),
    },
  ];

  return (
    <PageContainer>
      <PageHeader
        title="Precios Dinámicos y Brecha Cambiaria VE"
        subtitle="Reglas por moneda de pago, brecha cambiaria (Ref vs BCV), zona, segmento y simulador trimonetario."
        actions={
          tab === 'REGLAS' && (
            <Button variant="contained" startIcon={<AddIcon />} onClick={abrirCrear}>
              Nueva Regla de Precio
            </Button>
          )
        }
      />

      {bannerErr && (
        <Alert severity="error" sx={{ mb: 2 }} onClose={() => setBannerErr('')}>
          {bannerErr}
        </Alert>
      )}

      <Tabs value={tab} onChange={(_, v: 'REGLAS' | 'SIMULADOR') => setTab(v)} sx={{ mb: 2 }}>
        <Tab label="Reglas Configuradas" value="REGLAS" />
        <Tab label="Simulador Brecha Cambiaria" value="SIMULADOR" />
      </Tabs>

      {tab === 'REGLAS' ? (
        <>
          <Stack direction="row" spacing={1.5} alignItems="center" flexWrap="wrap" useFlexGap sx={{ mb: 3 }}>
            <FormControl size="small" sx={{ minWidth: 200 }}>
              <InputLabel id="rp-factor-label">Tipo de Factor</InputLabel>
              <Select
                labelId="rp-factor-label"
                label="Tipo de Factor"
                value={tipoFactorFiltro}
                onChange={(e) => {
                  setTipoFactorFiltro(e.target.value);
                  setPage(1);
                }}
              >
                <MenuItem value="">Todos</MenuItem>
                {TIPOS_FACTOR.map((f) => (
                  <MenuItem key={f.value} value={f.value}>
                    {f.label}
                  </MenuItem>
                ))}
              </Select>
            </FormControl>
            <FormControl size="small" sx={{ minWidth: 200 }}>
              <InputLabel id="rp-modo-label">Modo de Cálculo</InputLabel>
              <Select
                labelId="rp-modo-label"
                label="Modo de Cálculo"
                value={modoFiltro}
                onChange={(e) => {
                  setModoFiltro(e.target.value);
                  setPage(1);
                }}
              >
                <MenuItem value="">Todos</MenuItem>
                {MODOS_CALCULO.map((m) => (
                  <MenuItem key={m.value} value={m.value}>
                    {m.label}
                  </MenuItem>
                ))}
              </Select>
            </FormControl>
            <TextField
              size="small"
              label="Buscar código, nombre o condición"
              value={searchFiltro}
              onChange={(e) => {
                setSearchFiltro(e.target.value);
                setPage(1);
              }}
            />
          </Stack>

          <DataTable
            columns={columns}
            rows={reglas}
            getRowKey={(r) => r.id_regla}
            loading={isLoading}
            emptyMessage="No hay reglas de precio dinámico configuradas."
          />
          <Pagination page={page} count={count} pageSize={20} onChange={setPage} />
        </>
      ) : (
        <Stack spacing={3}>
          <Card sx={{ p: 3 }}>
            <SectionTitle>Simular Cotización con Brecha Cambiaria</SectionTitle>
            {simErr && (
              <Alert severity="error" sx={{ mb: 2 }}>
                {simErr}
              </Alert>
            )}
            <Box
              sx={{
                display: 'grid',
                gridTemplateColumns: { xs: '1fr', sm: 'repeat(3, 1fr)' },
                gap: 2,
                mb: 2,
              }}
            >
              <TextField
                select
                required
                label="Producto"
                value={simProductoId}
                onChange={(e) => setSimProductoId(e.target.value)}
              >
                {productos.map((p) => (
                  <MenuItem key={p.id_producto} value={p.id_producto}>
                    {p.sku ? `${p.sku} — ` : ''}
                    {p.nombre_producto}
                  </MenuItem>
                ))}
              </TextField>
              <TextField
                label="Cantidad"
                inputMode="decimal"
                value={simCantidad}
                onChange={(e) => setSimCantidad(e.target.value)}
              />
              <TextField
                select
                label="Moneda / Medio de Pago"
                value={simMonedaPago}
                onChange={(e) => setSimMonedaPago(e.target.value)}
              >
                <MenuItem value="VES">VES (Bolívares)</MenuItem>
                <MenuItem value="USD">USD (Divisa)</MenuItem>
                <MenuItem value="USDT">USDT / Cripto</MenuItem>
                <MenuItem value="EUR">EUR</MenuItem>
              </TextField>
              <TextField
                label="Tasa Referencia (ej. PARALELA, USDT)"
                value={simTipoTasaRef}
                onChange={(e) => setSimTipoTasaRef(e.target.value)}
              />
              <TextField label="Zona / Ruta" value={simZona} onChange={(e) => setSimZona(e.target.value)} />
              <TextField
                label="Segmento / Canal"
                value={simSegmento}
                onChange={(e) => setSimSegmento(e.target.value)}
              />
              <TextField
                type="date"
                label="Fecha de Vigencia"
                InputLabelProps={{ shrink: true }}
                value={simFecha}
                onChange={(e) => setSimFecha(e.target.value)}
              />
            </Box>
            <Button
              variant="contained"
              startIcon={<CalculateOutlined />}
              onClick={() => cotizarMutation.mutate()}
              disabled={cotizarMutation.isPending}
            >
              {cotizarMutation.isPending ? 'Calculando...' : 'Simular Cotización'}
            </Button>
          </Card>

          {simResult && (
            <Stack spacing={2}>
              {simResult.precio_minimo_aplicado && (
                <Alert severity="info">Se aplicó el precio mínimo protegido configurado en el producto.</Alert>
              )}
              <Box
                sx={{
                  display: 'grid',
                  gridTemplateColumns: 'repeat(auto-fit, minmax(210px, 1fr))',
                  gap: 2,
                }}
              >
                <KpiCard
                  label="Precio Base"
                  value={formatoDecimal(simResult.precio_base)}
                  icon={<AttachMoneyOutlined />}
                  tone="tint"
                />
                <KpiCard
                  label="Precio Final Unitario"
                  value={formatoDecimal(simResult.precio_final)}
                  icon={<AttachMoneyOutlined />}
                  tone="brand"
                />
                <KpiCard
                  label={`Total Línea (${simResult.cantidad} u.)`}
                  value={formatoDecimal(simResult.total_linea)}
                  icon={<CalculateOutlined />}
                  tone="success"
                />
                <KpiCard
                  label="Brecha Cambiaria"
                  value={
                    simResult.brecha_cambiaria_pct !== null
                      ? `${formatoDecimal(simResult.brecha_cambiaria_pct)}%`
                      : 'N/A'
                  }
                  caption={`Ajuste total: ${formatoDecimal(simResult.descuento_recargo_pct)}%`}
                  icon={<PercentOutlined />}
                  tone="warning"
                />
              </Box>

              {simResult.equivalencias && (
                <Card sx={{ p: 2.5 }}>
                  <SectionTitle>Equivalencias Trimonetarias (USD / Fiscal VES / Referencia)</SectionTitle>
                  <Stack direction={{ xs: 'column', sm: 'row' }} spacing={3}>
                    <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                      <CurrencyExchangeOutlined color="primary" fontSize="small" />
                      <Typography variant="body2">
                        Base ({simResult.equivalencias.moneda_base_iso}):{' '}
                        <strong>
                          {simResult.equivalencias.monto_base !== null
                            ? formatoDecimal(simResult.equivalencias.monto_base)
                            : 'N/A'}
                        </strong>
                      </Typography>
                    </Box>
                    <Typography variant="body2">
                      Fiscal BCV ({simResult.equivalencias.moneda_pais_iso}):{' '}
                      <strong>
                        {simResult.equivalencias.monto_pais_fiscal !== null
                          ? formatoDecimal(simResult.equivalencias.monto_pais_fiscal)
                          : 'N/A'}
                      </strong>
                    </Typography>
                    <Typography variant="body2">
                      Referencia ({simResult.equivalencias.moneda_referencia_iso}):{' '}
                      <strong>
                        {simResult.equivalencias.monto_referencia !== null
                          ? formatoDecimal(simResult.equivalencias.monto_referencia)
                          : 'N/A'}
                      </strong>
                    </Typography>
                  </Stack>
                </Card>
              )}

              <Card sx={{ p: 2.5 }}>
                <SectionTitle>Reglas Aplicadas ({simResult.reglas_aplicadas.length})</SectionTitle>
                {simResult.reglas_aplicadas.length === 0 ? (
                  <Typography variant="body2" color="text.secondary">
                    No aplicaron reglas dinámicas para los parámetros indicados.
                  </Typography>
                ) : (
                  <Stack direction="row" spacing={1} flexWrap="wrap" useFlexGap>
                    {simResult.reglas_aplicadas.map((ra, idx) => (
                      <Chip
                        key={`${ra.codigo}-${idx}`}
                        label={`${ra.codigo} · ${ra.nombre}`}
                        variant="outlined"
                        color="primary"
                      />
                    ))}
                  </Stack>
                )}
              </Card>
            </Stack>
          )}
        </Stack>
      )}

      {/* Diálogo Crear / Editar Regla */}
      <Dialog open={dialogOpen} onClose={() => setDialogOpen(false)} fullWidth maxWidth="sm">
        <DialogTitle>{editando ? `Editar Regla ${editando.codigo}` : 'Nueva Regla de Precio Dinámico'}</DialogTitle>
        <DialogContent>
          <Stack spacing={2} sx={{ mt: 1 }}>
            {dialogErr && <Alert severity="error">{dialogErr}</Alert>}
            <Stack direction="row" spacing={2}>
              <TextField fullWidth required label="Código" value={codigo} onChange={(e) => setCodigo(e.target.value)} />
              <TextField fullWidth required label="Nombre" value={nombre} onChange={(e) => setNombre(e.target.value)} />
            </Stack>
            <Stack direction="row" spacing={2}>
              <TextField
                select
                fullWidth
                label="Tipo de Factor"
                value={tipoFactor}
                onChange={(e) => setTipoFactor(e.target.value as TipoFactorPrecio)}
              >
                {TIPOS_FACTOR.map((f) => (
                  <MenuItem key={f.value} value={f.value}>
                    {f.label}
                  </MenuItem>
                ))}
              </TextField>
              <TextField
                fullWidth
                label="Clave Condición (ej. VES, CARABOBO)"
                value={claveCondicion}
                onChange={(e) => setClaveCondicion(e.target.value)}
              />
            </Stack>
            <Stack direction="row" spacing={2}>
              <TextField
                select
                fullWidth
                label="Modo de Cálculo"
                value={modoCalculo}
                onChange={(e) => setModoCalculo(e.target.value as ModoCalculoPrecio)}
              >
                {MODOS_CALCULO.map((m) => (
                  <MenuItem key={m.value} value={m.value}>
                    {m.label}
                  </MenuItem>
                ))}
              </TextField>
              <TextField
                fullWidth
                required
                label="Valor Factor"
                inputMode="decimal"
                value={valorFactor}
                onChange={(e) => setValorFactor(e.target.value)}
              />
            </Stack>
            <Stack direction="row" spacing={2}>
              <TextField
                fullWidth
                label="Código Tasa Referencia (ej. PARALELA)"
                value={codigoTasaRef}
                onChange={(e) => setCodigoTasaRef(e.target.value)}
              />
              <TextField
                fullWidth
                label="Cantidad Mínima"
                inputMode="decimal"
                value={cantidadMinima}
                onChange={(e) => setCantidadMinima(e.target.value)}
              />
              <TextField
                fullWidth
                type="number"
                label="Prioridad"
                value={prioridad}
                onChange={(e) => setPrioridad(e.target.value)}
              />
            </Stack>
            <Stack direction="row" spacing={2}>
              <TextField
                fullWidth
                type="date"
                label="Vigente Desde"
                InputLabelProps={{ shrink: true }}
                value={vigenteDesde}
                onChange={(e) => setVigenteDesde(e.target.value)}
              />
              <TextField
                fullWidth
                type="date"
                label="Vigente Hasta"
                InputLabelProps={{ shrink: true }}
                value={vigenteHasta}
                onChange={(e) => setVigenteHasta(e.target.value)}
              />
            </Stack>
            <Stack direction="row" spacing={2}>
              <FormControlLabel
                control={<Checkbox checked={acumulable} onChange={(e) => setAcumulable(e.target.checked)} />}
                label="Acumulable con otras reglas"
              />
              <FormControlLabel
                control={<Checkbox checked={activo} onChange={(e) => setActivo(e.target.checked)} />}
                label="Regla activa"
              />
            </Stack>
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setDialogOpen(false)} disabled={guardarMutation.isPending}>
            Cancelar
          </Button>
          <Button variant="contained" onClick={() => guardarMutation.mutate()} disabled={guardarMutation.isPending}>
            Guardar Regla
          </Button>
        </DialogActions>
      </Dialog>

      {/* Confirmación Eliminación */}
      <Dialog open={Boolean(confirmEliminar)} onClose={() => setConfirmEliminar(null)}>
        <DialogTitle>Eliminar Regla {confirmEliminar?.codigo}</DialogTitle>
        <DialogContent>
          <DialogContentText>
            ¿Seguro que deseas eliminar la regla &quot;{confirmEliminar?.nombre}&quot;?
          </DialogContentText>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setConfirmEliminar(null)} disabled={eliminarMutation.isPending}>
            Cancelar
          </Button>
          <Button
            variant="contained"
            color="error"
            onClick={() => confirmEliminar && eliminarMutation.mutate(confirmEliminar.id_regla)}
            disabled={eliminarMutation.isPending}
          >
            Confirmar Eliminación
          </Button>
        </DialogActions>
      </Dialog>
    </PageContainer>
  );
}
