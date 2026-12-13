import React, { useMemo, useState } from 'react';
import {
  Alert,
  Button,
  Card,
  CardContent,
  Chip,
  Divider,
  FormControl,
  InputLabel,
  MenuItem,
  Select,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableRow,
  TextField,
  Typography,
} from '@mui/material';
import CheckCircleOutline from '@mui/icons-material/CheckCircleOutline';
import PlayArrowOutlined from '@mui/icons-material/PlayArrowOutlined';
import {
  calcularDigitoRifModulo11,
  type SimuladorAcademia,
} from '../../services/academiaService';

interface DocSimulado {
  numero: string;
  cliente: string;
  ambito: 'FISCAL' | 'GERENCIAL';
  estado: 'EMITIDA' | 'VENCIDA' | 'BORRADOR';
  montoUsd: number;
}

const DOCS_SANDBOX: readonly DocSimulado[] = [
  {
    numero: 'FAC-000412',
    cliente: 'Lubricantes Oriente C.A.',
    ambito: 'FISCAL',
    estado: 'VENCIDA',
    montoUsd: 1240,
  },
  {
    numero: 'NV-000198',
    cliente: 'Lubricantes Oriente C.A.',
    ambito: 'GERENCIAL',
    estado: 'VENCIDA',
    montoUsd: 380,
  },
  {
    numero: 'FAC-000419',
    cliente: 'Autopartes El Ávila S.A.',
    ambito: 'FISCAL',
    estado: 'EMITIDA',
    montoUsd: 920,
  },
  {
    numero: 'FAC-000425',
    cliente: 'Distribuidora Maturín Norte',
    ambito: 'FISCAL',
    estado: 'VENCIDA',
    montoUsd: 650,
  },
];

export interface SimuladorSandboxProps {
  simulador: SimuladorAcademia;
  completado: boolean;
  guardando: boolean;
  onCompletar: (puntaje: number, datosEjercicio: Record<string, unknown>) => void;
}

export const SimuladorSandboxPanel: React.FC<SimuladorSandboxProps> = ({
  simulador,
  completado,
  guardando,
  onCompletar,
}) => {
  switch (simulador.tipo_simulador) {
    case 'SIM_POS_IGTF_MIXTO':
      return (
        <SimuladorPosIgtfMixto
          simulador={simulador}
          completado={completado}
          guardando={guardando}
          onCompletar={onCompletar}
        />
      );
    case 'SIM_FISCAL_SENIAT':
      return (
        <SimuladorFiscalSeniat
          simulador={simulador}
          completado={completado}
          guardando={guardando}
          onCompletar={onCompletar}
        />
      );
    case 'SIM_GALPON_FLUJO':
      return (
        <SimuladorGalponFlujo
          simulador={simulador}
          completado={completado}
          guardando={guardando}
          onCompletar={onCompletar}
        />
      );
    case 'SIM_BUSQUEDA_ATAJOS':
    default:
      return (
        <SimuladorBusquedaAtajos
          simulador={simulador}
          completado={completado}
          guardando={guardando}
          onCompletar={onCompletar}
        />
      );
  }
};

const SimuladorBusquedaAtajos: React.FC<SimuladorSandboxProps> = ({
  simulador,
  completado,
  guardando,
  onCompletar,
}) => {
  const [busqueda, setBusqueda] = useState<string>('');
  const [ambitoFiltro, setAmbitoFiltro] = useState<string>('TODOS');
  const [estadoFiltro, setEstadoFiltro] = useState<string>('TODOS');
  const [atajoElegido, setAtajoElegido] = useState<string>('');
  const [feedback, setFeedback] = useState<{ ok: boolean; msg: string } | null>(null);

  const filtrados = useMemo(() => {
    const q = busqueda.trim().toLowerCase();
    return DOCS_SANDBOX.filter((doc) => {
      if (ambitoFiltro !== 'TODOS' && doc.ambito !== ambitoFiltro) return false;
      if (estadoFiltro !== 'TODOS' && doc.estado !== estadoFiltro) return false;
      if (q && !doc.cliente.toLowerCase().includes(q) && !doc.numero.toLowerCase().includes(q)) {
        return false;
      }
      return true;
    });
  }, [busqueda, ambitoFiltro, estadoFiltro]);

  const validarReto = () => {
    const filtroExacto =
      filtrados.length === 1 && filtrados[0]?.numero === 'FAC-000412' && ambitoFiltro === 'FISCAL';
    const atajoOk = atajoElegido === 'IDEMPOTENCY_OUTBOX';
    if (!filtroExacto) {
      setFeedback({
        ok: false,
        msg: 'Filtra únicamente la factura FISCAL y VENCIDA de «Oriente» (debe quedar solo FAC-000412 en la tabla).',
      });
      return;
    }
    if (!atajoOk) {
      setFeedback({
        ok: false,
        msg: 'Selecciona la respuesta correcta sobre recarga F5 Offline-First y cola domainOutbox.',
      });
      return;
    }
    setFeedback({
      ok: true,
      msg: '¡Reto sandbox superado al 100 % sin tocar registros reales del ERP!',
    });
    onCompletar(100, {
      documento_aislado: 'FAC-000412',
      ambito: ambitoFiltro,
      estado: estadoFiltro,
      modo_offline: atajoElegido,
    });
  };

  return (
    <Card variant="outlined" sx={{ mb: 2 }}>
      <CardContent>
        <Stack direction="row" justifyContent="space-between" alignItems="center" sx={{ mb: 1 }}>
          <Typography variant="subtitle1" sx={{ fontWeight: 700 }}>
            {simulador.titulo}
          </Typography>
          <Chip
            size="small"
            color={completado ? 'success' : 'info'}
            icon={completado ? <CheckCircleOutline /> : undefined}
            label={completado ? 'Simulador aprobado' : '100 % en memoria'}
          />
        </Stack>
        <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
          <strong>Reto:</strong> 1) Aísla en la tabla simulada únicamente la factura{' '}
          <code>FISCAL</code> y <code>VENCIDA</code> del cliente <strong>Oriente</strong>. 2) Elige
          cómo protege Omni ERP tus operaciones si presionas <code>F5</code> sin internet.
        </Typography>

        <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1.5} sx={{ mb: 2 }}>
          <TextField
            size="small"
            label="Buscar cliente o número"
            placeholder="Ej: Oriente"
            value={busqueda}
            onChange={(e) => setBusqueda(e.target.value)}
            inputProps={{ 'aria-label': 'Buscar cliente o número sandbox' }}
            fullWidth
          />
          <FormControl size="small" sx={{ minWidth: 160 }}>
            <InputLabel id="sim1-ambito-lbl">Ámbito</InputLabel>
            <Select
              labelId="sim1-ambito-lbl"
              label="Ámbito"
              value={ambitoFiltro}
              onChange={(e) => setAmbitoFiltro(e.target.value)}
            >
              <MenuItem value="TODOS">Todos</MenuItem>
              <MenuItem value="FISCAL">FISCAL</MenuItem>
              <MenuItem value="GERENCIAL">GERENCIAL</MenuItem>
            </Select>
          </FormControl>
          <FormControl size="small" sx={{ minWidth: 160 }}>
            <InputLabel id="sim1-estado-lbl">Estado</InputLabel>
            <Select
              labelId="sim1-estado-lbl"
              label="Estado"
              value={estadoFiltro}
              onChange={(e) => setEstadoFiltro(e.target.value)}
            >
              <MenuItem value="TODOS">Todos</MenuItem>
              <MenuItem value="EMITIDA">EMITIDA</MenuItem>
              <MenuItem value="VENCIDA">VENCIDA</MenuItem>
            </Select>
          </FormControl>
        </Stack>

        <Table size="small" sx={{ mb: 2 }}>
          <TableHead>
            <TableRow>
              <TableCell>Documento</TableCell>
              <TableCell>Cliente</TableCell>
              <TableCell>Ámbito</TableCell>
              <TableCell>Estado</TableCell>
              <TableCell align="right">Monto USD</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {filtrados.map((d) => (
              <TableRow key={d.numero}>
                <TableCell>{d.numero}</TableCell>
                <TableCell>{d.cliente}</TableCell>
                <TableCell>{d.ambito}</TableCell>
                <TableCell>{d.estado}</TableCell>
                <TableCell align="right">${d.montoUsd.toFixed(2)}</TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>

        <FormControl size="small" fullWidth sx={{ mb: 2 }}>
          <InputLabel id="sim1-atajo-lbl">Comportamiento Offline-First ante F5</InputLabel>
          <Select
            labelId="sim1-atajo-lbl"
            label="Comportamiento Offline-First ante F5"
            value={atajoElegido}
            onChange={(e) => setAtajoElegido(e.target.value)}
          >
            <MenuItem value="">Selecciona una opción…</MenuItem>
            <MenuItem value="IDEMPOTENCY_OUTBOX">
              Conserva sesión local 24 h y sincroniza domainOutbox con Idempotency-Key sin duplicar
            </MenuItem>
            <MenuItem value="PIERDE_DATOS">
              Borra la cola local y obliga a transcribir todo de nuevo
            </MenuItem>
          </Select>
        </FormControl>

        {feedback && (
          <Alert severity={feedback.ok ? 'success' : 'warning'} sx={{ mb: 1.5 }}>
            {feedback.msg}
          </Alert>
        )}

        <Button
          variant="contained"
          startIcon={<PlayArrowOutlined />}
          disabled={guardando}
          onClick={validarReto}
        >
          Validar simulador de búsqueda y atajos
        </Button>
      </CardContent>
    </Card>
  );
};

const SimuladorPosIgtfMixto: React.FC<SimuladorSandboxProps> = ({
  simulador,
  completado,
  guardando,
  onCompletar,
}) => {
  const totalFacturaUsd = 100;
  const tasaBcv = 50;
  const [pagoDivisaUsd, setPagoDivisaUsd] = useState<string>('60');
  const [pagoVesBs, setPagoVesBs] = useState<string>('2000');
  const [modoIgtf, setModoIgtf] = useState<string>('METODO_ALTERNO_VES');
  const [igtfUsdInput, setIgtfUsdInput] = useState<string>('1.80');
  const [billeteUsdEntregado, setBilleteUsdEntregado] = useState<string>('70');
  const [vueltoUsdInput, setVueltoUsdInput] = useState<string>('10.00');
  const [feedback, setFeedback] = useState<{ ok: boolean; msg: string } | null>(null);

  const divisaNum = Number.parseFloat(pagoDivisaUsd) || 0;
  const vesNum = Number.parseFloat(pagoVesBs) || 0;
  const igtfEsperadoUsd = Math.round(divisaNum * 0.03 * 100) / 100;
  const equivalenteVesEnUsd = Math.round((vesNum / tasaBcv) * 100) / 100;
  const billeteNum = Number.parseFloat(billeteUsdEntregado) || 0;
  const cargoUsdEnGaveta =
    modoIgtf === 'MISMO_METODO' ? divisaNum + igtfEsperadoUsd : divisaNum;
  const vueltoEsperadoUsd = Math.max(0, Math.round((billeteNum - cargoUsdEnGaveta) * 100) / 100);

  const validarCobro = () => {
    const igtfIngresado = Number.parseFloat(igtfUsdInput);
    const vueltoIngresado = Number.parseFloat(vueltoUsdInput);
    const totalBaseCubierto = Math.round((divisaNum + equivalenteVesEnUsd) * 100) / 100;

    if (Math.abs(totalBaseCubierto - totalFacturaUsd) > 0.02) {
      setFeedback({
        ok: false,
        msg: `La suma del pago en USD ($${divisaNum.toFixed(2)}) + Pago Móvil Bs ($${equivalenteVesEnUsd.toFixed(2)} eq.) debe cubrir exactamente los $100.00 de la factura (actual: $${totalBaseCubierto.toFixed(2)}).`,
      });
      return;
    }
    if (Number.isNaN(igtfIngresado) || Math.abs(igtfIngresado - igtfEsperadoUsd) > 0.02) {
      setFeedback({
        ok: false,
        msg: `El IGTF (3 %) solo aplica sobre los $${divisaNum.toFixed(2)} en divisa: el valor correcto es $${igtfEsperadoUsd.toFixed(2)}.`,
      });
      return;
    }
    if (Number.isNaN(vueltoIngresado) || Math.abs(vueltoIngresado - vueltoEsperadoUsd) > 0.02) {
      setFeedback({
        ok: false,
        msg: `Para un billete entregado de $${billeteNum.toFixed(2)} en modo ${modoIgtf}, el vuelto esperado sobre la porción USD es $${vueltoEsperadoUsd.toFixed(2)}.`,
      });
      return;
    }

    setFeedback({
      ok: true,
      msg: `¡Cuadre POS trimonetario exacto! IGTF $${igtfEsperadoUsd.toFixed(2)} (${(igtfEsperadoUsd * tasaBcv).toFixed(2)} Bs) y vuelto $${vueltoEsperadoUsd.toFixed(2)} verificados.`,
    });
    onCompletar(100, {
      pago_divisa_usd: divisaNum,
      igtf_calculado_usd: igtfIngresado,
      modo_igtf: modoIgtf,
      vuelto_usd: vueltoIngresado,
    });
  };

  return (
    <Card variant="outlined" sx={{ mb: 2 }}>
      <CardContent>
        <Stack direction="row" justifyContent="space-between" alignItems="center" sx={{ mb: 1 }}>
          <Typography variant="subtitle1" sx={{ fontWeight: 700 }}>
            {simulador.titulo}
          </Typography>
          <Chip
            size="small"
            color={completado ? 'success' : 'info'}
            icon={completado ? <CheckCircleOutline /> : undefined}
            label={completado ? 'Simulador aprobado' : 'Caja Sandbox en memoria'}
          />
        </Stack>
        <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
          <strong>Escenario:</strong> Factura mostrador por <strong>$100.00</strong> (IVA incluido) ·
          Tasa BCV <strong>50.00 Bs/USD</strong>. Configura un cobro mixto USD + Bs, elige uno de los
          3 modos de IGTF (3 %) y cuadra el vuelto.
        </Typography>

        <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1.5} sx={{ mb: 2 }}>
          <TextField
            size="small"
            label="Porción pagada en USD"
            value={pagoDivisaUsd}
            onChange={(e) => setPagoDivisaUsd(e.target.value)}
            fullWidth
          />
          <TextField
            size="small"
            label="Porción Pago Móvil (VES Bs)"
            value={pagoVesBs}
            onChange={(e) => setPagoVesBs(e.target.value)}
            helperText={`Equivale a $${equivalenteVesEnUsd.toFixed(2)} USD a tasa 50`}
            fullWidth
          />
          <FormControl size="small" fullWidth>
            <InputLabel id="sim2-modo-igtf-lbl">Modo IGTF 3 %</InputLabel>
            <Select
              labelId="sim2-modo-igtf-lbl"
              label="Modo IGTF 3 %"
              value={modoIgtf}
              onChange={(e) => setModoIgtf(e.target.value)}
            >
              <MenuItem value="MISMO_METODO">MISMO_METODO (3 % en USD)</MenuItem>
              <MenuItem value="METODO_ALTERNO_VES">METODO_ALTERNO_VES (3 % en Bs)</MenuItem>
              <MenuItem value="CARGO_DIFERIDO_VES">CARGO_DIFERIDO_VES (Cargo fijo Bs)</MenuItem>
            </Select>
          </FormControl>
        </Stack>

        <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1.5} sx={{ mb: 2 }}>
          <TextField
            size="small"
            label="IGTF 3 % calculado (USD)"
            value={igtfUsdInput}
            onChange={(e) => setIgtfUsdInput(e.target.value)}
            fullWidth
          />
          <TextField
            size="small"
            label="Billete USD recibido del cliente"
            value={billeteUsdEntregado}
            onChange={(e) => setBilleteUsdEntregado(e.target.value)}
            fullWidth
          />
          <TextField
            size="small"
            label="Vuelto sobre efectivo USD (USD)"
            value={vueltoUsdInput}
            onChange={(e) => setVueltoUsdInput(e.target.value)}
            fullWidth
          />
        </Stack>

        {feedback && (
          <Alert severity={feedback.ok ? 'success' : 'warning'} sx={{ mb: 1.5 }}>
            {feedback.msg}
          </Alert>
        )}

        <Button
          variant="contained"
          startIcon={<PlayArrowOutlined />}
          disabled={guardando}
          onClick={validarCobro}
        >
          Validar cobro mixto e IGTF
        </Button>
      </CardContent>
    </Card>
  );
};

const SimuladorFiscalSeniat: React.FC<SimuladorSandboxProps> = ({
  simulador,
  completado,
  guardando,
  onCompletar,
}) => {
  const [letraRif, setLetraRif] = useState<string>('J');
  const [cuerpoRif, setCuerpoRif] = useState<string>('30543012');
  const [digitoInput, setDigitoInput] = useState<string>('8');
  const [retencionIvaInput, setRetencionIvaInput] = useState<string>('12.00');
  const [netoSinRetInput, setNetoSinRetInput] = useState<string>('104.00');
  const [feedback, setFeedback] = useState<{ ok: boolean; msg: string } | null>(null);

  const digitoCalculado = useMemo(
    () => calcularDigitoRifModulo11(letraRif, cuerpoRif),
    [letraRif, cuerpoRif],
  );

  const validarFiscal = () => {
    if (digitoCalculado === null) {
      setFeedback({
        ok: false,
        msg: 'Ingresa un prefijo oficial (V, E, J, P, G, C) y exactamente 8 dígitos base.',
      });
      return;
    }
    if (digitoInput.trim() !== String(digitoCalculado)) {
      setFeedback({
        ok: false,
        msg: `Dígito Módulo 11 incorrecto para ${letraRif}-${cuerpoRif}: según tabla SENIAT el 9.º dígito verificador es ${digitoCalculado}.`,
      });
      return;
    }
    const retNum = Number.parseFloat(retencionIvaInput);
    const netoNum = Number.parseFloat(netoSinRetInput);
    if (Number.isNaN(retNum) || Math.abs(retNum - 12) > 0.02) {
      setFeedback({
        ok: false,
        msg: 'Para una base de $100 + IVA 16 % ($16), la retención IVA del 75 % es $12.00.',
      });
      return;
    }
    if (Number.isNaN(netoNum) || Math.abs(netoNum - 104) > 0.02) {
      setFeedback({
        ok: false,
        msg: 'El saldo neto a cobrar descontando los $12.00 de retención IVA esperada sobre $116.00 es $104.00.',
      });
      return;
    }

    const rifFormateado = `${letraRif.trim().toUpperCase()}-${cuerpoRif.replace(/\D/g, '')}-${digitoCalculado}`;
    setFeedback({
      ok: true,
      msg: `¡RIF ${rifFormateado} validado por Módulo 11 SENIAT y liquidación tributaria correcta!`,
    });
    onCompletar(100, {
      rif_validado: rifFormateado,
      retencion_iva_usd: retNum,
      saldo_neto_sin_retencion_usd: netoNum,
    });
  };

  return (
    <Card variant="outlined" sx={{ mb: 2 }}>
      <CardContent>
        <Stack direction="row" justifyContent="space-between" alignItems="center" sx={{ mb: 1 }}>
          <Typography variant="subtitle1" sx={{ fontWeight: 700 }}>
            {simulador.titulo}
          </Typography>
          <Chip
            size="small"
            color={completado ? 'success' : 'info'}
            icon={completado ? <CheckCircleOutline /> : undefined}
            label={completado ? 'Simulador aprobado' : 'Laboratorio SENIAT'}
          />
        </Stack>
        <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
          <strong>Parte A:</strong> Verifica un RIF real con el algoritmo oficial Módulo 11 SENIAT (
          <code>V/E/J/P/G/C</code>). <strong>Parte B:</strong> Factura de <strong>$100.00</strong>{' '}
          base + <strong>$16.00</strong> IVA (16 %) a Contribuyente Especial (retención 75 %):
          calcula la retención IVA y el neto a cobrar (<code>CxC S/Ret</code>).
        </Typography>

        <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1.5} sx={{ mb: 2 }}>
          <FormControl size="small" sx={{ minWidth: 110 }}>
            <InputLabel id="sim3-letra-lbl">Prefijo</InputLabel>
            <Select
              labelId="sim3-letra-lbl"
              label="Prefijo"
              value={letraRif}
              onChange={(e) => setLetraRif(e.target.value)}
            >
              <MenuItem value="V">V (1)</MenuItem>
              <MenuItem value="E">E (2)</MenuItem>
              <MenuItem value="J">J (3)</MenuItem>
              <MenuItem value="P">P (4)</MenuItem>
              <MenuItem value="G">G (5)</MenuItem>
              <MenuItem value="C">C (6)</MenuItem>
            </Select>
          </FormControl>
          <TextField
            size="small"
            label="8 dígitos base del RIF"
            value={cuerpoRif}
            onChange={(e) => setCuerpoRif(e.target.value.replace(/\D/g, '').slice(0, 8))}
            fullWidth
          />
          <TextField
            size="small"
            label="9.º Dígito Verificador"
            value={digitoInput}
            onChange={(e) => setDigitoInput(e.target.value.replace(/\D/g, '').slice(0, 1))}
            helperText={
              digitoCalculado !== null ? `Sugerencia Módulo 11: ${digitoCalculado}` : 'Completa 8 dígitos'
            }
            fullWidth
          />
        </Stack>

        <Divider sx={{ my: 1.5 }} />

        <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1.5} sx={{ mb: 2 }}>
          <TextField
            size="small"
            label="Retención IVA 75 % sobre $16.00 (USD)"
            value={retencionIvaInput}
            onChange={(e) => setRetencionIvaInput(e.target.value)}
            fullWidth
          />
          <TextField
            size="small"
            label="Saldo Neto CxC S/Ret sobre $116.00 (USD)"
            value={netoSinRetInput}
            onChange={(e) => setNetoSinRetInput(e.target.value)}
            fullWidth
          />
        </Stack>

        {feedback && (
          <Alert severity={feedback.ok ? 'success' : 'warning'} sx={{ mb: 1.5 }}>
            {feedback.msg}
          </Alert>
        )}

        <Button
          variant="contained"
          startIcon={<PlayArrowOutlined />}
          disabled={guardando}
          onClick={validarFiscal}
        >
          Validar RIF Módulo 11 y retenciones
        </Button>
      </CardContent>
    </Card>
  );
};

const SimuladorGalponFlujo: React.FC<SimuladorSandboxProps> = ({
  simulador,
  completado,
  guardando,
  onCompletar,
}) => {
  const cantidadTotal = 53;
  const unidadesPorCaja = 12;
  const [cajasInput, setCajasInput] = useState<string>('4');
  const [sueltasInput, setSueltasInput] = useState<string>('5');
  const [reglaDevolucion, setReglaDevolucion] = useState<string>('CONFIRMAR_ALMACEN');
  const [feedback, setFeedback] = useState<{ ok: boolean; msg: string } | null>(null);

  const validarGalpon = () => {
    const cajas = Number.parseInt(cajasInput, 10);
    const sueltas = Number.parseInt(sueltasInput, 10);
    if (cajas !== 4 || sueltas !== 5) {
      setFeedback({
        ok: false,
        msg: 'Para 53 unidades de un SKU con 12 unidades/caja: 53 ÷ 12 = 4 cajas completas (48 und) + 5 unidades sueltas.',
      });
      return;
    }
    if (reglaDevolucion !== 'CONFIRMAR_ALMACEN') {
      setFeedback({
        ok: false,
        msg: 'Recuerda: la devolución en puerta registrada por el chofer NO mueve stock ni emite NC hasta que almacén confirma recepción física.',
      });
      return;
    }

    setFeedback({
      ok: true,
      msg: '¡Empaque logístico «4 cj + 5 und» y protocolo de devoluciones en puerta verificados!',
    });
    onCompletar(100, {
      cantidad_total: cantidadTotal,
      unidades_por_caja: unidadesPorCaja,
      cajas,
      unidades_sueltas: sueltas,
      protocolo_devolucion: reglaDevolucion,
    });
  };

  return (
    <Card variant="outlined" sx={{ mb: 2 }}>
      <CardContent>
        <Stack direction="row" justifyContent="space-between" alignItems="center" sx={{ mb: 1 }}>
          <Typography variant="subtitle1" sx={{ fontWeight: 700 }}>
            {simulador.titulo}
          </Typography>
          <Chip
            size="small"
            color={completado ? 'success' : 'info'}
            icon={completado ? <CheckCircleOutline /> : undefined}
            label={completado ? 'Simulador aprobado' : 'Galpón & TMS Sandbox'}
          />
        </Stack>
        <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
          <strong>Ejercicio de Picking:</strong> Debes cargar al camión <strong>53 unidades</strong>{' '}
          de Aceite 20W50 cuyo empaque es <strong>12 unidades por caja</strong>. Calcula cuántas
          cajas cerradas y unidades sueltas mostrará el Consolidado de Carga SKU (<code>Code128</code>
          ) y confirma la regla de devolución en puerta (180 días).
        </Typography>

        <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1.5} sx={{ mb: 2 }}>
          <TextField
            size="small"
            label="Cajas cerradas (cj)"
            value={cajasInput}
            onChange={(e) => setCajasInput(e.target.value)}
            fullWidth
          />
          <TextField
            size="small"
            label="Unidades sueltas (und)"
            value={sueltasInput}
            onChange={(e) => setSueltasInput(e.target.value)}
            fullWidth
          />
          <FormControl size="small" fullWidth>
            <InputLabel id="sim4-dev-lbl">Devolución en Puerta (Chofer)</InputLabel>
            <Select
              labelId="sim4-dev-lbl"
              label="Devolución en Puerta (Chofer)"
              value={reglaDevolucion}
              onChange={(e) => setReglaDevolucion(e.target.value)}
            >
              <MenuItem value="CONFIRMAR_ALMACEN">
                Queda REGISTRADA_CHOFER; mueve stock/NC recién al confirmar recepción en almacén
              </MenuItem>
              <MenuItem value="AUTOMATICA_CALLE">
                Emite Nota de Crédito Fiscal inmediatamente desde el teléfono del chofer
              </MenuItem>
            </Select>
          </FormControl>
        </Stack>

        {feedback && (
          <Alert severity={feedback.ok ? 'success' : 'warning'} sx={{ mb: 1.5 }}>
            {feedback.msg}
          </Alert>
        )}

        <Button
          variant="contained"
          startIcon={<PlayArrowOutlined />}
          disabled={guardando}
          onClick={validarGalpon}
        >
          Validar picking Cajas + Unidades y flujo TMS
        </Button>
      </CardContent>
    </Card>
  );
};
