import React, { useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
  Alert,
  Box,
  Button,
  MenuItem,
  Stack,
  TextField,
  ToggleButton,
  ToggleButtonGroup,
  Typography,
} from '@mui/material';
import ArrowBackIcon from '@mui/icons-material/ArrowBack';
import { PageContainer, PageHeader } from '../../components/ui';
import {
  productoInventarioService,
  stockActualService,
  movimientoService,
} from '../../services/inventarioService';
import { almacenesService } from '../../services/almacenesService';
import { almacenesKeys, inventarioKeys } from '../../lib/queryKeys';
import { getEmpresaId } from '../../utils/empresa';
import { formatoDecimal } from '../../lib/decimal';
import { parseDecimalSeguro } from '../../schemas/decimal.schemas';
import { useOnlineStatus } from '../../hooks/useOnlineStatus';
import {
  enqueueDomainOutbox,
  isTransientOfflineError,
  runWithIdempotencyKey,
  useDomainOutbox,
} from '../../lib/domainOutbox';
import { newIdempotencyKey } from '../../lib/idempotency';

type TipoAjuste = 'ENTRADA' | 'SALIDA';
type AmbitoAjuste = 'FISCAL' | 'GERENCIAL';

interface FormState {
  id_producto: string;
  id_almacen: string;
  tipo_ajuste: TipoAjuste;
  ambito: AmbitoAjuste;
  cantidad: string;
  costo_unitario: string;
  numero_lote: string;
  fecha_fabricacion: string;
  fecha_vencimiento: string;
  observaciones: string;
  fecha_hora: string;
}

function nowISOLocal(): string {
  const d = new Date();
  d.setMinutes(d.getMinutes() - d.getTimezoneOffset());
  return d.toISOString().slice(0, 16);
}

const AjusteInventarioPage: React.FC = () => {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [searchParams] = useSearchParams();

  const [form, setForm] = useState<FormState>({
    id_producto: searchParams.get('producto') ?? '',
    id_almacen: searchParams.get('almacen') ?? '',
    tipo_ajuste: 'ENTRADA',
    ambito: 'FISCAL',
    cantidad: '',
    costo_unitario: '',
    numero_lote: '',
    fecha_fabricacion: '',
    fecha_vencimiento: '',
    observaciones: '',
    fecha_hora: nowISOLocal(),
  });
  const [successMsg, setSuccessMsg] = useState('');
  const [errorMsg, setErrorMsg] = useState('');

  const empresaActiva = getEmpresaId() || '';
  const online = useOnlineStatus();
  const { pending: inventarioPending, conflicts: inventarioConflicts } = useDomainOutbox({
    domain: 'inventario',
    empresaId: empresaActiva,
  });

  const { data: productos = [] } = useQuery({
    queryKey: inventarioKeys.productosInventario(),
    queryFn: () => productoInventarioService.getAll(),
  });

  const { data: stockList = [] } = useQuery({
    queryKey: inventarioKeys.stockActualAll(),
    queryFn: () => stockActualService.getAll(),
  });

  const { data: almacenesCatalogo = [] } = useQuery({
    queryKey: almacenesKeys.all(),
    queryFn: () => almacenesService.getAll(),
  });

  const almacenesMap = new Map<string, string>();
  for (const a of almacenesCatalogo) {
    if (a.activo === false) continue;
    if (empresaActiva && a.id_empresa && a.id_empresa !== empresaActiva) continue;
    almacenesMap.set(a.id_almacen, a.nombre_almacen);
  }
  for (const s of stockList) {
    if (!almacenesMap.has(s.id_almacen)) {
      almacenesMap.set(s.id_almacen, s.almacen_nombre ?? s.id_almacen);
    }
  }
  const almacenes = [...almacenesMap.entries()];

  const productoSeleccionado = productos.find((p) => p.id_producto === form.id_producto);
  const almacenSeleccionado = almacenesCatalogo.find((a) => a.id_almacen === form.id_almacen);
  const stockActual = stockList.find(
    (s) => s.id_producto === form.id_producto && s.id_almacen === form.id_almacen,
  );

  const empresaId =
    almacenSeleccionado?.id_empresa ||
    productoSeleccionado?.id_empresa ||
    empresaActiva ||
    stockList[0]?.id_empresa ||
    '';

  const ajusteMutation = useMutation({
    networkMode: 'always',
    mutationFn: async () => {
      const cantidad = parseDecimalSeguro(form.cantidad);
      if (!cantidad || cantidad.lte(0)) throw new Error('La cantidad debe ser mayor a 0.');
      const costoRaw = form.costo_unitario.trim();
      const costoUnitario = costoRaw ? parseDecimalSeguro(costoRaw) : null;
      if (costoRaw && (!costoUnitario || costoUnitario.lt(0))) {
        throw new Error('El costo unitario debe ser un número válido mayor o igual a 0.');
      }
      if (!form.id_producto) throw new Error('Seleccione un producto.');
      if (!form.id_almacen) throw new Error('Seleccione un almacén.');
      const loteLimpio = form.numero_lote.trim();
      if (productoSeleccionado?.maneja_lotes && form.tipo_ajuste === 'ENTRADA' && !loteLimpio) {
        throw new Error('Este producto maneja lotes; indique el número de lote para el ajuste.');
      }
      if (
        form.fecha_fabricacion &&
        form.fecha_vencimiento &&
        form.fecha_vencimiento < form.fecha_fabricacion
      ) {
        throw new Error('La fecha de vencimiento no puede ser anterior a la de fabricación.');
      }

      const payload = {
        id_empresa: empresaId,
        id_producto: form.id_producto,
        id_almacen_destino: form.id_almacen,
        tipo_movimiento: 'AJUSTE' as const,
        cantidad: form.tipo_ajuste === 'SALIDA' ? cantidad.negated().toString() : cantidad.toString(),
        fecha_hora_movimiento: new Date(form.fecha_hora).toISOString(),
        observaciones: form.observaciones || undefined,
        costo_unitario_movimiento: costoUnitario ? costoUnitario.toString() : undefined,
        ambito: form.ambito,
        numero_lote: loteLimpio || undefined,
        fecha_fabricacion: form.fecha_fabricacion || undefined,
        fecha_vencimiento: form.fecha_vencimiento || undefined,
      };
      const idempotencyKey = newIdempotencyKey();
      const label = `Ajuste ${form.tipo_ajuste} ${productoSeleccionado?.nombre_producto || form.id_producto} (${payload.cantidad})`;

      const encolarOffline = async () => {
        await enqueueDomainOutbox({
          idempotencyKey,
          domain: 'inventario',
          action: 'inventario_ajuste',
          empresaId,
          endpoint: '/inventario/movimientos-inventario/',
          payload: payload as unknown as Record<string, unknown>,
          label,
        });
        return { offlineQueued: true as const };
      };

      if (!online) {
        return encolarOffline();
      }
      try {
        await runWithIdempotencyKey('inventario:ajuste', idempotencyKey, () =>
          movimientoService.registrarAjuste(payload),
        );
        return { offlineQueued: false as const };
      } catch (err) {
        if (isTransientOfflineError(err)) {
          return encolarOffline();
        }
        throw err;
      }
    },
    onSuccess: (outcome) => {
      if (outcome.offlineQueued) {
        setSuccessMsg('Sin conexión — ajuste guardado en cola offline para sincronizar al reconectar.');
      } else {
        queryClient.invalidateQueries({ queryKey: inventarioKeys.stockActualAll() });
        queryClient.invalidateQueries({ queryKey: inventarioKeys.kardexAll() });
        setSuccessMsg('Ajuste registrado correctamente.');
      }
      setErrorMsg('');
      setForm((f) => ({
        ...f,
        cantidad: '',
        costo_unitario: '',
        numero_lote: '',
        fecha_fabricacion: '',
        fecha_vencimiento: '',
        observaciones: '',
        fecha_hora: nowISOLocal(),
      }));
    },
    onError: (err: Error) => {
      setErrorMsg(err.message);
      setSuccessMsg('');
    },
  });

  function handleChange(field: keyof FormState, value: string) {
    setForm((f) => ({ ...f, [field]: value }));
    setSuccessMsg('');
    setErrorMsg('');
  }

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    ajusteMutation.mutate();
  }

  return (
    <PageContainer maxWidth={640}>
      <Button startIcon={<ArrowBackIcon />} onClick={() => navigate('/inventario/stock')} sx={{ mb: 1 }}>
        Volver al stock
      </Button>
      <PageHeader
        title="Ajuste Manual de Inventario"
        subtitle="Registra una entrada o salida de ajuste con motivo documentado."
      />

      <Box component="form" onSubmit={handleSubmit}>
        <Stack spacing={2.5}>
          {inventarioPending.length > 0 && (
            <Alert severity="info" data-testid="ajuste-outbox-pending">
              {`${inventarioPending.length} movimiento(s) de inventario en cola offline pendiente(s) de sincronizar.`}
            </Alert>
          )}
          {inventarioConflicts.length > 0 && (
            <Alert severity="warning" data-testid="ajuste-outbox-conflicts">
              {`${inventarioConflicts.length} movimiento(s) offline requieren revisión o tienen conflicto.`}
            </Alert>
          )}
          {successMsg && <Alert severity="success">{successMsg}</Alert>}
          {errorMsg && <Alert severity="error">{errorMsg}</Alert>}

          <TextField select label="Producto" value={form.id_producto} onChange={(e) => handleChange('id_producto', e.target.value)} required fullWidth>
            <MenuItem value="">— Seleccionar producto —</MenuItem>
            {productos.map((p) => (
              <MenuItem key={p.id_producto} value={p.id_producto}>
                {p.nombre_producto} {p.sku ? `(${p.sku})` : ''}
              </MenuItem>
            ))}
          </TextField>

          <TextField select label="Almacén" value={form.id_almacen} onChange={(e) => handleChange('id_almacen', e.target.value)} required fullWidth>
            <MenuItem value="">— Seleccionar almacén —</MenuItem>
            {almacenes.map(([id, nombre]) => (
              <MenuItem key={id} value={id}>{nombre}</MenuItem>
            ))}
          </TextField>

          {stockActual && (
            <Alert severity="info" icon={false}>
              <strong>Stock actual:</strong>{' '}
              {formatoDecimal(stockActual.cantidad_disponible, 0, 4)} unidades disponibles · Mínimo:{' '}
              {formatoDecimal(stockActual.cantidad_minima, 0, 4)}
            </Alert>
          )}

          <Box>
            <Typography variant="body2" fontWeight={600} mb={1}>Tipo de ajuste *</Typography>
            <ToggleButtonGroup
              exclusive
              value={form.tipo_ajuste}
              onChange={(_, val) => val && handleChange('tipo_ajuste', val)}
              fullWidth
              color="primary"
            >
              <ToggleButton value="ENTRADA">📦 Entrada de inventario</ToggleButton>
              <ToggleButton value="SALIDA">📤 Salida de inventario</ToggleButton>
            </ToggleButtonGroup>
          </Box>

          <TextField type="number" label="Cantidad" value={form.cantidad} onChange={(e) => handleChange('cantidad', e.target.value)} required placeholder="Ej: 50" inputProps={{ min: '0.0001', step: 'any' }} fullWidth />

          <TextField type="number" label="Costo unitario (opcional)" value={form.costo_unitario} onChange={(e) => handleChange('costo_unitario', e.target.value)} placeholder="Ej: 12.50" inputProps={{ min: '0', step: 'any' }} fullWidth />

          <TextField select label="Ámbito contable" value={form.ambito} onChange={(e) => handleChange('ambito', e.target.value)} fullWidth>
            <MenuItem value="FISCAL">Fiscal (SENIAT / VEN-NIF)</MenuItem>
            <MenuItem value="GERENCIAL">Gerencial (Interno)</MenuItem>
          </TextField>

          <TextField
            label={productoSeleccionado?.maneja_lotes ? 'Número de lote *' : 'Número de lote (opcional)'}
            value={form.numero_lote}
            onChange={(e) => handleChange('numero_lote', e.target.value)}
            required={Boolean(productoSeleccionado?.maneja_lotes && form.tipo_ajuste === 'ENTRADA')}
            placeholder="Ej: LOT-2026-001"
            fullWidth
          />

          <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
            <TextField
              type="date"
              label="Fecha fabricación (opcional)"
              value={form.fecha_fabricacion}
              onChange={(e) => handleChange('fecha_fabricacion', e.target.value)}
              fullWidth
              InputLabelProps={{ shrink: true }}
            />
            <TextField
              type="date"
              label="Fecha vencimiento (opcional)"
              value={form.fecha_vencimiento}
              onChange={(e) => handleChange('fecha_vencimiento', e.target.value)}
              fullWidth
              InputLabelProps={{ shrink: true }}
            />
          </Stack>

          <TextField type="datetime-local" label="Fecha y hora del movimiento" value={form.fecha_hora} onChange={(e) => handleChange('fecha_hora', e.target.value)} required fullWidth InputLabelProps={{ shrink: true }} />

          <TextField label="Motivo / Observaciones" value={form.observaciones} onChange={(e) => handleChange('observaciones', e.target.value)} placeholder="Describe el motivo del ajuste (conteo físico, merma, daño, etc.)" multiline minRows={3} fullWidth />

          <Stack direction="row" spacing={1}>
            <Button type="submit" variant="contained" disabled={ajusteMutation.isPending} sx={{ flex: 1 }}>
              {ajusteMutation.isPending ? 'Registrando…' : 'Registrar ajuste'}
            </Button>
            <Button type="button" variant="outlined" onClick={() => navigate('/inventario/stock')}>
              Cancelar
            </Button>
          </Stack>
        </Stack>
      </Box>
    </PageContainer>
  );
};

export default AjusteInventarioPage;
