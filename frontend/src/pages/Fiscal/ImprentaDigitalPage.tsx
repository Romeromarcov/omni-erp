import { useContext, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  Alert,
  Button,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  FormControl,
  InputLabel,
  Link,
  MenuItem,
  Select,
  Stack,
  TextField,
} from '@mui/material';
import AddIcon from '@mui/icons-material/Add';
import { useAuth } from '../../contexts/AuthContext';
import { useEmpresaActiva } from '../../hooks/useEmpresaActiva';
import VeOnlyGuard from '../../components/VeOnlyGuard';
import { FeedbackContext } from '../../contexts/feedbackTypes';
import { getEmpresaId } from '../../utils/empresa';
import { mensajeDeError } from '../../utils/api';
import { fiscalKeys } from '../../lib/queryKeys';
import {
  imprentaDigitalService,
  type DocumentoImprentaDigital,
  type ProveedorImprentaDigital,
  type TipoDocImprentaDigital,
} from '../../services/fiscalService';
import Pagination from '../../components/Pagination';
import { DataTable, PageContainer, PageHeader, StatusChip, type Column } from '../../components/ui';

function esUrlHttpSegura(url: string | null | undefined): boolean {
  if (!url) return false;
  return /^https?:\/\//i.test(url.trim());
}

export default function ImprentaDigitalPage() {
  const { user } = useAuth();
  const { empresaId: activeEmpresaId, esVenezuela } = useEmpresaActiva();
  const feedback = useContext(FeedbackContext);
  const queryClient = useQueryClient();
  const empresaId = activeEmpresaId || getEmpresaId() || user?.empresas?.[0]?.id_empresa || '';

  const [page, setPage] = useState(1);
  const [tipoFiltro, setTipoFiltro] = useState('');
  const [searchFiltro, setSearchFiltro] = useState('');
  const [bannerErr, setBannerErr] = useState('');

  // Emitir dialog
  const [openEmitir, setOpenEmitir] = useState(false);
  const [tipoDocumento, setTipoDocumento] = useState<TipoDocImprentaDigital>('FACTURA');
  const [referenciaDoc, setReferenciaDoc] = useState('');
  const [proveedor, setProveedor] = useState<ProveedorImprentaDigital>('SIMULADO');
  const [payloadNotas, setPayloadNotas] = useState('');
  const [emitirErr, setEmitirErr] = useState('');

  // Anular dialog
  const [anularTarget, setAnularTarget] = useState<DocumentoImprentaDigital | null>(null);
  const [motivoAnulacion, setMotivoAnulacion] = useState('');
  const [anularErr, setAnularErr] = useState('');

  const { data, isLoading } = useQuery({
    queryKey: fiscalKeys.imprentaDigital(empresaId, tipoFiltro || null, searchFiltro || null, page),
    queryFn: () =>
      imprentaDigitalService.listPaginated({
        tipo_documento: tipoFiltro || undefined,
        search: searchFiltro || undefined,
        page,
        page_size: 20,
      }),
  });
  const emisiones = data?.results ?? [];
  const count = data?.count ?? 0;

  const emitirMutation = useMutation({
    mutationFn: () => {
      if (!referenciaDoc.trim()) {
        throw new Error('La referencia del documento es obligatoria.');
      }
      return imprentaDigitalService.emitir({
        id_empresa: empresaId || undefined,
        tipo_documento: tipoDocumento,
        referencia_documento: referenciaDoc.trim(),
        proveedor,
        payload: payloadNotas.trim() ? { notas: payloadNotas.trim() } : {},
      });
    },
    onSuccess: (doc) => {
      setOpenEmitir(false);
      setEmitirErr('');
      setReferenciaDoc('');
      setPayloadNotas('');
      void queryClient.invalidateQueries({ queryKey: fiscalKeys.imprentaDigitalAll() });
      feedback?.snackbar.success(`Control ${doc.numero_control_asignado} asignado por imprenta digital.`);
    },
    onError: (err: unknown) => {
      setEmitirErr(mensajeDeError(err, 'Error al emitir documento en imprenta digital.'));
    },
  });

  const anularMutation = useMutation({
    mutationFn: () => {
      if (!anularTarget) throw new Error('Documento no seleccionado.');
      if (!motivoAnulacion.trim()) throw new Error('Debe indicar el motivo de anulación.');
      return imprentaDigitalService.anular(anularTarget.id_emision, motivoAnulacion.trim());
    },
    onSuccess: () => {
      setAnularTarget(null);
      setMotivoAnulacion('');
      setAnularErr('');
      void queryClient.invalidateQueries({ queryKey: fiscalKeys.imprentaDigitalAll() });
      feedback?.snackbar.success('Emisión digital anulada.');
    },
    onError: (err: unknown) => {
      setAnularErr(mensajeDeError(err, 'No se pudo anular la emisión digital.'));
    },
  });

  const columns: Column<DocumentoImprentaDigital>[] = [
    { key: 'tipo', header: 'Tipo Doc.', render: (d) => d.tipo_documento },
    { key: 'ref', header: 'Referencia', render: (d) => d.referencia_documento },
    { key: 'prov', header: 'Proveedor', render: (d) => d.proveedor },
    { key: 'ctrl', header: 'N° Control Asignado', render: (d) => d.numero_control_asignado },
    { key: 'cod', header: 'Código Validación', render: (d) => d.codigo_validacion },
    { key: 'estado', header: 'Estado', render: (d) => <StatusChip value={d.estado} /> },
    {
      key: 'emitido',
      header: 'Emitido En',
      render: (d) => new Date(d.emitido_en).toLocaleString(),
    },
    {
      key: 'verif',
      header: 'Verificación',
      render: (d) =>
        esUrlHttpSegura(d.url_verificacion) ? (
          <Link href={d.url_verificacion.trim()} target="_blank" rel="noopener noreferrer">
            Verificar SENIAT
          </Link>
        ) : (
          '—'
        ),
    },
    {
      key: 'acciones',
      header: 'Acciones',
      align: 'right',
      render: (d) =>
        d.estado === 'EMITIDO' ? (
          <Button
            size="small"
            variant="outlined"
            color="error"
            onClick={() => {
              setAnularErr('');
              setMotivoAnulacion('');
              setAnularTarget(d);
            }}
          >
            Anular
          </Button>
        ) : (
          '—'
        ),
    },
  ];

  if (!esVenezuela) {
    return <VeOnlyGuard />;
  }

  return (
    <PageContainer>
      <PageHeader
        title="Imprenta Digital SENIAT"
        subtitle="Emisión y anulación de números de control digitales (Providencia 000102/000121)."
        actions={
          <Button
            variant="contained"
            startIcon={<AddIcon />}
            onClick={() => {
              setEmitirErr('');
              setOpenEmitir(true);
            }}
          >
            Emitir en Imprenta Digital
          </Button>
        }
      />

      {bannerErr && (
        <Alert severity="error" sx={{ mb: 2 }} onClose={() => setBannerErr('')}>
          {bannerErr}
        </Alert>
      )}

      <Stack direction="row" spacing={1.5} alignItems="center" flexWrap="wrap" useFlexGap sx={{ mb: 3 }}>
        <FormControl size="small" sx={{ minWidth: 200 }}>
          <InputLabel id="imp-tipo-label">Tipo Documento</InputLabel>
          <Select
            labelId="imp-tipo-label"
            label="Tipo Documento"
            value={tipoFiltro}
            onChange={(e) => {
              setTipoFiltro(e.target.value);
              setPage(1);
            }}
          >
            <MenuItem value="">Todos</MenuItem>
            <MenuItem value="FACTURA">FACTURA</MenuItem>
            <MenuItem value="NOTA_CREDITO">NOTA_CREDITO</MenuItem>
            <MenuItem value="NOTA_DEBITO">NOTA_DEBITO</MenuItem>
            <MenuItem value="GUIA_DESPACHO">GUIA_DESPACHO</MenuItem>
          </Select>
        </FormControl>
        <TextField
          size="small"
          label="Buscar referencia o control"
          value={searchFiltro}
          onChange={(e) => {
            setSearchFiltro(e.target.value);
            setPage(1);
          }}
        />
      </Stack>

      <DataTable
        columns={columns}
        rows={emisiones}
        getRowKey={(d) => d.id_emision}
        loading={isLoading}
        emptyMessage="No hay documentos emitidos ante la Imprenta Digital."
      />
      <Pagination page={page} count={count} pageSize={20} onChange={setPage} />

      <Dialog open={openEmitir} onClose={() => setOpenEmitir(false)} fullWidth maxWidth="sm">
        <DialogTitle>Emitir Documento ante Imprenta Digital</DialogTitle>
        <DialogContent>
          <Stack spacing={2} sx={{ mt: 1 }}>
            {emitirErr && <Alert severity="error">{emitirErr}</Alert>}
            <TextField
              select
              label="Tipo de Documento"
              value={tipoDocumento}
              onChange={(e) => setTipoDocumento(e.target.value as TipoDocImprentaDigital)}
            >
              <MenuItem value="FACTURA">FACTURA</MenuItem>
              <MenuItem value="NOTA_CREDITO">NOTA_CREDITO</MenuItem>
              <MenuItem value="NOTA_DEBITO">NOTA_DEBITO</MenuItem>
              <MenuItem value="GUIA_DESPACHO">GUIA_DESPACHO</MenuItem>
            </TextField>
            <TextField
              required
              label="Referencia Documento (ej. FAC-000123)"
              value={referenciaDoc}
              onChange={(e) => setReferenciaDoc(e.target.value)}
            />
            <TextField
              select
              label="Proveedor de Imprenta Digital"
              value={proveedor}
              onChange={(e) => setProveedor(e.target.value as ProveedorImprentaDigital)}
            >
              <MenuItem value="SIMULADO">SIMULADO (Homologación)</MenuItem>
              <MenuItem value="UNIDIGITAL">UNIDIGITAL</MenuItem>
            </TextField>
            <TextField
              label="Notas / Metadatos adicionales (opcional)"
              value={payloadNotas}
              onChange={(e) => setPayloadNotas(e.target.value)}
            />
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setOpenEmitir(false)} disabled={emitirMutation.isPending}>
            Cancelar
          </Button>
          <Button variant="contained" onClick={() => emitirMutation.mutate()} disabled={emitirMutation.isPending}>
            Emitir Control Digital
          </Button>
        </DialogActions>
      </Dialog>

      <Dialog open={Boolean(anularTarget)} onClose={() => setAnularTarget(null)} fullWidth maxWidth="xs">
        <DialogTitle>Anular Emisión {anularTarget?.numero_control_asignado}</DialogTitle>
        <DialogContent>
          <Stack spacing={2} sx={{ mt: 1 }}>
            {anularErr && <Alert severity="error">{anularErr}</Alert>}
            <TextField
              required
              label="Motivo de Anulación"
              value={motivoAnulacion}
              onChange={(e) => setMotivoAnulacion(e.target.value)}
            />
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setAnularTarget(null)} disabled={anularMutation.isPending}>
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
