/**
 * Centro de Nómina Dual Venezolana VE (Plan 10 — PR-10.9).
 *
 * Agrupa en 5 pestañas la paridad UI del motor Ola 3B:
 *   0. Fichas Salariales Duales (LOTTT Bs + Paquete Gerencial USD)
 *   1. Préstamos y Adelantos (FISCAL / GERENCIAL)
 *   2. Corrida Dual Atómica & Exportadores TXT (Banesco/Mercantil/BDV + Parafiscales)
 *   3. Dispersiones & Arqueo Efectivo USD ($100..$1)
 *   4. Simulador de Liquidación LOTTT (Art. 142 garantía vs retroactividad, Art. 92)
 */
import { useMemo, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  Alert,
  Box,
  Button,
  Chip,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  Divider,
  FormControlLabel,
  MenuItem,
  Paper,
  Stack,
  Switch,
  Tab,
  Tabs,
  TextField,
  Typography,
} from '@mui/material';
import AddOutlined from '@mui/icons-material/AddOutlined';
import PlayArrowOutlined from '@mui/icons-material/PlayArrowOutlined';
import DownloadOutlined from '@mui/icons-material/DownloadOutlined';
import CalculateOutlined from '@mui/icons-material/CalculateOutlined';
import { PageContainer, PageHeader, DataTable, StatusChip, KpiCard } from '../../components/ui';
import type { Column } from '../../components/ui';
import {
  fichasSalarialesDualService,
  prestamosEmpleadosService,
  nominaDualService,
  vacacionesIndividualesService,
  liquidacionesEmpleadosService,
  type AmbitoNomina,
  type ArqueoEfectivoResponse,
  type CanalPagoNomina,
  type DispersionPagoNomina,
  type EnteParafiscal,
  type FichaSalarialDual,
  type FichaSalarialDualPayload,
  type FormatoBancoNomina,
  type LiquidacionEmpleado,
  type PrestamoEmpleado,
  type ProcesarNominaDualResponse,
  type SimuladorLiquidacionResponse,
  type TipoCuentaFormal,
  type VacacionIndividual,
} from '../../services/nominaDualService';
import { cuentasBancariasEmpresaService, type CuentaBancariaEmpresa } from '../../services/bancaElectronicaService';
import { nominaService } from '../../services/nominaService';
import { rrhhService } from '../../services/rrhhService';
import { nominaDualKeys, nominaKeys, rrhhKeys } from '../../lib/queryKeys';
import { newIdempotencyKey } from '../../lib/idempotency';
import { getEmpresaId } from '../../utils/empresa';
import { mensajeDeError } from '../../utils/api';
import { toFixedStr } from '../../lib/decimal';
import { useSnackbar } from '../../contexts/feedbackTypes';
import { useEmpresaActiva } from '../../hooks/useEmpresaActiva';
import VeOnlyGuard from '../../components/VeOnlyGuard';

const CANALES_PAGO: { value: CanalPagoNomina; label: string }[] = [
  { value: 'EFECTIVO_USD', label: 'Efectivo USD (Arqueo)' },
  { value: 'ZELLE', label: 'Zelle' },
  { value: 'USDT_BINANCE', label: 'USDT / Binance Pay' },
  { value: 'TRANSFERENCIA_BS', label: 'Transferencia Bancaria Bs' },
  { value: 'PAGO_MOVIL', label: 'Pago Móvil Bs' },
  { value: 'OTRO', label: 'Otro' },
];

const BANCOS_TXT: { value: FormatoBancoNomina; label: string }[] = [
  { value: 'BANESCO_TXT', label: 'Banesco TXT' },
  { value: 'MERCANTIL_TXT', label: 'Mercantil TXT' },
  { value: 'BDV_TXT', label: 'BDV TXT' },
];

const ENTES_PARAFISCAL: { value: EnteParafiscal; label: string }[] = [
  { value: 'FAOV', label: 'FAOV Banavih' },
  { value: 'IVSS_TIUNA', label: 'IVSS Tiuna' },
  { value: 'INCES', label: 'INCES 2%' },
  { value: 'ISLR_ARC', label: 'ISLR AR-C' },
];

const DENOMS_USD = ['100', '50', '20', '10', '5', '1'] as const;
const hoy = () => new Date().toISOString().slice(0, 10);

interface FichaForm {
  id_empleado: string;
  salario_base_formal_ves: string;
  cestaticket_mensual_ves: string;
  porcentaje_ari: string;
  cargas_familiares: string;
  banco_formal: string;
  cuenta_bancaria_formal: string;
  tipo_cuenta_formal: TipoCuentaFormal;
  paquete_objetivo_mensual: string;
  bono_fijo_gerencial: string;
  canal_pago_gerencial: CanalPagoNomina;
  referencia_pago_gerencial: string;
  activo: boolean;
}

const fichaVacia = (): FichaForm => ({
  id_empleado: '',
  salario_base_formal_ves: '130.00',
  cestaticket_mensual_ves: '1600.00',
  porcentaje_ari: '0.00',
  cargas_familiares: '0',
  banco_formal: '',
  cuenta_bancaria_formal: '',
  tipo_cuenta_formal: 'CORRIENTE',
  paquete_objetivo_mensual: '300.00',
  bono_fijo_gerencial: '0.00',
  canal_pago_gerencial: 'EFECTIVO_USD',
  referencia_pago_gerencial: '',
  activo: true,
});

interface PrestamoForm {
  id_empleado: string;
  ambito_descuento: AmbitoNomina;
  monto_principal: string;
  cuotas_totales: string;
  monto_cuota: string;
  fecha_otorgamiento: string;
  observaciones: string;
}

const prestamoVacio = (): PrestamoForm => ({
  id_empleado: '',
  ambito_descuento: 'GERENCIAL',
  monto_principal: '100.00',
  cuotas_totales: '2',
  monto_cuota: '50.00',
  fecha_otorgamiento: hoy(),
  observaciones: '',
});

export default function NominaDualPage() {
  const { empresaId: activeEmpresaId, esVenezuela } = useEmpresaActiva();
  const empresaId = activeEmpresaId || getEmpresaId() || '';
  const queryClient = useQueryClient();
  const snackbar = useSnackbar();
  const [tab, setTab] = useState(0);
  const [errorMsg, setErrorMsg] = useState('');

  // Catálogos compartidos
  const { data: empleados = [] } = useQuery({
    queryKey: rrhhKeys.empleadosDeEmpresa(empresaId),
    queryFn: () => rrhhService.getEmpleadosDeEmpresa(empresaId),
    enabled: esVenezuela && Boolean(empresaId),
  });
  const { data: periodos = [] } = useQuery({
    queryKey: nominaKeys.periodos(),
    queryFn: () => nominaService.getPeriodos(),
    enabled: esVenezuela,
  });
  const { data: procesosResp } = useQuery({
    queryKey: nominaKeys.procesos(1),
    queryFn: () => nominaService.getProcesosPaginated(1),
    enabled: esVenezuela,
  });
  const procesos = procesosResp?.results ?? [];

  // ── Tab 0: Fichas Salariales Duales ──
  const [canalFichaFiltro, setCanalFichaFiltro] = useState('');
  const [searchFicha, setSearchFicha] = useState('');
  const [fichaDialogOpen, setFichaDialogOpen] = useState(false);
  const [fichaError, setFichaError] = useState('');
  const [editandoFicha, setEditandoFicha] = useState<FichaSalarialDual | null>(null);
  const [fichaForm, setFichaForm] = useState<FichaForm>(fichaVacia());

  const { data: fichas = [], isLoading: cargandoFichas } = useQuery({
    queryKey: nominaDualKeys.fichas({ canal: canalFichaFiltro, search: searchFicha }),
    queryFn: () =>
      fichasSalarialesDualService.list({
        canal_pago_gerencial: canalFichaFiltro || undefined,
        search: searchFicha.trim() || undefined,
      }),
    enabled: esVenezuela,
  });

  const guardarFicha = useMutation({
    mutationFn: (payload: FichaSalarialDualPayload) => {
      if (editandoFicha) {
        const { id_empresa: _omit, ...patchPayload } = payload;
        void _omit;
        return fichasSalarialesDualService.update(editandoFicha.id_ficha, patchPayload);
      }
      return fichasSalarialesDualService.create(payload);
    },
    onSuccess: () => {
      snackbar.success(editandoFicha ? 'Ficha dual actualizada.' : 'Ficha dual creada.');
      setFichaError('');
      setFichaDialogOpen(false);
      void queryClient.invalidateQueries({ queryKey: nominaDualKeys.fichasAll() });
    },
    onError: (e: unknown) => setFichaError(mensajeDeError(e, 'No se pudo guardar la ficha dual.')),
  });

  const eliminarFicha = useMutation({
    mutationFn: (id: string) => fichasSalarialesDualService.remove(id),
    onSuccess: () => {
      snackbar.success('Ficha dual eliminada.');
      void queryClient.invalidateQueries({ queryKey: nominaDualKeys.fichasAll() });
    },
    onError: (e: unknown) => setErrorMsg(mensajeDeError(e, 'No se pudo eliminar la ficha.')),
  });

  // ── Tab 1: Préstamos ──
  const [estadoPrestamoFiltro, setEstadoPrestamoFiltro] = useState('');
  const [ambitoPrestamoFiltro, setAmbitoPrestamoFiltro] = useState('');
  const [prestamoDialogOpen, setPrestamoDialogOpen] = useState(false);
  const [prestamoError, setPrestamoError] = useState('');
  const [prestamoForm, setPrestamoForm] = useState<PrestamoForm>(prestamoVacio());

  const { data: prestamos = [], isLoading: cargandoPrestamos } = useQuery({
    queryKey: nominaDualKeys.prestamos({
      estado: estadoPrestamoFiltro,
      ambito: ambitoPrestamoFiltro,
    }),
    queryFn: () =>
      prestamosEmpleadosService.list({
        estado: estadoPrestamoFiltro || undefined,
        ambito_descuento: ambitoPrestamoFiltro || undefined,
      }),
    enabled: esVenezuela,
  });

  const crearPrestamo = useMutation({
    mutationFn: () =>
      prestamosEmpleadosService.create({
        id_empresa: empresaId,
        id_empleado: Number(prestamoForm.id_empleado),
        ambito_descuento: prestamoForm.ambito_descuento,
        monto_principal: prestamoForm.monto_principal,
        cuotas_totales: Number(prestamoForm.cuotas_totales) || 1,
        monto_cuota: prestamoForm.monto_cuota,
        saldo_pendiente: prestamoForm.monto_principal,
        fecha_otorgamiento: prestamoForm.fecha_otorgamiento,
        observaciones: prestamoForm.observaciones.trim(),
      }),
    onSuccess: () => {
      snackbar.success('Préstamo registrado.');
      setPrestamoError('');
      setPrestamoDialogOpen(false);
      void queryClient.invalidateQueries({ queryKey: nominaDualKeys.prestamosAll() });
    },
    onError: (e: unknown) => setPrestamoError(mensajeDeError(e, 'No se pudo crear el préstamo.')),
  });

  const anularPrestamo = useMutation({
    mutationFn: (id: string) => prestamosEmpleadosService.anular(id),
    onSuccess: () => {
      snackbar.success('Préstamo anulado.');
      void queryClient.invalidateQueries({ queryKey: nominaDualKeys.prestamosAll() });
    },
    onError: (e: unknown) => setErrorMsg(mensajeDeError(e, 'No se pudo anular el préstamo.')),
  });

  // ── Tab 2: Corrida Dual & Exportadores TXT ──
  const [periodoId, setPeriodoId] = useState('');
  const [tasaBcv, setTasaBcv] = useState('');
  const [incluirAsistencia, setIncluirAsistencia] = useState(true);
  const [amortizarPrestamos, setAmortizarPrestamos] = useState(true);
  const [generarDispersion, setGenerarDispersion] = useState(true);
  const [resultadoDual, setResultadoDual] = useState<ProcesarNominaDualResponse | null>(null);
  const [procesoExportId, setProcesoExportId] = useState('');

  const corridaDual = useMutation({
    mutationFn: (idempotencyKey: string) =>
      nominaDualService.procesarDual(
        {
          id_empresa: empresaId || undefined,
          id_periodo_nomina: periodoId,
          tasa_bcv: tasaBcv.trim() || null,
          incluir_asistencia: incluirAsistencia,
          amortizar_prestamos: amortizarPrestamos,
          generar_dispersion: generarDispersion,
        },
        idempotencyKey,
      ),
    onSuccess: (res) => {
      setResultadoDual(res);
      setProcesoExportId(res.proceso_fiscal.id_proceso_nomina);
      snackbar.success(`Nómina dual procesada (BCV ${res.tasa_bcv_aplicada}).`);
      void queryClient.invalidateQueries({ queryKey: nominaKeys.procesosAll() });
      void queryClient.invalidateQueries({ queryKey: nominaDualKeys.all() });
    },
    onError: (e: unknown) => setErrorMsg(mensajeDeError(e, 'Error al procesar nómina dual.')),
  });

  // ── Tab 3: Dispersiones & Arqueo USD ──
  const [dispCanal, setDispCanal] = useState('');
  const [dispEstado, setDispEstado] = useState('');
  const [dispProcesoId, setDispProcesoId] = useState('');

  const { data: dispersiones = [], isLoading: cargandoDisp } = useQuery({
    queryKey: nominaDualKeys.dispersiones({
      proceso: dispProcesoId,
      canal: dispCanal,
      estado: dispEstado,
    }),
    queryFn: () =>
      nominaDualService.listarDispersiones({
        id_proceso_nomina: dispProcesoId || undefined,
        canal_pago: dispCanal || undefined,
        estado: dispEstado || undefined,
      }),
    enabled: esVenezuela,
  });

  const { data: arqueo } = useQuery<ArqueoEfectivoResponse>({
    queryKey: nominaDualKeys.arqueo(dispProcesoId),
    queryFn: () => nominaDualService.obtenerArqueoEfectivo(dispProcesoId || undefined),
    enabled: esVenezuela,
  });

  const marcarDispPagada = useMutation({
    mutationFn: (id: string) => nominaDualService.marcarDispersionPagada(id),
    onSuccess: () => {
      snackbar.success('Dispersión marcada como pagada.');
      void queryClient.invalidateQueries({ queryKey: nominaDualKeys.dispersionesAll() });
      void queryClient.invalidateQueries({ queryKey: nominaDualKeys.arqueo(dispProcesoId) });
    },
    onError: (e: unknown) => setErrorMsg(mensajeDeError(e, 'No se pudo marcar pagada.')),
  });

  // ── Tab 4: Simulador Art. 142 LOTTT ──
  const [simEmpleadoId, setSimEmpleadoId] = useState('');
  const [simSalario, setSimSalario] = useState('500.00');
  const [simFechaEgreso, setSimFechaEgreso] = useState(hoy());
  const [simVacPend, setSimVacPend] = useState('0');
  const [simTasaInt, setSimTasaInt] = useState('0.1800');
  const [simDespido, setSimDespido] = useState(false);
  const [simResultado, setSimResultado] = useState<SimuladorLiquidacionResponse | null>(null);

  const simularLottt = useMutation({
    mutationFn: () =>
      nominaDualService.simularLiquidacion({
        id_empresa: empresaId || undefined,
        id_empleado: Number(simEmpleadoId),
        salario_mensual_integral: simSalario,
        fecha_egreso: simFechaEgreso,
        dias_vacaciones_pendientes: Number(simVacPend) || 0,
        despido_injustificado: simDespido,
        tasa_interes_prestaciones: simTasaInt,
      }),
    onSuccess: (res) => {
      setSimResultado(res);
      snackbar.success('Simulación Art. 142 LOTTT calculada.');
    },
    onError: (e: unknown) => setErrorMsg(mensajeDeError(e, 'Error al simular liquidación.')),
  });

  // ── Tab 5: Vacaciones Individuales & Tab 6: Liquidaciones / Finiquito ──
  const [vacEmpleadoId, setVacEmpleadoId] = useState('');
  const [vacFechaInicio, setVacFechaInicio] = useState(hoy());
  const [vacFechaFin, setVacFechaFin] = useState(hoy());
  const [vacDias, setVacDias] = useState('');
  const [liqEmpleadoId, setLiqEmpleadoId] = useState('');
  const [liqFechaEgreso, setLiqFechaEgreso] = useState(hoy());
  const [liqMotivo, setLiqMotivo] = useState('RENUNCIA');
  const [cuentaPagoDocId, setCuentaPagoDocId] = useState('');

  const { data: vacaciones = [], isLoading: cargandoVac } = useQuery({
    queryKey: nominaDualKeys.vacacionesAll(),
    queryFn: () => vacacionesIndividualesService.list(),
    enabled: esVenezuela && tab === 5,
  });

  const { data: liquidaciones = [], isLoading: cargandoLiq } = useQuery({
    queryKey: nominaDualKeys.liquidacionesAll(),
    queryFn: () => liquidacionesEmpleadosService.list(),
    enabled: esVenezuela && tab === 6,
  });

  const { data: cuentasBancariasDoc = [] } = useQuery({
    queryKey: ['finanzas', 'cuentas-bancarias', empresaId],
    queryFn: () => cuentasBancariasEmpresaService.getAll(),
    enabled: esVenezuela && (tab === 5 || tab === 6) && Boolean(empresaId),
  });

  const crearVacacion = useMutation({
    mutationFn: () =>
      vacacionesIndividualesService.create({
        id_empresa: empresaId || undefined,
        id_empleado: Number(vacEmpleadoId),
        fecha_inicio: vacFechaInicio,
        fecha_fin: vacFechaFin,
        dias_disfrute: vacDias.trim() || null,
      }),
    onSuccess: () => {
      snackbar.success('Vacación individual calculada.');
      void queryClient.invalidateQueries({ queryKey: nominaDualKeys.vacacionesAll() });
    },
    onError: (e: unknown) => setErrorMsg(mensajeDeError(e, 'No se pudo calcular la vacación.')),
  });

  const aprobarVacacion = useMutation({
    mutationFn: (id: string) => vacacionesIndividualesService.aprobar(id),
    onSuccess: () => {
      snackbar.success('Vacación aprobada y contabilizada.');
      void queryClient.invalidateQueries({ queryKey: nominaDualKeys.vacacionesAll() });
    },
    onError: (e: unknown) => setErrorMsg(mensajeDeError(e, 'No se pudo aprobar la vacación.')),
  });

  const pagarVacacion = useMutation({
    mutationFn: (id: string) =>
      vacacionesIndividualesService.pagar(id, { id_cuenta_bancaria: cuentaPagoDocId || undefined }),
    onSuccess: () => {
      snackbar.success('Vacación pagada desde banco.');
      void queryClient.invalidateQueries({ queryKey: nominaDualKeys.vacacionesAll() });
    },
    onError: (e: unknown) => setErrorMsg(mensajeDeError(e, 'No se pudo pagar la vacación.')),
  });

  const crearLiquidacion = useMutation({
    mutationFn: () =>
      liquidacionesEmpleadosService.create({
        id_empresa: empresaId || undefined,
        id_empleado: Number(liqEmpleadoId),
        fecha_egreso: liqFechaEgreso,
        motivo_egreso: liqMotivo,
      }),
    onSuccess: () => {
      snackbar.success('Liquidación LOTTT calculada.');
      void queryClient.invalidateQueries({ queryKey: nominaDualKeys.liquidacionesAll() });
    },
    onError: (e: unknown) => setErrorMsg(mensajeDeError(e, 'No se pudo calcular la liquidación.')),
  });

  const aprobarLiquidacion = useMutation({
    mutationFn: (id: string) => liquidacionesEmpleadosService.aprobar(id),
    onSuccess: () => {
      snackbar.success('Liquidación aprobada, préstamos descontados y empleado egresado.');
      void queryClient.invalidateQueries({ queryKey: nominaDualKeys.liquidacionesAll() });
      void queryClient.invalidateQueries({ queryKey: rrhhKeys.empleadosAll() });
    },
    onError: (e: unknown) => setErrorMsg(mensajeDeError(e, 'No se pudo aprobar la liquidación.')),
  });

  const pagarLiquidacion = useMutation({
    mutationFn: (id: string) =>
      liquidacionesEmpleadosService.pagar(id, { id_cuenta_bancaria: cuentaPagoDocId || undefined }),
    onSuccess: () => {
      snackbar.success('Liquidación pagada desde banco.');
      void queryClient.invalidateQueries({ queryKey: nominaDualKeys.liquidacionesAll() });
    },
    onError: (e: unknown) => setErrorMsg(mensajeDeError(e, 'No se pudo pagar la liquidación.')),
  });

  const abrirNuevaFicha = () => {
    setEditandoFicha(null);
    setFichaForm(fichaVacia());
    setFichaError('');
    setFichaDialogOpen(true);
  };

  const abrirEditarFicha = (f: FichaSalarialDual) => {
    setEditandoFicha(f);
    setFichaForm({
      id_empleado: String(f.id_empleado),
      salario_base_formal_ves: f.salario_base_formal_ves,
      cestaticket_mensual_ves: f.cestaticket_mensual_ves,
      porcentaje_ari: f.porcentaje_ari,
      cargas_familiares: String(f.cargas_familiares),
      banco_formal: f.banco_formal,
      cuenta_bancaria_formal: f.cuenta_bancaria_formal,
      tipo_cuenta_formal:
        f.tipo_cuenta_formal === 'AHORRO' ? 'AHORRO' : 'CORRIENTE',
      paquete_objetivo_mensual: f.paquete_objetivo_mensual,
      bono_fijo_gerencial: f.bono_fijo_gerencial,
      canal_pago_gerencial: (f.canal_pago_gerencial as CanalPagoNomina) || 'EFECTIVO_USD',
      referencia_pago_gerencial: f.referencia_pago_gerencial,
      activo: f.activo,
    });
    setFichaError('');
    setFichaDialogOpen(true);
  };

  const handleGuardarFicha = () => {
    if (!fichaForm.id_empleado) {
      setFichaError('Seleccione un empleado para la ficha dual.');
      return;
    }
    setFichaError('');
    guardarFicha.mutate({
      id_empresa: empresaId,
      id_empleado: Number(fichaForm.id_empleado),
      salario_base_formal_ves: fichaForm.salario_base_formal_ves || '0.00',
      cestaticket_mensual_ves: fichaForm.cestaticket_mensual_ves || '0.00',
      porcentaje_ari: fichaForm.porcentaje_ari || '0.00',
      cargas_familiares: Number(fichaForm.cargas_familiares) || 0,
      banco_formal: fichaForm.banco_formal.trim(),
      cuenta_bancaria_formal: fichaForm.cuenta_bancaria_formal.trim(),
      tipo_cuenta_formal: fichaForm.tipo_cuenta_formal,
      paquete_objetivo_mensual: fichaForm.paquete_objetivo_mensual || '0.00',
      bono_fijo_gerencial: fichaForm.bono_fijo_gerencial || '0.00',
      canal_pago_gerencial: fichaForm.canal_pago_gerencial,
      referencia_pago_gerencial: fichaForm.referencia_pago_gerencial.trim(),
      activo: fichaForm.activo,
    });
  };

  const descargaTxt = async (tipo: 'banco' | 'parafiscal', codigo: string) => {
    if (!procesoExportId) {
      setErrorMsg('Seleccione un proceso de nómina para exportar.');
      return;
    }
    try {
      if (tipo === 'banco') {
        await nominaDualService.exportarTxtBanco(procesoExportId, codigo as FormatoBancoNomina);
      } else {
        await nominaDualService.exportarTxtParafiscal(procesoExportId, codigo as EnteParafiscal);
      }
      snackbar.success(`Archivo ${codigo} descargado.`);
    } catch (e: unknown) {
      setErrorMsg(mensajeDeError(e, `No se pudo descargar ${codigo}.`));
    }
  };

  const colsFichas: Column<FichaSalarialDual>[] = [
    {
      key: 'emp',
      header: 'Empleado',
      render: (f) => `${f.empleado_nombre} (${f.empleado_cedula})`,
    },
    {
      key: 'formal',
      header: 'Salario Formal (Bs)',
      align: 'right',
      render: (f) => toFixedStr(f.salario_base_formal_ves),
    },
    {
      key: 'cesta',
      header: 'Cestaticket (Bs)',
      align: 'right',
      render: (f) => toFixedStr(f.cestaticket_mensual_ves),
    },
    {
      key: 'obj',
      header: 'Paquete Obj. (USD)',
      align: 'right',
      render: (f) => toFixedStr(f.paquete_objetivo_mensual),
    },
    {
      key: 'canal',
      header: 'Canal Gerencial',
      render: (f) => <Chip size="small" label={f.canal_pago_gerencial} />,
    },
    {
      key: 'acciones',
      header: 'Acciones',
      render: (f) => (
        <Stack direction="row" spacing={1}>
          <Button size="small" onClick={() => abrirEditarFicha(f)}>
            Editar
          </Button>
          <Button
            size="small"
            color="error"
            disabled={eliminarFicha.isPending}
            onClick={() => eliminarFicha.mutate(f.id_ficha)}
          >
            Eliminar
          </Button>
        </Stack>
      ),
    },
  ];

  const colsPrestamos: Column<PrestamoEmpleado>[] = [
    { key: 'emp', header: 'Empleado', render: (p) => p.empleado_nombre },
    { key: 'amb', header: 'Ámbito', render: (p) => <Chip size="small" label={p.ambito_descuento} /> },
    { key: 'prin', header: 'Principal', align: 'right', render: (p) => toFixedStr(p.monto_principal) },
    { key: 'cuota', header: 'Cuota', align: 'right', render: (p) => toFixedStr(p.monto_cuota) },
    { key: 'saldo', header: 'Saldo', align: 'right', render: (p) => toFixedStr(p.saldo_pendiente) },
    { key: 'est', header: 'Estado', render: (p) => <StatusChip value={p.estado} label={p.estado} /> },
    {
      key: 'acc',
      header: 'Acciones',
      render: (p) => (
        <Button
          size="small"
          color="error"
          disabled={p.estado !== 'ACTIVO' || anularPrestamo.isPending}
          onClick={() => anularPrestamo.mutate(p.id_prestamo)}
        >
          Anular
        </Button>
      ),
    },
  ];

  const colsDispersiones: Column<DispersionPagoNomina>[] = [
    { key: 'emp', header: 'Empleado', render: (d) => `${d.empleado_nombre} (${d.empleado_cedula})` },
    { key: 'amb', header: 'Ámbito', render: (d) => d.ambito },
    { key: 'canal', header: 'Canal', render: (d) => <Chip size="small" label={d.canal_pago} /> },
    { key: 'monto', header: 'Monto', align: 'right', render: (d) => toFixedStr(d.monto) },
    { key: 'ref', header: 'Referencia', render: (d) => d.referencia_destino || '—' },
    { key: 'est', header: 'Estado', render: (d) => <StatusChip value={d.estado} label={d.estado} /> },
    {
      key: 'acc',
      header: 'Acciones',
      render: (d) => (
        <Button
          size="small"
          variant="contained"
          disabled={d.estado !== 'PENDIENTE' || marcarDispPagada.isPending}
          onClick={() => marcarDispPagada.mutate(d.id_dispersion)}
        >
          Marcar pagado
        </Button>
      ),
    },
  ];

  const billetesMap = useMemo(() => {
    const m = new Map<string, number>();
    if (arqueo?.boveda_billetes) {
      for (const [k, v] of Object.entries(arqueo.boveda_billetes)) {
        m.set(k, v);
      }
    }
    return m;
  }, [arqueo]);

  if (!esVenezuela) {
    return <VeOnlyGuard />;
  }

  return (
    <PageContainer>
      <PageHeader
        title="Nómina Dual VE & Simulador LOTTT"
        subtitle="Gestión integrada de capa formal LOTTT (Bs), paquete gerencial (USD/USDT), préstamos, arqueo de billetes y cálculo de liquidación Art. 142."
      />

      {errorMsg && (
        <Alert severity="error" sx={{ mb: 2 }} onClose={() => setErrorMsg('')}>
          {errorMsg}
        </Alert>
      )}

      <Paper variant="outlined" sx={{ mb: 3 }}>
        <Tabs value={tab} onChange={(_, v: number) => setTab(v)} variant="scrollable" scrollButtons="auto">
          <Tab label="Fichas Duales" />
          <Tab label="Préstamos" />
          <Tab label="Corrida Dual & TXT" />
          <Tab label="Dispersiones & Arqueo USD" />
          <Tab label="Simulador Art. 142 LOTTT" />
          <Tab label="Vacaciones Individuales" />
          <Tab label="Liquidaciones" />
        </Tabs>
      </Paper>

      {tab === 0 && (
        <Stack spacing={2}>
          <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2} justifyContent="space-between">
            <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
              <TextField
                size="small"
                label="Buscar empleado"
                value={searchFicha}
                onChange={(e) => setSearchFicha(e.target.value)}
              />
              <TextField
                select
                size="small"
                label="Canal gerencial"
                value={canalFichaFiltro}
                onChange={(e) => setCanalFichaFiltro(e.target.value)}
                sx={{ minWidth: 200 }}
              >
                <MenuItem value="">Todos los canales</MenuItem>
                {CANALES_PAGO.map((c) => (
                  <MenuItem key={c.value} value={c.value}>
                    {c.label}
                  </MenuItem>
                ))}
              </TextField>
            </Stack>
            <Button variant="contained" startIcon={<AddOutlined />} onClick={abrirNuevaFicha}>
              Nueva ficha dual
            </Button>
          </Stack>
          <DataTable
            columns={colsFichas}
            rows={fichas}
            getRowKey={(f) => f.id_ficha}
            loading={cargandoFichas}
            emptyMessage="Sin fichas salariales duales."
          />
        </Stack>
      )}

      {tab === 1 && (
        <Stack spacing={2}>
          <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2} justifyContent="space-between">
            <Stack direction="row" spacing={2}>
              <TextField
                select
                size="small"
                label="Estado préstamo"
                value={estadoPrestamoFiltro}
                onChange={(e) => setEstadoPrestamoFiltro(e.target.value)}
                sx={{ minWidth: 160 }}
              >
                <MenuItem value="">Todos</MenuItem>
                <MenuItem value="ACTIVO">Activo</MenuItem>
                <MenuItem value="PAGADO">Pagado</MenuItem>
                <MenuItem value="ANULADO">Anulado</MenuItem>
              </TextField>
              <TextField
                select
                size="small"
                label="Ámbito descuento"
                value={ambitoPrestamoFiltro}
                onChange={(e) => setAmbitoPrestamoFiltro(e.target.value)}
                sx={{ minWidth: 160 }}
              >
                <MenuItem value="">Todos</MenuItem>
                <MenuItem value="FISCAL">Fiscal (Bs)</MenuItem>
                <MenuItem value="GERENCIAL">Gerencial (USD)</MenuItem>
              </TextField>
            </Stack>
            <Button
              variant="contained"
              startIcon={<AddOutlined />}
              onClick={() => {
                setPrestamoForm(prestamoVacio());
                setPrestamoError('');
                setPrestamoDialogOpen(true);
              }}
            >
              Nuevo préstamo
            </Button>
          </Stack>
          <DataTable
            columns={colsPrestamos}
            rows={prestamos}
            getRowKey={(p) => p.id_prestamo}
            loading={cargandoPrestamos}
            emptyMessage="Sin préstamos registrados."
          />
        </Stack>
      )}

      {tab === 2 && (
        <Stack spacing={3}>
          <Paper variant="outlined" sx={{ p: 3 }}>
            <Typography variant="h6" sx={{ mb: 2 }}>
              Ejecutar Corrida Dual Atómica (Fiscal Bs + Gerencial USD)
            </Typography>
            <Stack spacing={2}>
              <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
                <TextField
                  select
                  label="Período de nómina"
                  value={periodoId}
                  onChange={(e) => setPeriodoId(e.target.value)}
                  fullWidth
                >
                  {periodos.map((p) => (
                    <MenuItem key={p.id_periodo_nomina} value={p.id_periodo_nomina}>
                      {p.nombre_periodo} ({p.tipo_periodo})
                    </MenuItem>
                  ))}
                </TextField>
                <TextField
                  label="Tasa BCV manual (opcional)"
                  value={tasaBcv}
                  onChange={(e) => setTasaBcv(e.target.value)}
                  placeholder="Ej. 48.50"
                  fullWidth
                />
              </Stack>
              <Stack direction="row" spacing={2} flexWrap="wrap" useFlexGap>
                <FormControlLabel
                  control={<Switch checked={incluirAsistencia} onChange={(_, v) => setIncluirAsistencia(v)} />}
                  label="Incluir asistencia"
                />
                <FormControlLabel
                  control={<Switch checked={amortizarPrestamos} onChange={(_, v) => setAmortizarPrestamos(v)} />}
                  label="Amortizar préstamos"
                />
                <FormControlLabel
                  control={<Switch checked={generarDispersion} onChange={(_, v) => setGenerarDispersion(v)} />}
                  label="Generar dispersión y arqueo"
                />
              </Stack>
              <Box>
                <Button
                  variant="contained"
                  startIcon={<PlayArrowOutlined />}
                  disabled={!periodoId || corridaDual.isPending}
                  onClick={() => corridaDual.mutate(newIdempotencyKey())}
                >
                  Procesar Nómina Dual
                </Button>
              </Box>
            </Stack>
            {resultadoDual && (
              <Alert severity="success" sx={{ mt: 2 }}>
                Corrida completada · Tasa BCV: {resultadoDual.tasa_bcv_aplicada} · Fiscal:{' '}
                {resultadoDual.proceso_fiscal.numero_proceso} (Neto {toFixedStr(resultadoDual.proceso_fiscal.total_neto)}) · Gerencial:{' '}
                {resultadoDual.proceso_gerencial.numero_proceso} (Neto {toFixedStr(resultadoDual.proceso_gerencial.total_neto)}) · Dispersiones:{' '}
                {resultadoDual.total_dispersiones}
              </Alert>
            )}
          </Paper>

          <Paper variant="outlined" sx={{ p: 3 }}>
            <Typography variant="h6" sx={{ mb: 2 }}>
              Exportadores Bancarios y Parafiscales VE (TXT)
            </Typography>
            <Stack spacing={2}>
              <TextField
                select
                size="small"
                label="Proceso de nómina"
                value={procesoExportId}
                onChange={(e) => setProcesoExportId(e.target.value)}
                fullWidth
              >
                {procesos.map((p) => (
                  <MenuItem key={p.id_proceso_nomina} value={p.id_proceso_nomina}>
                    {p.numero_proceso} · Neto {toFixedStr(p.total_neto)} ({p.estado})
                  </MenuItem>
                ))}
              </TextField>
              <Stack direction="row" spacing={1} flexWrap="wrap" useFlexGap>
                {BANCOS_TXT.map((b) => (
                  <Button
                    key={b.value}
                    variant="outlined"
                    size="small"
                    startIcon={<DownloadOutlined />}
                    disabled={!procesoExportId}
                    onClick={() => void descargaTxt('banco', b.value)}
                  >
                    {b.label}
                  </Button>
                ))}
                {ENTES_PARAFISCAL.map((e) => (
                  <Button
                    key={e.value}
                    variant="outlined"
                    size="small"
                    color="secondary"
                    startIcon={<DownloadOutlined />}
                    disabled={!procesoExportId}
                    onClick={() => void descargaTxt('parafiscal', e.value)}
                  >
                    {e.label}
                  </Button>
                ))}
              </Stack>
            </Stack>
          </Paper>
        </Stack>
      )}

      {tab === 3 && (
        <Stack spacing={3}>
          <Paper variant="outlined" sx={{ p: 2 }}>
            <Typography variant="subtitle1" fontWeight={600} sx={{ mb: 1.5 }}>
              Arqueo de Bóveda Efectivo USD ($100..$1)
            </Typography>
            <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2} sx={{ mb: 2 }}>
              <KpiCard
                label="Total Efectivo USD"
                value={toFixedStr(arqueo?.total_efectivo_usd ?? '0')}
                tone="success"
              />
              <KpiCard
                label="Centavos residuales USD"
                value={toFixedStr(arqueo?.total_centavos_residuales_usd ?? '0')}
                tone="warning"
              />
            </Stack>
            <Stack direction="row" spacing={1} flexWrap="wrap" useFlexGap>
              {DENOMS_USD.map((d) => (
                <Chip key={d} label={`$${d}: ${billetesMap.get(d) ?? 0} billetes`} variant="outlined" />
              ))}
            </Stack>
          </Paper>

          <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
            <TextField
              select
              size="small"
              label="Proceso"
              value={dispProcesoId}
              onChange={(e) => setDispProcesoId(e.target.value)}
              sx={{ minWidth: 220 }}
            >
              <MenuItem value="">Todos</MenuItem>
              {procesos.map((p) => (
                <MenuItem key={p.id_proceso_nomina} value={p.id_proceso_nomina}>
                  {p.numero_proceso}
                </MenuItem>
              ))}
            </TextField>
            <TextField
              select
              size="small"
              label="Canal"
              value={dispCanal}
              onChange={(e) => setDispCanal(e.target.value)}
              sx={{ minWidth: 180 }}
            >
              <MenuItem value="">Todos</MenuItem>
              {CANALES_PAGO.map((c) => (
                <MenuItem key={c.value} value={c.value}>
                  {c.label}
                </MenuItem>
              ))}
            </TextField>
            <TextField
              select
              size="small"
              label="Estado"
              value={dispEstado}
              onChange={(e) => setDispEstado(e.target.value)}
              sx={{ minWidth: 160 }}
            >
              <MenuItem value="">Todos</MenuItem>
              <MenuItem value="PENDIENTE">Pendiente</MenuItem>
              <MenuItem value="PAGADO">Pagado</MenuItem>
              <MenuItem value="ANULADO">Anulado</MenuItem>
            </TextField>
          </Stack>

          <DataTable
            columns={colsDispersiones}
            rows={dispersiones}
            getRowKey={(d) => d.id_dispersion}
            loading={cargandoDisp}
            emptyMessage="Sin órdenes de dispersión."
          />
        </Stack>
      )}

      {tab === 4 && (
        <Stack spacing={3}>
          <Paper variant="outlined" sx={{ p: 3 }}>
            <Typography variant="h6" sx={{ mb: 2 }}>
              Simulador de Liquidación LOTTT (Art. 142 y Art. 92)
            </Typography>
            <Stack spacing={2}>
              <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
                <TextField
                  select
                  label="Empleado a simular"
                  value={simEmpleadoId}
                  onChange={(e) => setSimEmpleadoId(e.target.value)}
                  fullWidth
                >
                  {empleados.map((e) => (
                    <MenuItem key={e.id} value={String(e.id)}>
                      {e.nombre} {e.apellido} ({e.cedula})
                    </MenuItem>
                  ))}
                </TextField>
                <TextField
                  label="Salario mensual integral"
                  value={simSalario}
                  onChange={(e) => setSimSalario(e.target.value)}
                  fullWidth
                />
                <TextField
                  label="Fecha de egreso"
                  type="date"
                  value={simFechaEgreso}
                  onChange={(e) => setSimFechaEgreso(e.target.value)}
                  slotProps={{ inputLabel: { shrink: true } }}
                  fullWidth
                />
              </Stack>
              <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2} alignItems="center">
                <TextField
                  label="Vacaciones vencidas (días)"
                  type="number"
                  value={simVacPend}
                  onChange={(e) => setSimVacPend(e.target.value)}
                  fullWidth
                />
                <TextField
                  label="Tasa interés prestaciones"
                  value={simTasaInt}
                  onChange={(e) => setSimTasaInt(e.target.value)}
                  fullWidth
                />
                <FormControlLabel
                  control={<Switch checked={simDespido} onChange={(_, v) => setSimDespido(v)} />}
                  label="Despido injustificado (Art. 92)"
                />
              </Stack>
              <Box>
                <Button
                  variant="contained"
                  startIcon={<CalculateOutlined />}
                  disabled={!simEmpleadoId || simularLottt.isPending}
                  onClick={() => simularLottt.mutate()}
                >
                  Calcular Liquidación
                </Button>
              </Box>
            </Stack>
          </Paper>

          {simResultado && (
            <Paper variant="outlined" sx={{ p: 3 }}>
              <Typography variant="subtitle1" fontWeight={700} sx={{ mb: 1 }}>
                Resultado Comparativo Art. 142 ({simResultado.regimen_aplicado})
              </Typography>
              <Divider sx={{ mb: 2 }} />
              <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2} useFlexGap flexWrap="wrap">
                <KpiCard label="Garantía Lit. a/b" value={toFixedStr(simResultado.garantia_art142_capital)} tone="tint" />
                <KpiCard label="Retroactividad Lit. c" value={toFixedStr(simResultado.retroactividad_art142_c)} tone="tint" />
                <KpiCard label="Prestaciones Ganadoras" value={toFixedStr(simResultado.prestaciones_aplicadas)} tone="success" />
                <KpiCard label="Neto Liquidación" value={toFixedStr(simResultado.neto_liquidacion)} tone="brand" />
              </Stack>
              <Typography variant="body2" color="text.secondary" sx={{ mt: 2 }}>
                Servicio: {simResultado.dias_servicio} días ({simResultado.anios_antiguedad_completos} años completos) · Intereses:{' '}
                {toFixedStr(simResultado.intereses_prestaciones)} · Vacaciones fracc.: {toFixedStr(simResultado.vacaciones_fraccionadas)} · Indem. Art. 92:{' '}
                {toFixedStr(simResultado.indemnizacion_art92)} · Préstamos deducidos: {toFixedStr(simResultado.deduccion_prestamos_pendientes)}
              </Typography>
            </Paper>
          )}
        </Stack>
      )}

      {tab === 5 && (
        <Stack spacing={2}>
          <Paper variant="outlined" sx={{ p: 2 }}>
            <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2} alignItems="center" flexWrap="wrap" useFlexGap>
              <TextField
                select
                size="small"
                label="Empleado"
                value={vacEmpleadoId}
                onChange={(e) => setVacEmpleadoId(e.target.value)}
                sx={{ minWidth: 220 }}
              >
                {empleados.map((e) => (
                  <MenuItem key={e.id} value={String(e.id)}>
                    {e.nombre} {e.apellido} ({e.cedula})
                  </MenuItem>
                ))}
              </TextField>
              <TextField
                size="small"
                type="date"
                label="Inicio"
                value={vacFechaInicio}
                onChange={(e) => setVacFechaInicio(e.target.value)}
                slotProps={{ inputLabel: { shrink: true } }}
              />
              <TextField
                size="small"
                type="date"
                label="Fin"
                value={vacFechaFin}
                onChange={(e) => setVacFechaFin(e.target.value)}
                slotProps={{ inputLabel: { shrink: true } }}
              />
              <TextField
                size="small"
                label="Días disfrute (opc.)"
                value={vacDias}
                onChange={(e) => setVacDias(e.target.value)}
                sx={{ width: 150 }}
              />
              <Button
                variant="contained"
                onClick={() => crearVacacion.mutate()}
                disabled={!vacEmpleadoId || crearVacacion.isPending}
              >
                Calcular Vacación
              </Button>
              <TextField
                select
                size="small"
                label="Banco para pago"
                value={cuentaPagoDocId}
                onChange={(e) => setCuentaPagoDocId(e.target.value)}
                sx={{ minWidth: 220 }}
              >
                <MenuItem value="">Seleccione cuenta…</MenuItem>
                {cuentasBancariasDoc.map((c: CuentaBancariaEmpresa) => (
                  <MenuItem key={c.id_cuenta_bancaria} value={c.id_cuenta_bancaria}>
                    {c.nombre_banco} — {c.numero_cuenta}
                  </MenuItem>
                ))}
              </TextField>
            </Stack>
          </Paper>
          <DataTable
            columns={[
              { key: 'emp', header: 'Empleado', render: (v: VacacionIndividual) => `${v.empleado_nombre} (${v.empleado_cedula})` },
              { key: 'fechas', header: 'Período', render: (v: VacacionIndividual) => `${v.fecha_inicio} .. ${v.fecha_fin}` },
              { key: 'dias', header: 'Días / Bono', render: (v: VacacionIndividual) => `${v.dias_disfrute}d + ${v.dias_bono_vacacional}d` },
              { key: 'total', header: 'Total', align: 'right', render: (v: VacacionIndividual) => toFixedStr(v.monto_total) },
              { key: 'estado', header: 'Estado', render: (v: VacacionIndividual) => <StatusChip value={v.estado} /> },
              {
                key: 'acc',
                header: 'Acciones',
                render: (v: VacacionIndividual) => (
                  <Stack direction="row" spacing={1}>
                    {v.estado === 'BORRADOR' && (
                      <Button size="small" color="success" onClick={() => aprobarVacacion.mutate(v.id_vacacion)}>
                        Aprobar
                      </Button>
                    )}
                    {v.estado === 'APROBADA' && (
                      <Button
                        size="small"
                        variant="contained"
                        disabled={!cuentaPagoDocId}
                        onClick={() => pagarVacacion.mutate(v.id_vacacion)}
                      >
                        Pagar
                      </Button>
                    )}
                  </Stack>
                ),
              },
            ]}
            rows={vacaciones}
            getRowKey={(v) => v.id_vacacion}
            loading={cargandoVac}
            emptyMessage="Sin vacaciones individuales registradas."
          />
        </Stack>
      )}

      {tab === 6 && (
        <Stack spacing={2}>
          <Paper variant="outlined" sx={{ p: 2 }}>
            <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2} alignItems="center" flexWrap="wrap" useFlexGap>
              <TextField
                select
                size="small"
                label="Empleado"
                value={liqEmpleadoId}
                onChange={(e) => setLiqEmpleadoId(e.target.value)}
                sx={{ minWidth: 220 }}
              >
                {empleados.map((e) => (
                  <MenuItem key={e.id} value={String(e.id)}>
                    {e.nombre} {e.apellido} ({e.cedula})
                  </MenuItem>
                ))}
              </TextField>
              <TextField
                size="small"
                type="date"
                label="Fecha egreso"
                value={liqFechaEgreso}
                onChange={(e) => setLiqFechaEgreso(e.target.value)}
                slotProps={{ inputLabel: { shrink: true } }}
              />
              <TextField
                select
                size="small"
                label="Motivo egreso"
                value={liqMotivo}
                onChange={(e) => setLiqMotivo(e.target.value)}
                sx={{ minWidth: 200 }}
              >
                <MenuItem value="RENUNCIA">Renuncia voluntaria</MenuItem>
                <MenuItem value="DESPIDO_JUSTIFICADO">Despido justificado</MenuItem>
                <MenuItem value="DESPIDO_INJUSTIFICADO">Despido injustificado</MenuItem>
                <MenuItem value="MUTUO_ACUERDO">Mutuo acuerdo</MenuItem>
              </TextField>
              <Button
                variant="contained"
                onClick={() => crearLiquidacion.mutate()}
                disabled={!liqEmpleadoId || crearLiquidacion.isPending}
              >
                Generar Liquidación
              </Button>
              <TextField
                select
                size="small"
                label="Banco para pago"
                value={cuentaPagoDocId}
                onChange={(e) => setCuentaPagoDocId(e.target.value)}
                sx={{ minWidth: 220 }}
              >
                <MenuItem value="">Seleccione cuenta…</MenuItem>
                {cuentasBancariasDoc.map((c: CuentaBancariaEmpresa) => (
                  <MenuItem key={c.id_cuenta_bancaria} value={c.id_cuenta_bancaria}>
                    {c.nombre_banco} — {c.numero_cuenta}
                  </MenuItem>
                ))}
              </TextField>
            </Stack>
          </Paper>
          <DataTable
            columns={[
              { key: 'emp', header: 'Empleado', render: (l: LiquidacionEmpleado) => `${l.empleado_nombre} (${l.empleado_cedula})` },
              { key: 'egreso', header: 'Egreso', render: (l: LiquidacionEmpleado) => `${l.fecha_egreso} (${l.motivo_egreso})` },
              { key: 'reg', header: 'Régimen', render: (l: LiquidacionEmpleado) => l.regimen_aplicado },
              { key: 'neto', header: 'Neto a pagar', align: 'right', render: (l: LiquidacionEmpleado) => toFixedStr(l.neto_pagar) },
              { key: 'estado', header: 'Estado', render: (l: LiquidacionEmpleado) => <StatusChip value={l.estado} /> },
              {
                key: 'acc',
                header: 'Acciones',
                render: (l: LiquidacionEmpleado) => (
                  <Stack direction="row" spacing={1}>
                    {l.estado === 'BORRADOR' && (
                      <Button size="small" color="success" onClick={() => aprobarLiquidacion.mutate(l.id_liquidacion)}>
                        Aprobar
                      </Button>
                    )}
                    {l.estado === 'APROBADA' && (
                      <Button
                        size="small"
                        variant="contained"
                        disabled={!cuentaPagoDocId}
                        onClick={() => pagarLiquidacion.mutate(l.id_liquidacion)}
                      >
                        Pagar
                      </Button>
                    )}
                  </Stack>
                ),
              },
            ]}
            rows={liquidaciones}
            getRowKey={(l) => l.id_liquidacion}
            loading={cargandoLiq}
            emptyMessage="Sin liquidaciones registradas."
          />
        </Stack>
      )}

      {/* Diálogo Ficha Dual */}
      <Dialog open={fichaDialogOpen} onClose={() => setFichaDialogOpen(false)} fullWidth maxWidth="sm">
        <DialogTitle>{editandoFicha ? 'Editar ficha dual' : 'Nueva ficha salarial dual'}</DialogTitle>
        <DialogContent>
          <Stack spacing={2} sx={{ mt: 1 }}>
            {fichaError && (
              <Alert severity="error" onClose={() => setFichaError('')}>
                {fichaError}
              </Alert>
            )}
            <TextField
              select
              label="Empleado"
              value={fichaForm.id_empleado}
              onChange={(e) => setFichaForm((f) => ({ ...f, id_empleado: e.target.value }))}
              disabled={Boolean(editandoFicha)}
              fullWidth
            >
              {empleados.map((e) => (
                <MenuItem key={e.id} value={String(e.id)}>
                  {e.nombre} {e.apellido} ({e.cedula})
                </MenuItem>
              ))}
            </TextField>
            <Stack direction="row" spacing={1}>
              <TextField
                label="Salario formal (Bs)"
                value={fichaForm.salario_base_formal_ves}
                onChange={(e) => setFichaForm((f) => ({ ...f, salario_base_formal_ves: e.target.value }))}
                fullWidth
              />
              <TextField
                label="Cestaticket mensual (Bs)"
                value={fichaForm.cestaticket_mensual_ves}
                onChange={(e) => setFichaForm((f) => ({ ...f, cestaticket_mensual_ves: e.target.value }))}
                fullWidth
              />
            </Stack>
            <Stack direction="row" spacing={1}>
              <TextField
                label="Paquete objetivo (USD)"
                value={fichaForm.paquete_objetivo_mensual}
                onChange={(e) => setFichaForm((f) => ({ ...f, paquete_objetivo_mensual: e.target.value }))}
                fullWidth
              />
              <TextField
                label="Bono fijo gerencial"
                value={fichaForm.bono_fijo_gerencial}
                onChange={(e) => setFichaForm((f) => ({ ...f, bono_fijo_gerencial: e.target.value }))}
                fullWidth
              />
            </Stack>
            <Stack direction="row" spacing={1}>
              <TextField
                select
                label="Canal gerencial"
                value={fichaForm.canal_pago_gerencial}
                onChange={(e) => setFichaForm((f) => ({ ...f, canal_pago_gerencial: e.target.value as CanalPagoNomina }))}
                fullWidth
              >
                {CANALES_PAGO.map((c) => (
                  <MenuItem key={c.value} value={c.value}>
                    {c.label}
                  </MenuItem>
                ))}
              </TextField>
              <TextField
                label="Referencia canal gerencial"
                value={fichaForm.referencia_pago_gerencial}
                onChange={(e) => setFichaForm((f) => ({ ...f, referencia_pago_gerencial: e.target.value }))}
                fullWidth
              />
            </Stack>
            <Stack direction="row" spacing={1}>
              <TextField
                label="Banco formal"
                value={fichaForm.banco_formal}
                onChange={(e) => setFichaForm((f) => ({ ...f, banco_formal: e.target.value }))}
                fullWidth
              />
              <TextField
                label="Cuenta formal"
                value={fichaForm.cuenta_bancaria_formal}
                onChange={(e) => setFichaForm((f) => ({ ...f, cuenta_bancaria_formal: e.target.value }))}
                fullWidth
              />
            </Stack>
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setFichaDialogOpen(false)}>Cancelar</Button>
          <Button variant="contained" onClick={handleGuardarFicha} disabled={guardarFicha.isPending}>
            Guardar ficha
          </Button>
        </DialogActions>
      </Dialog>

      {/* Diálogo Préstamo */}
      <Dialog open={prestamoDialogOpen} onClose={() => setPrestamoDialogOpen(false)} fullWidth maxWidth="sm">
        <DialogTitle>Nuevo préstamo a empleado</DialogTitle>
        <DialogContent>
          <Stack spacing={2} sx={{ mt: 1 }}>
            {prestamoError && (
              <Alert severity="error" onClose={() => setPrestamoError('')}>
                {prestamoError}
              </Alert>
            )}
            <TextField
              select
              label="Empleado préstamo"
              value={prestamoForm.id_empleado}
              onChange={(e) => setPrestamoForm((f) => ({ ...f, id_empleado: e.target.value }))}
              fullWidth
            >
              {empleados.map((e) => (
                <MenuItem key={e.id} value={String(e.id)}>
                  {e.nombre} {e.apellido}
                </MenuItem>
              ))}
            </TextField>
            <Stack direction="row" spacing={1}>
              <TextField
                select
                label="Ámbito de descuento"
                value={prestamoForm.ambito_descuento}
                onChange={(e) => setPrestamoForm((f) => ({ ...f, ambito_descuento: e.target.value as AmbitoNomina }))}
                fullWidth
              >
                <MenuItem value="GERENCIAL">Gerencial (USD)</MenuItem>
                <MenuItem value="FISCAL">Fiscal (Bs)</MenuItem>
              </TextField>
              <TextField
                label="Fecha otorgamiento"
                type="date"
                value={prestamoForm.fecha_otorgamiento}
                onChange={(e) => setPrestamoForm((f) => ({ ...f, fecha_otorgamiento: e.target.value }))}
                slotProps={{ inputLabel: { shrink: true } }}
                fullWidth
              />
            </Stack>
            <Stack direction="row" spacing={1}>
              <TextField
                label="Monto principal"
                value={prestamoForm.monto_principal}
                onChange={(e) => setPrestamoForm((f) => ({ ...f, monto_principal: e.target.value }))}
                fullWidth
              />
              <TextField
                label="Cuotas totales"
                type="number"
                value={prestamoForm.cuotas_totales}
                onChange={(e) => setPrestamoForm((f) => ({ ...f, cuotas_totales: e.target.value }))}
                fullWidth
              />
              <TextField
                label="Monto cuota"
                value={prestamoForm.monto_cuota}
                onChange={(e) => setPrestamoForm((f) => ({ ...f, monto_cuota: e.target.value }))}
                fullWidth
              />
            </Stack>
            <TextField
              label="Observaciones"
              value={prestamoForm.observaciones}
              onChange={(e) => setPrestamoForm((f) => ({ ...f, observaciones: e.target.value }))}
              fullWidth
            />
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setPrestamoDialogOpen(false)}>Cancelar</Button>
          <Button variant="contained" onClick={() => crearPrestamo.mutate()} disabled={!prestamoForm.id_empleado || crearPrestamo.isPending}>
            Guardar préstamo
          </Button>
        </DialogActions>
      </Dialog>
    </PageContainer>
  );
}
