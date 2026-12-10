import { useContext, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  Alert,
  Box,
  Button,
  Checkbox,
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
} from '@mui/material';
import AddIcon from '@mui/icons-material/Add';
import DownloadIcon from '@mui/icons-material/Download';
import PlaylistAddCheckOutlined from '@mui/icons-material/PlaylistAddCheckOutlined';
import PictureAsPdfOutlined from '@mui/icons-material/PictureAsPdfOutlined';
import ReceiptLongOutlined from '@mui/icons-material/ReceiptLongOutlined';
import AttachMoneyOutlined from '@mui/icons-material/AttachMoneyOutlined';
import SummarizeOutlined from '@mui/icons-material/SummarizeOutlined';
import { useAuth } from '../../contexts/AuthContext';
import { useEmpresaActiva } from '../../hooks/useEmpresaActiva';
import VeOnlyGuard from '../../components/VeOnlyGuard';
import { FeedbackContext } from '../../contexts/feedbackTypes';
import { getEmpresaId } from '../../utils/empresa';
import { mensajeDeError } from '../../utils/api';
import { formatoDecimal, sumDecimals } from '../../lib/decimal';
import { fiscalKeys } from '../../lib/queryKeys';
import { contabilidadService } from '../../services/contabilidadService';
import { comprasService } from '../../services/comprasService';
import { facturaFiscalService } from '../../services/ventas';
import {
  actividadMunicipalService,
  conceptoIslrService,
  retencionIslrService,
  retencionIvaService,
  retencionMunicipalService,
  type ComprobanteRetencionISLR,
  type ComprobanteRetencionIVA,
  type ComprobanteRetencionMunicipal,
} from '../../services/fiscalService';
import Pagination from '../../components/Pagination';
import { DataTable, KpiCard, PageContainer, PageHeader, StatusChip, type Column } from '../../components/ui';

function currentYYYYMM(): string {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}`;
}

export default function RetencionesPage() {
  const { user } = useAuth();
  const { empresaId: activeEmpresaId, esVenezuela } = useEmpresaActiva();
  const feedback = useContext(FeedbackContext);
  const queryClient = useQueryClient();
  const empresaId = activeEmpresaId || getEmpresaId() || user?.empresas?.[0]?.id_empresa || '';

  const [tab, setTab] = useState<'IVA' | 'ISLR' | 'MUNICIPAL'>('IVA');
  const [pageIva, setPageIva] = useState(1);
  const [pageIslr, setPageIslr] = useState(1);
  const [pageMuni, setPageMuni] = useState(1);
  const [periodoMes, setPeriodoMes] = useState('');
  const [estadoFiltro, setEstadoFiltro] = useState('');
  const [tipoOperacionFiltro, setTipoOperacionFiltro] = useState('');
  const [municipioFiltro, setMunicipioFiltro] = useState('');
  const [errorBanner, setErrorBanner] = useState('');

  const periodoAAAAMM = periodoMes ? periodoMes.replace('-', '') : '';
  const periodoExport = periodoAAAAMM || currentYYYYMM().replace('-', '');

  // Dialog states - Emitir IVA
  const [openEmitirIva, setOpenEmitirIva] = useState(false);
  const [ivaContacto, setIvaContacto] = useState('');
  const [ivaTipoOp, setIvaTipoOp] = useState<'COMPRA' | 'VENTA'>('COMPRA');
  const [ivaTipoTx, setIvaTipoTx] = useState<'01' | '02' | '03'>('01');
  const [ivaFacturaCompra, setIvaFacturaCompra] = useState('');
  const [ivaFacturaVenta, setIvaFacturaVenta] = useState('');
  const [ivaNumDoc, setIvaNumDoc] = useState('');
  const [ivaNumCtrl, setIvaNumCtrl] = useState('');
  const [ivaNumAfectado, setIvaNumAfectado] = useState('0');
  const [ivaFecha, setIvaFecha] = useState(() => new Date().toISOString().slice(0, 10));
  const [ivaBase, setIvaBase] = useState('');
  const [ivaExento, setIvaExento] = useState('0');
  const [ivaAlicuota, setIvaAlicuota] = useState('16');
  const [ivaPctRet, setIvaPctRet] = useState('');
  const [ivaDialogErr, setIvaDialogErr] = useState('');

  // Dialog states - Emitir ISLR
  const [openEmitirIslr, setOpenEmitirIslr] = useState(false);
  const [islrContacto, setIslrContacto] = useState('');
  const [islrConcepto, setIslrConcepto] = useState('');
  const [islrFacturaCompra, setIslrFacturaCompra] = useState('');
  const [islrNumFactura, setIslrNumFactura] = useState('');
  const [islrNumCtrl, setIslrNumCtrl] = useState('');
  const [islrFecha, setIslrFecha] = useState(() => new Date().toISOString().slice(0, 10));
  const [islrMontoOp, setIslrMontoOp] = useState('');
  const [islrValorUt, setIslrValorUt] = useState('');
  const [islrOmitirExencion, setIslrOmitirExencion] = useState(false);
  const [islrDialogErr, setIslrDialogErr] = useState('');

  // Dialog states - Registrar Retención Municipal (IAE)
  const [openEmitirMuni, setOpenEmitirMuni] = useState(false);
  const [muniActividad, setMuniActividad] = useState('');
  const [muniTipoOp, setMuniTipoOp] = useState<'COMPRA' | 'VENTA'>('COMPRA');
  const [muniMunicipio, setMuniMunicipio] = useState('General');
  const [muniLicencia, setMuniLicencia] = useState('');
  const [muniContacto, setMuniContacto] = useState('');
  const [muniFacturaCompra, setMuniFacturaCompra] = useState('');
  const [muniFacturaVenta, setMuniFacturaVenta] = useState('');
  const [muniTerceroNombre, setMuniTerceroNombre] = useState('');
  const [muniTerceroRif, setMuniTerceroRif] = useState('');
  const [muniNumFactura, setMuniNumFactura] = useState('');
  const [muniNumControl, setMuniNumControl] = useState('');
  const [muniFecha, setMuniFecha] = useState(() => new Date().toISOString().slice(0, 10));
  const [muniBaseVes, setMuniBaseVes] = useState('');
  const [muniTasa, setMuniTasa] = useState('1');
  const [muniPctRet, setMuniPctRet] = useState('');
  const [muniDialogErr, setMuniDialogErr] = useState('');

  // Confirm Void
  const [confirmAnular, setConfirmAnular] = useState<{
    tipo: 'IVA' | 'ISLR' | 'MUNICIPAL';
    id: string;
    numero: string;
  } | null>(null);

  // Queries
  const { data: ivaPage, isLoading: loadingIva } = useQuery({
    queryKey: fiscalKeys.retencionesIva(empresaId, {
      periodo: periodoAAAAMM || undefined,
      estado: estadoFiltro || undefined,
      tipo_operacion: tipoOperacionFiltro || undefined,
      page: pageIva,
    }),
    queryFn: () =>
      retencionIvaService.listPaginated({
        periodo: periodoAAAAMM || undefined,
        estado: estadoFiltro || undefined,
        tipo_operacion: tipoOperacionFiltro || undefined,
        page: pageIva,
        page_size: 20,
      }),
  });
  const retencionesIva = ivaPage?.results ?? [];
  const countIva = ivaPage?.count ?? 0;

  const { data: islrPage, isLoading: loadingIslr } = useQuery({
    queryKey: fiscalKeys.retencionesIslr(empresaId, {
      periodo: periodoAAAAMM || undefined,
      estado: estadoFiltro || undefined,
      page: pageIslr,
    }),
    queryFn: () =>
      retencionIslrService.listPaginated({
        periodo: periodoAAAAMM || undefined,
        estado: estadoFiltro || undefined,
        page: pageIslr,
        page_size: 20,
      }),
  });
  const retencionesIslr = islrPage?.results ?? [];
  const countIslr = islrPage?.count ?? 0;

  const { data: muniPage, isLoading: loadingMuni } = useQuery({
    queryKey: fiscalKeys.retencionesMunicipales(empresaId, {
      periodo: periodoAAAAMM || undefined,
      estado: estadoFiltro || undefined,
      tipo_operacion: tipoOperacionFiltro || undefined,
      municipio: municipioFiltro.trim() || undefined,
      page: pageMuni,
    }),
    queryFn: () =>
      retencionMunicipalService.listPaginated({
        periodo: periodoAAAAMM || undefined,
        estado: estadoFiltro || undefined,
        tipo_operacion: tipoOperacionFiltro || undefined,
        municipio: municipioFiltro.trim() || undefined,
        page: pageMuni,
        page_size: 20,
      }),
    enabled: tab === 'MUNICIPAL',
  });
  const retencionesMuni = muniPage?.results ?? [];
  const countMuni = muniPage?.count ?? 0;

  const { data: actividadesMunicipales = [] } = useQuery({
    queryKey: fiscalKeys.actividadesMunicipales(empresaId, null),
    queryFn: () => actividadMunicipalService.list(),
    enabled: openEmitirMuni || tab === 'MUNICIPAL',
  });

  const { data: contactosRaw = [] } = useQuery({
    queryKey: ['contabilidad', 'contactos-selector-fiscal', empresaId],
    queryFn: () => contabilidadService.getContactosSelector(),
    enabled: openEmitirIva || openEmitirIslr || openEmitirMuni,
  });
  const contactos = contactosRaw.filter((c) => {
    const emp = (c as { id_empresa?: string }).id_empresa;
    return !empresaId || !emp || emp === empresaId;
  });

  const { data: conceptosIslr = [] } = useQuery({
    queryKey: fiscalKeys.conceptosIslr(),
    queryFn: () => conceptoIslrService.list(),
    enabled: openEmitirIslr,
  });

  const { data: facturasCompraRaw = [] } = useQuery({
    queryKey: ['compras', 'facturas-compra', 'selector-fiscal', empresaId],
    queryFn: () => comprasService.getFacturasCompra({ ambito: 'FISCAL', page_size: 100 }),
    enabled: openEmitirIva || openEmitirIslr || (openEmitirMuni && muniTipoOp === 'COMPRA'),
  });
  const facturasCompra = facturasCompraRaw.filter(
    (f) => !empresaId || !f.id_empresa || f.id_empresa === empresaId,
  );

  const { data: facturasVentaResp } = useQuery({
    queryKey: ['ventas', 'facturas-fiscales', 'selector-retencion', empresaId],
    queryFn: () => facturaFiscalService.getAllPaginated(1, 100),
    enabled: (openEmitirIva && ivaTipoOp === 'VENTA') || (openEmitirMuni && muniTipoOp === 'VENTA'),
  });
  const facturasVenta = (facturasVentaResp?.results ?? []).filter(
    (f) => !empresaId || !f.id_empresa || f.id_empresa === empresaId,
  );

  // Mutations
  const emitirIvaMutation = useMutation({
    mutationFn: () => {
      if (!ivaContacto || !ivaNumDoc.trim() || !ivaBase.trim()) {
        throw new Error('Contacto, N° documento y base imponible son obligatorios.');
      }
      return retencionIvaService.emitir({
        id_empresa: empresaId || undefined,
        contacto: ivaContacto,
        fecha_emision: ivaFecha,
        numero_documento: ivaNumDoc.trim(),
        numero_control: ivaNumCtrl.trim(),
        numero_documento_afectado: ivaNumAfectado.trim() || '0',
        tipo_operacion: ivaTipoOp,
        tipo_transaccion: ivaTipoTx,
        base_imponible: ivaBase.trim(),
        monto_exento: ivaExento.trim() || '0',
        alicuota_iva: ivaAlicuota.trim() || '16',
        ...(ivaPctRet.trim() ? { porcentaje_retencion: ivaPctRet.trim() } : {}),
        ...(ivaFacturaCompra ? { factura_compra: ivaFacturaCompra } : {}),
        ...(ivaFacturaVenta ? { factura_venta: ivaFacturaVenta } : {}),
      });
    },
    onSuccess: (comp) => {
      setOpenEmitirIva(false);
      setIvaDialogErr('');
      void queryClient.invalidateQueries({ queryKey: fiscalKeys.retencionesIvaAll() });
      feedback?.snackbar.success(`Retención IVA ${comp.numero_comprobante} emitida.`);
    },
    onError: (err: unknown) => {
      setIvaDialogErr(mensajeDeError(err, 'No se pudo emitir la retención de IVA.'));
    },
  });

  const emitirIslrMutation = useMutation({
    mutationFn: () => {
      if (!islrContacto || !islrConcepto || !islrNumFactura.trim() || !islrMontoOp.trim()) {
        throw new Error('Contacto, concepto ISLR, N° factura y monto de operación son obligatorios.');
      }
      return retencionIslrService.emitir({
        id_empresa: empresaId || undefined,
        contacto: islrContacto,
        concepto: islrConcepto,
        fecha_emision: islrFecha,
        numero_factura: islrNumFactura.trim(),
        numero_control: islrNumCtrl.trim(),
        monto_operacion: islrMontoOp.trim(),
        ...(islrValorUt.trim() ? { valor_ut: islrValorUt.trim() } : {}),
        ...(islrFacturaCompra ? { factura_compra: islrFacturaCompra } : {}),
        omitir_exencion: islrOmitirExencion,
      });
    },
    onSuccess: (comp) => {
      setOpenEmitirIslr(false);
      setIslrDialogErr('');
      void queryClient.invalidateQueries({ queryKey: fiscalKeys.retencionesIslrAll() });
      feedback?.snackbar.success(`Retención ISLR ${comp.numero_comprobante} emitida.`);
    },
    onError: (err: unknown) => {
      setIslrDialogErr(mensajeDeError(err, 'No se pudo emitir la retención ISLR.'));
    },
  });

  const cargarCatalogoMuniMutation = useMutation({
    mutationFn: () =>
      actividadMunicipalService.cargarCatalogo({
        id_empresa: empresaId || undefined,
        municipio: municipioFiltro.trim() || muniMunicipio.trim() || 'General',
      }),
    onSuccess: (res) => {
      void queryClient.invalidateQueries({ queryKey: fiscalKeys.actividadesMunicipalesAll() });
      feedback?.snackbar.success(
        `Catálogo municipal (${res.municipio}): ${res.creados} creadas, ${res.existentes} existentes.`,
      );
    },
    onError: (err: unknown) => {
      setErrorBanner(mensajeDeError(err, 'No se pudo cargar el catálogo de actividades municipales.'));
    },
  });

  const emitirMuniMutation = useMutation({
    mutationFn: () => {
      if (!muniActividad || !muniBaseVes.trim()) {
        throw new Error('Actividad económica municipal y base imponible (Bs.) son obligatorias.');
      }
      return retencionMunicipalService.registrar({
        id_empresa: empresaId || undefined,
        actividad_economica: muniActividad,
        tipo_operacion: muniTipoOp,
        fecha_emision: muniFecha,
        municipio: muniMunicipio.trim() || undefined,
        licencia_actividades_economicas: muniLicencia.trim() || undefined,
        ...(muniContacto ? { contacto: muniContacto } : {}),
        ...(muniFacturaCompra ? { id_factura_compra: muniFacturaCompra } : {}),
        ...(muniFacturaVenta ? { id_factura_venta: muniFacturaVenta } : {}),
        ...(muniTerceroNombre.trim() ? { tercero_nombre: muniTerceroNombre.trim() } : {}),
        ...(muniTerceroRif.trim() ? { tercero_rif: muniTerceroRif.trim() } : {}),
        ...(muniNumFactura.trim() ? { numero_factura_origen: muniNumFactura.trim() } : {}),
        ...(muniNumControl.trim() ? { numero_control_origen: muniNumControl.trim() } : {}),
        base_imponible_ves: muniBaseVes.trim(),
        ...(muniTasa.trim() ? { tasa_cambio: muniTasa.trim() } : {}),
        ...(muniPctRet.trim() ? { porcentaje_retencion: muniPctRet.trim() } : {}),
      });
    },
    onSuccess: (comp) => {
      setOpenEmitirMuni(false);
      setMuniDialogErr('');
      void queryClient.invalidateQueries({ queryKey: fiscalKeys.retencionesMunicipalesAll() });
      feedback?.snackbar.success(`Retención Municipal ${comp.numero_comprobante} registrada.`);
    },
    onError: (err: unknown) => {
      setMuniDialogErr(mensajeDeError(err, 'No se pudo registrar la retención municipal.'));
    },
  });

  const anularMutation = useMutation({
    mutationFn: async () => {
      if (!confirmAnular) return;
      if (confirmAnular.tipo === 'IVA') {
        await retencionIvaService.anular(confirmAnular.id);
      } else if (confirmAnular.tipo === 'ISLR') {
        await retencionIslrService.anular(confirmAnular.id);
      } else {
        await retencionMunicipalService.anular(confirmAnular.id);
      }
    },
    onSuccess: () => {
      const target = confirmAnular;
      setConfirmAnular(null);
      if (target?.tipo === 'IVA') {
        void queryClient.invalidateQueries({ queryKey: fiscalKeys.retencionesIvaAll() });
      } else if (target?.tipo === 'ISLR') {
        void queryClient.invalidateQueries({ queryKey: fiscalKeys.retencionesIslrAll() });
      } else {
        void queryClient.invalidateQueries({ queryKey: fiscalKeys.retencionesMunicipalesAll() });
      }
      feedback?.snackbar.success(`Comprobante ${target?.numero ?? ''} anulado.`);
    },
    onError: (err: unknown) => {
      setConfirmAnular(null);
      setErrorBanner(mensajeDeError(err, 'No se pudo anular el comprobante.'));
    },
  });

  const ivaActivas = retencionesIva.filter((r) => r.estado === 'EMITIDO');
  const totalBaseIva = sumDecimals(ivaActivas.map((r) => r.base_imponible));
  const totalRetenidoIva = sumDecimals(ivaActivas.map((r) => r.monto_retenido));

  const islrActivas = retencionesIslr.filter((r) => r.estado === 'EMITIDO');
  const totalOperacionIslr = sumDecimals(islrActivas.map((r) => r.monto_operacion));
  const totalRetenidoIslr = sumDecimals(islrActivas.map((r) => r.monto_retenido));

  const muniActivas = retencionesMuni.filter((r) => r.estado === 'EMITIDO');
  const totalBaseMuni = sumDecimals(muniActivas.map((r) => r.base_imponible_ves));
  const totalRetenidoMuni = sumDecimals(muniActivas.map((r) => r.monto_retenido_ves));

  const colsIva: Column<ComprobanteRetencionIVA>[] = [
    { key: 'comprobante', header: 'Comprobante', render: (r) => r.numero_comprobante },
    { key: 'fecha', header: 'Fecha', render: (r) => r.fecha_emision },
    { key: 'op', header: 'Op.', render: (r) => r.tipo_operacion },
    {
      key: 'contacto',
      header: 'Sujeto Retenido',
      render: (r) => `${r.contacto_nombre || r.contacto}${r.contacto_rif ? ` (${r.contacto_rif})` : ''}`,
    },
    { key: 'doc', header: 'Documento', render: (r) => r.numero_documento },
    {
      key: 'base',
      header: 'Base Imponible',
      align: 'right',
      render: (r) => formatoDecimal(r.base_imponible),
    },
    {
      key: 'retenido',
      header: 'IVA Retenido',
      align: 'right',
      render: (r) => formatoDecimal(r.monto_retenido),
    },
    { key: 'estado', header: 'Estado', render: (r) => <StatusChip value={r.estado} /> },
    {
      key: 'acciones',
      header: 'Acciones',
      align: 'right',
      render: (r) => (
        <Stack direction="row" spacing={1} justifyContent="flex-end">
          <Button
            size="small"
            variant="outlined"
            startIcon={<PictureAsPdfOutlined />}
            onClick={() =>
              void retencionIvaService
                .descargarPdf(r.id_comprobante, r.numero_comprobante)
                .catch((err) => setErrorBanner(mensajeDeError(err, 'No se pudo descargar el PDF.')))
            }
          >
            PDF
          </Button>
          {r.estado === 'EMITIDO' && (
            <Button
              size="small"
              variant="outlined"
              color="error"
              onClick={() =>
                setConfirmAnular({ tipo: 'IVA', id: r.id_comprobante, numero: r.numero_comprobante })
              }
            >
              Anular
            </Button>
          )}
        </Stack>
      ),
    },
  ];

  const colsIslr: Column<ComprobanteRetencionISLR>[] = [
    { key: 'comprobante', header: 'Comprobante', render: (r) => r.numero_comprobante },
    { key: 'fecha', header: 'Fecha', render: (r) => r.fecha_emision },
    {
      key: 'contacto',
      header: 'Sujeto Retenido',
      render: (r) => `${r.contacto_nombre || r.contacto}${r.contacto_rif ? ` (${r.contacto_rif})` : ''}`,
    },
    {
      key: 'concepto',
      header: 'Concepto Decreto 1808',
      render: (r) => (r.concepto_codigo ? `${r.concepto_codigo} · ${r.concepto_nombre ?? ''}` : r.concepto),
    },
    { key: 'factura', header: 'N° Factura', render: (r) => r.numero_factura },
    {
      key: 'monto_op',
      header: 'Monto Operación',
      align: 'right',
      render: (r) => formatoDecimal(r.monto_operacion),
    },
    {
      key: 'retenido',
      header: 'ISLR Retenido',
      align: 'right',
      render: (r) => formatoDecimal(r.monto_retenido),
    },
    { key: 'estado', header: 'Estado', render: (r) => <StatusChip value={r.estado} /> },
    {
      key: 'acciones',
      header: 'Acciones',
      align: 'right',
      render: (r) => (
        <Stack direction="row" spacing={1} justifyContent="flex-end">
          <Button
            size="small"
            variant="outlined"
            startIcon={<PictureAsPdfOutlined />}
            onClick={() =>
              void retencionIslrService
                .descargarPdf(r.id_comprobante, r.numero_comprobante)
                .catch((err) => setErrorBanner(mensajeDeError(err, 'No se pudo descargar el PDF.')))
            }
          >
            PDF
          </Button>
          {r.estado === 'EMITIDO' && (
            <Button
              size="small"
              variant="outlined"
              color="error"
              onClick={() =>
                setConfirmAnular({ tipo: 'ISLR', id: r.id_comprobante, numero: r.numero_comprobante })
              }
            >
              Anular
            </Button>
          )}
        </Stack>
      ),
    },
  ];

  const colsMuni: Column<ComprobanteRetencionMunicipal>[] = [
    { key: 'comprobante', header: 'Comprobante', render: (r) => r.numero_comprobante },
    { key: 'fecha', header: 'Fecha', render: (r) => r.fecha_emision },
    { key: 'op', header: 'Op.', render: (r) => r.tipo_operacion },
    { key: 'municipio', header: 'Alcaldía / Mun.', render: (r) => r.municipio },
    {
      key: 'actividad',
      header: 'Actividad Económica',
      render: (r) =>
        r.actividad_codigo ? `${r.actividad_codigo} · ${r.actividad_nombre ?? ''}` : r.actividad_economica,
    },
    {
      key: 'tercero',
      header: 'Tercero',
      render: (r) => `${r.tercero_nombre}${r.tercero_rif ? ` (${r.tercero_rif})` : ''}`,
    },
    { key: 'factura', header: 'Factura Origen', render: (r) => r.numero_factura_origen || '—' },
    {
      key: 'base_ves',
      header: 'Base Imponible (Bs.)',
      align: 'right',
      render: (r) => formatoDecimal(r.base_imponible_ves),
    },
    {
      key: 'retenido_ves',
      header: 'IAE Retenido (Bs.)',
      align: 'right',
      render: (r) => `${formatoDecimal(r.monto_retenido_ves)} (${r.alicuota_aplicada}%)`,
    },
    { key: 'estado', header: 'Estado', render: (r) => <StatusChip value={r.estado} /> },
    {
      key: 'acciones',
      header: 'Acciones',
      align: 'right',
      render: (r) => (
        <Stack direction="row" spacing={1} justifyContent="flex-end">
          <Button
            size="small"
            variant="outlined"
            startIcon={<PictureAsPdfOutlined />}
            onClick={() =>
              void retencionMunicipalService
                .descargarPdf(r.id_comprobante, r.numero_comprobante)
                .catch((err) => setErrorBanner(mensajeDeError(err, 'No se pudo descargar el PDF municipal.')))
            }
          >
            PDF
          </Button>
          {r.estado === 'EMITIDO' && (
            <Button
              size="small"
              variant="outlined"
              color="error"
              onClick={() =>
                setConfirmAnular({ tipo: 'MUNICIPAL', id: r.id_comprobante, numero: r.numero_comprobante })
              }
            >
              Anular
            </Button>
          )}
        </Stack>
      ),
    },
  ];

  if (!esVenezuela) {
    return <VeOnlyGuard />;
  }

  return (
    <PageContainer>
      <PageHeader
        title="Retenciones IVA, ISLR y Municipales — SENIAT & Alcaldías 360°"
        subtitle="Emisión, anulación, comprobantes PDF y archivos TXT/CSV/XML SENIAT y Alcaldías."
        actions={
          tab === 'IVA' ? (
            <Stack direction="row" spacing={1}>
              <Button
                variant="outlined"
                startIcon={<DownloadIcon />}
                disabled={!empresaId}
                onClick={() =>
                  void retencionIvaService
                    .exportarTxt(empresaId, periodoExport)
                    .catch((err) => setErrorBanner(mensajeDeError(err, 'No se pudo exportar TXT IVA.')))
                }
              >
                Exportar TXT SENIAT
              </Button>
              <Button
                variant="contained"
                startIcon={<AddIcon />}
                onClick={() => {
                  setIvaDialogErr('');
                  setOpenEmitirIva(true);
                }}
              >
                Emitir Retención IVA
              </Button>
            </Stack>
          ) : tab === 'ISLR' ? (
            <Stack direction="row" spacing={1}>
              <Button
                variant="outlined"
                startIcon={<DownloadIcon />}
                disabled={!empresaId}
                onClick={() =>
                  void retencionIslrService
                    .exportarXml(empresaId, periodoExport)
                    .catch((err) => setErrorBanner(mensajeDeError(err, 'No se pudo exportar XML ISLR.')))
                }
              >
                Exportar XML SENIAT
              </Button>
              <Button
                variant="contained"
                startIcon={<AddIcon />}
                onClick={() => {
                  setIslrDialogErr('');
                  setOpenEmitirIslr(true);
                }}
              >
                Emitir Retención ISLR
              </Button>
            </Stack>
          ) : (
            <Stack direction="row" spacing={1} flexWrap="wrap" useFlexGap>
              <Button
                variant="outlined"
                startIcon={<PlaylistAddCheckOutlined />}
                disabled={!empresaId || cargarCatalogoMuniMutation.isPending}
                onClick={() => cargarCatalogoMuniMutation.mutate()}
              >
                Cargar Catálogo Actividades
              </Button>
              <Button
                variant="outlined"
                startIcon={<DownloadIcon />}
                disabled={!empresaId}
                onClick={() =>
                  void retencionMunicipalService
                    .exportarTxt(empresaId, periodoExport, 'TXT', municipioFiltro.trim() || undefined)
                    .catch((err) => setErrorBanner(mensajeDeError(err, 'No se pudo exportar TXT municipal.')))
                }
              >
                Exportar TXT Municipal
              </Button>
              <Button
                variant="outlined"
                startIcon={<DownloadIcon />}
                disabled={!empresaId}
                onClick={() =>
                  void retencionMunicipalService
                    .exportarTxt(empresaId, periodoExport, 'CSV', municipioFiltro.trim() || undefined)
                    .catch((err) => setErrorBanner(mensajeDeError(err, 'No se pudo exportar CSV municipal.')))
                }
              >
                Exportar CSV Municipal
              </Button>
              <Button
                variant="contained"
                startIcon={<AddIcon />}
                onClick={() => {
                  setMuniDialogErr('');
                  setOpenEmitirMuni(true);
                }}
              >
                Registrar Retención Municipal
              </Button>
            </Stack>
          )
        }
      />

      {errorBanner && (
        <Alert severity="error" sx={{ mb: 2 }} onClose={() => setErrorBanner('')}>
          {errorBanner}
        </Alert>
      )}

      <Tabs
        value={tab}
        onChange={(_, v: 'IVA' | 'ISLR' | 'MUNICIPAL') => setTab(v)}
        sx={{ mb: 2 }}
      >
        <Tab label="Retenciones IVA (TXT SENIAT)" value="IVA" />
        <Tab label="Retenciones ISLR (Decreto 1808 / XML)" value="ISLR" />
        <Tab label="Retenciones Municipales (IAE)" value="MUNICIPAL" />
      </Tabs>

      <Stack direction="row" spacing={1.5} alignItems="center" flexWrap="wrap" useFlexGap sx={{ mb: 3 }}>
        <TextField
          type="month"
          size="small"
          label="Período Impositivo"
          InputLabelProps={{ shrink: true }}
          value={periodoMes}
          onChange={(e) => {
            setPeriodoMes(e.target.value);
            setPageIva(1);
            setPageIslr(1);
            setPageMuni(1);
          }}
        />
        <FormControl size="small" sx={{ minWidth: 150 }}>
          <InputLabel id="ret-estado-label">Estado</InputLabel>
          <Select
            labelId="ret-estado-label"
            label="Estado"
            value={estadoFiltro}
            onChange={(e) => {
              setEstadoFiltro(e.target.value);
              setPageIva(1);
              setPageIslr(1);
              setPageMuni(1);
            }}
          >
            <MenuItem value="">Todos</MenuItem>
            <MenuItem value="EMITIDO">Emitido</MenuItem>
            <MenuItem value="ANULADO">Anulado</MenuItem>
          </Select>
        </FormControl>
        {(tab === 'IVA' || tab === 'MUNICIPAL') && (
          <FormControl size="small" sx={{ minWidth: 160 }}>
            <InputLabel id="ret-tipo-op-label">Tipo Operación</InputLabel>
            <Select
              labelId="ret-tipo-op-label"
              label="Tipo Operación"
              value={tipoOperacionFiltro}
              onChange={(e) => {
                setTipoOperacionFiltro(e.target.value);
                setPageIva(1);
                setPageMuni(1);
              }}
            >
              <MenuItem value="">Todas</MenuItem>
              <MenuItem value="COMPRA">Compra</MenuItem>
              <MenuItem value="VENTA">Venta</MenuItem>
            </Select>
          </FormControl>
        )}
        {tab === 'MUNICIPAL' && (
          <TextField
            size="small"
            label="Municipio / Alcaldía"
            placeholder="Ej. Chacao, Valencia, Maturín"
            value={municipioFiltro}
            onChange={(e) => {
              setMunicipioFiltro(e.target.value);
              setPageMuni(1);
            }}
          />
        )}
      </Stack>

      {tab === 'IVA' ? (
        <>
          <Box
            sx={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))',
              gap: 2,
              mb: 3,
            }}
          >
            <KpiCard label="Comprobantes Emitidos" value={String(ivaActivas.length)} icon={<ReceiptLongOutlined />} tone="brand" />
            <KpiCard label="Base Imponible Activa" value={formatoDecimal(totalBaseIva)} icon={<AttachMoneyOutlined />} tone="tint" />
            <KpiCard label="Total IVA Retenido" value={formatoDecimal(totalRetenidoIva)} icon={<SummarizeOutlined />} tone="warning" />
          </Box>
          <DataTable
            columns={colsIva}
            rows={retencionesIva}
            getRowKey={(r) => r.id_comprobante}
            loading={loadingIva}
            emptyMessage="No hay comprobantes de retención de IVA para los filtros seleccionados."
          />
          <Pagination page={pageIva} count={countIva} pageSize={20} onChange={setPageIva} />
        </>
      ) : tab === 'ISLR' ? (
        <>
          <Box
            sx={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))',
              gap: 2,
              mb: 3,
            }}
          >
            <KpiCard label="Comprobantes Emitidos" value={String(islrActivas.length)} icon={<ReceiptLongOutlined />} tone="brand" />
            <KpiCard label="Monto Operación Activo" value={formatoDecimal(totalOperacionIslr)} icon={<AttachMoneyOutlined />} tone="tint" />
            <KpiCard label="Total ISLR Retenido" value={formatoDecimal(totalRetenidoIslr)} icon={<SummarizeOutlined />} tone="warning" />
          </Box>
          <DataTable
            columns={colsIslr}
            rows={retencionesIslr}
            getRowKey={(r) => r.id_comprobante}
            loading={loadingIslr}
            emptyMessage="No hay comprobantes de retención de ISLR para los filtros seleccionados."
          />
          <Pagination page={pageIslr} count={countIslr} pageSize={20} onChange={setPageIslr} />
        </>
      ) : (
        <>
          <Box
            sx={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))',
              gap: 2,
              mb: 3,
            }}
          >
            <KpiCard label="Comprobantes Municipales" value={String(muniActivas.length)} icon={<ReceiptLongOutlined />} tone="brand" />
            <KpiCard label="Base Imponible Bs. Activa" value={formatoDecimal(totalBaseMuni)} icon={<AttachMoneyOutlined />} tone="tint" />
            <KpiCard label="Total IAE Retenido Bs." value={formatoDecimal(totalRetenidoMuni)} icon={<SummarizeOutlined />} tone="warning" />
          </Box>
          <DataTable
            columns={colsMuni}
            rows={retencionesMuni}
            getRowKey={(r) => r.id_comprobante}
            loading={loadingMuni}
            emptyMessage="No hay comprobantes de retención municipal (IAE) para los filtros seleccionados."
          />
          <Pagination page={pageMuni} count={countMuni} pageSize={20} onChange={setPageMuni} />
        </>
      )}

      {/* Diálogo Emitir Retención IVA */}
      <Dialog open={openEmitirIva} onClose={() => setOpenEmitirIva(false)} fullWidth maxWidth="sm">
        <DialogTitle>Emitir Comprobante de Retención IVA</DialogTitle>
        <DialogContent>
          <Stack spacing={2} sx={{ mt: 1 }}>
            {ivaDialogErr && <Alert severity="error">{ivaDialogErr}</Alert>}
            <TextField
              select
              label="Contacto (Proveedor / Cliente)"
              required
              value={ivaContacto}
              onChange={(e) => setIvaContacto(e.target.value)}
            >
              {contactos.map((c) => (
                <MenuItem key={c.id_contacto} value={c.id_contacto}>
                  {c.nombre_completo || c.nombre || c.id_contacto}
                  {c.rif ? ` · ${c.rif}` : ''}
                </MenuItem>
              ))}
            </TextField>
            <Stack direction="row" spacing={2}>
              <TextField
                select
                fullWidth
                label="Tipo Operación"
                value={ivaTipoOp}
                onChange={(e) => {
                  const val = e.target.value as 'COMPRA' | 'VENTA';
                  setIvaTipoOp(val);
                  setIvaFacturaCompra('');
                  setIvaFacturaVenta('');
                }}
              >
                <MenuItem value="COMPRA">COMPRA</MenuItem>
                <MenuItem value="VENTA">VENTA</MenuItem>
              </TextField>
              <TextField
                select
                fullWidth
                label="Tipo Transacción"
                value={ivaTipoTx}
                onChange={(e) => setIvaTipoTx(e.target.value as '01' | '02' | '03')}
              >
                <MenuItem value="01">01 — Registro / Factura</MenuItem>
                <MenuItem value="02">02 — Nota de Débito</MenuItem>
                <MenuItem value="03">03 — Nota de Crédito</MenuItem>
              </TextField>
            </Stack>
            {ivaTipoOp === 'COMPRA' ? (
              <TextField
                select
                label="Factura de Compra (opcional)"
                value={ivaFacturaCompra}
                onChange={(e) => {
                  const fid = e.target.value;
                  setIvaFacturaCompra(fid);
                  const found = facturasCompra.find((f) => f.id_factura_compra === fid);
                  if (found) {
                    if (!ivaNumDoc) setIvaNumDoc(found.numero_factura);
                    if (!ivaNumCtrl && found.numero_control) setIvaNumCtrl(found.numero_control);
                  }
                }}
              >
                <MenuItem value="">Sin vínculo directo</MenuItem>
                {facturasCompra.map((f) => (
                  <MenuItem key={f.id_factura_compra} value={f.id_factura_compra}>
                    {f.numero_factura} — {formatoDecimal(f.monto_total)}
                  </MenuItem>
                ))}
              </TextField>
            ) : (
              <TextField
                select
                label="Factura de Venta (opcional)"
                value={ivaFacturaVenta}
                onChange={(e) => {
                  const fid = e.target.value;
                  setIvaFacturaVenta(fid);
                  const found = facturasVenta.find((f) => f.id_factura === fid);
                  if (found) {
                    if (!ivaNumDoc) setIvaNumDoc(found.numero_factura);
                    if (!ivaNumCtrl && found.numero_control) setIvaNumCtrl(found.numero_control);
                  }
                }}
              >
                <MenuItem value="">Sin vínculo directo</MenuItem>
                {facturasVenta.map((f) => (
                  <MenuItem key={f.id_factura} value={f.id_factura}>
                    {f.numero_factura} — {formatoDecimal(f.monto_total)}
                  </MenuItem>
                ))}
              </TextField>
            )}
            <Stack direction="row" spacing={2}>
              <TextField
                fullWidth
                required
                label="N° Documento"
                value={ivaNumDoc}
                onChange={(e) => setIvaNumDoc(e.target.value)}
              />
              <TextField
                fullWidth
                label="N° Control"
                value={ivaNumCtrl}
                onChange={(e) => setIvaNumCtrl(e.target.value)}
              />
            </Stack>
            <Stack direction="row" spacing={2}>
              <TextField
                fullWidth
                type="date"
                label="Fecha Emisión"
                InputLabelProps={{ shrink: true }}
                value={ivaFecha}
                onChange={(e) => setIvaFecha(e.target.value)}
              />
              <TextField
                fullWidth
                label="Doc. Afectado"
                value={ivaNumAfectado}
                onChange={(e) => setIvaNumAfectado(e.target.value)}
              />
            </Stack>
            <Stack direction="row" spacing={2}>
              <TextField
                fullWidth
                required
                label="Base Imponible"
                inputMode="decimal"
                value={ivaBase}
                onChange={(e) => setIvaBase(e.target.value)}
              />
              <TextField
                fullWidth
                label="Monto Exento"
                inputMode="decimal"
                value={ivaExento}
                onChange={(e) => setIvaExento(e.target.value)}
              />
            </Stack>
            <Stack direction="row" spacing={2}>
              <TextField
                fullWidth
                label="Alícuota IVA (%)"
                inputMode="decimal"
                value={ivaAlicuota}
                onChange={(e) => setIvaAlicuota(e.target.value)}
              />
              <TextField
                fullWidth
                label="% Retención (opcional, default perfil)"
                inputMode="decimal"
                value={ivaPctRet}
                onChange={(e) => setIvaPctRet(e.target.value)}
              />
            </Stack>
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setOpenEmitirIva(false)} disabled={emitirIvaMutation.isPending}>
            Cancelar
          </Button>
          <Button variant="contained" onClick={() => emitirIvaMutation.mutate()} disabled={emitirIvaMutation.isPending}>
            Emitir Retención IVA
          </Button>
        </DialogActions>
      </Dialog>

      {/* Diálogo Emitir Retención ISLR */}
      <Dialog open={openEmitirIslr} onClose={() => setOpenEmitirIslr(false)} fullWidth maxWidth="sm">
        <DialogTitle>Emitir Comprobante de Retención ISLR</DialogTitle>
        <DialogContent>
          <Stack spacing={2} sx={{ mt: 1 }}>
            {islrDialogErr && <Alert severity="error">{islrDialogErr}</Alert>}
            <TextField
              select
              required
              label="Contacto (Proveedor)"
              value={islrContacto}
              onChange={(e) => setIslrContacto(e.target.value)}
            >
              {contactos.map((c) => (
                <MenuItem key={c.id_contacto} value={c.id_contacto}>
                  {c.nombre_completo || c.nombre || c.id_contacto}
                  {c.rif ? ` · ${c.rif}` : ''}
                </MenuItem>
              ))}
            </TextField>
            <TextField
              select
              required
              label="Concepto ISLR (Decreto 1808)"
              value={islrConcepto}
              onChange={(e) => setIslrConcepto(e.target.value)}
            >
              {conceptosIslr.map((c) => (
                <MenuItem key={c.id} value={c.id}>
                  {c.codigo} — {c.nombre} ({c.porcentaje_retencion}%)
                </MenuItem>
              ))}
            </TextField>
            <TextField
              select
              label="Factura de Compra (opcional)"
              value={islrFacturaCompra}
              onChange={(e) => {
                const fid = e.target.value;
                setIslrFacturaCompra(fid);
                const found = facturasCompra.find((f) => f.id_factura_compra === fid);
                if (found) {
                  if (!islrNumFactura) setIslrNumFactura(found.numero_factura);
                  if (!islrNumCtrl && found.numero_control) setIslrNumCtrl(found.numero_control);
                }
              }}
            >
              <MenuItem value="">Sin vínculo directo</MenuItem>
              {facturasCompra.map((f) => (
                <MenuItem key={f.id_factura_compra} value={f.id_factura_compra}>
                  {f.numero_factura} — {formatoDecimal(f.monto_total)}
                </MenuItem>
              ))}
            </TextField>
            <Stack direction="row" spacing={2}>
              <TextField
                fullWidth
                required
                label="N° Factura"
                value={islrNumFactura}
                onChange={(e) => setIslrNumFactura(e.target.value)}
              />
              <TextField
                fullWidth
                label="N° Control"
                value={islrNumCtrl}
                onChange={(e) => setIslrNumCtrl(e.target.value)}
              />
            </Stack>
            <Stack direction="row" spacing={2}>
              <TextField
                fullWidth
                type="date"
                label="Fecha Emisión"
                InputLabelProps={{ shrink: true }}
                value={islrFecha}
                onChange={(e) => setIslrFecha(e.target.value)}
              />
              <TextField
                fullWidth
                required
                label="Monto Operación"
                inputMode="decimal"
                value={islrMontoOp}
                onChange={(e) => setIslrMontoOp(e.target.value)}
              />
            </Stack>
            <TextField
              label="Valor UT (opcional)"
              inputMode="decimal"
              value={islrValorUt}
              onChange={(e) => setIslrValorUt(e.target.value)}
            />
            <FormControlLabel
              control={
                <Checkbox
                  checked={islrOmitirExencion}
                  onChange={(e) => setIslrOmitirExencion(e.target.checked)}
                />
              }
              label="Omitir verificación de exención"
            />
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setOpenEmitirIslr(false)} disabled={emitirIslrMutation.isPending}>
            Cancelar
          </Button>
          <Button variant="contained" onClick={() => emitirIslrMutation.mutate()} disabled={emitirIslrMutation.isPending}>
            Emitir Retención ISLR
          </Button>
        </DialogActions>
      </Dialog>

      {/* Diálogo Registrar Retención Municipal (IAE) */}
      <Dialog open={openEmitirMuni} onClose={() => setOpenEmitirMuni(false)} fullWidth maxWidth="sm">
        <DialogTitle>Registrar Comprobante de Retención Municipal (IAE)</DialogTitle>
        <DialogContent>
          <Stack spacing={2} sx={{ mt: 1 }}>
            {muniDialogErr && <Alert severity="error">{muniDialogErr}</Alert>}
            <TextField
              select
              required
              label="Actividad Económica Municipal"
              value={muniActividad}
              onChange={(e) => {
                const actId = e.target.value;
                setMuniActividad(actId);
                const found = actividadesMunicipales.find((a) => a.id_actividad === actId);
                if (found && found.municipio) {
                  setMuniMunicipio(found.municipio);
                }
              }}
            >
              {actividadesMunicipales.map((a) => (
                <MenuItem key={a.id_actividad} value={a.id_actividad}>
                  [{a.municipio}] {a.codigo} — {a.nombre} ({a.alicuota}%)
                </MenuItem>
              ))}
            </TextField>
            <Stack direction="row" spacing={2}>
              <TextField
                select
                fullWidth
                label="Tipo Operación"
                value={muniTipoOp}
                onChange={(e) => {
                  const val = e.target.value as 'COMPRA' | 'VENTA';
                  setMuniTipoOp(val);
                  setMuniFacturaCompra('');
                  setMuniFacturaVenta('');
                }}
              >
                <MenuItem value="COMPRA">COMPRA (Retenemos a Proveedor)</MenuItem>
                <MenuItem value="VENTA">VENTA (Cliente nos Retiene)</MenuItem>
              </TextField>
              <TextField
                fullWidth
                label="Municipio / Alcaldía"
                value={muniMunicipio}
                onChange={(e) => setMuniMunicipio(e.target.value)}
              />
            </Stack>
            <Stack direction="row" spacing={2}>
              <TextField
                select
                fullWidth
                label="Contacto (opcional)"
                value={muniContacto}
                onChange={(e) => {
                  const cid = e.target.value;
                  setMuniContacto(cid);
                  const found = contactos.find((c) => c.id_contacto === cid);
                  if (found) {
                    if (!muniTerceroNombre) setMuniTerceroNombre(found.nombre_completo || found.nombre || '');
                    if (!muniTerceroRif && found.rif) setMuniTerceroRif(found.rif);
                  }
                }}
              >
                <MenuItem value="">Manual / Desde factura</MenuItem>
                {contactos.map((c) => (
                  <MenuItem key={c.id_contacto} value={c.id_contacto}>
                    {c.nombre_completo || c.nombre || c.id_contacto}
                    {c.rif ? ` · ${c.rif}` : ''}
                  </MenuItem>
                ))}
              </TextField>
              <TextField
                fullWidth
                label="Licencia Act. Económicas"
                value={muniLicencia}
                onChange={(e) => setMuniLicencia(e.target.value)}
              />
            </Stack>
            {muniTipoOp === 'COMPRA' ? (
              <TextField
                select
                label="Factura de Compra (opcional)"
                value={muniFacturaCompra}
                onChange={(e) => {
                  const fid = e.target.value;
                  setMuniFacturaCompra(fid);
                  const found = facturasCompra.find((f) => f.id_factura_compra === fid);
                  if (found) {
                    if (!muniNumFactura) setMuniNumFactura(found.numero_factura);
                    if (!muniNumControl && found.numero_control) setMuniNumControl(found.numero_control);
                  }
                }}
              >
                <MenuItem value="">Sin vínculo directo</MenuItem>
                {facturasCompra.map((f) => (
                  <MenuItem key={f.id_factura_compra} value={f.id_factura_compra}>
                    {f.numero_factura} — {formatoDecimal(f.monto_total)}
                  </MenuItem>
                ))}
              </TextField>
            ) : (
              <TextField
                select
                label="Factura de Venta (opcional)"
                value={muniFacturaVenta}
                onChange={(e) => {
                  const fid = e.target.value;
                  setMuniFacturaVenta(fid);
                  const found = facturasVenta.find((f) => f.id_factura === fid);
                  if (found) {
                    if (!muniNumFactura) setMuniNumFactura(found.numero_factura);
                    if (!muniNumControl && found.numero_control) setMuniNumControl(found.numero_control);
                  }
                }}
              >
                <MenuItem value="">Sin vínculo directo</MenuItem>
                {facturasVenta.map((f) => (
                  <MenuItem key={f.id_factura} value={f.id_factura}>
                    {f.numero_factura} — {formatoDecimal(f.monto_total)}
                  </MenuItem>
                ))}
              </TextField>
            )}
            <Stack direction="row" spacing={2}>
              <TextField
                fullWidth
                label="Tercero Nombre"
                value={muniTerceroNombre}
                onChange={(e) => setMuniTerceroNombre(e.target.value)}
              />
              <TextField
                fullWidth
                label="Tercero RIF"
                value={muniTerceroRif}
                onChange={(e) => setMuniTerceroRif(e.target.value)}
              />
            </Stack>
            <Stack direction="row" spacing={2}>
              <TextField
                fullWidth
                label="N° Factura Origen"
                value={muniNumFactura}
                onChange={(e) => setMuniNumFactura(e.target.value)}
              />
              <TextField
                fullWidth
                label="N° Control Origen"
                value={muniNumControl}
                onChange={(e) => setMuniNumControl(e.target.value)}
              />
            </Stack>
            <Stack direction="row" spacing={2}>
              <TextField
                fullWidth
                type="date"
                label="Fecha Emisión"
                InputLabelProps={{ shrink: true }}
                value={muniFecha}
                onChange={(e) => setMuniFecha(e.target.value)}
              />
              <TextField
                fullWidth
                required
                label="Base Imponible (Bs.)"
                inputMode="decimal"
                value={muniBaseVes}
                onChange={(e) => setMuniBaseVes(e.target.value)}
              />
            </Stack>
            <Stack direction="row" spacing={2}>
              <TextField
                fullWidth
                label="Tasa Cambio BCV"
                inputMode="decimal"
                value={muniTasa}
                onChange={(e) => setMuniTasa(e.target.value)}
              />
              <TextField
                fullWidth
                label="% Retención (opcional, ej. 100 u 80)"
                inputMode="decimal"
                value={muniPctRet}
                onChange={(e) => setMuniPctRet(e.target.value)}
              />
            </Stack>
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setOpenEmitirMuni(false)} disabled={emitirMuniMutation.isPending}>
            Cancelar
          </Button>
          <Button
            variant="contained"
            onClick={() => emitirMuniMutation.mutate()}
            disabled={emitirMuniMutation.isPending}
          >
            Registrar Retención Municipal
          </Button>
        </DialogActions>
      </Dialog>

      {/* Diálogo Confirmar Anulación */}
      <Dialog open={Boolean(confirmAnular)} onClose={() => setConfirmAnular(null)}>
        <DialogTitle>Anular Comprobante {confirmAnular?.numero}</DialogTitle>
        <DialogContent>
          <DialogContentText>
            Esta acción anulará el comprobante de retención {confirmAnular?.tipo} y revertirá el asiento asociado.
          </DialogContentText>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setConfirmAnular(null)} disabled={anularMutation.isPending}>
            Cancelar
          </Button>
          <Button
            variant="contained"
            color="error"
            onClick={() => anularMutation.mutate()}
            disabled={anularMutation.isPending}
          >
            Confirmar Anulación
          </Button>
        </DialogActions>
      </Dialog>
    </PageContainer>
  );
}
