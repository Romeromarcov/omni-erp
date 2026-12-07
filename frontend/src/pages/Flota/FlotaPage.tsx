/**
 * Micro-app Flota Patrimonial (Plan 10 · PR-10.11).
 *
 * 5 pestañas operables standalone o integradas con TMS, RRHH, Gastos y Contabilidad:
 *   0. TCO y Alertas (KPIs operativos, costos por km, alertas y botón Evaluar Vencimientos)
 *   1. Unidades Patrimoniales (CRUD + Odómetro + Asignar Conductor + vínculo opcional TMS/CC)
 *   2. Combustible (km/L) (Registro de cargas + detección anomalías + Gasto contable opcional)
 *   3. Mantenimiento (Preventivo/Correctivo + Iniciar/Completar/Cancelar + Gasto contable)
 *   4. Documentos VE e Historial (RCV, Casco, SADA, RACDA, INTT, Trimestre + historial asignaciones/odómetro)
 */
import { useMemo, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  Alert,
  Box,
  Button,
  Checkbox,
  Chip,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  FormControlLabel,
  MenuItem,
  Paper,
  Stack,
  Tab,
  Tabs,
  TextField,
  Typography,
} from '@mui/material';
import AddOutlined from '@mui/icons-material/AddOutlined';
import BuildOutlined from '@mui/icons-material/BuildOutlined';
import DirectionsCarOutlined from '@mui/icons-material/DirectionsCarOutlined';
import LocalGasStationOutlined from '@mui/icons-material/LocalGasStationOutlined';
import PersonAddOutlined from '@mui/icons-material/PersonAddOutlined';
import RefreshOutlined from '@mui/icons-material/RefreshOutlined';
import SpeedOutlined from '@mui/icons-material/SpeedOutlined';
import VerifiedUserOutlined from '@mui/icons-material/VerifiedUserOutlined';
import { DataTable, KpiCard, PageContainer, PageHeader, StatusChip } from '../../components/ui';
import type { Column } from '../../components/ui';
import {
  flotaService,
  type AmbitoFlota,
  type CargaCombustible,
  type DocumentoVehiculo,
  type EstadoMantenimientoFlota,
  type EstadoUnidadFlota,
  type HistorialAsignacionConductor,
  type LecturaOdometro,
  type MantenimientoVehiculo,
  type TcoUnidadItem,
  type TipoCombustibleFlota,
  type TipoDocumentoVehiculo,
  type TipoMantenimientoFlota,
  type TipoUnidadFlota,
  type UnidadFlota,
  type UnidadFlotaPayload,
} from '../../services/flotaService';
import { tmsService } from '../../services/tmsService';
import { contabilidadService } from '../../services/contabilidadService';
import { proveedoresService } from '../../services/proveedoresService';
import { rrhhService } from '../../services/rrhhService';
import { flotaKeys, tmsKeys } from '../../lib/queryKeys';
import { newIdempotencyKey } from '../../lib/idempotency';
import { mutationRetry } from '../../lib/queryClient';
import { toFixedStr } from '../../lib/decimal';
import { getEmpresaId } from '../../utils/empresa';
import { mensajeDeError } from '../../utils/api';
import { useSnackbar } from '../../contexts/feedbackTypes';

const TIPOS_UNIDAD: TipoUnidadFlota[] = [
  'SEDAN',
  'PICKUP',
  'PANEL',
  'CAMION_350',
  'CAMION_750',
  'GANDOLA',
  'MOTO',
  'MAQUINARIA',
  'OTRO',
];
const TIPOS_COMBUSTIBLE: TipoCombustibleFlota[] = ['GASOLINA', 'DIESEL', 'GAS_GNV', 'ELECTRICO', 'HIBRIDO'];
const ESTADOS_UNIDAD: EstadoUnidadFlota[] = ['ACTIVA', 'EN_MANTENIMIENTO', 'INACTIVA', 'DESINCORPORADA'];
const TIPOS_MANT: TipoMantenimientoFlota[] = ['PREVENTIVO', 'CORRECTIVO', 'INSPECCION', 'CAUCHO_BATERIA'];
const ESTADOS_MANT: EstadoMantenimientoFlota[] = ['PROGRAMADO', 'EN_TALLER', 'COMPLETADO', 'CANCELADO'];
const TIPOS_DOC: TipoDocumentoVehiculo[] = [
  'RCV',
  'SEGURO_CASCO',
  'TRIMESTRE_MUNICIPAL',
  'CERTIFICADO_CIRCULACION',
  'PERMISO_SADA',
  'PERMISO_RACDA',
  'INSPECCION_INTT',
  'OTRO',
];

const FLOTA_COLOR_MAP = {
  activa: 'success',
  en_mantenimiento: 'warning',
  inactiva: 'default',
  desincorporada: 'error',
  programado: 'info',
  en_taller: 'warning',
  completado: 'success',
  cancelado: 'default',
  vigente: 'success',
  por_vencer: 'warning',
  vencido: 'error',
  renovado: 'info',
} as const;

function hoyIso(): string {
  return new Date().toISOString().slice(0, 10);
}

export default function FlotaPage() {
  const empresaId = getEmpresaId();
  const queryClient = useQueryClient();
  const snackbar = useSnackbar();
  const showSuccess = snackbar.success;
  const showError = snackbar.error;

  const [tab, setTab] = useState(0);
  const [pageError, setPageError] = useState('');

  // Filtros
  const [searchUnidad, setSearchUnidad] = useState('');
  const [filtroEstadoUnidad, setFiltroEstadoUnidad] = useState('');
  const [tcoDesde, setTcoDesde] = useState('');
  const [tcoHasta, setTcoHasta] = useState('');
  const [filtroSoloAlertasComb, setFiltroSoloAlertasComb] = useState(false);
  const [filtroEstadoMant, setFiltroEstadoMant] = useState('');

  // Modal Unidad
  const [unidadDlgOpen, setUnidadDlgOpen] = useState(false);
  const [unidadEdit, setUnidadEdit] = useState<UnidadFlota | null>(null);
  const [uCodigo, setUCodigo] = useState('');
  const [uPlaca, setUPlaca] = useState('');
  const [uMarca, setUMarca] = useState('');
  const [uModelo, setUModelo] = useState('');
  const [uAnio, setUAnio] = useState('2024');
  const [uTipo, setUTipo] = useState<TipoUnidadFlota>('PANEL');
  const [uComb, setUComb] = useState<TipoCombustibleFlota>('GASOLINA');
  const [uOdo, setUOdo] = useState('0.00');
  const [uTanque, setUTanque] = useState('60.00');
  const [uRend, setURend] = useState('8.00');
  const [uCostoAdq, setUCostoAdq] = useState('0.00');
  const [uIntervalo, setUIntervalo] = useState('5000');
  const [uVehTms, setUVehTms] = useState('');
  const [uCentroCosto, setUCentroCosto] = useState('');
  const [uErr, setUErr] = useState('');

  // Modal Odómetro
  const [odoDlgOpen, setOdoDlgOpen] = useState(false);
  const [odoUnidad, setOdoUnidad] = useState<UnidadFlota | null>(null);
  const [odoKm, setOdoKm] = useState('');
  const [odoObs, setOdoObs] = useState('');
  const [odoErr, setOdoErr] = useState('');

  // Modal Asignar Conductor
  const [asigDlgOpen, setAsigDlgOpen] = useState(false);
  const [asigUnidad, setAsigUnidad] = useState<UnidadFlota | null>(null);
  const [asigNombre, setAsigNombre] = useState('');
  const [asigCedula, setAsigCedula] = useState('');
  const [asigEmpleadoId, setAsigEmpleadoId] = useState<string>('');
  const [asigCondTmsId, setAsigCondTmsId] = useState<string>('');
  const [asigObs, setAsigObs] = useState('');
  const [asigErr, setAsigErr] = useState('');

  // Modal Combustible
  const [combDlgOpen, setCombDlgOpen] = useState(false);
  const [cUnidadId, setCUnidadId] = useState('');
  const [cFecha, setCFecha] = useState(hoyIso());
  const [cLitros, setCLitros] = useState('40.00');
  const [cMontoUsd, setCMontoUsd] = useState('20.00');
  const [cOdo, setCOdo] = useState('');
  const [cEstacion, setCEstacion] = useState('');
  const [cComprobante, setCComprobante] = useState('');
  const [cAmbito, setCAmbito] = useState<AmbitoFlota>('FISCAL');
  const [cGenGasto, setCGenGasto] = useState(true);
  const [cAprobarGasto, setCAprobarGasto] = useState(false);
  const [cErr, setCErr] = useState('');

  // Modal Crear Mantenimiento
  const [mantDlgOpen, setMantDlgOpen] = useState(false);
  const [mUnidadId, setMUnidadId] = useState('');
  const [mTipo, setMTipo] = useState<TipoMantenimientoFlota>('PREVENTIVO');
  const [mTitulo, setMTitulo] = useState('');
  const [mFechaProg, setMFechaProg] = useState(hoyIso());
  const [mTaller, setMTaller] = useState('');
  const [mAmbito, setMAmbito] = useState<AmbitoFlota>('FISCAL');
  const [mProvId, setMProvId] = useState('');
  const [mErr, setMErr] = useState('');

  // Modal Completar Mantenimiento
  const [compDlgOpen, setCompDlgOpen] = useState(false);
  const [compMant, setCompMant] = useState<MantenimientoVehiculo | null>(null);
  const [compOdo, setCompOdo] = useState('');
  const [compMo, setCompMo] = useState('0.00');
  const [compRep, setCompRep] = useState('0.00');
  const [compFactura, setCompFactura] = useState('');
  const [compGenGasto, setCompGenGasto] = useState(true);
  const [compAprobarGasto, setCompAprobarGasto] = useState(false);
  const [compErr, setCompErr] = useState('');

  // Modal Documento
  const [docDlgOpen, setDocDlgOpen] = useState(false);
  const [dUnidadId, setDUnidadId] = useState('');
  const [dTipo, setDTipo] = useState<TipoDocumentoVehiculo>('RCV');
  const [dNumero, setDNumero] = useState('');
  const [dEntidad, setDEntidad] = useState('');
  const [dVence, setDVence] = useState(hoyIso());
  const [dDiasAlerta, setDDiasAlerta] = useState('30');
  const [dPrima, setDPrima] = useState('0.00');
  const [dErr, setDErr] = useState('');

  // Queries principales
  const {
    data: tcoResumen,
    isLoading: cargandoTco,
    isError: errorTco,
    error: errTco,
  } = useQuery({
    queryKey: flotaKeys.tcoResumen(empresaId, tcoDesde || null, tcoHasta || null),
    queryFn: () =>
      flotaService.getTcoResumen({
        fecha_desde: tcoDesde || undefined,
        fecha_hasta: tcoHasta || undefined,
      }),
  });

  const { data: unidades = [], isLoading: cargandoUnidades } = useQuery({
    queryKey: flotaKeys.unidades(empresaId, filtroEstadoUnidad || null, searchUnidad || null),
    queryFn: () =>
      flotaService.listUnidades({
        estado: filtroEstadoUnidad || undefined,
        search: searchUnidad || undefined,
      }),
  });

  const { data: cargas = [], isLoading: cargandoCargas } = useQuery({
    queryKey: flotaKeys.combustible(empresaId, null, filtroSoloAlertasComb),
    queryFn: () =>
      flotaService.listCargasCombustible({
        alerta_consumo: filtroSoloAlertasComb ? 'true' : undefined,
      }),
  });

  const { data: mantenimientos = [], isLoading: cargandoMants } = useQuery({
    queryKey: flotaKeys.mantenimientos(empresaId, null, filtroEstadoMant || null),
    queryFn: () =>
      flotaService.listMantenimientos({
        estado: filtroEstadoMant || undefined,
      }),
  });

  const { data: documentos = [], isLoading: cargandoDocs } = useQuery({
    queryKey: flotaKeys.documentos(empresaId),
    queryFn: () => flotaService.listDocumentos(),
  });

  const { data: asignaciones = [] } = useQuery({
    queryKey: flotaKeys.asignaciones(empresaId),
    queryFn: () => flotaService.listAsignaciones(),
  });

  const { data: lecturas = [] } = useQuery({
    queryKey: flotaKeys.odometro(empresaId),
    queryFn: () => flotaService.listLecturasOdometro(),
  });

  // Selectores de integración opcional (degradación limpia si no están activos)
  const { data: vehiculosTms = [] } = useQuery({
    queryKey: tmsKeys.vehiculos(),
    queryFn: () => tmsService.vehiculos.list(),
    retry: false,
  });

  const { data: conductoresTms = [] } = useQuery({
    queryKey: tmsKeys.conductores(),
    queryFn: () => tmsService.conductores.list(),
    retry: false,
  });

  const { data: centrosCosto = [] } = useQuery({
    queryKey: ['flota', 'centros-costo', empresaId],
    queryFn: () => contabilidadService.listCentrosCosto(),
    retry: false,
  });

  const { data: proveedores = [] } = useQuery({
    queryKey: ['flota', 'proveedores', empresaId],
    queryFn: () => proveedoresService.getAll({ empresa: empresaId ?? undefined }),
    retry: false,
  });

  const { data: empleados = [] } = useQuery({
    queryKey: ['flota', 'empleados', empresaId],
    queryFn: () => (empresaId ? rrhhService.getEmpleadosDeEmpresa(empresaId) : Promise.resolve([])),
    enabled: Boolean(empresaId),
    retry: false,
  });

  const invalidateFlota = () => {
    void queryClient.invalidateQueries({ queryKey: flotaKeys.all() });
  };

  // Mutaciones
  const guardarUnidad = useMutation({
    mutationFn: (payload: UnidadFlotaPayload) =>
      unidadEdit
        ? flotaService.updateUnidad(unidadEdit.id_unidad, payload)
        : flotaService.createUnidad(payload),
    onSuccess: () => {
      invalidateFlota();
      setUnidadDlgOpen(false);
      setUnidadEdit(null);
      setUErr('');
      showSuccess(unidadEdit ? 'Unidad de flota actualizada.' : 'Unidad de flota registrada.');
    },
    onError: (e) => setUErr(mensajeDeError(e, 'No se pudo guardar la unidad de flota.')),
  });

  const eliminarUnidad = useMutation({
    mutationFn: (id: string) => flotaService.deleteUnidad(id),
    onSuccess: () => {
      invalidateFlota();
      showSuccess('Unidad desactivada.');
    },
    onError: (e) => {
      const msg = mensajeDeError(e, 'No se pudo desactivar la unidad.');
      setPageError(msg);
      showError(msg);
    },
  });

  const registrarOdometroMut = useMutation({
    mutationFn: ({
      idUnidad,
      odometroKm,
      obs,
      idempotencyKey,
    }: {
      idUnidad: string;
      odometroKm: string;
      obs: string;
      idempotencyKey: string;
    }) =>
      flotaService.registrarOdometro(
        idUnidad,
        { odometro_km: odometroKm, origen: 'MANUAL', observaciones: obs },
        idempotencyKey,
      ),
    retry: mutationRetry,
    onSuccess: () => {
      invalidateFlota();
      setOdoDlgOpen(false);
      setOdoUnidad(null);
      setOdoKm('');
      setOdoObs('');
      setOdoErr('');
      showSuccess('Lectura de odómetro registrada.');
    },
    onError: (e) => setOdoErr(mensajeDeError(e, 'No se pudo registrar el odómetro.')),
  });

  const asignarConductorMut = useMutation({
    mutationFn: (vars: {
      idUnidad: string;
      conductor_nombre?: string;
      conductor_cedula?: string;
      id_empleado?: number | null;
      id_conductor_tms?: string | null;
      observaciones?: string;
      idempotencyKey: string;
    }) => {
      const { idUnidad, idempotencyKey, ...body } = vars;
      return flotaService.asignarConductor(idUnidad, body, idempotencyKey);
    },
    retry: mutationRetry,
    onSuccess: () => {
      invalidateFlota();
      setAsigDlgOpen(false);
      setAsigUnidad(null);
      setAsigNombre('');
      setAsigCedula('');
      setAsigEmpleadoId('');
      setAsigCondTmsId('');
      setAsigObs('');
      setAsigErr('');
      showSuccess('Conductor asignado a la unidad.');
    },
    onError: (e) => setAsigErr(mensajeDeError(e, 'No se pudo asignar el conductor.')),
  });

  const crearCargaCombMut = useMutation({
    mutationFn: () =>
      flotaService.createCargaCombustible({
        id_unidad: cUnidadId,
        fecha_carga: cFecha,
        litros: cLitros,
        monto_total_usd: cMontoUsd,
        odometro_km: cOdo,
        estacion_servicio: cEstacion,
        numero_comprobante: cComprobante,
        ambito: cAmbito,
        generar_gasto: cGenGasto,
        aprobar_gasto_auto: cGenGasto ? cAprobarGasto : false,
      }),
    onSuccess: (res) => {
      invalidateFlota();
      setCombDlgOpen(false);
      setCErr('');
      setCEstacion('');
      setCComprobante('');
      if (res.alerta_consumo) {
        showError(`Carga guardada con alerta: ${res.motivo_alerta}`);
      } else {
        showSuccess('Carga de combustible registrada.');
      }
    },
    onError: (e) => setCErr(mensajeDeError(e, 'No se pudo registrar la carga de combustible.')),
  });

  const crearMantMut = useMutation({
    mutationFn: () =>
      flotaService.createMantenimiento({
        id_unidad: mUnidadId,
        tipo: mTipo,
        titulo: mTitulo,
        fecha_programada: mFechaProg,
        taller_externo: mTaller,
        ambito: mAmbito,
        id_proveedor: mProvId || null,
      }),
    onSuccess: () => {
      invalidateFlota();
      setMantDlgOpen(false);
      setMTitulo('');
      setMTaller('');
      setMProvId('');
      setMErr('');
      showSuccess('Mantenimiento programado.');
    },
    onError: (e) => setMErr(mensajeDeError(e, 'No se pudo programar el mantenimiento.')),
  });

  const iniciarMantMut = useMutation({
    mutationFn: ({ id, key }: { id: string; key: string }) =>
      flotaService.iniciarMantenimiento(id, key),
    retry: mutationRetry,
    onSuccess: () => {
      invalidateFlota();
      showSuccess('Mantenimiento iniciado (en taller).');
    },
    onError: (e) => setPageError(mensajeDeError(e, 'No se pudo iniciar el mantenimiento.')),
  });

  const cancelarMantMut = useMutation({
    mutationFn: ({ id, key }: { id: string; key: string }) =>
      flotaService.cancelarMantenimiento(id, key),
    retry: mutationRetry,
    onSuccess: () => {
      invalidateFlota();
      showSuccess('Mantenimiento cancelado.');
    },
    onError: (e) => setPageError(mensajeDeError(e, 'No se pudo cancelar el mantenimiento.')),
  });

  const completarMantMut = useMutation({
    mutationFn: ({ id, key }: { id: string; key: string }) =>
      flotaService.completarMantenimiento(id, {
        odometro_km: compOdo || null,
        costo_mano_obra_usd: compMo,
        costo_repuestos_usd: compRep,
        numero_factura: compFactura,
        generar_gasto: compGenGasto,
        aprobar_gasto_auto: compGenGasto ? compAprobarGasto : false,
        idempotencyKey: key,
      }),
    retry: mutationRetry,
    onSuccess: () => {
      invalidateFlota();
      setCompDlgOpen(false);
      setCompMant(null);
      setCompOdo('');
      setCompMo('0.00');
      setCompRep('0.00');
      setCompFactura('');
      setCompErr('');
      showSuccess('Mantenimiento completado.');
    },
    onError: (e) => setCompErr(mensajeDeError(e, 'No se pudo completar el mantenimiento.')),
  });

  const crearDocMut = useMutation({
    mutationFn: () =>
      flotaService.createDocumento({
        id_unidad: dUnidadId,
        tipo_documento: dTipo,
        numero_documento: dNumero,
        entidad_emisora: dEntidad,
        fecha_vencimiento: dVence,
        dias_alerta_previa: Number(dDiasAlerta) || 30,
        costo_prima_usd: dPrima || '0.00',
      }),
    onSuccess: () => {
      invalidateFlota();
      setDocDlgOpen(false);
      setDNumero('');
      setDEntidad('');
      setDPrima('0.00');
      setDErr('');
      showSuccess('Documento / póliza registrado.');
    },
    onError: (e) => setDErr(mensajeDeError(e, 'No se pudo registrar el documento.')),
  });

  const evaluarVencMut = useMutation({
    mutationFn: (key: string) => flotaService.evaluarVencimientos(undefined, key),
    retry: mutationRetry,
    onSuccess: (res) => {
      invalidateFlota();
      showSuccess(
        `Documentos evaluados: ${res.evaluados} (${res.vencidos} vencidos, ${res.por_vencer} por vencer).`,
      );
    },
    onError: (e) => setPageError(mensajeDeError(e, 'Error evaluando vencimientos.')),
  });

  const resetUnidadForm = (u?: UnidadFlota | null) => {
    setUnidadEdit(u ?? null);
    setUCodigo(u?.codigo ?? '');
    setUPlaca(u?.placa ?? '');
    setUMarca(u?.marca ?? '');
    setUModelo(u?.modelo ?? '');
    setUAnio(String(u?.anio ?? 2024));
    setUTipo((u?.tipo_unidad as TipoUnidadFlota) ?? 'PANEL');
    setUComb((u?.tipo_combustible as TipoCombustibleFlota) ?? 'GASOLINA');
    setUOdo(u?.odometro_actual_km ?? '0.00');
    setUTanque(u?.capacidad_tanque_litros ?? '60.00');
    setURend(u?.rendimiento_esperado_kml ?? '8.00');
    setUCostoAdq(u?.costo_adquisicion_usd ?? '0.00');
    setUIntervalo(String(u?.intervalo_mantenimiento_km ?? 5000));
    setUVehTms(u?.id_vehiculo_tms ?? '');
    setUCentroCosto(u?.id_centro_costo ?? '');
    setUErr('');
  };

  const unidadesMap = useMemo(() => {
    const m = new Map<string, UnidadFlota>();
    unidades.forEach((u) => m.set(u.id_unidad, u));
    return m;
  }, [unidades]);

  const colsTco: Column<TcoUnidadItem>[] = [
    { key: 'cod', header: 'Unidad', render: (r) => `${r.codigo} (${r.placa})` },
    { key: 'mar', header: 'Marca / Modelo', render: (r) => r.marca_modelo },
    { key: 'odo', header: 'Odómetro km', align: 'right', render: (r) => toFixedStr(r.odometro_actual_km) },
    { key: 'comb', header: 'Combustible $', align: 'right', render: (r) => toFixedStr(r.costo_combustible_usd) },
    { key: 'mant', header: 'Mant. $', align: 'right', render: (r) => toFixedStr(r.costo_mantenimiento_usd) },
    { key: 'doc', header: 'Pólizas $', align: 'right', render: (r) => toFixedStr(r.costo_documentos_usd) },
    { key: 'tot', header: 'TCO Op. $', align: 'right', render: (r) => toFixedStr(r.costo_total_operativo_usd) },
    { key: 'ckm', header: '$/km', align: 'right', render: (r) => toFixedStr(r.costo_por_km_usd, 4) },
    {
      key: 'ale',
      header: 'Alertas',
      render: (r) => (
        <Stack direction="row" spacing={0.5} flexWrap="wrap">
          {r.alertas.documentos_vencidos > 0 && (
            <Chip size="small" color="error" label={`${r.alertas.documentos_vencidos} Doc. venc.`} />
          )}
          {r.alertas.documentos_por_vencer > 0 && (
            <Chip size="small" color="warning" label={`${r.alertas.documentos_por_vencer} Por vencer`} />
          )}
          {r.alertas.combustible > 0 && (
            <Chip size="small" color="warning" label={`${r.alertas.combustible} Comb.`} />
          )}
          {r.alertas.mantenimiento_vencido_km && (
            <Chip size="small" color="error" label="Mant. km venc." />
          )}
        </Stack>
      ),
    },
  ];

  const colsUnidades: Column<UnidadFlota>[] = [
    { key: 'cod', header: 'Código', render: (u) => u.codigo },
    { key: 'pla', header: 'Placa', render: (u) => u.placa },
    { key: 'mod', header: 'Vehículo', render: (u) => `${u.marca} ${u.modelo} (${u.anio})` },
    { key: 'odo', header: 'Odómetro', align: 'right', render: (u) => `${toFixedStr(u.odometro_actual_km)} km` },
    { key: 'cond', header: 'Conductor', render: (u) => u.conductor_asignado_nombre || 'Sin asignar' },
    {
      key: 'tms',
      header: 'TMS / C. Costo',
      render: (u) => u.vehiculo_tms_placa || u.centro_costo_nombre || 'Standalone',
    },
    {
      key: 'est',
      header: 'Estado',
      render: (u) => <StatusChip value={u.estado} colorMap={FLOTA_COLOR_MAP} />,
    },
    {
      key: 'acc',
      header: 'Acciones',
      render: (u) => (
        <Stack direction="row" spacing={0.5} flexWrap="wrap">
          <Button
            size="small"
            startIcon={<SpeedOutlined />}
            onClick={() => {
              setOdoUnidad(u);
              setOdoKm(u.odometro_actual_km);
              setOdoObs('');
              setOdoErr('');
              setOdoDlgOpen(true);
            }}
          >
            Odómetro
          </Button>
          <Button
            size="small"
            startIcon={<PersonAddOutlined />}
            onClick={() => {
              setAsigUnidad(u);
              setAsigNombre('');
              setAsigCedula('');
              setAsigEmpleadoId('');
              setAsigCondTmsId('');
              setAsigObs('');
              setAsigErr('');
              setAsigDlgOpen(true);
            }}
          >
            Conductor
          </Button>
          <Button
            size="small"
            onClick={() => {
              resetUnidadForm(u);
              setUnidadDlgOpen(true);
            }}
          >
            Editar
          </Button>
          <Button size="small" color="error" onClick={() => eliminarUnidad.mutate(u.id_unidad)}>
            Desactivar
          </Button>
        </Stack>
      ),
    },
  ];

  const colsCombustible: Column<CargaCombustible>[] = [
    { key: 'fec', header: 'Fecha', render: (c) => c.fecha_carga },
    { key: 'uni', header: 'Unidad', render: (c) => `${c.unidad_codigo ?? ''} (${c.unidad_placa ?? c.id_unidad})` },
    { key: 'lit', header: 'Litros', align: 'right', render: (c) => toFixedStr(c.litros) },
    { key: 'usd', header: 'Monto USD', align: 'right', render: (c) => toFixedStr(c.monto_total_usd) },
    { key: 'kmr', header: 'Km Rec.', align: 'right', render: (c) => (c.km_recorridos ? toFixedStr(c.km_recorridos) : '—') },
    { key: 'kml', header: 'km/L', align: 'right', render: (c) => (c.rendimiento_kml ? toFixedStr(c.rendimiento_kml) : '—') },
    { key: 'amb', header: 'Ámbito', render: (c) => c.ambito },
    {
      key: 'ale',
      header: 'Estado',
      render: (c) =>
        c.alerta_consumo ? (
          <Chip size="small" color="error" label="Alerta consumo" title={c.motivo_alerta} />
        ) : (
          <Chip size="small" color="success" label={c.id_gasto ? 'Con Gasto' : 'Normal'} />
        ),
    },
  ];

  const colsMants: Column<MantenimientoVehiculo>[] = [
    { key: 'fec', header: 'Fecha Prog.', render: (m) => m.fecha_programada },
    { key: 'uni', header: 'Unidad', render: (m) => `${m.unidad_codigo ?? ''} (${m.unidad_placa ?? m.id_unidad})` },
    { key: 'tip', header: 'Tipo', render: (m) => m.tipo },
    { key: 'tit', header: 'Título', render: (m) => m.titulo },
    { key: 'cos', header: 'Total USD', align: 'right', render: (m) => toFixedStr(m.costo_total_usd) },
    { key: 'est', header: 'Estado', render: (m) => <StatusChip value={m.estado} colorMap={FLOTA_COLOR_MAP} /> },
    {
      key: 'acc',
      header: 'Acciones',
      render: (m) => (
        <Stack direction="row" spacing={0.5}>
          {m.estado === 'PROGRAMADO' && (
            <Button
              size="small"
              variant="outlined"
              disabled={iniciarMantMut.isPending}
              onClick={() => iniciarMantMut.mutate({ id: m.id_mantenimiento, key: newIdempotencyKey() })}
            >
              Iniciar
            </Button>
          )}
          {(m.estado === 'PROGRAMADO' || m.estado === 'EN_TALLER') && (
            <>
              <Button
                size="small"
                variant="contained"
                onClick={() => {
                  const u = unidadesMap.get(m.id_unidad);
                  setCompMant(m);
                  setCompOdo(u?.odometro_actual_km ?? '');
                  setCompMo(m.costo_mano_obra_usd);
                  setCompRep(m.costo_repuestos_usd);
                  setCompFactura(m.numero_factura);
                  setCompErr('');
                  setCompDlgOpen(true);
                }}
              >
                Completar
              </Button>
              <Button
                size="small"
                color="error"
                disabled={cancelarMantMut.isPending}
                onClick={() => cancelarMantMut.mutate({ id: m.id_mantenimiento, key: newIdempotencyKey() })}
              >
                Cancelar
              </Button>
            </>
          )}
        </Stack>
      ),
    },
  ];

  const colsDocs: Column<DocumentoVehiculo>[] = [
    { key: 'uni', header: 'Unidad', render: (d) => `${d.unidad_codigo ?? ''} (${d.unidad_placa ?? d.id_unidad})` },
    { key: 'tip', header: 'Documento VE', render: (d) => d.tipo_documento },
    { key: 'num', header: 'Número', render: (d) => d.numero_documento },
    { key: 'ent', header: 'Entidad', render: (d) => d.entidad_emisora || '—' },
    { key: 'ven', header: 'Vence', render: (d) => d.fecha_vencimiento },
    { key: 'pri', header: 'Prima USD', align: 'right', render: (d) => toFixedStr(d.costo_prima_usd) },
    { key: 'est', header: 'Estado', render: (d) => <StatusChip value={d.estado} colorMap={FLOTA_COLOR_MAP} /> },
  ];

  const colsAsig: Column<HistorialAsignacionConductor>[] = [
    { key: 'uni', header: 'Unidad', render: (a) => `${a.unidad_codigo ?? ''} (${a.unidad_placa ?? a.id_unidad})` },
    { key: 'con', header: 'Conductor', render: (a) => `${a.conductor_nombre} (${a.conductor_cedula || 'S/C'})` },
    { key: 'ini', header: 'Inicio', render: (a) => a.fecha_inicio.slice(0, 10) },
    { key: 'vig', header: 'Vigente', render: (a) => <StatusChip value={a.vigente} label={a.vigente ? 'Vigente' : 'Cerrada'} /> },
  ];

  const colsLecturas: Column<LecturaOdometro>[] = [
    { key: 'uni', header: 'Unidad', render: (l) => `${l.unidad_codigo ?? ''} (${l.unidad_placa ?? l.id_unidad})` },
    { key: 'km', header: 'Odómetro', align: 'right', render: (l) => `${toFixedStr(l.odometro_km)} km` },
    { key: 'ori', header: 'Origen', render: (l) => l.origen },
    { key: 'fec', header: 'Fecha', render: (l) => l.fecha_lectura.slice(0, 10) },
  ];

  return (
    <PageContainer>
      <PageHeader
        title="Flota Patrimonial"
        subtitle="Micro-app autónoma o integrada a TMS, RRHH y Gastos: unidades, odómetro, combustible km/L, mantenimiento, documentos VE y TCO."
        actions={
          <Button variant="outlined" startIcon={<RefreshOutlined />} onClick={invalidateFlota}>
            Refrescar
          </Button>
        }
      />

      {(pageError || errorTco) && (
        <Alert severity="error" sx={{ mb: 2 }} onClose={() => setPageError('')}>
          {pageError || mensajeDeError(errTco, 'No se pudo cargar la información de Flota.')}
        </Alert>
      )}

      <Paper variant="outlined" sx={{ mb: 3 }}>
        <Tabs value={tab} onChange={(_, v: number) => setTab(v)} variant="scrollable" scrollButtons="auto">
          <Tab label="TCO y Alertas" />
          <Tab label="Unidades" />
          <Tab label="Combustible (km/L)" />
          <Tab label="Mantenimiento" />
          <Tab label="Documentos VE e Historial" />
        </Tabs>
      </Paper>

      {tab === 0 && (
        <Stack spacing={3}>
          <Box
            sx={{
              display: 'grid',
              gridTemplateColumns: { xs: '1fr 1fr', md: 'repeat(5, 1fr)' },
              gap: 2,
            }}
          >
            <KpiCard label="Unidades" value={tcoResumen?.total_unidades ?? 0} tone="brand" />
            <KpiCard label="Combustible USD" value={`$ ${toFixedStr(tcoResumen?.costo_combustible_usd ?? '0')}`} tone="tint" />
            <KpiCard label="Mantenimiento USD" value={`$ ${toFixedStr(tcoResumen?.costo_mantenimiento_usd ?? '0')}`} tone="warning" />
            <KpiCard label="TCO Operativo USD" value={`$ ${toFixedStr(tcoResumen?.costo_total_operativo_usd ?? '0')}`} tone="success" />
            <KpiCard
              label="Alertas activas"
              value={
                (tcoResumen?.alertas_totales.documentos_vencidos ?? 0) +
                (tcoResumen?.alertas_totales.documentos_por_vencer ?? 0) +
                (tcoResumen?.alertas_totales.combustible ?? 0) +
                (tcoResumen?.alertas_totales.mantenimiento_vencido_km ?? 0)
              }
              tone="error"
            />
          </Box>

          <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2} justifyContent="space-between" alignItems="center">
            <Stack direction="row" spacing={2}>
              <TextField size="small" type="date" label="Desde" InputLabelProps={{ shrink: true }} value={tcoDesde} onChange={(e) => setTcoDesde(e.target.value)} />
              <TextField size="small" type="date" label="Hasta" InputLabelProps={{ shrink: true }} value={tcoHasta} onChange={(e) => setTcoHasta(e.target.value)} />
            </Stack>
            <Button
              variant="contained"
              startIcon={<VerifiedUserOutlined />}
              disabled={evaluarVencMut.isPending}
              onClick={() => evaluarVencMut.mutate(newIdempotencyKey())}
            >
              Evaluar vencimientos VE
            </Button>
          </Stack>

          <DataTable
            columns={colsTco}
            rows={tcoResumen?.unidades ?? []}
            getRowKey={(r) => r.id_unidad}
            loading={cargandoTco}
            emptyMessage="Sin unidades de flota registradas."
          />
        </Stack>
      )}

      {tab === 1 && (
        <Stack spacing={2}>
          <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2} justifyContent="space-between">
            <Stack direction="row" spacing={2}>
              <TextField size="small" label="Buscar unidad" value={searchUnidad} onChange={(e) => setSearchUnidad(e.target.value)} />
              <TextField
                select
                size="small"
                label="Estado"
                value={filtroEstadoUnidad}
                onChange={(e) => setFiltroEstadoUnidad(e.target.value)}
                sx={{ minWidth: 180 }}
              >
                <MenuItem value="">Todos</MenuItem>
                {ESTADOS_UNIDAD.map((e) => (
                  <MenuItem key={e} value={e}>
                    {e}
                  </MenuItem>
                ))}
              </TextField>
            </Stack>
            <Button
              variant="contained"
              startIcon={<DirectionsCarOutlined />}
              onClick={() => {
                resetUnidadForm(null);
                setUnidadDlgOpen(true);
              }}
            >
              Nueva unidad
            </Button>
          </Stack>
          <DataTable
            columns={colsUnidades}
            rows={unidades}
            getRowKey={(u) => u.id_unidad}
            loading={cargandoUnidades}
            emptyMessage="Sin unidades registradas."
          />
        </Stack>
      )}

      {tab === 2 && (
        <Stack spacing={2}>
          <Stack direction="row" justifyContent="space-between" alignItems="center">
            <FormControlLabel
              control={<Checkbox checked={filtroSoloAlertasComb} onChange={(e) => setFiltroSoloAlertasComb(e.target.checked)} />}
              label="Solo alertas de consumo anómalo"
            />
            <Button
              variant="contained"
              startIcon={<LocalGasStationOutlined />}
              disabled={unidades.length === 0}
              onClick={() => {
                const primera = unidades[0];
                setCUnidadId(primera?.id_unidad ?? '');
                setCOdo(primera?.odometro_actual_km ?? '0.00');
                setCErr('');
                setCombDlgOpen(true);
              }}
            >
              Registrar carga combustible
            </Button>
          </Stack>
          <DataTable
            columns={colsCombustible}
            rows={cargas}
            getRowKey={(c) => c.id_carga}
            loading={cargandoCargas}
            emptyMessage="Sin cargas de combustible."
          />
        </Stack>
      )}

      {tab === 3 && (
        <Stack spacing={2}>
          <Stack direction="row" justifyContent="space-between" alignItems="center">
            <TextField
              select
              size="small"
              label="Estado mantenimiento"
              value={filtroEstadoMant}
              onChange={(e) => setFiltroEstadoMant(e.target.value)}
              sx={{ minWidth: 200 }}
            >
              <MenuItem value="">Todos</MenuItem>
              {ESTADOS_MANT.map((e) => (
                <MenuItem key={e} value={e}>
                  {e}
                </MenuItem>
              ))}
            </TextField>
            <Button
              variant="contained"
              startIcon={<BuildOutlined />}
              disabled={unidades.length === 0}
              onClick={() => {
                setMUnidadId(unidades[0]?.id_unidad ?? '');
                setMErr('');
                setMantDlgOpen(true);
              }}
            >
              Programar mantenimiento
            </Button>
          </Stack>
          <DataTable
            columns={colsMants}
            rows={mantenimientos}
            getRowKey={(m) => m.id_mantenimiento}
            loading={cargandoMants}
            emptyMessage="Sin mantenimientos registrados."
          />
        </Stack>
      )}

      {tab === 4 && (
        <Stack spacing={3}>
          <Stack direction="row" justifyContent="space-between" alignItems="center">
            <Typography variant="h6">Pólizas y Permisos Regulatorios VE</Typography>
            <Button
              variant="contained"
              startIcon={<AddOutlined />}
              disabled={unidades.length === 0}
              onClick={() => {
                setDUnidadId(unidades[0]?.id_unidad ?? '');
                setDErr('');
                setDocDlgOpen(true);
              }}
            >
              Nuevo documento VE
            </Button>
          </Stack>
          <DataTable
            columns={colsDocs}
            rows={documentos}
            getRowKey={(d) => d.id_documento}
            loading={cargandoDocs}
            emptyMessage="Sin documentos registrados."
          />

          <Typography variant="h6">Historial de Conductores Asignados</Typography>
          <DataTable columns={colsAsig} rows={asignaciones} getRowKey={(a) => a.id_asignacion} emptyMessage="Sin asignaciones." />

          <Typography variant="h6">Bitácora de Odómetro</Typography>
          <DataTable columns={colsLecturas} rows={lecturas} getRowKey={(l) => l.id_lectura} emptyMessage="Sin lecturas." />
        </Stack>
      )}

      {/* Diálogo Unidad */}
      <Dialog open={unidadDlgOpen} onClose={() => setUnidadDlgOpen(false)} fullWidth maxWidth="sm">
        <DialogTitle>{unidadEdit ? 'Editar Unidad de Flota' : 'Nueva Unidad de Flota'}</DialogTitle>
        <DialogContent>
          <Stack spacing={2} sx={{ mt: 1 }}>
            {uErr && <Alert severity="error">{uErr}</Alert>}
            <Stack direction="row" spacing={2}>
              <TextField fullWidth label="Código" value={uCodigo} onChange={(e) => setUCodigo(e.target.value)} />
              <TextField fullWidth label="Placa" value={uPlaca} onChange={(e) => setUPlaca(e.target.value)} />
            </Stack>
            <Stack direction="row" spacing={2}>
              <TextField fullWidth label="Marca" value={uMarca} onChange={(e) => setUMarca(e.target.value)} />
              <TextField fullWidth label="Modelo" value={uModelo} onChange={(e) => setUModelo(e.target.value)} />
              <TextField label="Año" type="number" value={uAnio} onChange={(e) => setUAnio(e.target.value)} sx={{ width: 110 }} />
            </Stack>
            <Stack direction="row" spacing={2}>
              <TextField select fullWidth label="Tipo unidad" value={uTipo} onChange={(e) => setUTipo(e.target.value as TipoUnidadFlota)}>
                {TIPOS_UNIDAD.map((t) => (
                  <MenuItem key={t} value={t}>{t}</MenuItem>
                ))}
              </TextField>
              <TextField select fullWidth label="Combustible" value={uComb} onChange={(e) => setUComb(e.target.value as TipoCombustibleFlota)}>
                {TIPOS_COMBUSTIBLE.map((c) => (
                  <MenuItem key={c} value={c}>{c}</MenuItem>
                ))}
              </TextField>
            </Stack>
            <Stack direction="row" spacing={2}>
              <TextField fullWidth label="Odómetro actual (km)" value={uOdo} onChange={(e) => setUOdo(e.target.value)} />
              <TextField fullWidth label="Tanque (L)" value={uTanque} onChange={(e) => setUTanque(e.target.value)} />
              <TextField fullWidth label="Rend. esp. (km/L)" value={uRend} onChange={(e) => setURend(e.target.value)} />
            </Stack>
            <Stack direction="row" spacing={2}>
              <TextField fullWidth label="Costo adquisición USD" value={uCostoAdq} onChange={(e) => setUCostoAdq(e.target.value)} />
              <TextField fullWidth label="Intervalo mant. (km)" type="number" value={uIntervalo} onChange={(e) => setUIntervalo(e.target.value)} />
            </Stack>
            <TextField select fullWidth label="Vehículo TMS vinculado (opcional)" value={uVehTms} onChange={(e) => setUVehTms(e.target.value)}>
              <MenuItem value="">Standalone (sin vínculo TMS)</MenuItem>
              {vehiculosTms.map((v) => (
                <MenuItem key={v.id_vehiculo} value={v.id_vehiculo}>{v.placa} - {v.marca_modelo}</MenuItem>
              ))}
            </TextField>
            <TextField select fullWidth label="Centro de costo (opcional)" value={uCentroCosto} onChange={(e) => setUCentroCosto(e.target.value)}>
              <MenuItem value="">Sin centro de costo</MenuItem>
              {centrosCosto.map((cc) => (
                <MenuItem key={cc.id_centro_costo} value={cc.id_centro_costo}>{cc.codigo} - {cc.nombre}</MenuItem>
              ))}
            </TextField>
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setUnidadDlgOpen(false)}>Cancelar</Button>
          <Button
            variant="contained"
            disabled={guardarUnidad.isPending || !uCodigo.trim() || !uPlaca.trim() || !uMarca.trim() || !uModelo.trim()}
            onClick={() =>
              guardarUnidad.mutate({
                codigo: uCodigo.trim(),
                placa: uPlaca.trim(),
                marca: uMarca.trim(),
                modelo: uModelo.trim(),
                anio: Number(uAnio) || 2024,
                tipo_unidad: uTipo,
                tipo_combustible: uComb,
                odometro_actual_km: uOdo,
                capacidad_tanque_litros: uTanque,
                rendimiento_esperado_kml: uRend,
                costo_adquisicion_usd: uCostoAdq,
                intervalo_mantenimiento_km: Number(uIntervalo) || 5000,
                id_vehiculo_tms: uVehTms || null,
                id_centro_costo: uCentroCosto || null,
              })
            }
          >
            Guardar
          </Button>
        </DialogActions>
      </Dialog>

      {/* Diálogo Odómetro */}
      <Dialog open={odoDlgOpen} onClose={() => setOdoDlgOpen(false)} fullWidth maxWidth="xs">
        <DialogTitle>Registrar Odómetro — {odoUnidad?.placa}</DialogTitle>
        <DialogContent>
          <Stack spacing={2} sx={{ mt: 1 }}>
            {odoErr && <Alert severity="error">{odoErr}</Alert>}
            <TextField fullWidth label="Nuevo odómetro (km)" value={odoKm} onChange={(e) => setOdoKm(e.target.value)} />
            <TextField fullWidth label="Observaciones" value={odoObs} onChange={(e) => setOdoObs(e.target.value)} />
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setOdoDlgOpen(false)}>Cancelar</Button>
          <Button
            variant="contained"
            disabled={registrarOdometroMut.isPending || !odoUnidad || !odoKm.trim()}
            onClick={() => {
              if (!odoUnidad) return;
              registrarOdometroMut.mutate({
                idUnidad: odoUnidad.id_unidad,
                odometroKm: odoKm.trim(),
                obs: odoObs.trim(),
                idempotencyKey: newIdempotencyKey(),
              });
            }}
          >
            Confirmar lectura
          </Button>
        </DialogActions>
      </Dialog>

      {/* Diálogo Asignar Conductor */}
      <Dialog open={asigDlgOpen} onClose={() => setAsigDlgOpen(false)} fullWidth maxWidth="xs">
        <DialogTitle>Asignar Conductor — {asigUnidad?.placa}</DialogTitle>
        <DialogContent>
          <Stack spacing={2} sx={{ mt: 1 }}>
            {asigErr && <Alert severity="error">{asigErr}</Alert>}
            <TextField select fullWidth label="Empleado RRHH (opcional)" value={asigEmpleadoId} onChange={(e) => setAsigEmpleadoId(e.target.value)}>
              <MenuItem value="">Ninguno</MenuItem>
              {empleados.map((emp) => (
                <MenuItem key={emp.id} value={String(emp.id)}>
                  {emp.nombre} {emp.apellido} ({emp.cedula})
                </MenuItem>
              ))}
            </TextField>
            <TextField select fullWidth label="Conductor TMS (opcional)" value={asigCondTmsId} onChange={(e) => setAsigCondTmsId(e.target.value)}>
              <MenuItem value="">Ninguno</MenuItem>
              {conductoresTms.map((c) => (
                <MenuItem key={c.id_conductor} value={c.id_conductor}>
                  {c.nombre_completo} ({c.cedula})
                </MenuItem>
              ))}
            </TextField>
            <TextField fullWidth label="Nombre conductor (manual/externo)" value={asigNombre} onChange={(e) => setAsigNombre(e.target.value)} />
            <TextField fullWidth label="Cédula" value={asigCedula} onChange={(e) => setAsigCedula(e.target.value)} />
            <TextField fullWidth label="Observaciones" value={asigObs} onChange={(e) => setAsigObs(e.target.value)} />
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setAsigDlgOpen(false)}>Cancelar</Button>
          <Button
            variant="contained"
            disabled={
              asignarConductorMut.isPending ||
              !asigUnidad ||
              (!asigNombre.trim() && !asigEmpleadoId && !asigCondTmsId)
            }
            onClick={() => {
              if (!asigUnidad) return;
              asignarConductorMut.mutate({
                idUnidad: asigUnidad.id_unidad,
                conductor_nombre: asigNombre.trim(),
                conductor_cedula: asigCedula.trim(),
                id_empleado: asigEmpleadoId ? Number(asigEmpleadoId) : null,
                id_conductor_tms: asigCondTmsId || null,
                observaciones: asigObs.trim(),
                idempotencyKey: newIdempotencyKey(),
              });
            }}
          >
            Confirmar asignación
          </Button>
        </DialogActions>
      </Dialog>

      {/* Diálogo Combustible */}
      <Dialog open={combDlgOpen} onClose={() => setCombDlgOpen(false)} fullWidth maxWidth="sm">
        <DialogTitle>Registrar Carga de Combustible</DialogTitle>
        <DialogContent>
          <Stack spacing={2} sx={{ mt: 1 }}>
            {cErr && <Alert severity="error">{cErr}</Alert>}
            <TextField
              select
              fullWidth
              label="Unidad"
              value={cUnidadId}
              onChange={(e) => {
                setCUnidadId(e.target.value);
                const u = unidadesMap.get(e.target.value);
                if (u) setCOdo(u.odometro_actual_km);
              }}
            >
              {unidades.map((u) => (
                <MenuItem key={u.id_unidad} value={u.id_unidad}>{u.codigo} ({u.placa})</MenuItem>
              ))}
            </TextField>
            <Stack direction="row" spacing={2}>
              <TextField fullWidth type="date" label="Fecha" InputLabelProps={{ shrink: true }} value={cFecha} onChange={(e) => setCFecha(e.target.value)} />
              <TextField fullWidth label="Litros" value={cLitros} onChange={(e) => setCLitros(e.target.value)} />
              <TextField fullWidth label="Monto USD" value={cMontoUsd} onChange={(e) => setCMontoUsd(e.target.value)} />
            </Stack>
            <Stack direction="row" spacing={2}>
              <TextField fullWidth label="Odómetro actual (km)" value={cOdo} onChange={(e) => setCOdo(e.target.value)} />
              <TextField select fullWidth label="Ámbito" value={cAmbito} onChange={(e) => setCAmbito(e.target.value as AmbitoFlota)}>
                <MenuItem value="FISCAL">FISCAL</MenuItem>
                <MenuItem value="GERENCIAL">GERENCIAL</MenuItem>
              </TextField>
            </Stack>
            <Stack direction="row" spacing={2}>
              <TextField fullWidth label="Estación de servicio" value={cEstacion} onChange={(e) => setCEstacion(e.target.value)} />
              <TextField fullWidth label="Nº Comprobante" value={cComprobante} onChange={(e) => setCComprobante(e.target.value)} />
            </Stack>
            <FormControlLabel
              control={<Checkbox checked={cGenGasto} onChange={(e) => setCGenGasto(e.target.checked)} />}
              label="Generar gasto contable vinculado"
            />
            {cGenGasto && (
              <FormControlLabel
                control={<Checkbox checked={cAprobarGasto} onChange={(e) => setCAprobarGasto(e.target.checked)} />}
                label="Aprobar y contabilizar gasto automáticamente (R-CODE-11)"
              />
            )}
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setCombDlgOpen(false)}>Cancelar</Button>
          <Button variant="contained" disabled={crearCargaCombMut.isPending || !cUnidadId || !cOdo.trim()} onClick={() => crearCargaCombMut.mutate()}>
            Guardar carga
          </Button>
        </DialogActions>
      </Dialog>

      {/* Diálogo Programar Mantenimiento */}
      <Dialog open={mantDlgOpen} onClose={() => setMantDlgOpen(false)} fullWidth maxWidth="sm">
        <DialogTitle>Programar Mantenimiento</DialogTitle>
        <DialogContent>
          <Stack spacing={2} sx={{ mt: 1 }}>
            {mErr && <Alert severity="error">{mErr}</Alert>}
            <TextField select fullWidth label="Unidad" value={mUnidadId} onChange={(e) => setMUnidadId(e.target.value)}>
              {unidades.map((u) => (
                <MenuItem key={u.id_unidad} value={u.id_unidad}>{u.codigo} ({u.placa})</MenuItem>
              ))}
            </TextField>
            <Stack direction="row" spacing={2}>
              <TextField select fullWidth label="Tipo" value={mTipo} onChange={(e) => setMTipo(e.target.value as TipoMantenimientoFlota)}>
                {TIPOS_MANT.map((t) => (
                  <MenuItem key={t} value={t}>{t}</MenuItem>
                ))}
              </TextField>
              <TextField fullWidth type="date" label="Fecha programada" InputLabelProps={{ shrink: true }} value={mFechaProg} onChange={(e) => setMFechaProg(e.target.value)} />
            </Stack>
            <TextField fullWidth label="Título del servicio" value={mTitulo} onChange={(e) => setMTitulo(e.target.value)} />
            <Stack direction="row" spacing={2}>
              <TextField fullWidth label="Taller externo" value={mTaller} onChange={(e) => setMTaller(e.target.value)} />
              <TextField select fullWidth label="Ámbito" value={mAmbito} onChange={(e) => setMAmbito(e.target.value as AmbitoFlota)}>
                <MenuItem value="FISCAL">FISCAL</MenuItem>
                <MenuItem value="GERENCIAL">GERENCIAL</MenuItem>
              </TextField>
            </Stack>
            <TextField select fullWidth label="Proveedor (opcional)" value={mProvId} onChange={(e) => setMProvId(e.target.value)}>
              <MenuItem value="">Sin proveedor</MenuItem>
              {proveedores.map((p) => (
                <MenuItem key={p.id_proveedor} value={p.id_proveedor}>{p.razon_social}</MenuItem>
              ))}
            </TextField>
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setMantDlgOpen(false)}>Cancelar</Button>
          <Button variant="contained" disabled={crearMantMut.isPending || !mUnidadId || !mTitulo.trim()} onClick={() => crearMantMut.mutate()}>
            Programar
          </Button>
        </DialogActions>
      </Dialog>

      {/* Diálogo Completar Mantenimiento */}
      <Dialog open={compDlgOpen} onClose={() => setCompDlgOpen(false)} fullWidth maxWidth="sm">
        <DialogTitle>Completar Mantenimiento — {compMant?.titulo}</DialogTitle>
        <DialogContent>
          <Stack spacing={2} sx={{ mt: 1 }}>
            {compErr && <Alert severity="error">{compErr}</Alert>}
            <Stack direction="row" spacing={2}>
              <TextField fullWidth label="Odómetro servicio (km)" value={compOdo} onChange={(e) => setCompOdo(e.target.value)} />
              <TextField fullWidth label="Nº Factura" value={compFactura} onChange={(e) => setCompFactura(e.target.value)} />
            </Stack>
            <Stack direction="row" spacing={2}>
              <TextField fullWidth label="Mano de obra USD" value={compMo} onChange={(e) => setCompMo(e.target.value)} />
              <TextField fullWidth label="Repuestos USD" value={compRep} onChange={(e) => setCompRep(e.target.value)} />
            </Stack>
            <FormControlLabel
              control={<Checkbox checked={compGenGasto} onChange={(e) => setCompGenGasto(e.target.checked)} />}
              label="Generar gasto contable en módulo Gastos"
            />
            {compGenGasto && (
              <FormControlLabel
                control={<Checkbox checked={compAprobarGasto} onChange={(e) => setCompAprobarGasto(e.target.checked)} />}
                label="Aprobar y contabilizar gasto automáticamente (R-CODE-11)"
              />
            )}
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setCompDlgOpen(false)}>Cancelar</Button>
          <Button
            variant="contained"
            disabled={completarMantMut.isPending || !compMant}
            onClick={() => {
              if (!compMant) return;
              completarMantMut.mutate({ id: compMant.id_mantenimiento, key: newIdempotencyKey() });
            }}
          >
            Completar servicio
          </Button>
        </DialogActions>
      </Dialog>

      {/* Diálogo Nuevo Documento VE */}
      <Dialog open={docDlgOpen} onClose={() => setDocDlgOpen(false)} fullWidth maxWidth="sm">
        <DialogTitle>Registrar Póliza / Permiso Vehicular VE</DialogTitle>
        <DialogContent>
          <Stack spacing={2} sx={{ mt: 1 }}>
            {dErr && <Alert severity="error">{dErr}</Alert>}
            <TextField select fullWidth label="Unidad" value={dUnidadId} onChange={(e) => setDUnidadId(e.target.value)}>
              {unidades.map((u) => (
                <MenuItem key={u.id_unidad} value={u.id_unidad}>{u.codigo} ({u.placa})</MenuItem>
              ))}
            </TextField>
            <Stack direction="row" spacing={2}>
              <TextField select fullWidth label="Tipo documento" value={dTipo} onChange={(e) => setDTipo(e.target.value as TipoDocumentoVehiculo)}>
                {TIPOS_DOC.map((t) => (
                  <MenuItem key={t} value={t}>{t}</MenuItem>
                ))}
              </TextField>
              <TextField fullWidth label="Número" value={dNumero} onChange={(e) => setDNumero(e.target.value)} />
            </Stack>
            <Stack direction="row" spacing={2}>
              <TextField fullWidth label="Entidad emisora" value={dEntidad} onChange={(e) => setDEntidad(e.target.value)} />
              <TextField fullWidth label="Costo / Prima USD" value={dPrima} onChange={(e) => setDPrima(e.target.value)} />
            </Stack>
            <Stack direction="row" spacing={2}>
              <TextField fullWidth type="date" label="Fecha vencimiento" InputLabelProps={{ shrink: true }} value={dVence} onChange={(e) => setDVence(e.target.value)} />
              <TextField fullWidth type="number" label="Días alerta previa" value={dDiasAlerta} onChange={(e) => setDDiasAlerta(e.target.value)} />
            </Stack>
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setDocDlgOpen(false)}>Cancelar</Button>
          <Button variant="contained" disabled={crearDocMut.isPending || !dUnidadId || !dNumero.trim()} onClick={() => crearDocMut.mutate()}>
            Guardar documento
          </Button>
        </DialogActions>
      </Dialog>
    </PageContainer>
  );
}
