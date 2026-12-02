import { useContext, useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  Alert,
  Box,
  Button,
  Card,
  IconButton,
  MenuItem,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableRow,
  TextField,
  Typography,
} from '@mui/material';
import AddOutlined from '@mui/icons-material/AddOutlined';
import DeleteOutline from '@mui/icons-material/DeleteOutline';
import { facturaFiscalService, notaDebitoFiscalService } from '../../../services/ventas';
import { get } from '../../../services/api';
import { FeedbackContext } from '../../../contexts/feedbackTypes';
import { finanzasKeys, ventasKeys } from '../../../lib/queryKeys';
import { D, toFixedStr } from '../../../lib/decimal';
import { mensajeDeError, toList } from '../../../utils/api';
import type { FacturaFiscal, MotivoNotaDebitoFiscal } from '../../../types/ventas';
import { PageContainer, PageHeader, SectionTitle } from '../../../components/ui';

interface MonedaOption {
  id_moneda: string;
  codigo_iso: string;
  nombre: string;
}

interface LineaDetalleInput {
  descripcion: string;
  cantidad: string;
  precio_unitario: string;
  alicuota_iva: string;
}

const MOTIVOS: Array<{ value: MotivoNotaDebitoFiscal; label: string }> = [
  { value: 'INTERES_MORA', label: 'Interés de Mora' },
  { value: 'DIFERENCIA_CAMBIARIA', label: 'Diferencia Cambiaria' },
  { value: 'AJUSTE_PRECIO', label: 'Ajuste de Precio' },
  { value: 'CARGO_ADICIONAL', label: 'Cargo Adicional' },
  { value: 'ERROR_FACTURACION', label: 'Error de Facturación' },
  { value: 'OTRO', label: 'Otro' },
];

const hoy = () => new Date().toISOString().slice(0, 10);

export default function NotaDebitoFiscalFormPage() {
  const { id } = useParams<{ id: string }>();
  const isEditing = Boolean(id);
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const feedback = useContext(FeedbackContext);

  const [idFacturaOrigen, setIdFacturaOrigen] = useState('');
  const [idCliente, setIdCliente] = useState('');
  const [idMoneda, setIdMoneda] = useState('');
  const [numeroNotaDebito, setNumeroNotaDebito] = useState('');
  const [numeroControl, setNumeroControl] = useState('');
  const [fechaEmision, setFechaEmision] = useState(hoy());
  const [fechaVencimiento, setFechaVencimiento] = useState('');
  const [motivo, setMotivo] = useState<MotivoNotaDebitoFiscal>('AJUSTE_PRECIO');
  const [tasaCambio, setTasaCambio] = useState('1.000000');
  const [baseImponible, setBaseImponible] = useState('0.00');
  const [montoIva, setMontoIva] = useState('0.00');
  const [observaciones, setObservaciones] = useState('');
  const [lineas, setLineas] = useState<LineaDetalleInput[]>([]);
  const [errorMsg, setErrorMsg] = useState('');
  const [hidratado, setHidratado] = useState(false);

  const { data: facturasResp } = useQuery({
    queryKey: ['ventas', 'facturas-fiscales', 'selector-nd'],
    queryFn: () => facturaFiscalService.getAllPaginated(1, 100),
  });
  const facturas = facturasResp?.results ?? [];

  const { data: monedasRaw } = useQuery({
    queryKey: finanzasKeys.monedas.listFull(),
    queryFn: () => get<MonedaOption[] | { results: MonedaOption[] }>('/finanzas/monedas/?limit=1000'),
  });
  const monedas = toList<MonedaOption>(monedasRaw);

  const { data: notaExistente } = useQuery({
    queryKey: ventasKeys.notasDebitoFiscal.detail(id ?? ''),
    queryFn: () => notaDebitoFiscalService.getById(id!),
    enabled: isEditing,
  });

  useEffect(() => {
    if (!isEditing || !notaExistente || hidratado) return;
    setIdFacturaOrigen(notaExistente.id_factura_origen || '');
    setIdCliente(notaExistente.id_cliente || '');
    setIdMoneda(notaExistente.id_moneda || '');
    setNumeroNotaDebito(notaExistente.numero_nota_debito || '');
    setNumeroControl(notaExistente.numero_control || '');
    setFechaEmision(notaExistente.fecha_emision || hoy());
    setFechaVencimiento(notaExistente.fecha_vencimiento || '');
    setMotivo(notaExistente.motivo || 'AJUSTE_PRECIO');
    setTasaCambio(notaExistente.tasa_cambio || '1.000000');
    setBaseImponible(notaExistente.base_imponible || '0.00');
    setMontoIva(notaExistente.monto_iva || '0.00');
    setObservaciones(notaExistente.observaciones || '');
    setHidratado(true);
  }, [isEditing, notaExistente, hidratado]);

  const base4 = toFixedStr(D(baseImponible), 4);
  const iva4 = toFixedStr(D(montoIva), 4);
  const montoTotal = toFixedStr(D(base4).plus(D(iva4)), 4);

  const facturaSeleccionada = facturas.find((f: FacturaFiscal) => f.id_factura === idFacturaOrigen);

  function handleSelectFactura(facturaId: string) {
    setIdFacturaOrigen(facturaId);
    const fac = facturas.find((f) => f.id_factura === facturaId);
    if (fac) {
      if (fac.id_cliente?.id_cliente) setIdCliente(fac.id_cliente.id_cliente);
      if (fac.id_moneda) setIdMoneda(fac.id_moneda);
      if (fac.tasa_cambio) setTasaCambio(fac.tasa_cambio);
    }
  }

  function calcularIva16() {
    const iva = D(baseImponible).times(D('0.16'));
    setMontoIva(toFixedStr(iva, 4));
  }

  function recalcularDesdeLineas(items: LineaDetalleInput[]) {
    let base = D(0);
    let iva = D(0);
    for (const l of items) {
      const sub = D(l.cantidad).times(D(l.precio_unitario));
      const imp = sub.times(D(l.alicuota_iva)).div(D(100));
      base = base.plus(sub);
      iva = iva.plus(imp);
    }
    setBaseImponible(toFixedStr(base, 4));
    setMontoIva(toFixedStr(iva, 4));
  }

  const guardarMutation = useMutation({
    mutationFn: async () => {
      if (!idFacturaOrigen || !idCliente || !idMoneda) {
        throw new Error('Seleccione una factura fiscal de origen y una moneda válida.');
      }
      if (D(base4).lt(D(0)) || D(iva4).lt(D(0))) {
        throw new Error('La base imponible y el IVA no pueden ser negativos.');
      }
      if (D(montoTotal).lte(D(0))) {
        throw new Error('El monto total debe ser mayor que cero.');
      }
      if (!isEditing && lineas.length > 0) {
        for (let i = 0; i < lineas.length; i++) {
          const l = lineas.at(i);
          if (!l || !l.descripcion.trim()) {
            throw new Error(`La línea ${i + 1} requiere una descripción.`);
          }
          if (D(l.cantidad).lte(D(0))) {
            throw new Error(`La cantidad de la línea ${i + 1} debe ser mayor que cero.`);
          }
          if (D(l.precio_unitario).lt(D(0)) || D(l.alicuota_iva).lt(D(0))) {
            throw new Error(`El precio y la alícuota de la línea ${i + 1} no pueden ser negativos.`);
          }
        }
      }
      const payload = {
        id_factura_origen: idFacturaOrigen,
        id_cliente: idCliente,
        id_moneda: idMoneda,
        numero_nota_debito: numeroNotaDebito.trim(),
        numero_control: numeroControl.trim(),
        fecha_emision: fechaEmision,
        fecha_vencimiento: fechaVencimiento || null,
        motivo,
        tasa_cambio: tasaCambio || '1.000000',
        base_imponible: base4,
        monto_iva: iva4,
        monto_total: montoTotal,
        observaciones,
      };
      const saved = isEditing
        ? await notaDebitoFiscalService.update(id!, payload)
        : await notaDebitoFiscalService.create(payload);

      if (!isEditing && lineas.length > 0) {
        for (const l of lineas) {
          const sub = D(l.cantidad).times(D(l.precio_unitario));
          const imp = sub.times(D(l.alicuota_iva)).div(D(100));
          const tot = sub.plus(imp);
          await notaDebitoFiscalService.createDetalle({
            id_nota_debito_fiscal: saved.id_nota_debito_fiscal,
            descripcion: l.descripcion || 'Ajuste fiscal',
            cantidad: toFixedStr(D(l.cantidad), 4),
            precio_unitario: toFixedStr(D(l.precio_unitario), 4),
            alicuota_iva: toFixedStr(D(l.alicuota_iva), 2),
            subtotal: toFixedStr(sub, 4),
            monto_impuesto: toFixedStr(imp, 4),
            total_linea: toFixedStr(tot, 4),
          });
        }
      }
      return saved;
    },
    onSuccess: (saved) => {
      void queryClient.invalidateQueries({ queryKey: ventasKeys.notasDebitoFiscal.all() });
      feedback?.snackbar.success(isEditing ? 'Nota de débito actualizada.' : 'Nota de débito creada en borrador.');
      navigate(`/ventas/notas-debito-fiscal/${saved.id_nota_debito_fiscal}`);
    },
    onError: (err: unknown) => {
      const msg = mensajeDeError(err, 'No se pudo guardar la nota de débito fiscal.');
      setErrorMsg(msg);
    },
  });

  return (
    <PageContainer maxWidth={920}>
      <PageHeader
        title={isEditing ? 'Editar Nota de Débito Fiscal' : 'Nueva Nota de Débito Fiscal'}
        actions={
          <Button variant="outlined" onClick={() => navigate('/ventas/notas-debito-fiscal')}>
            Volver
          </Button>
        }
      />

      {errorMsg && (
        <Alert severity="error" sx={{ mb: 2 }}>
          {errorMsg}
        </Alert>
      )}

      {facturaSeleccionada && !['EMITIDA', 'PAGADA', 'VENCIDA'].includes(facturaSeleccionada.estado) && (
        <Alert severity="warning" sx={{ mb: 2 }}>
          La factura seleccionada está en estado {facturaSeleccionada.estado}. Para emitir la nota de débito, la
          factura origen debe estar EMITIDA, PAGADA o VENCIDA.
        </Alert>
      )}

      <Card sx={{ p: 3 }}>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            setErrorMsg('');
            guardarMutation.mutate();
          }}
          noValidate
        >
          <SectionTitle>Datos Fiscales de la Nota de Débito</SectionTitle>
          <Box
            sx={{
              display: 'grid',
              gridTemplateColumns: { xs: '1fr', sm: 'repeat(2, 1fr)' },
              gap: 2,
              mb: 3,
            }}
          >
            <TextField
              select
              label="Factura Fiscal Origen"
              required
              value={idFacturaOrigen}
              onChange={(e) => handleSelectFactura(e.target.value)}
            >
              {facturas.map((f) => (
                <MenuItem key={f.id_factura} value={f.id_factura}>
                  {f.numero_factura} — {f.id_cliente?.razon_social || f.id_cliente?.nombre || ''} ({f.estado})
                </MenuItem>
              ))}
            </TextField>

            <TextField
              select
              label="Motivo"
              required
              value={motivo}
              onChange={(e) => setMotivo(e.target.value as MotivoNotaDebitoFiscal)}
            >
              {MOTIVOS.map((m) => (
                <MenuItem key={m.value} value={m.value}>
                  {m.label}
                </MenuItem>
              ))}
            </TextField>

            <TextField
              label="N° Nota de Débito (opcional en borrador)"
              value={numeroNotaDebito}
              onChange={(e) => setNumeroNotaDebito(e.target.value)}
              helperText="Si se deja vacío, SENIAT asigna correlativo automático al emitir."
            />

            <TextField
              label="N° Control"
              value={numeroControl}
              onChange={(e) => setNumeroControl(e.target.value)}
            />

            <TextField
              label="Fecha de Emisión"
              type="date"
              required
              InputLabelProps={{ shrink: true }}
              value={fechaEmision}
              onChange={(e) => setFechaEmision(e.target.value)}
            />

            <TextField
              label="Fecha de Vencimiento"
              type="date"
              InputLabelProps={{ shrink: true }}
              value={fechaVencimiento}
              onChange={(e) => setFechaVencimiento(e.target.value)}
            />

            <TextField
              select
              label="Moneda"
              required
              value={idMoneda}
              onChange={(e) => setIdMoneda(e.target.value)}
            >
              {monedas.map((m) => (
                <MenuItem key={m.id_moneda} value={m.id_moneda}>
                  {m.codigo_iso} — {m.nombre}
                </MenuItem>
              ))}
            </TextField>

            <TextField
              label="Tasa de Cambio"
              inputMode="decimal"
              value={tasaCambio}
              onChange={(e) => setTasaCambio(e.target.value)}
            />
          </Box>

          <SectionTitle
            action={
              <Button size="small" variant="outlined" onClick={calcularIva16}>
                Calcular IVA 16%
              </Button>
            }
          >
            Montos Impositivos
          </SectionTitle>
          <Box
            sx={{
              display: 'grid',
              gridTemplateColumns: { xs: '1fr', sm: 'repeat(3, 1fr)' },
              gap: 2,
              mb: 3,
            }}
          >
            <TextField
              label="Base Imponible"
              inputMode="decimal"
              required
              value={baseImponible}
              onChange={(e) => setBaseImponible(e.target.value)}
            />
            <TextField
              label="Monto IVA"
              inputMode="decimal"
              required
              value={montoIva}
              onChange={(e) => setMontoIva(e.target.value)}
            />
            <TextField label="Monto Total" value={montoTotal} InputProps={{ readOnly: true }} />
          </Box>

          {!isEditing && (
            <Box sx={{ mb: 3 }}>
              <SectionTitle
                action={
                  <Button
                    size="small"
                    variant="outlined"
                    startIcon={<AddOutlined />}
                    onClick={() =>
                      setLineas((prev) => [
                        ...prev,
                        { descripcion: '', cantidad: '1', precio_unitario: '0.00', alicuota_iva: '16.00' },
                      ])
                    }
                  >
                    Agregar Línea
                  </Button>
                }
              >
                Detalles (Opcional)
              </SectionTitle>
              {lineas.length > 0 && (
                <>
                  <Table size="small" sx={{ mb: 1 }}>
                    <TableHead>
                      <TableRow>
                        <TableCell>Descripción</TableCell>
                        <TableCell width={110}>Cantidad</TableCell>
                        <TableCell width={140}>Precio Unit.</TableCell>
                        <TableCell width={110}>IVA %</TableCell>
                        <TableCell width={56} />
                      </TableRow>
                    </TableHead>
                    <TableBody>
                      {lineas.map((l, idx) => (
                        <TableRow key={idx}>
                          <TableCell>
                            <TextField
                              size="small"
                              fullWidth
                              placeholder="Descripción"
                              value={l.descripcion}
                              onChange={(e) => {
                                const val = e.target.value;
                                setLineas((prev) =>
                                  prev.map((row, i) => (i === idx ? { ...row, descripcion: val } : row)),
                                );
                              }}
                            />
                          </TableCell>
                          <TableCell>
                            <TextField
                              size="small"
                              inputMode="decimal"
                              value={l.cantidad}
                              onChange={(e) => {
                                const val = e.target.value;
                                setLineas((prev) =>
                                  prev.map((row, i) => (i === idx ? { ...row, cantidad: val } : row)),
                                );
                              }}
                            />
                          </TableCell>
                          <TableCell>
                            <TextField
                              size="small"
                              inputMode="decimal"
                              value={l.precio_unitario}
                              onChange={(e) => {
                                const val = e.target.value;
                                setLineas((prev) =>
                                  prev.map((row, i) => (i === idx ? { ...row, precio_unitario: val } : row)),
                                );
                              }}
                            />
                          </TableCell>
                          <TableCell>
                            <TextField
                              size="small"
                              inputMode="decimal"
                              value={l.alicuota_iva}
                              onChange={(e) => {
                                const val = e.target.value;
                                setLineas((prev) =>
                                  prev.map((row, i) => (i === idx ? { ...row, alicuota_iva: val } : row)),
                                );
                              }}
                            />
                          </TableCell>
                          <TableCell>
                            <IconButton
                              size="small"
                              color="error"
                              onClick={() => setLineas((prev) => prev.filter((_, i) => i !== idx))}
                            >
                              <DeleteOutline fontSize="small" />
                            </IconButton>
                          </TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                  <Button size="small" onClick={() => recalcularDesdeLineas(lineas)}>
                    Sincronizar Montos desde Líneas
                  </Button>
                </>
              )}
            </Box>
          )}

          <TextField
            label="Observaciones"
            fullWidth
            multiline
            rows={2}
            value={observaciones}
            onChange={(e) => setObservaciones(e.target.value)}
            sx={{ mb: 3 }}
          />

          <Stack direction="row" spacing={1.5} justifyContent="flex-end">
            <Button variant="outlined" onClick={() => navigate('/ventas/notas-debito-fiscal')}>
              Cancelar
            </Button>
            <Button type="submit" variant="contained" disabled={guardarMutation.isPending}>
              {guardarMutation.isPending ? 'Guardando...' : 'Guardar Nota de Débito'}
            </Button>
          </Stack>
          <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mt: 1 }}>
            La nota se guarda como BORRADOR en ámbito FISCAL. Podrás emitirla al SENIAT desde la vista de detalle.
          </Typography>
        </form>
      </Card>
    </PageContainer>
  );
}
