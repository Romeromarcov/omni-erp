import React, { useState, useEffect, useMemo } from 'react';
import {
  Modal, Box, Typography, TextField, Button, Select, MenuItem,
  FormControl, InputLabel, IconButton, List, ListItem, ListItemText,
  Divider, Paper,
} from '@mui/material';
import type { SelectChangeEvent } from '@mui/material';
import DeleteIcon from '@mui/icons-material/Delete';

import type { Pago, NotaCredito, ModalPagoProps } from './types';
import Decimal from 'decimal.js';
import { D, sumDecimals, toFixedStr, type DecimalInput } from '../../lib/decimal';
import { useModalPagoData } from './useModalPagoData';
import CamposDinamicos from './CamposDinamicos';
import SeccionNotasCredito from './SeccionNotasCredito';
import SeccionVuelto from './SeccionVuelto';
import ResumenPago from './ResumenPago';
import { useSnackbar } from '../../contexts/feedbackTypes';

// Re-exportar los tipos públicos que usan otros módulos
export type { Pago, NotaCredito } from './types';

const FORM_VACIO: Pago = {
  id_metodo_pago: '', id_moneda: '', monto: '', referencia: '',
  tasa: '1', tipo_tasa: 'OFICIAL_BCV',
  id_caja_fisica: '', id_caja_virtual: '', id_cuenta_bancaria: '',
  id_datafono: '', banco_destino: '', metodo: '', moneda: '',
};

const ModalPago: React.FC<ModalPagoProps> = ({
  open,
  monto,
  onClose,
  onConfirm,
  empresaId,
  tipoDocumento,
  idDocumento: _idDocumento,
  idCliente,
  idProveedor,
  tipoOperacionInicial,
}) => {
  const snackbar = useSnackbar();
  const [pagos, setPagos] = useState<Pago[]>([]);
  const [form, setForm] = useState<Pago>(FORM_VACIO);
  const [tipoOperacion, setTipoOperacion] = useState<'INGRESO' | 'EGRESO'>(tipoOperacionInicial ?? 'INGRESO');
  const [notasCreditoSeleccionadas, setNotasCreditoSeleccionadas] = useState<NotaCredito[]>([]);
  const [mostrarVueltos, setMostrarVueltos] = useState(false);
  const [vuelto, setVuelto] = useState<Pago | null>(null);

  const { metodos, monedas, cajas, tasaBCV, toleranciaPositiva, permitirNegativas, notasCredito, cuentasBancarias, datafonos, tasaBCVNoDisponible, tasaBCVError } =
    useModalPagoData({ empresaId, idCliente, idProveedor });

  const monedaBase = useMemo(
    () => monedas.find(m => m.es_base) ?? monedas.find(m => m.codigo_iso?.toUpperCase() === 'USD'),
    [monedas]
  );
  const monedaPais = useMemo(
    () => monedas.find(m => m.es_pais) ?? monedas.find(m => m.codigo_iso?.toUpperCase() === 'VES'),
    [monedas]
  );

  useEffect(() => {
    setForm(f => f.tipo_tasa === 'OFICIAL_BCV' ? { ...f, tasa: tasaBCV } : f);
  }, [tasaBCV]);

  useEffect(() => {
    if (!tipoDocumento) return;
    const ingresos = ['PEDIDO', 'NOTA_VENTA', 'FACTURA'];
    const egresos = ['CXP', 'GASTO', 'REEMBOLSO_GASTO', 'NOMINA', 'IMPUESTO'];
    if (ingresos.includes(tipoDocumento)) setTipoOperacion('INGRESO');
    else if (egresos.includes(tipoDocumento)) setTipoOperacion('EGRESO');
  }, [tipoDocumento]);

  useEffect(() => {
    if (!form.id_metodo_pago || !cuentasBancarias.length || !datafonos.length || !cajas.length) return;

    const cuentaCompatible = cuentasBancarias.find(
      c => c.metodos_pago?.includes(form.id_metodo_pago) && c.monedas?.includes(form.id_moneda)
    );
    if (cuentaCompatible) {
      setForm(f => ({ ...f, id_cuenta_bancaria: cuentaCompatible.id_cuenta_bancaria, id_datafono: '', id_caja_virtual: '' }));
      return;
    }

    const datafonoCompatible = datafonos.find(
      d => d.metodos_pago?.includes(form.id_metodo_pago) && d.monedas?.includes(form.id_moneda)
    );
    if (datafonoCompatible) {
      setForm(f => ({ ...f, id_datafono: datafonoCompatible.id_datafono, id_cuenta_bancaria: '', id_caja_virtual: '' }));
      return;
    }

    const metodo = metodos.find(m => m.id_metodo_pago === form.id_metodo_pago);
    if (metodo?.tipo_metodo?.toLowerCase().includes('efectivo')) {
      const cajaCompatible = cajas.find(c => c.moneda_codigo_iso === form.moneda);
      if (cajaCompatible) {
        setForm(f => ({ ...f, id_caja_virtual: cajaCompatible.id_caja, id_cuenta_bancaria: '', id_datafono: '' }));
        return;
      }
    }
    setForm(f => ({ ...f, id_cuenta_bancaria: '', id_datafono: '', id_caja_virtual: '' }));
  }, [form.id_metodo_pago, form.metodo, form.id_moneda, form.moneda, cuentasBancarias, datafonos, cajas, metodos]);

  // BUG-M6 / FE-HIGH-7 / R-CODE-4: toda la aritmética monetaria del cobro
  // permanece en Decimal y se serializa como string decimal exacto (sin `.toNumber()`).
  const conversiones = useMemo(
    () => (montoVal: DecimalInput, tasa: DecimalInput, monedaId: string): { base: string; pais: string } => {
      if (!monedaBase || !monedaPais) return { base: '0', pais: '0' };
      const m = D(montoVal);
      const t = D(tasa);
      if (monedaId === monedaBase.codigo_iso) return { base: m.toString(), pais: m.times(t).toString() };
      if (monedaId === monedaPais.codigo_iso) {
        return { base: t.isZero() ? '0' : m.dividedBy(t).toString(), pais: m.toString() };
      }
      const base = t.isZero() ? D(0) : m.dividedBy(t);
      return { base: base.toString(), pais: base.times(D(tasaBCV)).toString() };
    },
    [monedaBase, monedaPais, tasaBCV]
  );

  const totalPagadoBase = useMemo<Decimal>(
    () => sumDecimals(pagos.map(p => p.monto_base ?? 0)),
    [pagos]
  );
  const totalNotasCreditoBase = useMemo<Decimal>(
    () => sumDecimals(notasCreditoSeleccionadas.map(nota => {
      const tasaNota = nota.id_moneda === monedaBase?.id_moneda ? D(1)
        : nota.id_moneda === monedaPais?.id_moneda ? (D(tasaBCV).isZero() ? D(0) : D(1).dividedBy(D(tasaBCV)))
        : D(tasaBCV);
      return D(nota.monto_disponible).times(tasaNota);
    })),
    [notasCreditoSeleccionadas, monedaBase, monedaPais, tasaBCV]
  );

  const totalPagadoConNotasBase = totalPagadoBase.plus(totalNotasCreditoBase);
  const saldoRestanteConNotasBase = D(monto).minus(totalPagadoConNotasBase);

  const calcularVueltoDisponible = (): Decimal => {
    const v = totalPagadoConNotasBase.minus(D(monto));
    return v.isNegative() ? D(0) : v;
  };
  const esDiferenciaAceptable = (diferencia: DecimalInput) => {
    const d = D(diferencia);
    return d.gt(0) ? d.lte(D(toleranciaPositiva)) : permitirNegativas;
  };

  const handleFormChange = (
    e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement> | SelectChangeEvent<string>
  ) => {
    const { name, value } = e.target;
    if (name === 'tasa') { setForm(f => ({ ...f, tasa: value, tipo_tasa: 'MANUAL' })); return; }
    if (name === 'id_moneda') {
      const monedaSel = monedas.find(m => m.id_moneda === value);
      setForm(f => ({ ...f, id_moneda: value, moneda: monedaSel?.codigo_iso ?? value }));
      return;
    }
    if (name === 'id_metodo_pago') {
      const metodoSel = metodos.find(m => m.id_metodo_pago === value);
      setForm(f => ({ ...f, id_metodo_pago: value, metodo: metodoSel?.nombre_metodo ?? value }));
      return;
    }
    setForm(f => ({ ...f, [name]: value }));
  };

  const handleAddPago = () => {
    if (!form.id_metodo_pago || !form.id_moneda || !form.monto || D(form.monto).lte(0)) {
      snackbar.warning('Por favor, complete todos los campos obligatorios del pago.');
      return;
    }
    const metodo = metodos.find(m => m.id_metodo_pago === form.id_metodo_pago);
    if (!metodo) { snackbar.warning('Método de pago no válido.'); return; }
    const tipo = metodo.tipo_metodo?.toLowerCase() ?? '';
    if ((tipo.includes('efectivo') || tipo.includes('cash')) && !form.id_caja_virtual) {
      snackbar.warning('Para pagos en efectivo, debe seleccionar una caja virtual.'); return;
    }
    if ((tipo.includes('transferencia') || tipo.includes('cheque') || tipo.includes('banco')) && !form.id_cuenta_bancaria) {
      snackbar.warning('Para este método de pago, debe seleccionar una cuenta bancaria.'); return;
    }
    if ((tipo.includes('tarjeta') || tipo.includes('debito') || tipo.includes('credito')) && !form.id_datafono) {
      snackbar.warning('Para pagos con tarjeta, debe seleccionar un datáfono.'); return;
    }
    if (!form.id_caja_virtual && !form.id_cuenta_bancaria && !form.id_datafono) {
      snackbar.warning('Debe seleccionar al menos una entidad financiera para el pago.'); return;
    }
    const conv = conversiones(form.monto, form.tasa, form.moneda ?? '');
    setPagos(prev => [...prev, { ...form, monto_base: conv.base, monto_pais: conv.pais }]);
    setForm({ ...FORM_VACIO, tasa: tasaBCV });
  };

  const handleRemovePago = (idx: number) => setPagos(prev => prev.filter((_, i) => i !== idx));

  const handleConfigurarVuelto = () => {
    const vueltoDisp = calcularVueltoDisponible();
    if (vueltoDisp.lte(0)) return;
    setMostrarVueltos(true);
    const monedaVuelto = monedaPais?.codigo_iso ?? monedaBase?.codigo_iso ?? 'VES';
    const tasaVuelto = monedaVuelto === monedaBase?.codigo_iso ? '1' : tasaBCV;
    const metodoEfectivo =
      metodos.find((m) => m.tipo_metodo?.toLowerCase().includes('efectivo'))?.id_metodo_pago ??
      form.id_metodo_pago ??
      metodos[0]?.id_metodo_pago ??
      '';
    const cajaVuelto =
      cajas.find((c) => c.moneda_codigo_iso === monedaVuelto)?.id_caja ?? form.id_caja_virtual;
    const montoVuelto =
      monedaVuelto === monedaBase?.codigo_iso
        ? vueltoDisp.toFixed(2)
        : vueltoDisp.times(D(tasaVuelto)).toFixed(2);
    setVuelto({
      id_metodo_pago: metodoEfectivo,
      id_moneda: monedaVuelto,
      monto: montoVuelto,
      tasa: tasaVuelto,
      referencia: 'Vuelto automático',
      observaciones: 'Vuelto generado automáticamente por pago excedente',
      id_caja_virtual: cajaVuelto,
    });
  };

  if (!open) return null;

  const vueltoDisponible = calcularVueltoDisponible();

  return (
    <Modal open={open} onClose={onClose}>
      <Paper sx={{
        position: 'absolute', top: '50%', left: '50%',
        transform: 'translate(-50%, -50%)',
        width: { xs: '95vw', md: '80%' },
        maxWidth: 900,
        borderRadius: 'var(--omni-radius-card-xl, 20px)',
        boxShadow: 'var(--omni-shadow-card-soft, 0 8px 40px rgba(0,0,0,0.14))',
        p: { xs: 2.5, md: 4 },
        maxHeight: '90vh', overflowY: 'auto',
      }}>
        {/* Header */}
        <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 0.5 }}>
          <Typography
            component="h2"
            sx={{ fontWeight: 700, fontSize: { xs: 16, md: 18 }, letterSpacing: '-0.3px' }}
          >
            Registrar Pago
          </Typography>
        </Box>
        <Divider sx={{ mb: 2.5 }} />

        {/* Tipo de operación */}
        <Box sx={{ mb: 3 }}>
          <FormControl fullWidth size="small">
            <InputLabel>Tipo de Operación</InputLabel>
            <Select
              value={tipoOperacion}
              onChange={e => setTipoOperacion(e.target.value as 'INGRESO' | 'EGRESO')}
              label="Tipo de Operación"
            >
              <MenuItem value="INGRESO">INGRESO</MenuItem>
              <MenuItem value="EGRESO">EGRESO</MenuItem>
            </Select>
          </FormControl>
          {tipoDocumento && (
            <Typography variant="caption" color="textSecondary" sx={{ mt: 0.5, display: 'block' }}>
              Detectado automáticamente del documento: {tipoDocumento}
            </Typography>
          )}
        </Box>

        <ResumenPago
          monto={monto}
          totalPagadoConNotasBase={totalPagadoConNotasBase}
          saldoRestante={saldoRestanteConNotasBase}
          toleranciaPositiva={toleranciaPositiva}
          notasCreditoCount={notasCreditoSeleccionadas.length}
          monedaBase={monedaBase}
          monedaPais={monedaPais}
          tasaBCV={tasaBCV}
          esDiferenciaAceptable={esDiferenciaAceptable}
        />

        {/* Notas de crédito */}
        <SeccionNotasCredito
          notasCredito={notasCredito}
          notasCreditoSeleccionadas={notasCreditoSeleccionadas}
          monedas={monedas}
          monedaBase={monedaBase}
          monedaPais={monedaPais}
          tasaBCV={tasaBCV}
          onToggle={nota =>
            setNotasCreditoSeleccionadas(prev =>
              prev.some(nc => nc.id_nota_credito === nota.id_nota_credito)
                ? prev.filter(nc => nc.id_nota_credito !== nota.id_nota_credito)
                : [...prev, nota]
            )
          }
        />

        {/* Formulario de nuevo pago */}
        <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 1.5, alignItems: 'flex-start' }}>
          <Box sx={{ width: { xs: '100%', md: '20%' } }}>
            <FormControl fullWidth size="small">
              <InputLabel>Método</InputLabel>
              <Select name="id_metodo_pago" value={form.id_metodo_pago} onChange={handleFormChange} label="Método">
                {metodos.map(m => <MenuItem key={m.id_metodo_pago} value={m.id_metodo_pago}>{m.nombre_metodo}</MenuItem>)}
              </Select>
            </FormControl>
          </Box>
          <Box sx={{ width: { xs: '100%', md: '15%' } }}>
            <FormControl fullWidth size="small">
              <InputLabel>Moneda</InputLabel>
              <Select name="id_moneda" value={form.id_moneda} onChange={handleFormChange} label="Moneda">
                {monedas.map(m => <MenuItem key={m.id_moneda} value={m.id_moneda}>{m.codigo_iso}</MenuItem>)}
              </Select>
            </FormControl>
          </Box>
          <Box sx={{ width: { xs: '100%', md: '15%' } }}>
            <TextField fullWidth size="small" label={`Tasa → ${monedaBase?.codigo_iso ?? 'BASE'}`} name="tasa" type="number" value={form.tasa} onChange={handleFormChange} />
          </Box>
          <Box sx={{ width: { xs: '100%', md: '15%' } }}>
            <TextField fullWidth size="small" label="Monto" name="monto" type="number" value={form.monto} onChange={handleFormChange} />
          </Box>
          <Box sx={{ width: { xs: '100%', md: '15%' } }}>
            <TextField fullWidth size="small" label="Referencia" name="referencia" value={form.referencia ?? ''} onChange={handleFormChange} />
          </Box>

          {form.id_metodo_pago && form.id_moneda && (
            <CamposDinamicos
              metodoId={form.id_metodo_pago}
              form={form}
              metodos={metodos}
              monedas={monedas}
              cuentasBancarias={cuentasBancarias}
              datafonos={datafonos}
              cajas={cajas}
              onFormChange={handleFormChange}
            />
          )}

          <Box sx={{ width: { xs: '100%', md: '15%' }, alignSelf: 'flex-end' }}>
            <Button
              fullWidth
              variant="contained"
              onClick={handleAddPago}
              disabled={!form.id_metodo_pago || !form.id_moneda || !form.monto || D(form.monto).lte(0)}
            >
              Agregar
            </Button>
          </Box>
        </Box>

        {/* Vuelto */}
        <SeccionVuelto
          vueltoDisponible={vueltoDisponible}
          mostrarVueltos={mostrarVueltos}
          vuelto={vuelto}
          monedas={monedas}
          monedaBase={monedaBase}
          onConfigurar={handleConfigurarVuelto}
          onMonedaChange={(codigoIso) =>
            setVuelto((prev) => {
              if (!prev) return null;
              const tasaNueva = codigoIso === monedaBase?.codigo_iso ? '1' : tasaBCV;
              const cajaCompat = cajas.find((c) => c.moneda_codigo_iso === codigoIso)?.id_caja ?? prev.id_caja_virtual;
              const montoNuevo =
                codigoIso === monedaBase?.codigo_iso
                  ? vueltoDisponible.toFixed(2)
                  : vueltoDisponible.times(D(tasaNueva)).toFixed(2);
              return { ...prev, id_moneda: codigoIso, tasa: tasaNueva, monto: montoNuevo, id_caja_virtual: cajaCompat };
            })
          }
          onMontoChange={val => setVuelto(prev => prev ? { ...prev, monto: val } : null)}
          onTasaChange={val => setVuelto(prev => prev ? { ...prev, tasa: val } : null)}
          onConfirmarVuelto={() => { /* lógica adicional de vuelto si aplica */ }}
          onCancelar={() => setMostrarVueltos(false)}
        />

        {/* Lista de pagos */}
        <List sx={{ mt: 2 }}>
          {pagos.map((p, idx) => (
            <ListItem
              key={idx}
              divider
              secondaryAction={
                <IconButton edge="end" aria-label="delete" onClick={() => handleRemovePago(idx)}>
                  <DeleteIcon fontSize="small" />
                </IconButton>
              }
            >
              <ListItemText
                primary={`${metodos.find(m => m.id_metodo_pago === p.id_metodo_pago)?.nombre_metodo} – ${p.referencia}`}
                secondary={`Monto: ${monedas.find(m => m.codigo_iso === p.moneda)?.codigo_iso} ${toFixedStr(p.monto)} | Base: ${monedaBase?.codigo_iso} ${toFixedStr(p.monto_base ?? 0)} | País: ${monedaPais?.codigo_iso} ${toFixedStr(p.monto_pais ?? 0)}`}
                slotProps={{ primary: { sx: { fontWeight: 600, fontSize: 14 } }, secondary: { sx: { fontVariantNumeric: 'tabular-nums', fontSize: 12 } } }}
              />
            </ListItem>
          ))}
        </List>

        <Divider sx={{ my: 2 }} />

        {/* Acciones */}
        {tasaBCVError && (
          <Typography color="error" variant="body2" sx={{ mt: 2 }}>
            No se pudo cargar la tasa BCV. No es posible confirmar pagos hasta que la tasa esté disponible.
          </Typography>
        )}
        <Box sx={{ display: 'flex', justifyContent: 'flex-end', gap: 1, mt: 2, flexWrap: 'wrap' }}>
          <Button onClick={onClose} variant="outlined">Cancelar</Button>
          <Button
            variant="contained"
            onClick={() => {
              if (!esDiferenciaAceptable(saldoRestanteConNotasBase)) {
                snackbar.warning(`El total de pagos tiene una diferencia que excede la tolerancia configurada (${toFixedStr(toleranciaPositiva)}). No se pueden confirmar los pagos.`);
                return;
              }
              const vueltoResuelto = vuelto
                ? {
                    ...vuelto,
                    id_moneda: monedas.find((m) => m.codigo_iso === vuelto.id_moneda)?.id_moneda ?? vuelto.id_moneda,
                  }
                : null;
              onConfirm(pagos, vueltoResuelto ? [vueltoResuelto] : undefined, notasCreditoSeleccionadas);
            }}
            disabled={tasaBCVNoDisponible || (pagos.length === 0 && notasCreditoSeleccionadas.length === 0)}
          >
            Confirmar pagos
          </Button>
        </Box>
      </Paper>
    </Modal>
  );
};

export default ModalPago;
