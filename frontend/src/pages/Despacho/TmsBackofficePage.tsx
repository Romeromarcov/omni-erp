/**
 * Backoffice TMS Logístico, Ruteo VRP IA, Guía SENIAT, Delivery Externo y Torre GPS (PR-10.10).
 *
 * 5 pestañas conectadas 1:1 con `apps/despacho/views_tms.py`:
 *   0. Torre de Control GPS (KPIs + telemetría vehículos + actualización GPS + rutas activas)
 *   1. Rutas VRP, Guía SENIAT & Delivery Externo (optimización, iniciar/cancelar, tracking, WhatsApp)
 *   2. Vehículos (CRUD + estado + GPS)
 *   3. Conductores (CRUD + vehículo asignado + disponibilidad)
 *   4. Zonas Logísticas & Tarifas de Flete (CRUD doble)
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
  Divider,
  Drawer,
  FormControlLabel,
  Link,
  ListItemText,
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
import LocalShippingOutlined from '@mui/icons-material/LocalShippingOutlined';
import MyLocationOutlined from '@mui/icons-material/MyLocationOutlined';
import PlayArrowOutlined from '@mui/icons-material/PlayArrowOutlined';
import ReceiptLongOutlined from '@mui/icons-material/ReceiptLongOutlined';
import RefreshOutlined from '@mui/icons-material/RefreshOutlined';
import RouteOutlined from '@mui/icons-material/RouteOutlined';
import WhatsAppIcon from '@mui/icons-material/WhatsApp';
import { DataTable, KpiCard, PageContainer, PageHeader, StatusChip } from '../../components/ui';
import type { Column } from '../../components/ui';
import {
  tmsService,
  type ConductorTms,
  type ConductorTmsPayload,
  type EstadoVehiculoTms,
  type ParadaEntregaTms,
  type ProveedorDeliveryExterno,
  type ProveedorGuiaSeniat,
  type RutaDespachoTms,
  type TarifaFlete,
  type TarifaFletePayload,
  type TipoCalculoFlete,
  type TipoVehiculoTms,
  type VehiculoTms,
  type VehiculoTmsPayload,
  type ZonaLogistica,
  type ZonaLogisticaPayload,
} from '../../services/tmsService';
import { despachoService } from '../../services/despachoService';
import { almacenesService } from '../../services/almacenesService';
import { safeExternalUrl } from '../../services/portalesService';
import { tmsKeys } from '../../lib/queryKeys';
import { newIdempotencyKey } from '../../lib/idempotency';
import { mutationRetry } from '../../lib/queryClient';
import { shouldUseHashRouter } from '../../platform';
import { getEmpresaId } from '../../utils/empresa';
import { mensajeDeError } from '../../utils/api';
import { toFixedStr } from '../../lib/decimal';
import { useSnackbar } from '../../contexts/feedbackTypes';

const TIPOS_VEHICULO: TipoVehiculoTms[] = [
  'MOTO',
  'PANEL',
  'CAMION_350',
  'CAMION_750',
  'GANDOLA',
  'EXTERNO',
];
const ESTADOS_VEHICULO: EstadoVehiculoTms[] = [
  'DISPONIBLE',
  'EN_RUTA',
  'MANTENIMIENTO',
  'INACTIVO',
];
const TIPOS_CALCULO_FLETE: TipoCalculoFlete[] = [
  'FIJA',
  'POR_KG',
  'POR_KM',
  'POR_M3',
  'POR_PALETA',
];
const PROVEEDORES_EXT: ProveedorDeliveryExterno[] = [
  'SIMULADO',
  'UBER_DIRECT',
  'RIDERY',
  'YUMMY',
];

export default function TmsBackofficePage() {
  const empresaId = getEmpresaId() || '';
  const queryClient = useQueryClient();
  const snackbar = useSnackbar();
  const [tab, setTab] = useState(0);
  const [pageError, setPageError] = useState('');

  // Catálogos y filtros
  const [filtroEstadoRuta, setFiltroEstadoRuta] = useState('');
  const [filtroEstadoVehiculo, setFiltroEstadoVehiculo] = useState('');
  const [filtroZonaTarifa, setFiltroZonaTarifa] = useState('');
  const [searchVehiculo, setSearchVehiculo] = useState('');

  const { data: torre } = useQuery({
    queryKey: tmsKeys.torreControl(empresaId),
    queryFn: () => tmsService.rutas.torreControl(empresaId || undefined),
  });
  const { data: rutas = [], isLoading: cargandoRutas } = useQuery({
    queryKey: [...tmsKeys.rutas(filtroEstadoRuta), empresaId],
    queryFn: () => tmsService.rutas.list({ estado: filtroEstadoRuta || undefined }),
  });
  const { data: vehiculos = [], isLoading: cargandoVehiculos } = useQuery({
    queryKey: [...tmsKeys.vehiculos(filtroEstadoVehiculo, searchVehiculo), empresaId],
    queryFn: () =>
      tmsService.vehiculos.list({
        estado: filtroEstadoVehiculo || undefined,
        search: searchVehiculo.trim() || undefined,
      }),
  });
  const { data: conductores = [], isLoading: cargandoConductores } = useQuery({
    queryKey: [...tmsKeys.conductores(), empresaId],
    queryFn: () => tmsService.conductores.list(),
  });
  const { data: zonas = [], isLoading: cargandoZonas } = useQuery({
    queryKey: [...tmsKeys.zonas(), empresaId],
    queryFn: () => tmsService.zonas.list(),
  });
  const { data: tarifas = [], isLoading: cargandoTarifas } = useQuery({
    queryKey: [...tmsKeys.tarifas(filtroZonaTarifa), empresaId],
    queryFn: () => tmsService.tarifas.list(filtroZonaTarifa || undefined),
  });
  const { data: almacenes = [] } = useQuery({
    queryKey: tmsKeys.almacenes(empresaId),
    queryFn: () => almacenesService.getAll(),
  });
  const { data: despachosPendientes = [] } = useQuery({
    queryKey: tmsKeys.despachosPendientes(empresaId),
    queryFn: () => despachoService.getAll({ empresa: empresaId || undefined, estado: 'PENDIENTE' }),
  });

  // ── GPS Modal (Torre & Vehículos) ──
  const [gpsVehId, setGpsVehId] = useState('');
  const [gpsPlaca, setGpsPlaca] = useState('');
  const [gpsLat, setGpsLat] = useState('10.480594');
  const [gpsLng, setGpsLng] = useState('-66.903606');
  const [gpsErr, setGpsErr] = useState('');

  const actualizarGps = useMutation({
    retry: mutationRetry,
    mutationFn: (key: string) =>
      tmsService.vehiculos.actualizarGps(gpsVehId, { latitud: gpsLat, longitud: gpsLng }, key),
    onSuccess: () => {
      snackbar.success(`GPS actualizado para ${gpsPlaca}.`);
      setGpsVehId('');
      void queryClient.invalidateQueries({ queryKey: tmsKeys.all() });
    },
    onError: (e: unknown) => setGpsErr(mensajeDeError(e, 'No se pudo actualizar el GPS.')),
  });

  // ── VRP Dialog & Cotizador / Delivery / Guía SENIAT / Paradas Drawer ──
  const [vrpOpen, setVrpOpen] = useState(false);
  const [vrpAlmacen, setVrpAlmacen] = useState('');
  const [vrpDespachos, setVrpDespachos] = useState<string[]>([]);
  const [vrpVehiculos, setVrpVehiculos] = useState<string[]>([]);
  const [vrpLat, setVrpLat] = useState('10.480594');
  const [vrpLng, setVrpLng] = useState('-66.903606');
  const [vrpFactor, setVrpFactor] = useState('1.10');
  const [vrpZona, setVrpZona] = useState('');
  const [vrpErr, setVrpErr] = useState('');

  const optimizarVrp = useMutation({
    retry: mutationRetry,
    mutationFn: (key: string) =>
      tmsService.rutas.optimizarVrp(
        {
          id_almacen_origen: vrpAlmacen,
          despachos: vrpDespachos,
          vehiculos: vrpVehiculos,
          origen_lat: vrpLat,
          origen_lng: vrpLng,
          factor_trafico: vrpFactor || '1.00',
          id_zona: vrpZona || null,
        },
        key,
      ),
    onSuccess: (res) => {
      snackbar.success(
        `VRP completado: ${res.rutas_creadas} rutas creadas (${res.despachos_asignados} despachos).`,
      );
      setVrpOpen(false);
      void queryClient.invalidateQueries({ queryKey: tmsKeys.all() });
    },
    onError: (e: unknown) => setVrpErr(mensajeDeError(e, 'No se pudo optimizar las rutas VRP.')),
  });

  const [cotizarOpen, setCotizarOpen] = useState(false);
  const [cotProv, setCotProv] = useState<ProveedorDeliveryExterno>('SIMULADO');
  const [cotOriLat, setCotOriLat] = useState('10.480594');
  const [cotOriLng, setCotOriLng] = useState('-66.903606');
  const [cotDesLat, setCotDesLat] = useState('10.491000');
  const [cotDesLng, setCotDesLng] = useState('-66.851000');
  const [cotPeso, setCotPeso] = useState('15.00');
  const [cotResult, setCotResult] = useState<Record<string, unknown> | null>(null);

  const cotizarDel = useMutation({
    mutationFn: () =>
      tmsService.rutas.cotizarDelivery({
        proveedor: cotProv,
        origen_lat: cotOriLat,
        origen_lng: cotOriLng,
        destino_lat: cotDesLat,
        destino_lng: cotDesLng,
        peso_kg: cotPeso,
      }),
    onSuccess: (res) => setCotResult(res),
    onError: (e: unknown) => setPageError(mensajeDeError(e, 'No se pudo cotizar el envío.')),
  });

  const [delivRuta, setDelivRuta] = useState<RutaDespachoTms | null>(null);
  const [delivProv, setDelivProv] = useState<ProveedorDeliveryExterno>('SIMULADO');
  const [delivLat, setDelivLat] = useState('10.491000');
  const [delivLng, setDelivLng] = useState('-66.851000');
  const [delivDir, setDelivDir] = useState('');
  const [delivErr, setDelivErr] = useState('');

  const solicitarDelivery = useMutation({
    retry: mutationRetry,
    mutationFn: (key: string) => {
      if (!delivRuta) throw new Error('Ruta requerida');
      return tmsService.rutas.solicitarDelivery(
        delivRuta.id_ruta,
        {
          proveedor: delivProv,
          destino_lat: delivLat,
          destino_lng: delivLng,
          direccion_destino: delivDir,
        },
        key,
      );
    },
    onSuccess: () => {
      snackbar.success('Delivery externo asignado a la ruta.');
      setDelivRuta(null);
      void queryClient.invalidateQueries({ queryKey: tmsKeys.rutasAll() });
    },
    onError: (e: unknown) => setDelivErr(mensajeDeError(e, 'Error asignando delivery externo.')),
  });

  const [guiaRuta, setGuiaRuta] = useState<RutaDespachoTms | null>(null);
  const [guiaProv, setGuiaProv] = useState<ProveedorGuiaSeniat>('SIMULADO');
  const [guiaErr, setGuiaErr] = useState('');

  const emitirGuia = useMutation({
    retry: mutationRetry,
    mutationFn: (key: string) => {
      if (!guiaRuta) throw new Error('Ruta requerida');
      return tmsService.rutas.emitirGuiaSeniat(guiaRuta.id_ruta, guiaProv, key);
    },
    onSuccess: (res) => {
      snackbar.success(`Guía SENIAT ${res.numero_control} emitida.`);
      setGuiaRuta(null);
      void queryClient.invalidateQueries({ queryKey: tmsKeys.rutasAll() });
    },
    onError: (e: unknown) => setGuiaErr(mensajeDeError(e, 'No se pudo emitir la Guía SENIAT.')),
  });

  const iniciarRuta = useMutation({
    retry: mutationRetry,
    mutationFn: ({ id, key }: { id: string; key: string }) => tmsService.rutas.iniciar(id, key),
    onSuccess: () => {
      snackbar.success('Ruta iniciada.');
      void queryClient.invalidateQueries({ queryKey: tmsKeys.all() });
    },
    onError: (e: unknown) => setPageError(mensajeDeError(e, 'No se pudo iniciar la ruta.')),
  });

  const cancelarRuta = useMutation({
    retry: mutationRetry,
    mutationFn: ({ id, key }: { id: string; key: string }) => tmsService.rutas.cancelar(id, key),
    onSuccess: () => {
      snackbar.success('Ruta cancelada.');
      void queryClient.invalidateQueries({ queryKey: tmsKeys.all() });
    },
    onError: (e: unknown) => setPageError(mensajeDeError(e, 'No se pudo cancelar la ruta.')),
  });

  const consultarTrackingExt = async (rutaId: string) => {
    try {
      const res = await tmsService.rutas.trackingDelivery(rutaId);
      snackbar.success(
        `Tracking externo: ${String(res.estado ?? res.status ?? JSON.stringify(res))}`,
      );
    } catch (e: unknown) {
      setPageError(mensajeDeError(e, 'No se pudo consultar tracking externo.'));
    }
  };

  // Drawer paradas + WhatsApp tracking
  const [rutaDrawer, setRutaDrawer] = useState<RutaDespachoTms | null>(null);
  const { data: paradasRuta = [], isLoading: cargandoParadas } = useQuery({
    queryKey: tmsKeys.paradas(rutaDrawer?.id_ruta),
    queryFn: () => tmsService.paradas.list(rutaDrawer?.id_ruta),
    enabled: Boolean(rutaDrawer),
  });

  const abrirWhatsappParada = async (paradaId: string) => {
    try {
      const res = await tmsService.paradas.whatsappTracking(paradaId, window.location.origin);
      const href = safeExternalUrl(res.whatsapp_deeplink);
      if (href) {
        window.open(href, '_blank', 'noopener,noreferrer');
      } else {
        snackbar.success(`Tracking generado: ${res.tracking_url}`);
      }
    } catch (e: unknown) {
      setPageError(mensajeDeError(e, 'No se pudo generar el enlace WhatsApp.'));
    }
  };

  // ── CRUD Vehículo ──
  const [vehDlgOpen, setVehDlgOpen] = useState(false);
  const [vehEdit, setVehEdit] = useState<VehiculoTms | null>(null);
  const [vehPlaca, setVehPlaca] = useState('');
  const [vehMarca, setVehMarca] = useState('');
  const [vehTipo, setVehTipo] = useState<TipoVehiculoTms>('PANEL');
  const [vehCapKg, setVehCapKg] = useState('1500.00');
  const [vehVel, setVehVel] = useState('40.00');
  const [vehErr, setVehErr] = useState('');

  const guardarVehiculo = useMutation({
    mutationFn: () => {
      const payload: VehiculoTmsPayload = {
        placa: vehPlaca.trim(),
        marca_modelo: vehMarca.trim(),
        tipo_vehiculo: vehTipo,
        capacidad_kg: vehCapKg || '1000.00',
        velocidad_promedio_kmh: vehVel || '35.00',
      };
      return vehEdit
        ? tmsService.vehiculos.update(vehEdit.id_vehiculo, payload)
        : tmsService.vehiculos.create(payload);
    },
    onSuccess: () => {
      snackbar.success(vehEdit ? 'Vehículo actualizado.' : 'Vehículo registrado.');
      setVehDlgOpen(false);
      void queryClient.invalidateQueries({ queryKey: tmsKeys.vehiculosAll() });
    },
    onError: (e: unknown) => setVehErr(mensajeDeError(e, 'No se pudo guardar el vehículo.')),
  });

  const eliminarVehiculo = useMutation({
    mutationFn: (id: string) => tmsService.vehiculos.remove(id),
    onSuccess: () => {
      snackbar.success('Vehículo desactivado.');
      void queryClient.invalidateQueries({ queryKey: tmsKeys.vehiculosAll() });
    },
    onError: (e: unknown) => setPageError(mensajeDeError(e, 'No se pudo eliminar vehículo.')),
  });

  // ── CRUD Conductor ──
  const [condDlgOpen, setCondDlgOpen] = useState(false);
  const [condEdit, setCondEdit] = useState<ConductorTms | null>(null);
  const [condNombre, setCondNombre] = useState('');
  const [condCedula, setCondCedula] = useState('');
  const [condTel, setCondTel] = useState('');
  const [condLicencia, setCondLicencia] = useState('5TA');
  const [condVehId, setCondVehId] = useState('');
  const [condDisp, setCondDisp] = useState(true);
  const [condErr, setCondErr] = useState('');

  const guardarConductor = useMutation({
    mutationFn: () => {
      const payload: ConductorTmsPayload = {
        nombre_completo: condNombre.trim(),
        cedula: condCedula.trim(),
        telefono: condTel.trim(),
        licencia_grado: condLicencia.trim() || '5TA',
        id_vehiculo_asignado: condVehId || null,
        disponible: condDisp,
      };
      return condEdit
        ? tmsService.conductores.update(condEdit.id_conductor, payload)
        : tmsService.conductores.create(payload);
    },
    onSuccess: () => {
      snackbar.success(condEdit ? 'Conductor actualizado.' : 'Conductor registrado.');
      setCondDlgOpen(false);
      void queryClient.invalidateQueries({ queryKey: tmsKeys.conductoresAll() });
    },
    onError: (e: unknown) => setCondErr(mensajeDeError(e, 'No se pudo guardar conductor.')),
  });

  const eliminarConductor = useMutation({
    mutationFn: (id: string) => tmsService.conductores.remove(id),
    onSuccess: () => {
      snackbar.success('Conductor desactivado.');
      void queryClient.invalidateQueries({ queryKey: tmsKeys.conductoresAll() });
    },
    onError: (e: unknown) => setPageError(mensajeDeError(e, 'No se pudo eliminar conductor.')),
  });

  // ── CRUD Zona y Tarifa ──
  const [zonaDlgOpen, setZonaDlgOpen] = useState(false);
  const [zonaEdit, setZonaEdit] = useState<ZonaLogistica | null>(null);
  const [zonaCodigo, setZonaCodigo] = useState('');
  const [zonaNombre, setZonaNombre] = useState('');
  const [zonaCiudad, setZonaCiudad] = useState('');
  const [zonaTarifaBase, setZonaTarifaBase] = useState('10.00');
  const [zonaErr, setZonaErr] = useState('');

  const guardarZona = useMutation({
    mutationFn: () => {
      const payload: ZonaLogisticaPayload = {
        codigo: zonaCodigo.trim(),
        nombre: zonaNombre.trim(),
        ciudad: zonaCiudad.trim(),
        tarifa_base_usd: zonaTarifaBase || '0.00',
      };
      return zonaEdit
        ? tmsService.zonas.update(zonaEdit.id_zona, payload)
        : tmsService.zonas.create(payload);
    },
    onSuccess: () => {
      snackbar.success(zonaEdit ? 'Zona actualizada.' : 'Zona creada.');
      setZonaDlgOpen(false);
      void queryClient.invalidateQueries({ queryKey: tmsKeys.zonasAll() });
    },
    onError: (e: unknown) => setZonaErr(mensajeDeError(e, 'No se pudo guardar la zona.')),
  });

  const eliminarZona = useMutation({
    mutationFn: (id: string) => tmsService.zonas.remove(id),
    onSuccess: () => {
      snackbar.success('Zona eliminada.');
      void queryClient.invalidateQueries({ queryKey: tmsKeys.zonasAll() });
    },
    onError: (e: unknown) => setPageError(mensajeDeError(e, 'No se pudo eliminar la zona.')),
  });

  const [tarDlgOpen, setTarDlgOpen] = useState(false);
  const [tarEdit, setTarEdit] = useState<TarifaFlete | null>(null);
  const [tarZonaId, setTarZonaId] = useState('');
  const [tarTipo, setTarTipo] = useState<TipoCalculoFlete>('FIJA');
  const [tarBase, setTarBase] = useState('15.00');
  const [tarUnit, setTarUnit] = useState('0.50');
  const [tarMin, setTarMin] = useState('10.00');
  const [tarErr, setTarErr] = useState('');

  const guardarTarifa = useMutation({
    mutationFn: () => {
      const payload: TarifaFletePayload = {
        id_zona: tarZonaId,
        tipo_calculo: tarTipo,
        monto_base_usd: tarBase || '0.00',
        tarifa_unidad_usd: tarUnit || '0.00',
        minimo_usd: tarMin || '0.00',
      };
      return tarEdit
        ? tmsService.tarifas.update(tarEdit.id_tarifa, payload)
        : tmsService.tarifas.create(payload);
    },
    onSuccess: () => {
      snackbar.success(tarEdit ? 'Tarifa actualizada.' : 'Tarifa creada.');
      setTarDlgOpen(false);
      void queryClient.invalidateQueries({ queryKey: tmsKeys.tarifasAll() });
    },
    onError: (e: unknown) => setTarErr(mensajeDeError(e, 'No se pudo guardar tarifa.')),
  });

  const eliminarTarifa = useMutation({
    mutationFn: (id: string) => tmsService.tarifas.remove(id),
    onSuccess: () => {
      snackbar.success('Tarifa eliminada.');
      void queryClient.invalidateQueries({ queryKey: tmsKeys.tarifasAll() });
    },
    onError: (e: unknown) => setPageError(mensajeDeError(e, 'No se pudo eliminar la tarifa.')),
  });

  const despachosDispMap = useMemo(
    () => new Map(despachosPendientes.map((d) => [d.id_despacho, d.numero_despacho])),
    [despachosPendientes],
  );
  const vehiculosMap = useMemo(
    () => new Map(vehiculos.map((v) => [v.id_vehiculo, v.placa])),
    [vehiculos],
  );

  const colsRutas: Column<RutaDespachoTms>[] = [
    { key: 'cod', header: 'Código', render: (r) => r.codigo },
    { key: 'fecha', header: 'Fecha', render: (r) => r.fecha_ruta },
    { key: 'veh', header: 'Vehículo / Conductor', render: (r) => `${r.vehiculo_placa ?? '—'} · ${r.conductor_nombre ?? '—'}` },
    { key: 'km', header: 'Km', align: 'right', render: (r) => toFixedStr(r.distancia_estimada_km) },
    { key: 'guia', header: 'Guía SENIAT / Delivery', render: (r) => r.guia_numero_control || r.referencia_delivery_externo || r.proveedor_delivery_externo },
    { key: 'est', header: 'Estado', render: (r) => <StatusChip value={r.estado} label={r.estado_display ?? r.estado} /> },
    {
      key: 'acc',
      header: 'Acciones',
      render: (r) => (
        <Stack direction="row" spacing={0.5} flexWrap="wrap" useFlexGap>
          <Button size="small" onClick={() => setRutaDrawer(r)}>
            Paradas
          </Button>
          {r.estado === 'PLANIFICADA' && (
            <>
              <Button
                size="small"
                color="success"
                startIcon={<PlayArrowOutlined />}
                disabled={iniciarRuta.isPending || cancelarRuta.isPending}
                onClick={() => iniciarRuta.mutate({ id: r.id_ruta, key: newIdempotencyKey() })}
              >
                Iniciar
              </Button>
              <Button
                size="small"
                color="error"
                disabled={iniciarRuta.isPending || cancelarRuta.isPending}
                onClick={() => cancelarRuta.mutate({ id: r.id_ruta, key: newIdempotencyKey() })}
              >
                Cancelar
              </Button>
            </>
          )}
          {!r.id_guia_imprenta_digital && (
            <Button
              size="small"
              startIcon={<ReceiptLongOutlined />}
              onClick={() => {
                setGuiaRuta(r);
                setGuiaErr('');
              }}
            >
              Guía SENIAT
            </Button>
          )}
          {r.referencia_delivery_externo ? (
            <Button size="small" onClick={() => void consultarTrackingExt(r.id_ruta)}>
              Tracking Deliv.
            </Button>
          ) : (
            <Button
              size="small"
              onClick={() => {
                setDelivRuta(r);
                setDelivDir('');
                setDelivErr('');
              }}
            >
              Delivery Ext.
            </Button>
          )}
        </Stack>
      ),
    },
  ];

  const colsVehiculos: Column<VehiculoTms>[] = [
    { key: 'placa', header: 'Placa', render: (v) => v.placa },
    { key: 'marca', header: 'Modelo', render: (v) => `${v.marca_modelo} (${v.tipo_vehiculo})` },
    { key: 'cap', header: 'Cap. Kg', align: 'right', render: (v) => toFixedStr(v.capacidad_kg) },
    {
      key: 'gps',
      header: 'GPS',
      render: (v) => (v.latitud_actual ? `${v.latitud_actual}, ${v.longitud_actual}` : 'Sin GPS'),
    },
    { key: 'est', header: 'Estado', render: (v) => <StatusChip value={v.estado} label={v.estado} /> },
    {
      key: 'acc',
      header: 'Acciones',
      render: (v) => (
        <Stack direction="row" spacing={0.5}>
          <Button
            size="small"
            startIcon={<MyLocationOutlined />}
            onClick={() => {
              setGpsVehId(v.id_vehiculo);
              setGpsPlaca(v.placa);
              setGpsLat(v.latitud_actual || '10.480594');
              setGpsLng(v.longitud_actual || '-66.903606');
              setGpsErr('');
            }}
          >
            GPS
          </Button>
          <Button
            size="small"
            onClick={() => {
              setVehEdit(v);
              setVehPlaca(v.placa);
              setVehMarca(v.marca_modelo);
              setVehTipo((v.tipo_vehiculo as TipoVehiculoTms) || 'PANEL');
              setVehCapKg(v.capacidad_kg);
              setVehVel(v.velocidad_promedio_kmh);
              setVehErr('');
              setVehDlgOpen(true);
            }}
          >
            Editar
          </Button>
          <Button size="small" color="error" onClick={() => eliminarVehiculo.mutate(v.id_vehiculo)}>
            Eliminar
          </Button>
        </Stack>
      ),
    },
  ];

  const colsConductores: Column<ConductorTms>[] = [
    { key: 'nom', header: 'Nombre', render: (c) => c.nombre_completo },
    { key: 'ced', header: 'Cédula', render: (c) => c.cedula },
    { key: 'tel', header: 'Teléfono', render: (c) => c.telefono || '—' },
    { key: 'veh', header: 'Vehículo', render: (c) => c.vehiculo_placa || 'Sin asignar' },
    {
      key: 'disp',
      header: 'Disponible',
      render: (c) => <StatusChip value={c.disponible} label={c.disponible ? 'Disponible' : 'Ocupado'} />,
    },
    {
      key: 'acc',
      header: 'Acciones',
      render: (c) => (
        <Stack direction="row" spacing={1}>
          <Button
            size="small"
            onClick={() => {
              setCondEdit(c);
              setCondNombre(c.nombre_completo);
              setCondCedula(c.cedula);
              setCondTel(c.telefono);
              setCondLicencia(c.licencia_grado);
              setCondVehId(c.id_vehiculo_asignado || '');
              setCondDisp(c.disponible);
              setCondErr('');
              setCondDlgOpen(true);
            }}
          >
            Editar
          </Button>
          <Button size="small" color="error" onClick={() => eliminarConductor.mutate(c.id_conductor)}>
            Eliminar
          </Button>
        </Stack>
      ),
    },
  ];

  const colsZonas: Column<ZonaLogistica>[] = [
    { key: 'cod', header: 'Código', render: (z) => z.codigo },
    { key: 'nom', header: 'Nombre', render: (z) => z.nombre },
    { key: 'ciu', header: 'Ciudad', render: (z) => z.ciudad || '—' },
    { key: 'tar', header: 'Tarifa Base USD', align: 'right', render: (z) => toFixedStr(z.tarifa_base_usd) },
    {
      key: 'acc',
      header: 'Acciones',
      render: (z) => (
        <Stack direction="row" spacing={1}>
          <Button
            size="small"
            onClick={() => {
              setZonaEdit(z);
              setZonaCodigo(z.codigo);
              setZonaNombre(z.nombre);
              setZonaCiudad(z.ciudad);
              setZonaTarifaBase(z.tarifa_base_usd);
              setZonaErr('');
              setZonaDlgOpen(true);
            }}
          >
            Editar
          </Button>
          <Button size="small" color="error" onClick={() => eliminarZona.mutate(z.id_zona)}>
            Eliminar
          </Button>
        </Stack>
      ),
    },
  ];

  const colsTarifas: Column<TarifaFlete>[] = [
    { key: 'zona', header: 'Zona', render: (t) => t.zona_nombre ?? t.id_zona },
    { key: 'tipo', header: 'Cálculo', render: (t) => t.tipo_calculo },
    { key: 'base', header: 'Base USD', align: 'right', render: (t) => toFixedStr(t.monto_base_usd) },
    { key: 'unit', header: 'Unidad USD', align: 'right', render: (t) => toFixedStr(t.tarifa_unidad_usd) },
    { key: 'min', header: 'Mínimo USD', align: 'right', render: (t) => toFixedStr(t.minimo_usd) },
    {
      key: 'acc',
      header: 'Acciones',
      render: (t) => (
        <Stack direction="row" spacing={1}>
          <Button
            size="small"
            onClick={() => {
              setTarEdit(t);
              setTarZonaId(t.id_zona);
              setTarTipo((t.tipo_calculo as TipoCalculoFlete) || 'FIJA');
              setTarBase(t.monto_base_usd);
              setTarUnit(t.tarifa_unidad_usd);
              setTarMin(t.minimo_usd);
              setTarErr('');
              setTarDlgOpen(true);
            }}
          >
            Editar
          </Button>
          <Button size="small" color="error" onClick={() => eliminarTarifa.mutate(t.id_tarifa)}>
            Eliminar
          </Button>
        </Stack>
      ),
    },
  ];

  return (
    <PageContainer>
      <PageHeader
        title="Torre de Control TMS y Ruteo VRP"
        subtitle="Gestión integral de flota de despacho, conductores, optimización VRP IA, Guía SENIAT, delivery externo y tracking en vivo."
        actions={
          <Button
            variant="outlined"
            startIcon={<RefreshOutlined />}
            onClick={() => void queryClient.invalidateQueries({ queryKey: tmsKeys.all() })}
          >
            Refrescar TMS
          </Button>
        }
      />

      {pageError && (
        <Alert severity="error" sx={{ mb: 2 }} onClose={() => setPageError('')}>
          {pageError}
        </Alert>
      )}

      <Paper variant="outlined" sx={{ mb: 3 }}>
        <Tabs value={tab} onChange={(_, v: number) => setTab(v)} variant="scrollable" scrollButtons="auto">
          <Tab label="Torre de Control GPS" />
          <Tab label="Rutas VRP & Guía SENIAT" />
          <Tab label="Vehículos" />
          <Tab label="Conductores" />
          <Tab label="Zonas y Tarifas Flete" />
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
            <KpiCard label="Rutas planificadas" value={torre?.kpis.rutas_planificadas ?? 0} tone="tint" />
            <KpiCard label="Rutas en curso" value={torre?.kpis.rutas_en_curso ?? 0} tone="brand" />
            <KpiCard label="Vehículos disponibles" value={torre?.kpis.vehiculos_disponibles ?? 0} tone="success" />
            <KpiCard label="Vehículos en ruta" value={torre?.kpis.vehiculos_en_ruta ?? 0} tone="warning" />
            <KpiCard label="Paradas pendientes" value={torre?.kpis.paradas_pendientes ?? 0} tone="tint" />
          </Box>

          <Paper variant="outlined" sx={{ p: 2 }}>
            <Typography variant="h6" sx={{ mb: 1.5 }}>
              Telemetría GPS de Unidades
            </Typography>
            <Stack spacing={1}>
              {(torre?.vehiculos ?? []).map((v) => {
                const mapHref =
                  v.latitud_actual && v.longitud_actual
                    ? safeExternalUrl(
                        `https://www.google.com/maps?q=${encodeURIComponent(v.latitud_actual)},${encodeURIComponent(v.longitud_actual)}`,
                      )
                    : undefined;
                return (
                  <Stack
                    key={v.id_vehiculo}
                    direction={{ xs: 'column', sm: 'row' }}
                    justifyContent="space-between"
                    alignItems={{ sm: 'center' }}
                    sx={{ p: 1, border: '1px solid', borderColor: 'divider', borderRadius: 1 }}
                  >
                    <Typography variant="body2" fontWeight={600}>
                      {v.placa} · {v.marca_modelo} ({v.estado}) — {v.latitud_actual ? `${v.latitud_actual}, ${v.longitud_actual}` : 'Sin señal GPS'}
                    </Typography>
                    <Stack direction="row" spacing={1}>
                      {mapHref && (
                        <Button component={Link} href={mapHref} target="_blank" rel="noopener noreferrer" size="small">
                          Mapa
                        </Button>
                      )}
                      <Button
                        size="small"
                        variant="outlined"
                        startIcon={<MyLocationOutlined />}
                        onClick={() => {
                          setGpsVehId(v.id_vehiculo);
                          setGpsPlaca(v.placa);
                          setGpsLat(v.latitud_actual || '10.480594');
                          setGpsLng(v.longitud_actual || '-66.903606');
                          setGpsErr('');
                        }}
                      >
                        Actualizar GPS
                      </Button>
                    </Stack>
                  </Stack>
                );
              })}
              {(torre?.vehiculos ?? []).length === 0 && (
                <Typography variant="body2" color="text.secondary">
                  Sin vehículos en torre de control.
                </Typography>
              )}
            </Stack>
          </Paper>
        </Stack>
      )}

      {tab === 1 && (
        <Stack spacing={2}>
          <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2} justifyContent="space-between">
            <TextField
              select
              size="small"
              label="Filtrar estado ruta"
              value={filtroEstadoRuta}
              onChange={(e) => setFiltroEstadoRuta(e.target.value)}
              sx={{ minWidth: 200 }}
            >
              <MenuItem value="">Todas</MenuItem>
              <MenuItem value="PLANIFICADA">Planificada</MenuItem>
              <MenuItem value="EN_CURSO">En Curso</MenuItem>
              <MenuItem value="COMPLETADA">Completada</MenuItem>
              <MenuItem value="CANCELADA">Cancelada</MenuItem>
            </TextField>
            <Stack direction="row" spacing={1}>
              <Button variant="outlined" startIcon={<LocalShippingOutlined />} onClick={() => { setCotResult(null); setCotizarOpen(true); }}>
                Cotizar Delivery Ext.
              </Button>
              <Button
                variant="contained"
                startIcon={<RouteOutlined />}
                onClick={() => {
                  setVrpErr('');
                  setVrpOpen(true);
                }}
              >
                Optimizar VRP IA
              </Button>
            </Stack>
          </Stack>
          <DataTable
            columns={colsRutas}
            rows={rutas}
            getRowKey={(r) => r.id_ruta}
            loading={cargandoRutas}
            emptyMessage="Sin rutas de despacho."
          />
        </Stack>
      )}

      {tab === 2 && (
        <Stack spacing={2}>
          <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2} justifyContent="space-between">
            <Stack direction="row" spacing={2}>
              <TextField size="small" label="Buscar vehículo" value={searchVehiculo} onChange={(e) => setSearchVehiculo(e.target.value)} />
              <TextField
                select
                size="small"
                label="Estado vehículo"
                value={filtroEstadoVehiculo}
                onChange={(e) => setFiltroEstadoVehiculo(e.target.value)}
                sx={{ minWidth: 180 }}
              >
                <MenuItem value="">Todos</MenuItem>
                {ESTADOS_VEHICULO.map((es) => (
                  <MenuItem key={es} value={es}>
                    {es}
                  </MenuItem>
                ))}
              </TextField>
            </Stack>
            <Button
              variant="contained"
              startIcon={<AddOutlined />}
              onClick={() => {
                setVehEdit(null);
                setVehPlaca('');
                setVehMarca('');
                setVehTipo('PANEL');
                setVehCapKg('1500.00');
                setVehVel('40.00');
                setVehErr('');
                setVehDlgOpen(true);
              }}
            >
              Nuevo vehículo
            </Button>
          </Stack>
          <DataTable columns={colsVehiculos} rows={vehiculos} getRowKey={(v) => v.id_vehiculo} loading={cargandoVehiculos} emptyMessage="Sin vehículos." />
        </Stack>
      )}

      {tab === 3 && (
        <Stack spacing={2}>
          <Stack direction="row" justifyContent="flex-end">
            <Button
              variant="contained"
              startIcon={<AddOutlined />}
              onClick={() => {
                setCondEdit(null);
                setCondNombre('');
                setCondCedula('');
                setCondTel('');
                setCondLicencia('5TA');
                setCondVehId('');
                setCondDisp(true);
                setCondErr('');
                setCondDlgOpen(true);
              }}
            >
              Nuevo conductor
            </Button>
          </Stack>
          <DataTable columns={colsConductores} rows={conductores} getRowKey={(c) => c.id_conductor} loading={cargandoConductores} emptyMessage="Sin conductores." />
        </Stack>
      )}

      {tab === 4 && (
        <Stack spacing={3}>
          <Stack direction="row" justifyContent="space-between" alignItems="center">
            <Typography variant="h6">Zonas Logísticas</Typography>
            <Button
              variant="contained"
              startIcon={<AddOutlined />}
              onClick={() => {
                setZonaEdit(null);
                setZonaCodigo('');
                setZonaNombre('');
                setZonaCiudad('');
                setZonaTarifaBase('10.00');
                setZonaErr('');
                setZonaDlgOpen(true);
              }}
            >
              Nueva zona
            </Button>
          </Stack>
          <DataTable columns={colsZonas} rows={zonas} getRowKey={(z) => z.id_zona} loading={cargandoZonas} emptyMessage="Sin zonas logísticas." />

          <Divider />

          <Stack direction={{ xs: 'column', sm: 'row' }} justifyContent="space-between" alignItems={{ sm: 'center' }} spacing={2}>
            <Stack direction="row" spacing={2} alignItems="center">
              <Typography variant="h6">Tarifas de Flete</Typography>
              <TextField
                select
                size="small"
                label="Filtrar zona tarifa"
                value={filtroZonaTarifa}
                onChange={(e) => setFiltroZonaTarifa(e.target.value)}
                sx={{ minWidth: 200 }}
              >
                <MenuItem value="">Todas las zonas</MenuItem>
                {zonas.map((z) => (
                  <MenuItem key={z.id_zona} value={z.id_zona}>
                    {z.nombre}
                  </MenuItem>
                ))}
              </TextField>
            </Stack>
            <Button
              variant="contained"
              startIcon={<AddOutlined />}
              onClick={() => {
                setTarEdit(null);
                setTarZonaId(zonas[0]?.id_zona ?? '');
                setTarTipo('FIJA');
                setTarBase('15.00');
                setTarUnit('0.50');
                setTarMin('10.00');
                setTarErr('');
                setTarDlgOpen(true);
              }}
            >
              Nueva tarifa
            </Button>
          </Stack>
          <DataTable columns={colsTarifas} rows={tarifas} getRowKey={(t) => t.id_tarifa} loading={cargandoTarifas} emptyMessage="Sin tarifas." />
        </Stack>
      )}

      {/* Diálogo GPS */}
      <Dialog open={Boolean(gpsVehId)} onClose={() => setGpsVehId('')} fullWidth maxWidth="xs">
        <DialogTitle>Actualizar GPS · {gpsPlaca}</DialogTitle>
        <DialogContent>
          <Stack spacing={2} sx={{ mt: 1 }}>
            {gpsErr && <Alert severity="error">{gpsErr}</Alert>}
            <TextField label="Latitud GPS" value={gpsLat} onChange={(e) => setGpsLat(e.target.value)} fullWidth />
            <TextField label="Longitud GPS" value={gpsLng} onChange={(e) => setGpsLng(e.target.value)} fullWidth />
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setGpsVehId('')}>Cancelar</Button>
          <Button variant="contained" onClick={() => actualizarGps.mutate(newIdempotencyKey())} disabled={actualizarGps.isPending}>
            Guardar GPS
          </Button>
        </DialogActions>
      </Dialog>

      {/* Diálogo VRP */}
      <Dialog open={vrpOpen} onClose={() => setVrpOpen(false)} fullWidth maxWidth="sm">
        <DialogTitle>Optimizar Rutas VRP IA</DialogTitle>
        <DialogContent>
          <Stack spacing={2} sx={{ mt: 1 }}>
            {vrpErr && <Alert severity="error">{vrpErr}</Alert>}
            <TextField select label="Almacén origen VRP" value={vrpAlmacen} onChange={(e) => setVrpAlmacen(e.target.value)} fullWidth>
              {almacenes.map((a) => (
                <MenuItem key={a.id_almacen} value={a.id_almacen}>
                  {a.nombre_almacen}
                </MenuItem>
              ))}
            </TextField>
            <TextField
              select
              label="Despachos pendientes VRP"
              SelectProps={{
                multiple: true,
                renderValue: (selected) => (selected as string[]).map((id) => despachosDispMap.get(id) ?? id).join(', '),
              }}
              value={vrpDespachos}
              onChange={(e) => setVrpDespachos(typeof e.target.value === 'string' ? e.target.value.split(',') : (e.target.value as string[]))}
              fullWidth
            >
              {despachosPendientes.map((d) => (
                <MenuItem key={d.id_despacho} value={d.id_despacho}>
                  <Checkbox checked={vrpDespachos.includes(d.id_despacho)} />
                  <ListItemText primary={`${d.numero_despacho} · ${d.direccion_destino}`} />
                </MenuItem>
              ))}
            </TextField>
            <TextField
              select
              label="Vehículos VRP"
              SelectProps={{
                multiple: true,
                renderValue: (selected) => (selected as string[]).map((id) => vehiculosMap.get(id) ?? id).join(', '),
              }}
              value={vrpVehiculos}
              onChange={(e) => setVrpVehiculos(typeof e.target.value === 'string' ? e.target.value.split(',') : (e.target.value as string[]))}
              fullWidth
            >
              {vehiculos.map((v) => (
                <MenuItem key={v.id_vehiculo} value={v.id_vehiculo}>
                  <Checkbox checked={vrpVehiculos.includes(v.id_vehiculo)} />
                  <ListItemText primary={`${v.placa} (${v.estado})`} />
                </MenuItem>
              ))}
            </TextField>
            <Stack direction="row" spacing={1}>
              <TextField label="Origen Lat" value={vrpLat} onChange={(e) => setVrpLat(e.target.value)} fullWidth />
              <TextField label="Origen Lng" value={vrpLng} onChange={(e) => setVrpLng(e.target.value)} fullWidth />
              <TextField label="Factor tráfico" value={vrpFactor} onChange={(e) => setVrpFactor(e.target.value)} fullWidth />
            </Stack>
            <TextField select label="Zona logística opcional" value={vrpZona} onChange={(e) => setVrpZona(e.target.value)} fullWidth>
              <MenuItem value="">Automática / Ninguna</MenuItem>
              {zonas.map((z) => (
                <MenuItem key={z.id_zona} value={z.id_zona}>
                  {z.nombre}
                </MenuItem>
              ))}
            </TextField>
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setVrpOpen(false)}>Cancelar</Button>
          <Button
            variant="contained"
            disabled={!vrpAlmacen || vrpDespachos.length === 0 || vrpVehiculos.length === 0 || optimizarVrp.isPending}
            onClick={() => optimizarVrp.mutate(newIdempotencyKey())}
          >
            Ejecutar VRP
          </Button>
        </DialogActions>
      </Dialog>

      {/* Diálogo Cotizar Delivery Externo */}
      <Dialog open={cotizarOpen} onClose={() => setCotizarOpen(false)} fullWidth maxWidth="xs">
        <DialogTitle>Cotizar Delivery Externo</DialogTitle>
        <DialogContent>
          <Stack spacing={2} sx={{ mt: 1 }}>
            <TextField select label="Proveedor delivery" value={cotProv} onChange={(e) => setCotProv(e.target.value as ProveedorDeliveryExterno)} fullWidth>
              {PROVEEDORES_EXT.map((p) => (
                <MenuItem key={p} value={p}>
                  {p}
                </MenuItem>
              ))}
            </TextField>
            <Stack direction="row" spacing={1}>
              <TextField label="Origen Lat" value={cotOriLat} onChange={(e) => setCotOriLat(e.target.value)} fullWidth />
              <TextField label="Origen Lng" value={cotOriLng} onChange={(e) => setCotOriLng(e.target.value)} fullWidth />
            </Stack>
            <Stack direction="row" spacing={1}>
              <TextField label="Destino Lat" value={cotDesLat} onChange={(e) => setCotDesLat(e.target.value)} fullWidth />
              <TextField label="Destino Lng" value={cotDesLng} onChange={(e) => setCotDesLng(e.target.value)} fullWidth />
            </Stack>
            <TextField label="Peso (kg)" value={cotPeso} onChange={(e) => setCotPeso(e.target.value)} fullWidth />
            {cotResult && <Alert severity="info">Tarifa USD: {String(cotResult.tarifa_usd ?? cotResult.precio_usd ?? JSON.stringify(cotResult))}</Alert>}
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setCotizarOpen(false)}>Cerrar</Button>
          <Button variant="contained" onClick={() => cotizarDel.mutate()} disabled={cotizarDel.isPending}>
            Cotizar envío
          </Button>
        </DialogActions>
      </Dialog>

      {/* Diálogo Solicitar Delivery Externo */}
      <Dialog open={Boolean(delivRuta)} onClose={() => setDelivRuta(null)} fullWidth maxWidth="xs">
        <DialogTitle>Asignar Delivery Externo · {delivRuta?.codigo}</DialogTitle>
        <DialogContent>
          <Stack spacing={2} sx={{ mt: 1 }}>
            {delivErr && <Alert severity="error">{delivErr}</Alert>}
            <TextField select label="Proveedor externo" value={delivProv} onChange={(e) => setDelivProv(e.target.value as ProveedorDeliveryExterno)} fullWidth>
              {PROVEEDORES_EXT.map((p) => (
                <MenuItem key={p} value={p}>
                  {p}
                </MenuItem>
              ))}
            </TextField>
            <Stack direction="row" spacing={1}>
              <TextField label="Latitud destino" value={delivLat} onChange={(e) => setDelivLat(e.target.value)} fullWidth />
              <TextField label="Longitud destino" value={delivLng} onChange={(e) => setDelivLng(e.target.value)} fullWidth />
            </Stack>
            <TextField label="Dirección destino" value={delivDir} onChange={(e) => setDelivDir(e.target.value)} fullWidth />
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setDelivRuta(null)}>Cancelar</Button>
          <Button variant="contained" onClick={() => solicitarDelivery.mutate(newIdempotencyKey())} disabled={!delivDir.trim() || solicitarDelivery.isPending}>
            Solicitar unidad
          </Button>
        </DialogActions>
      </Dialog>

      {/* Diálogo Guía SENIAT */}
      <Dialog open={Boolean(guiaRuta)} onClose={() => setGuiaRuta(null)} fullWidth maxWidth="xs">
        <DialogTitle>Emitir Guía SENIAT · {guiaRuta?.codigo}</DialogTitle>
        <DialogContent>
          <Stack spacing={2} sx={{ mt: 1 }}>
            {guiaErr && <Alert severity="error">{guiaErr}</Alert>}
            <TextField select label="Imprenta Digital" value={guiaProv} onChange={(e) => setGuiaProv(e.target.value as ProveedorGuiaSeniat)} fullWidth>
              <MenuItem value="SIMULADO">Simulado VE</MenuItem>
              <MenuItem value="UNIDIGITAL">Unidigital SENIAT</MenuItem>
            </TextField>
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setGuiaRuta(null)}>Cancelar</Button>
          <Button variant="contained" onClick={() => emitirGuia.mutate(newIdempotencyKey())} disabled={emitirGuia.isPending}>
            Confirmar Guía SENIAT
          </Button>
        </DialogActions>
      </Dialog>

      {/* Diálogos CRUD Vehículo / Conductor / Zona / Tarifa */}
      <Dialog open={vehDlgOpen} onClose={() => setVehDlgOpen(false)} fullWidth maxWidth="xs">
        <DialogTitle>{vehEdit ? 'Editar vehículo' : 'Nuevo vehículo TMS'}</DialogTitle>
        <DialogContent>
          <Stack spacing={2} sx={{ mt: 1 }}>
            {vehErr && <Alert severity="error">{vehErr}</Alert>}
            <TextField label="Placa" value={vehPlaca} onChange={(e) => setVehPlaca(e.target.value)} fullWidth />
            <TextField label="Marca y modelo" value={vehMarca} onChange={(e) => setVehMarca(e.target.value)} fullWidth />
            <TextField select label="Tipo vehículo" value={vehTipo} onChange={(e) => setVehTipo(e.target.value as TipoVehiculoTms)} fullWidth>
              {TIPOS_VEHICULO.map((tv) => (
                <MenuItem key={tv} value={tv}>
                  {tv}
                </MenuItem>
              ))}
            </TextField>
            <Stack direction="row" spacing={1}>
              <TextField label="Capacidad (kg)" value={vehCapKg} onChange={(e) => setVehCapKg(e.target.value)} fullWidth />
              <TextField label="Velocidad (km/h)" value={vehVel} onChange={(e) => setVehVel(e.target.value)} fullWidth />
            </Stack>
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setVehDlgOpen(false)}>Cancelar</Button>
          <Button variant="contained" onClick={() => guardarVehiculo.mutate()} disabled={!vehPlaca.trim() || !vehMarca.trim()}>
            Guardar vehículo
          </Button>
        </DialogActions>
      </Dialog>

      <Dialog open={condDlgOpen} onClose={() => setCondDlgOpen(false)} fullWidth maxWidth="xs">
        <DialogTitle>{condEdit ? 'Editar conductor' : 'Nuevo conductor TMS'}</DialogTitle>
        <DialogContent>
          <Stack spacing={2} sx={{ mt: 1 }}>
            {condErr && <Alert severity="error">{condErr}</Alert>}
            <TextField label="Nombre completo" value={condNombre} onChange={(e) => setCondNombre(e.target.value)} fullWidth />
            <TextField label="Cédula conductor" value={condCedula} onChange={(e) => setCondCedula(e.target.value)} fullWidth />
            <Stack direction="row" spacing={1}>
              <TextField label="Teléfono conductor" value={condTel} onChange={(e) => setCondTel(e.target.value)} fullWidth />
              <TextField label="Grado licencia" value={condLicencia} onChange={(e) => setCondLicencia(e.target.value)} fullWidth />
            </Stack>
            <TextField select label="Vehículo asignado" value={condVehId} onChange={(e) => setCondVehId(e.target.value)} fullWidth>
              <MenuItem value="">Sin vehículo fijo</MenuItem>
              {vehiculos.map((v) => (
                <MenuItem key={v.id_vehiculo} value={v.id_vehiculo}>
                  {v.placa} · {v.marca_modelo}
                </MenuItem>
              ))}
            </TextField>
            <FormControlLabel control={<Switch checked={condDisp} onChange={(_, v) => setCondDisp(v)} />} label="Conductor disponible" />
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setCondDlgOpen(false)}>Cancelar</Button>
          <Button variant="contained" onClick={() => guardarConductor.mutate()} disabled={!condNombre.trim() || !condCedula.trim()}>
            Guardar conductor
          </Button>
        </DialogActions>
      </Dialog>

      <Dialog open={zonaDlgOpen} onClose={() => setZonaDlgOpen(false)} fullWidth maxWidth="xs">
        <DialogTitle>{zonaEdit ? 'Editar zona logística' : 'Nueva zona logística'}</DialogTitle>
        <DialogContent>
          <Stack spacing={2} sx={{ mt: 1 }}>
            {zonaErr && <Alert severity="error">{zonaErr}</Alert>}
            <TextField label="Código zona" value={zonaCodigo} onChange={(e) => setZonaCodigo(e.target.value)} fullWidth />
            <TextField label="Nombre zona" value={zonaNombre} onChange={(e) => setZonaNombre(e.target.value)} fullWidth />
            <TextField label="Ciudad" value={zonaCiudad} onChange={(e) => setZonaCiudad(e.target.value)} fullWidth />
            <TextField label="Tarifa base USD" value={zonaTarifaBase} onChange={(e) => setZonaTarifaBase(e.target.value)} fullWidth />
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setZonaDlgOpen(false)}>Cancelar</Button>
          <Button variant="contained" onClick={() => guardarZona.mutate()} disabled={!zonaCodigo.trim() || !zonaNombre.trim()}>
            Guardar zona
          </Button>
        </DialogActions>
      </Dialog>

      <Dialog open={tarDlgOpen} onClose={() => setTarDlgOpen(false)} fullWidth maxWidth="xs">
        <DialogTitle>{tarEdit ? 'Editar tarifa flete' : 'Nueva tarifa flete'}</DialogTitle>
        <DialogContent>
          <Stack spacing={2} sx={{ mt: 1 }}>
            {tarErr && <Alert severity="error">{tarErr}</Alert>}
            <TextField select label="Zona tarifa" value={tarZonaId} onChange={(e) => setTarZonaId(e.target.value)} fullWidth>
              {zonas.map((z) => (
                <MenuItem key={z.id_zona} value={z.id_zona}>
                  {z.nombre}
                </MenuItem>
              ))}
            </TextField>
            <TextField select label="Tipo cálculo" value={tarTipo} onChange={(e) => setTarTipo(e.target.value as TipoCalculoFlete)} fullWidth>
              {TIPOS_CALCULO_FLETE.map((tc) => (
                <MenuItem key={tc} value={tc}>
                  {tc}
                </MenuItem>
              ))}
            </TextField>
            <Stack direction="row" spacing={1}>
              <TextField label="Monto base USD" value={tarBase} onChange={(e) => setTarBase(e.target.value)} fullWidth />
              <TextField label="Tarifa unidad USD" value={tarUnit} onChange={(e) => setTarUnit(e.target.value)} fullWidth />
              <TextField label="Mínimo USD" value={tarMin} onChange={(e) => setTarMin(e.target.value)} fullWidth />
            </Stack>
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setTarDlgOpen(false)}>Cancelar</Button>
          <Button variant="contained" onClick={() => guardarTarifa.mutate()} disabled={!tarZonaId}>
            Guardar tarifa
          </Button>
        </DialogActions>
      </Dialog>

      {/* Drawer Paradas & Tracking WhatsApp */}
      <Drawer anchor="right" open={Boolean(rutaDrawer)} onClose={() => setRutaDrawer(null)} slotProps={{ paper: { sx: { width: { xs: '100%', sm: 520 }, p: 3 } } }}>
        {rutaDrawer && (
          <Stack spacing={2}>
            <Stack direction="row" justifyContent="space-between" alignItems="center">
              <Typography variant="h6">Paradas de {rutaDrawer.codigo}</Typography>
              <Button size="small" onClick={() => setRutaDrawer(null)}>
                Cerrar
              </Button>
            </Stack>
            <Divider />
            {cargandoParadas && <Typography color="text.secondary">Cargando paradas…</Typography>}
            {paradasRuta.map((p: ParadaEntregaTms) => (
              <Paper key={p.id_parada} variant="outlined" sx={{ p: 1.5 }}>
                <Stack spacing={1}>
                  <Stack direction="row" justifyContent="space-between" alignItems="center">
                    <Typography fontWeight={600}>
                      #{p.secuencia} · {p.despacho_numero}
                    </Typography>
                    <Chip size="small" label={p.estado_display ?? p.estado} />
                  </Stack>
                  <Typography variant="body2" color="text.secondary">
                    {p.direccion_texto}
                  </Typography>
                  <Stack direction="row" spacing={1}>
                    <Button
                      size="small"
                      variant="outlined"
                      href={
                        shouldUseHashRouter()
                          ? `#/tracking/${p.token_tracking}`
                          : `/tracking/${p.token_tracking}`
                      }
                      target="_blank"
                      rel="noopener noreferrer"
                    >
                      Ver tracking público
                    </Button>
                    <Button size="small" color="success" startIcon={<WhatsAppIcon />} onClick={() => void abrirWhatsappParada(p.id_parada)}>
                      WhatsApp tracking
                    </Button>
                  </Stack>
                </Stack>
              </Paper>
            ))}
            {!cargandoParadas && paradasRuta.length === 0 && (
              <Typography color="text.secondary">Sin paradas asociadas.</Typography>
            )}
          </Stack>
        )}
      </Drawer>
    </PageContainer>
  );
}
