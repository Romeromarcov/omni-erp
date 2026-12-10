import { useEffect, useMemo, useRef, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  Alert,
  Box,
  Button,
  Card,
  CardContent,
  Checkbox,
  Chip,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  FormControlLabel,
  Link,
  MenuItem,
  Paper,
  Stack,
  TextField,
  Typography,
} from '@mui/material';
import AssignmentReturnOutlined from '@mui/icons-material/AssignmentReturnOutlined';
import CameraAltOutlined from '@mui/icons-material/CameraAltOutlined';
import CheckCircleOutlined from '@mui/icons-material/CheckCircleOutlined';
import LocalShippingOutlined from '@mui/icons-material/LocalShippingOutlined';
import LogoutOutlined from '@mui/icons-material/LogoutOutlined';
import MapOutlined from '@mui/icons-material/MapOutlined';
import MyLocationOutlined from '@mui/icons-material/MyLocationOutlined';
import NavigationOutlined from '@mui/icons-material/NavigationOutlined';
import PinOutlined from '@mui/icons-material/PinOutlined';
import QrCodeScannerOutlined from '@mui/icons-material/QrCodeScannerOutlined';
import { PageContainer, PageHeader, StatusChip } from '../../components/ui';
import MapaRutaTms from '../../components/tms/MapaRutaTms';
import {
  clearDriverPortalSession,
  comprimirImagenEpod,
  getDriverPortalSession,
  portalConductorService,
  portalVendedorService,
  safeExternalUrl,
  setDriverPortalSession,
  type DetalleEPODPayload,
  type DriverPortalSession,
  type ItemParadaPortalConductor,
  type ParadaPortalConductor,
  type RutaPortalConductor,
} from '../../services/portalesService';
import { tmsService } from '../../services/tmsService';
import { tmsKeys } from '../../lib/queryKeys';
import { newIdempotencyKey } from '../../lib/idempotency';
import { mutationRetry } from '../../lib/queryClient';
import { useOnlineStatus } from '../../hooks/useOnlineStatus';
import {
  enqueueDomainOutbox,
  flushDomainOutbox,
  isTransientOfflineError,
  useDomainOutbox,
} from '../../lib/domainOutbox';
import { getEmpresaId } from '../../utils/empresa';
import { mensajeDeError } from '../../utils/api';

type ResultadoEPOD = 'ENTREGADA' | 'ENTREGA_PARCIAL' | 'RECHAZADA';

function claveItemParada(item: ItemParadaPortalConductor): string {
  return item.id_detalle_despacho || item.id_producto;
}

function extraerQrQueryInicial(): string {
  if (typeof window === 'undefined') return '';
  try {
    const sp = new URLSearchParams(window.location.search);
    const directo = sp.get('qr');
    if (directo) return directo.trim();
    const hash = window.location.hash || '';
    const qIdx = hash.indexOf('?');
    if (qIdx >= 0) {
      const hsp = new URLSearchParams(hash.slice(qIdx + 1));
      return (hsp.get('qr') || '').trim();
    }
  } catch {
    /* noop */
  }
  return '';
}

export interface PortalConductorPageProps {
  initialQrToken?: string;
  forceQrLoginIfUnauthenticated?: boolean;
}

export default function PortalConductorPage({
  initialQrToken,
  forceQrLoginIfUnauthenticated = false,
}: PortalConductorPageProps = {}) {
  const qrInicial = useMemo(
    () => (initialQrToken?.trim() || extraerQrQueryInicial()),
    [initialQrToken],
  );
  const [driverSession, setDriverSession] = useState<DriverPortalSession | null>(() =>
    getDriverPortalSession(),
  );
  const [modoLoginQr, setModoLoginQr] = useState<boolean>(() =>
    Boolean((qrInicial || forceQrLoginIfUnauthenticated) && !getDriverPortalSession()),
  );
  const [qrTokenInput, setQrTokenInput] = useState<string>(qrInicial);
  const [qrCedulaInput, setQrCedulaInput] = useState<string>('');
  const [qrPinInput, setQrPinInput] = useState<string>('');

  const empresaId = driverSession?.empresa_id ?? getEmpresaId();
  const queryClient = useQueryClient();
  const online = useOnlineStatus();
  const { pending: conductorPending, conflicts: conductorConflicts } = useDomainOutbox({
    domain: 'conductor',
    empresaId: empresaId ?? '',
  });

  const [filtroConductor, setFiltroConductor] = useState('');
  const [feedback, setFeedback] = useState<{ tipo: 'success' | 'error'; msg: string } | null>(null);

  // Dialogo escaneo de bulto
  const [paradaScan, setParadaScan] = useState<ParadaPortalConductor | null>(null);
  const [codigoBulto, setCodigoBulto] = useState('');

  // Dialogo ePOD
  const [paradaEpod, setParadaEpod] = useState<ParadaPortalConductor | null>(null);
  const [resultadoEpod, setResultadoEpod] = useState<ResultadoEPOD>('ENTREGADA');
  const [receptorNombre, setReceptorNombre] = useState('');
  const [receptorCedula, setReceptorCedula] = useState('');
  const [firmaBase64, setFirmaBase64] = useState('');
  const [fotoUrl, setFotoUrl] = useState('');
  const [fotoPreviewNombre, setFotoPreviewNombre] = useState('');
  const [latitud, setLatitud] = useState('10.481000');
  const [longitud, setLongitud] = useState('-66.858000');
  const [gpsMensaje, setGpsMensaje] = useState('');
  const [observaciones, setObservaciones] = useState('');
  const [motivoRechazo, setMotivoRechazo] = useState('');
  const [causalSeleccionada, setCausalSeleccionada] = useState('');
  const [autoAprenderGps, setAutoAprenderGps] = useState(false);
  const [incluirCobro, setIncluirCobro] = useState(false);
  const [cobroMonto, setCobroMonto] = useState('');
  const [cobroMoneda, setCobroMoneda] = useState('');
  const [cobroMetodo, setCobroMetodo] = useState('');
  const [cobroRef, setCobroRef] = useState('');
  const [cantidadesParciales, setCantidadesParciales] = useState<Map<string, string>>(() => new Map());
  const [motivoFaltanteParcial, setMotivoFaltanteParcial] = useState('');

  // Dialogo Devolución en Puerta (Facturas históricas <= 180 días)
  const [devolucionCtx, setDevolucionCtx] = useState<{
    ruta: RutaPortalConductor;
    parada: ParadaPortalConductor;
  } | null>(null);
  const [devFacturaId, setDevFacturaId] = useState('');
  const [devCausalId, setDevCausalId] = useState('');
  const [devSku, setDevSku] = useState('');
  const [devNombreProd, setDevNombreProd] = useState('');
  const [devCantidad, setDevCantidad] = useState('1');
  const [devObservaciones, setDevObservaciones] = useState('');
  const [devFotoEvidencia, setDevFotoEvidencia] = useState('');

  // Canvas de firma táctil
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const dibujandoRef = useRef(false);
  const flushingQrRef = useRef(false);

  const esSesionQrLigera = Boolean(driverSession);
  const bloquearConsultasHastaLoginQr = modoLoginQr && !esSesionQrLigera;

  // Sincroniza automáticamente la cola offline del dominio 'conductor' en sesiones ligeras QR + PIN
  // (donde useGlobalSync de AppLayout no corre porque no existe JWT administrativo).
  useEffect(() => {
    const tokenQrActivo = driverSession?.driver_token;
    const empQrActiva = driverSession?.empresa_id;
    if (!online || !tokenQrActivo || !empQrActiva || conductorPending.length === 0 || flushingQrRef.current) {
      return;
    }
    flushingQrRef.current = true;
    void flushDomainOutbox(
      (endpoint, payload, idempotencyKey) =>
        portalConductorService.postOfflineOutboxItem(endpoint, payload, idempotencyKey, tokenQrActivo),
      { domain: 'conductor', empresaId: empQrActiva },
    )
      .then((res) => {
        if (res.enviados > 0) {
          setFeedback({
            tipo: 'success',
            msg: `${res.enviados} operación(es) offline sincronizada(s) automáticamente.`,
          });
          void queryClient.invalidateQueries({ queryKey: ['portal-conductor'] });
        }
      })
      .finally(() => {
        flushingQrRef.current = false;
      });
  }, [online, driverSession?.driver_token, driverSession?.empresa_id, conductorPending.length, queryClient]);

  const { data: rutasData, isLoading, isError: errorRutas, error: detalleErrorRutas } = useQuery({
    queryKey: ['portal-conductor', 'mis-rutas', empresaId, filtroConductor, driverSession?.driver_token ?? 'jwt'],
    queryFn: () =>
      portalConductorService.getMisRutas({
        empresa: esSesionQrLigera ? undefined : (empresaId ?? undefined),
        conductor: esSesionQrLigera ? undefined : (filtroConductor || undefined),
        driverToken: driverSession?.driver_token,
      }),
    enabled: !bloquearConsultasHastaLoginQr,
  });

  const { data: conductores = [] } = useQuery({
    queryKey: tmsKeys.conductores(),
    queryFn: () => tmsService.conductores.list(),
    enabled: !esSesionQrLigera && !bloquearConsultasHastaLoginQr,
  });

  const { data: monedas = [] } = useQuery({
    queryKey: ['portal-conductor', 'monedas'],
    queryFn: () => portalVendedorService.getMonedasCatalogo(),
    enabled: !esSesionQrLigera && !bloquearConsultasHastaLoginQr,
  });

  const { data: metodosPago = [] } = useQuery({
    queryKey: ['portal-conductor', 'metodos-pago'],
    queryFn: () => portalVendedorService.getMetodosPagoCatalogo(),
    enabled: !esSesionQrLigera && !bloquearConsultasHastaLoginQr,
  });

  const { data: facturasRetornablesData } = useQuery({
    queryKey: [
      'portal-conductor',
      'facturas-retornables',
      devolucionCtx?.parada.cliente_id,
      devolucionCtx?.ruta.id_ruta,
      driverSession?.driver_token ?? 'jwt',
    ],
    queryFn: () =>
      portalConductorService.getFacturasRetornables(
        devolucionCtx!.parada.cliente_id!,
        devolucionCtx!.ruta.id_ruta,
        driverSession?.driver_token,
      ),
    enabled: Boolean(devolucionCtx?.parada.cliente_id),
  });

  const loginPinMut = useMutation({
    mutationFn: () =>
      portalConductorService.autenticarPin({
        token_qr: qrTokenInput.trim(),
        cedula: qrCedulaInput.trim(),
        pin: qrPinInput.trim(),
      }),
    onSuccess: (sess) => {
      setDriverPortalSession(sess);
      setDriverSession(sess);
      setModoLoginQr(false);
      setQrPinInput('');
      setFeedback({
        tipo: 'success',
        msg: `Bienvenido, ${sess.conductor_nombre}. Ruta activa: ${sess.ruta_codigo}.`,
      });
      void queryClient.invalidateQueries({ queryKey: ['portal-conductor', 'mis-rutas'] });
    },
    onError: (err) => setFeedback({ tipo: 'error', msg: mensajeDeError(err, 'No se pudo validar el PIN.') }),
  });

  const cerrarSesionQr = () => {
    clearDriverPortalSession();
    setDriverSession(null);
    setModoLoginQr(true);
    setFeedback({ tipo: 'success', msg: 'Sesión ligera del chofer cerrada.' });
  };

  const reportarUbicacionMut = useMutation({
    retry: mutationRetry,
    mutationFn: (rutaId: string) =>
      portalConductorService.registrarUbicacion(
        { id_ruta: rutaId, latitud, longitud },
        newIdempotencyKey(),
        driverSession?.driver_token,
      ),
    onSuccess: (res) => {
      setFeedback({
        tipo: 'success',
        msg: `Ubicación GPS reportada (${res.placa}: ${res.latitud_actual}, ${res.longitud_actual}).`,
      });
      void queryClient.invalidateQueries({ queryKey: ['portal-conductor', 'mis-rutas'] });
    },
    onError: (err) => setFeedback({ tipo: 'error', msg: mensajeDeError(err) }),
  });

  const scanMut = useMutation({
    networkMode: 'always',
    retry: mutationRetry,
    mutationFn: async (idempotencyKey: string) => {
      if (!paradaScan) throw new Error('Selecciona una parada.');
      const payload = { codigo_bulto: codigoBulto };
      const endpoint = `/despacho/portal-conductor/paradas/${paradaScan.id_parada}/escanear-bulto/`;
      const encolarOffline = async () => {
        await enqueueDomainOutbox({
          idempotencyKey,
          domain: 'conductor',
          action: 'conductor_escanear',
          empresaId: empresaId ?? '',
          endpoint,
          payload,
          label: `Escaneo bulto ${codigoBulto} · Parada #${paradaScan.secuencia}`,
        });
        return { offlineQueued: true as const, codigo_bulto: codigoBulto };
      };
      if (!online) {
        return encolarOffline();
      }
      try {
        const res = await portalConductorService.escanearBulto(
          paradaScan.id_parada,
          payload,
          idempotencyKey,
          driverSession?.driver_token,
        );
        return { offlineQueued: false as const, res };
      } catch (err) {
        if (isTransientOfflineError(err)) {
          return encolarOffline();
        }
        throw err;
      }
    },
    onSuccess: (outcome) => {
      if (outcome.offlineQueued) {
        setFeedback({
          tipo: 'success',
          msg: `Bulto ${outcome.codigo_bulto} guardado en cola offline; se sincronizará al recuperar la conexión.`,
        });
      } else {
        setFeedback({ tipo: 'success', msg: `Bulto ${outcome.res.codigo_bulto} verificado en parada.` });
      }
      setParadaScan(null);
      setCodigoBulto('');
    },
    onError: (err) => setFeedback({ tipo: 'error', msg: mensajeDeError(err) }),
  });

  const epodMut = useMutation({
    networkMode: 'always',
    retry: mutationRetry,
    mutationFn: async (idempotencyKey: string) => {
      if (!paradaEpod) throw new Error('Selecciona una parada.');
      const itemsParada = paradaEpod.items_parada ?? [];
      const detallesEntrega: DetalleEPODPayload[] | undefined =
        resultadoEpod === 'ENTREGA_PARCIAL'
          ? itemsParada.map((item) => {
              const rawVal = cantidadesParciales.get(claveItemParada(item)) ?? item.cantidad_despachada;
              const num = Math.max(0, Math.min(Number(item.cantidad_despachada) || 0, Number(rawVal) || 0));
              return {
                id_detalle_despacho: item.id_detalle_despacho || null,
                id_producto: item.id_producto || null,
                cantidad_entregada: num.toFixed(4),
              };
            })
          : undefined;
      const obsFinal =
        resultadoEpod === 'ENTREGA_PARCIAL' && motivoFaltanteParcial.trim()
          ? [observaciones.trim(), `Faltante: ${motivoFaltanteParcial.trim()}`].filter(Boolean).join(' | ')
          : observaciones;
      const payload = {
        resultado: resultadoEpod,
        receptor_nombre: receptorNombre,
        receptor_cedula: receptorCedula,
        firma_base64: firmaBase64,
        foto_url: fotoUrl,
        latitud: latitud || null,
        longitud: longitud || null,
        observaciones: obsFinal,
        motivo_rechazo:
          resultadoEpod === 'RECHAZADA'
            ? motivoRechazo
            : resultadoEpod === 'ENTREGA_PARCIAL'
              ? motivoFaltanteParcial.trim()
              : '',
        cobro: incluirCobro
          ? {
              monto: cobroMonto,
              id_moneda: cobroMoneda,
              id_metodo_pago: cobroMetodo,
              referencia: cobroRef,
            }
          : null,
        ...(autoAprenderGps ? { actualizar_gps_cliente: true } : {}),
        ...(causalSeleccionada ? { causal: causalSeleccionada } : {}),
        ...(detallesEntrega ? { detalles_entrega: detallesEntrega } : {}),
      };
      const endpoint = `/despacho/portal-conductor/paradas/${paradaEpod.id_parada}/epod/`;
      const encolarOffline = async () => {
        await enqueueDomainOutbox({
          idempotencyKey,
          domain: 'conductor',
          action: 'conductor_epod',
          empresaId: empresaId ?? '',
          endpoint,
          payload: payload as unknown as Record<string, unknown>,
          label: `ePOD ${paradaEpod.despacho_numero} (${resultadoEpod})`,
        });
        return { offlineQueued: true as const };
      };
      if (!online) {
        return encolarOffline();
      }
      try {
        const res = await portalConductorService.registrarEpod(
          paradaEpod.id_parada,
          payload,
          idempotencyKey,
          driverSession?.driver_token,
        );
        return { offlineQueued: false as const, res };
      } catch (err) {
        if (isTransientOfflineError(err)) {
          return encolarOffline();
        }
        throw err;
      }
    },
    onSuccess: (outcome) => {
      if (outcome.offlineQueued) {
        setFeedback({
          tipo: 'success',
          msg: 'ePOD guardado en cola offline; se sincronizará al recuperar la conexión.',
        });
      } else {
        setFeedback({
          tipo: 'success',
          msg: `ePOD registrado · Despacho ${outcome.res.despacho_estado}${outcome.res.pago_id ? ' · Cobro aplicado' : ''}.`,
        });
        void queryClient.invalidateQueries({ queryKey: ['portal-conductor', 'mis-rutas'] });
      }
      setParadaEpod(null);
      setResultadoEpod('ENTREGADA');
      setReceptorNombre('');
      setReceptorCedula('');
      setFirmaBase64('');
      setFotoUrl('');
      setFotoPreviewNombre('');
      setGpsMensaje('');
      setObservaciones('');
      setMotivoRechazo('');
      setCausalSeleccionada('');
      setAutoAprenderGps(false);
      setIncluirCobro(false);
      setCobroMonto('');
      setCobroMoneda('');
      setCobroMetodo('');
      setCobroRef('');
      setCantidadesParciales(new Map());
      setMotivoFaltanteParcial('');
    },
    onError: (err) => setFeedback({ tipo: 'error', msg: mensajeDeError(err) }),
  });

  const registrarDevolucionMut = useMutation({
    retry: mutationRetry,
    mutationFn: (idempotencyKey: string) => {
      if (!devolucionCtx || !devolucionCtx.parada.cliente_id) {
        throw new Error('La parada debe estar asociada a un cliente.');
      }
      return portalConductorService.registrarDevolucionPuerta(
        {
          id_ruta: devolucionCtx.ruta.id_ruta,
          id_parada: devolucionCtx.parada.id_parada,
          id_cliente: devolucionCtx.parada.cliente_id,
          id_factura_historica: devFacturaId || null,
          causal: devCausalId || null,
          items: [
            {
              sku: devSku.trim() || 'ITEM-DEV',
              nombre_producto: devNombreProd.trim() || devSku.trim() || 'Producto devuelto',
              cantidad: devCantidad || '1',
            },
          ],
          foto_evidencia: devFotoEvidencia,
          latitud: latitud || null,
          longitud: longitud || null,
          observaciones: devObservaciones,
        },
        idempotencyKey,
        driverSession?.driver_token,
      );
    },
    onSuccess: () => {
      setFeedback({
        tipo: 'success',
        msg: 'Devolución en puerta registrada (pendiente de auditoría y confirmación en galpón).',
      });
      setDevolucionCtx(null);
      setDevFacturaId('');
      setDevCausalId('');
      setDevSku('');
      setDevNombreProd('');
      setDevCantidad('1');
      setDevObservaciones('');
      setDevFotoEvidencia('');
    },
    onError: (err) => setFeedback({ tipo: 'error', msg: mensajeDeError(err) }),
  });

  const capturarGps = () => {
    const geo = globalThis.navigator?.geolocation;
    if (!geo) {
      setGpsMensaje('Geolocalización no disponible en este navegador.');
      return;
    }
    geo.getCurrentPosition(
      (pos) => {
        setLatitud(pos.coords.latitude.toFixed(6));
        setLongitud(pos.coords.longitude.toFixed(6));
        setGpsMensaje('Ubicación GPS capturada automáticamente.');
      },
      () => setGpsMensaje('No se pudo obtener ubicación GPS; ingrese manualmente.'),
      { enableHighAccuracy: true, timeout: 8000 },
    );
  };

  const iniciarTrazo = (x: number, y: number) => {
    const ctx = canvasRef.current?.getContext('2d');
    if (!ctx) return;
    dibujandoRef.current = true;
    ctx.beginPath();
    ctx.moveTo(x, y);
  };

  const moverTrazo = (x: number, y: number) => {
    if (!dibujandoRef.current) return;
    const ctx = canvasRef.current?.getContext('2d');
    if (!ctx) return;
    ctx.lineWidth = 2;
    ctx.lineTo(x, y);
    ctx.stroke();
  };

  const finalizarTrazo = () => {
    if (!dibujandoRef.current) return;
    dibujandoRef.current = false;
    capturarFirmaCanvas();
  };

  const capturarFirmaCanvas = () => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    try {
      const dataUrl = canvas.toDataURL('image/png');
      setFirmaBase64(typeof dataUrl === 'string' && dataUrl ? dataUrl : 'data:image/png;base64,FIRMA');
    } catch {
      setFirmaBase64('data:image/png;base64,FIRMA');
    }
  };

  const limpiarFirma = () => {
    const canvas = canvasRef.current;
    const ctx = canvas?.getContext('2d');
    if (canvas && ctx) ctx.clearRect(0, 0, canvas.width, canvas.height);
    setFirmaBase64('');
  };

  const abrirDialogoEpod = (parada: ParadaPortalConductor) => {
    const inicial = new Map<string, string>();
    for (const item of parada.items_parada ?? []) {
      inicial.set(claveItemParada(item), String(Number(item.cantidad_despachada) || 0));
    }
    setCantidadesParciales(inicial);
    setMotivoFaltanteParcial('');
    setCausalSeleccionada('');
    setParadaEpod(parada);
  };

  const ajustarCantidadParcial = (item: ItemParadaPortalConductor, nuevoValor: number) => {
    const maxDesp = Number(item.cantidad_despachada) || 0;
    const acotado = Math.max(0, Math.min(maxDesp, Number.isFinite(nuevoValor) ? nuevoValor : 0));
    setCantidadesParciales((prev) => {
      const next = new Map(prev);
      next.set(claveItemParada(item), String(acotado));
      return next;
    });
  };

  const manejarFotoArchivo = (file: File | undefined) => {
    if (!file) return;
    setFotoPreviewNombre(file.name);
    const reader = new FileReader();
    reader.onload = () => {
      if (typeof reader.result === 'string') {
        const rawDataUrl = reader.result;
        void comprimirImagenEpod(rawDataUrl).then((comprimida) => {
          setFotoUrl(comprimida);
        });
      }
    };
    reader.readAsDataURL(file);
  };

  const itemsParadaActiva = paradaEpod?.items_parada ?? [];
  const entregaParcialValida =
    resultadoEpod !== 'ENTREGA_PARCIAL' ||
    (itemsParadaActiva.length > 0 &&
      itemsParadaActiva.every((item) => {
        const maxDesp = Number(item.cantidad_despachada) || 0;
        const actual = Number(cantidadesParciales.get(claveItemParada(item)) ?? maxDesp);
        return Number.isFinite(actual) && actual >= 0 && actual <= maxDesp;
      }) &&
      itemsParadaActiva.some((item) => {
        const maxDesp = Number(item.cantidad_despachada) || 0;
        const actual = Number(cantidadesParciales.get(claveItemParada(item)) ?? maxDesp);
        return actual < maxDesp;
      }));

  const rutas = rutasData?.rutas ?? [];
  const causalesDisponibles = rutasData?.causales ?? [];
  const facturasRetornables = facturasRetornablesData?.facturas ?? [];

  return (
    <PageContainer>
      <PageHeader
        title="Portal de Conductores"
        subtitle="Rutas optimizadas VRP, acceso ligero QR + PIN, mapa interactivo, bultos Cajas+Unidades, devoluciones en puerta y captura ePOD"
        actions={
          esSesionQrLigera ? (
            <Button
              variant="outlined"
              color="secondary"
              startIcon={<LogoutOutlined />}
              onClick={cerrarSesionQr}
            >
              Salir sesión QR
            </Button>
          ) : (
            <Button
              variant="outlined"
              startIcon={<PinOutlined />}
              onClick={() => setModoLoginQr((prev) => !prev)}
            >
              {modoLoginQr ? 'Usar sesión ERP' : 'Acceso Chofer QR + PIN'}
            </Button>
          )
        }
      />

      {feedback && (
        <Alert severity={feedback.tipo} onClose={() => setFeedback(null)} sx={{ mb: 2 }}>
          {feedback.msg}
        </Alert>
      )}

      {esSesionQrLigera && driverSession && (
        <Alert severity="success" sx={{ mb: 2 }} data-testid="driver-qr-active-banner">
          Sesión activa por QR: <strong>{driverSession.conductor_nombre}</strong> · Ruta{' '}
          <strong>{driverSession.ruta_codigo}</strong>
        </Alert>
      )}

      {bloquearConsultasHastaLoginQr && (
        <Card sx={{ mb: 3, maxWidth: 460 }} data-testid="driver-qr-pin-login">
          <CardContent>
            <Stack spacing={2}>
              <Typography variant="h6">Ingreso Ligero de Chofer (QR + Cédula + PIN)</Typography>
              <Typography variant="body2" color="text.secondary">
                Ingrese con el código QR del Manifiesto de Ruta, su número de cédula y su PIN de 6 dígitos sin usuario
                administrativo del ERP.
              </Typography>
              <TextField
                label="Código / Token QR de Ruta"
                value={qrTokenInput}
                onChange={(e) => setQrTokenInput(e.target.value)}
                size="small"
                fullWidth
              />
              <TextField
                label="Cédula del Chofer"
                value={qrCedulaInput}
                onChange={(e) => setQrCedulaInput(e.target.value)}
                placeholder="Ej. V-15925879"
                size="small"
                fullWidth
              />
              <TextField
                label="PIN de 6 dígitos"
                type="password"
                value={qrPinInput}
                onChange={(e) => setQrPinInput(e.target.value.replace(/\D/g, '').slice(0, 6))}
                slotProps={{ htmlInput: { maxLength: 6, inputMode: 'numeric' } }}
                size="small"
                fullWidth
              />
              <Button
                variant="contained"
                startIcon={<PinOutlined />}
                disabled={
                  loginPinMut.isPending ||
                  qrTokenInput.trim().length < 16 ||
                  qrCedulaInput.trim().length < 4 ||
                  qrPinInput.trim().length !== 6
                }
                onClick={() => loginPinMut.mutate()}
              >
                Ingresar a mi Ruta
              </Button>
            </Stack>
          </CardContent>
        </Card>
      )}

      {conductorPending.length > 0 && (
        <Alert severity="info" sx={{ mb: 2 }} data-testid="conductor-outbox-pending">
          {`${conductorPending.length} operación(es) de entrega en cola offline pendiente(s) de sincronizar.`}
        </Alert>
      )}
      {conductorConflicts.length > 0 && (
        <Alert severity="warning" sx={{ mb: 2 }} data-testid="conductor-outbox-conflicts">
          {`${conductorConflicts.length} operación(es) de entrega requieren revisión o tienen conflicto.`}
        </Alert>
      )}

      {!esSesionQrLigera && !bloquearConsultasHastaLoginQr && (
        <TextField
          select
          label="Conductor (supervisor)"
          value={filtroConductor}
          onChange={(e) => setFiltroConductor(e.target.value)}
          size="small"
          sx={{ mb: 2, minWidth: 300 }}
        >
          <MenuItem value="">Mis rutas asignadas</MenuItem>
          {conductores.map((c) => (
            <MenuItem key={c.id_conductor} value={c.id_conductor}>
              {c.nombre_completo} ({c.cedula})
            </MenuItem>
          ))}
        </TextField>
      )}

      {errorRutas && !bloquearConsultasHastaLoginQr && (
        <Alert severity="error" sx={{ mb: 2 }}>
          {mensajeDeError(detalleErrorRutas, 'No se pudieron cargar las rutas asignadas.')}
        </Alert>
      )}

      {isLoading && <Typography color="text.secondary">Cargando rutas asignadas…</Typography>}

      {!bloquearConsultasHastaLoginQr && (
        <Stack spacing={2}>
          {rutas.map((ruta) => (
            <Card key={ruta.id_ruta}>
              <CardContent>
                <Stack
                  direction={{ xs: 'column', sm: 'row' }}
                  justifyContent="space-between"
                  alignItems={{ xs: 'flex-start', sm: 'center' }}
                  spacing={1}
                  mb={2}
                >
                  <Stack direction="row" spacing={1} alignItems="center" flexWrap="wrap">
                    <LocalShippingOutlined color="primary" />
                    <Typography variant="h6">
                      {ruta.codigo} · Vehículo {ruta.vehiculo_placa ?? 'Sin asignar'}
                    </Typography>
                    {ruta.etiqueta_empaque && (
                      <Chip size="small" color="primary" variant="outlined" label={`Carga: ${ruta.etiqueta_empaque}`} />
                    )}
                  </Stack>
                  <Stack direction="row" spacing={1} alignItems="center">
                    <Button
                      size="small"
                      variant="outlined"
                      startIcon={<MyLocationOutlined />}
                      disabled={reportarUbicacionMut.isPending}
                      onClick={() => reportarUbicacionMut.mutate(ruta.id_ruta)}
                    >
                      Reportar mi GPS
                    </Button>
                    <StatusChip value={ruta.estado} colorMap={{ en_curso: 'info', planificada: 'warning' }} />
                  </Stack>
                </Stack>

                <Box sx={{ mb: 2 }}>
                  <MapaRutaTms
                    titulo="Mapa de Ruta en Vivo"
                    origen={
                      ruta.origen_lat && ruta.origen_lng
                        ? { latitud: ruta.origen_lat, longitud: ruta.origen_lng, nombre: 'Salida Almacén' }
                        : null
                    }
                    vehiculo={
                      ruta.vehiculo_placa && ruta.vehiculo_lat && ruta.vehiculo_lng
                        ? {
                            placa: ruta.vehiculo_placa,
                            latitud: ruta.vehiculo_lat,
                            longitud: ruta.vehiculo_lng,
                          }
                        : null
                    }
                    paradas={ruta.paradas.map((p) => ({
                      id_parada: p.id_parada,
                      secuencia: p.secuencia,
                      estado: p.estado,
                      etiqueta: p.cliente_nombre || p.despacho_numero,
                      direccion: p.direccion_texto,
                      empaque: p.etiqueta_empaque,
                      latitud: p.latitud,
                      longitud: p.longitud,
                    }))}
                    altura={220}
                  />
                </Box>

                {(ruta.paradas_agrupadas_por_cliente ?? []).length > 0 && (
                  <Paper
                    variant="outlined"
                    sx={{ p: 1.5, mb: 2, bgcolor: 'background.default' }}
                    data-testid="conductor-clientes-agrupados"
                  >
                    <Typography variant="subtitle2" fontWeight={700} gutterBottom>
                      Facturas Agrupadas por Cliente
                    </Typography>
                    <Stack spacing={0.75}>
                      {(ruta.paradas_agrupadas_por_cliente ?? []).map((g) => (
                        <Stack
                          key={g.clave_grupo}
                          direction={{ xs: 'column', sm: 'row' }}
                          justifyContent="space-between"
                          alignItems={{ sm: 'center' }}
                        >
                          <Typography variant="body2">
                            <strong>{g.cliente_nombre}</strong> — Docs: {g.facturas.join(', ') || g.despachos.join(', ')}
                          </Typography>
                          <Chip size="small" label={g.etiqueta_empaque} />
                        </Stack>
                      ))}
                    </Stack>
                  </Paper>
                )}

                <Stack spacing={1.5}>
                  {ruta.paradas.map((p) => {
                    const wazeHref = safeExternalUrl(p.waze_url);
                    const mapsHref = safeExternalUrl(p.google_maps_url);
                    return (
                      <Card key={p.id_parada} variant="outlined">
                        <CardContent>
                          <Stack
                            direction={{ xs: 'column', md: 'row' }}
                            justifyContent="space-between"
                            alignItems={{ xs: 'flex-start', md: 'center' }}
                            spacing={1}
                          >
                            <Box>
                              <Typography fontWeight={600}>
                                Parada #{p.secuencia} · {p.despacho_numero}
                                {p.etiqueta_empaque ? ` · ${p.etiqueta_empaque}` : ''}
                              </Typography>
                              <Typography variant="body2" color="text.secondary">
                                {p.cliente_nombre ? `${p.cliente_nombre} · ` : ''}
                                {p.direccion_texto} · Estado: {p.estado}
                              </Typography>
                              {(p.documentos_fiscales ?? []).length > 0 && (
                                <Typography variant="caption" color="text.secondary">
                                  Documentos: {(p.documentos_fiscales ?? []).join(', ')}
                                </Typography>
                              )}
                            </Box>

                            <Stack direction="row" spacing={1} flexWrap="wrap" useFlexGap>
                              {wazeHref && (
                                <Button
                                  component={Link}
                                  href={wazeHref}
                                  target="_blank"
                                  rel="noopener noreferrer"
                                  size="small"
                                  variant="outlined"
                                  startIcon={<NavigationOutlined />}
                                >
                                  Waze
                                </Button>
                              )}
                              {mapsHref && (
                                <Button
                                  component={Link}
                                  href={mapsHref}
                                  target="_blank"
                                  rel="noopener noreferrer"
                                  size="small"
                                  variant="outlined"
                                  startIcon={<MapOutlined />}
                                >
                                  Google Maps
                                </Button>
                              )}
                              <Button
                                size="small"
                                variant="outlined"
                                startIcon={<QrCodeScannerOutlined />}
                                onClick={() => setParadaScan(p)}
                              >
                                Escanear bulto
                              </Button>
                              {p.cliente_id && (
                                <Button
                                  size="small"
                                  variant="outlined"
                                  color="warning"
                                  startIcon={<AssignmentReturnOutlined />}
                                  onClick={() => setDevolucionCtx({ ruta, parada: p })}
                                >
                                  Devolución en puerta
                                </Button>
                              )}
                              <Button
                                size="small"
                                variant="contained"
                                startIcon={<CheckCircleOutlined />}
                                onClick={() => abrirDialogoEpod(p)}
                              >
                                Registrar ePOD
                              </Button>
                            </Stack>
                          </Stack>
                        </CardContent>
                      </Card>
                    );
                  })}
                </Stack>
              </CardContent>
            </Card>
          ))}

          {!isLoading && rutas.length === 0 && (
            <Typography color="text.secondary">No tienes rutas activas asignadas en este momento.</Typography>
          )}
        </Stack>
      )}

      <Dialog open={Boolean(paradaScan)} onClose={() => setParadaScan(null)} fullWidth maxWidth="xs">
        <DialogTitle>Escanear Bulto · Parada #{paradaScan?.secuencia}</DialogTitle>
        <DialogContent>
          <TextField
            label="SKU o Código de Barras"
            value={codigoBulto}
            onChange={(e) => setCodigoBulto(e.target.value)}
            fullWidth
            size="small"
            sx={{ mt: 1 }}
          />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setParadaScan(null)}>Cancelar</Button>
          <Button
            variant="contained"
            onClick={() => scanMut.mutate(newIdempotencyKey())}
            disabled={scanMut.isPending || !codigoBulto.trim()}
          >
            Verificar bulto
          </Button>
        </DialogActions>
      </Dialog>

      {/* Diálogo Devolución en Puerta (Facturas históricas <= 180 días) */}
      <Dialog open={Boolean(devolucionCtx)} onClose={() => setDevolucionCtx(null)} fullWidth maxWidth="sm">
        <DialogTitle>
          Devolución en Puerta (180 días) · {devolucionCtx?.parada.cliente_nombre ?? devolucionCtx?.parada.despacho_numero}
        </DialogTitle>
        <DialogContent>
          <Stack spacing={2} sx={{ mt: 1 }}>
            <Alert severity="info">
              Queda registrada por el chofer sin emitir Nota de Crédito ni tocar stock hasta confirmación de recepción en
              galpón.
            </Alert>
            <TextField
              select
              label="Factura histórica (últimos 180 días)"
              value={devFacturaId}
              onChange={(e) => setDevFacturaId(e.target.value)}
              size="small"
              fullWidth
            >
              <MenuItem value="">Sin factura específica / Por verificar</MenuItem>
              {facturasRetornables.map((f) => (
                <MenuItem key={f.id_factura} value={f.id_factura}>
                  {f.numero_factura} ({f.fecha_emision} · hace {f.dias_antiguedad}d)
                </MenuItem>
              ))}
            </TextField>
            {causalesDisponibles.length > 0 && (
              <TextField
                select
                label="Causal de devolución"
                value={devCausalId}
                onChange={(e) => setDevCausalId(e.target.value)}
                size="small"
                fullWidth
              >
                <MenuItem value="">Seleccionar causal</MenuItem>
                {causalesDisponibles.map((c) => (
                  <MenuItem key={c.id_causal} value={c.id_causal}>
                    {c.nombre} {c.requiere_foto ? '(Exige foto)' : ''}
                  </MenuItem>
                ))}
              </TextField>
            )}
            <Stack direction="row" spacing={1}>
              <TextField
                label="SKU devuelto"
                value={devSku}
                onChange={(e) => setDevSku(e.target.value)}
                size="small"
                fullWidth
              />
              <TextField
                label="Cantidad devuelta"
                type="number"
                value={devCantidad}
                onChange={(e) => setDevCantidad(e.target.value)}
                size="small"
                sx={{ width: 150 }}
              />
            </Stack>
            <TextField
              label="Descripción producto devuelto"
              value={devNombreProd}
              onChange={(e) => setDevNombreProd(e.target.value)}
              size="small"
              fullWidth
            />
            <TextField
              label="Foto evidencia devolución (URL o DataURL)"
              value={devFotoEvidencia}
              onChange={(e) => setDevFotoEvidencia(e.target.value)}
              size="small"
              fullWidth
            />
            <TextField
              label="Observaciones devolución"
              value={devObservaciones}
              onChange={(e) => setDevObservaciones(e.target.value)}
              size="small"
              fullWidth
            />
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setDevolucionCtx(null)}>Cancelar</Button>
          <Button
            variant="contained"
            color="warning"
            disabled={registrarDevolucionMut.isPending || Number(devCantidad) <= 0}
            onClick={() => registrarDevolucionMut.mutate(newIdempotencyKey())}
          >
            Registrar devolución
          </Button>
        </DialogActions>
      </Dialog>

      <Dialog open={Boolean(paradaEpod)} onClose={() => setParadaEpod(null)} fullWidth maxWidth="sm">
        <DialogTitle>Registrar ePOD · {paradaEpod?.despacho_numero}</DialogTitle>
        <DialogContent>
          <Stack spacing={2} sx={{ mt: 1 }}>
            <TextField
              select
              label="Resultado entrega"
              value={resultadoEpod}
              onChange={(e) => setResultadoEpod(e.target.value as ResultadoEPOD)}
              size="small"
            >
              <MenuItem value="ENTREGADA">Entregada conforme</MenuItem>
              <MenuItem value="ENTREGA_PARCIAL">Entrega parcial</MenuItem>
              <MenuItem value="RECHAZADA">Rechazada</MenuItem>
            </TextField>

            {resultadoEpod !== 'ENTREGADA' && causalesDisponibles.length > 0 && (
              <TextField
                select
                label="Causal tipificada de novedad"
                value={causalSeleccionada}
                onChange={(e) => setCausalSeleccionada(e.target.value)}
                size="small"
              >
                <MenuItem value="">Sin causal específica</MenuItem>
                {causalesDisponibles.map((c) => (
                  <MenuItem key={c.id_causal} value={c.id_causal}>
                    {c.nombre}
                  </MenuItem>
                ))}
              </TextField>
            )}

            {resultadoEpod === 'ENTREGA_PARCIAL' && (
              <Box
                sx={{ border: '1px solid', borderColor: 'divider', borderRadius: 1, p: 1.5 }}
                data-testid="epod-entrega-parcial-panel"
              >
                <Typography variant="subtitle2" gutterBottom>
                  Detalle de productos entregados (Entrega Parcial)
                </Typography>
                {itemsParadaActiva.length === 0 ? (
                  <Alert severity="warning">
                    Esta parada no reporta líneas de despacho cargadas para ajuste parcial.
                  </Alert>
                ) : (
                  <Stack spacing={1.25}>
                    {itemsParadaActiva.map((item) => {
                      const key = claveItemParada(item);
                      const maxDesp = Number(item.cantidad_despachada) || 0;
                      const valorStr = cantidadesParciales.get(key) ?? String(maxDesp);
                      const actualNum = Number(valorStr);
                      return (
                        <Stack
                          key={key}
                          direction={{ xs: 'column', sm: 'row' }}
                          justifyContent="space-between"
                          alignItems={{ xs: 'flex-start', sm: 'center' }}
                          spacing={1}
                        >
                          <Box>
                            <Typography variant="body2" fontWeight={600}>
                              {item.nombre_producto}
                            </Typography>
                            <Typography variant="caption" color="text.secondary">
                              {`${item.sku ? `${item.sku} · ` : ''}Despachado: ${maxDesp}${item.etiqueta_empaque ? ` (${item.etiqueta_empaque})` : ''}`}
                            </Typography>
                          </Box>
                          <Stack direction="row" spacing={0.5} alignItems="center">
                            <Button
                              size="small"
                              variant="outlined"
                              aria-label={`Disminuir ${item.nombre_producto}`}
                              onClick={() => ajustarCantidadParcial(item, actualNum - 1)}
                              disabled={actualNum <= 0}
                            >
                              -
                            </Button>
                            <TextField
                              size="small"
                              type="number"
                              label={`Entregado ${item.nombre_producto}`}
                              value={valorStr}
                              onChange={(e) => ajustarCantidadParcial(item, Number(e.target.value))}
                              slotProps={{ htmlInput: { min: 0, max: maxDesp, step: 'any' } }}
                              sx={{ width: 110 }}
                            />
                            <Button
                              size="small"
                              variant="outlined"
                              aria-label={`Aumentar ${item.nombre_producto}`}
                              onClick={() => ajustarCantidadParcial(item, actualNum + 1)}
                              disabled={actualNum >= maxDesp}
                            >
                              +
                            </Button>
                          </Stack>
                        </Stack>
                      );
                    })}
                    {!entregaParcialValida && (
                      <Alert severity="info">
                        Ajusta al menos un ítem a una cantidad menor a la despachada para registrar entrega parcial.
                      </Alert>
                    )}
                    <TextField
                      size="small"
                      label="Motivo / observación de faltante"
                      value={motivoFaltanteParcial}
                      onChange={(e) => setMotivoFaltanteParcial(e.target.value)}
                      fullWidth
                    />
                  </Stack>
                )}
              </Box>
            )}
            <Stack direction="row" spacing={1}>
              <TextField
                label="Receptor nombre"
                value={receptorNombre}
                onChange={(e) => setReceptorNombre(e.target.value)}
                size="small"
                fullWidth
              />
              <TextField
                label="Receptor cédula"
                value={receptorCedula}
                onChange={(e) => setReceptorCedula(e.target.value)}
                size="small"
                fullWidth
              />
            </Stack>

            <Box sx={{ border: '1px dashed', borderColor: 'divider', borderRadius: 1, p: 1.5 }}>
              <Stack direction="row" justifyContent="space-between" alignItems="center" mb={1}>
                <Typography variant="caption" color="text.secondary">
                  Firma táctil en pantalla
                </Typography>
                <Stack direction="row" spacing={1}>
                  <Button size="small" onClick={capturarFirmaCanvas}>
                    Capturar firma
                  </Button>
                  <Button size="small" color="secondary" onClick={limpiarFirma}>
                    Limpiar firma
                  </Button>
                </Stack>
              </Stack>
              <canvas
                ref={canvasRef}
                width={320}
                height={110}
                aria-label="Lienzo firma táctil"
                onPointerDown={(e) => {
                  const rect = e.currentTarget.getBoundingClientRect();
                  iniciarTrazo(e.clientX - rect.left, e.clientY - rect.top);
                }}
                onPointerMove={(e) => {
                  const rect = e.currentTarget.getBoundingClientRect();
                  moverTrazo(e.clientX - rect.left, e.clientY - rect.top);
                }}
                onPointerUp={finalizarTrazo}
                style={{ width: '100%', height: 110, backgroundColor: '#fafafa', touchAction: 'none', borderRadius: 4 }}
              />
            </Box>
            <TextField
              label="Firma (base64 / trazo)"
              value={firmaBase64}
              onChange={(e) => setFirmaBase64(e.target.value)}
              size="small"
            />

            <Stack direction="row" spacing={1} alignItems="center">
              <Button component="label" variant="outlined" size="small" startIcon={<CameraAltOutlined />}>
                Foto / Cámara
                <input
                  hidden
                  type="file"
                  accept="image/*"
                  capture="environment"
                  aria-label="Subir foto ePOD"
                  onChange={(e) => manejarFotoArchivo(e.target.files?.[0])}
                />
              </Button>
              {fotoPreviewNombre && (
                <Typography variant="caption" color="text.secondary">
                  {fotoPreviewNombre}
                </Typography>
              )}
            </Stack>
            <TextField
              label="URL Foto ePOD"
              value={fotoUrl}
              onChange={(e) => setFotoUrl(e.target.value)}
              slotProps={{ htmlInput: { maxLength: 350000 } }}
              size="small"
            />

            <Stack direction="row" spacing={1} alignItems="center">
              <TextField
                label="Latitud entrega"
                value={latitud}
                onChange={(e) => setLatitud(e.target.value)}
                size="small"
                fullWidth
              />
              <TextField
                label="Longitud entrega"
                value={longitud}
                onChange={(e) => setLongitud(e.target.value)}
                size="small"
                fullWidth
              />
              <Button
                size="small"
                variant="outlined"
                startIcon={<MyLocationOutlined />}
                onClick={capturarGps}
                sx={{ whiteSpace: 'nowrap' }}
              >
                GPS actual
              </Button>
            </Stack>
            {gpsMensaje && (
              <Typography variant="caption" color="text.secondary">
                {gpsMensaje}
              </Typography>
            )}
            <FormControlLabel
              control={<Checkbox checked={autoAprenderGps} onChange={(e) => setAutoAprenderGps(e.target.checked)} />}
              label="Auto-aprender ubicación GPS del cliente (si no tiene coordenadas registradas)"
            />

            <TextField
              label="Observaciones / motivo rechazo"
              value={observaciones}
              onChange={(e) => {
                setObservaciones(e.target.value);
                setMotivoRechazo(e.target.value);
              }}
              size="small"
            />
            {!esSesionQrLigera && (
              <FormControlLabel
                control={<Checkbox checked={incluirCobro} onChange={(e) => setIncluirCobro(e.target.checked)} />}
                label="Registrar cobro contra entrega"
              />
            )}
            {incluirCobro && !esSesionQrLigera && (
              <Stack spacing={1}>
                <Stack direction="row" spacing={1}>
                  <TextField
                    label="Monto cobro"
                    value={cobroMonto}
                    onChange={(e) => setCobroMonto(e.target.value)}
                    size="small"
                    fullWidth
                  />
                  <TextField
                    label="Referencia cobro"
                    value={cobroRef}
                    onChange={(e) => setCobroRef(e.target.value)}
                    size="small"
                    fullWidth
                  />
                </Stack>
                <Stack direction="row" spacing={1}>
                  <TextField
                    select
                    label="Moneda cobro"
                    value={cobroMoneda}
                    onChange={(e) => setCobroMoneda(e.target.value)}
                    size="small"
                    fullWidth
                  >
                    {monedas.map((m) => (
                      <MenuItem key={m.id_moneda} value={m.id_moneda}>
                        {m.codigo_iso} · {m.nombre}
                      </MenuItem>
                    ))}
                  </TextField>
                  <TextField
                    select
                    label="Método pago cobro"
                    value={cobroMetodo}
                    onChange={(e) => setCobroMetodo(e.target.value)}
                    size="small"
                    fullWidth
                  >
                    {metodosPago.map((mp) => (
                      <MenuItem key={mp.id_metodo_pago} value={mp.id_metodo_pago}>
                        {mp.nombre_metodo}
                      </MenuItem>
                    ))}
                  </TextField>
                </Stack>
              </Stack>
            )}
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setParadaEpod(null)}>Cancelar</Button>
          <Button
            variant="contained"
            onClick={() => epodMut.mutate(newIdempotencyKey())}
            disabled={
              epodMut.isPending ||
              !entregaParcialValida ||
              (resultadoEpod === 'RECHAZADA' ? !motivoRechazo.trim() : !receptorNombre.trim()) ||
              (incluirCobro && (!cobroMonto.trim() || !cobroMoneda || !cobroMetodo))
            }
          >
            Confirmar ePOD
          </Button>
        </DialogActions>
      </Dialog>
    </PageContainer>
  );
}
