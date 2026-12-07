import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { formatoDecimal, sumDecimals, type DecimalInput } from '../../lib/decimal';
import {
  Alert,
  Box,
  Button,
  CircularProgress,
  Paper,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  TextField,
  Typography,
} from '@mui/material';
import DownloadIcon from '@mui/icons-material/Download';
import PictureAsPdfOutlined from '@mui/icons-material/PictureAsPdfOutlined';
import ShoppingCartOutlined from '@mui/icons-material/ShoppingCartOutlined';
import AttachMoneyOutlined from '@mui/icons-material/AttachMoneyOutlined';
import PercentOutlined from '@mui/icons-material/PercentOutlined';
import SummarizeOutlined from '@mui/icons-material/SummarizeOutlined';
import { useAuth } from '../../contexts/AuthContext';
import { useEmpresaActiva } from '../../hooks/useEmpresaActiva';
import VeOnlyGuard from '../../components/VeOnlyGuard';
import { PageContainer, PageHeader, KpiCard } from '../../components/ui';
import { libroService, type LibroEntry } from '../../services/fiscalService';

function currentPeriodo(): string {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}`;
}

const LibroComprasPage: React.FC = () => {
  const { user } = useAuth();
  const { empresaId: activeEmpresaId, esVenezuela, etiquetaFiscal } = useEmpresaActiva();
  const empresaId = activeEmpresaId || user?.empresas?.[0]?.id_empresa || '';

  const [periodo, setPeriodo] = useState(currentPeriodo());
  const [queryPeriodo, setQueryPeriodo] = useState('');
  const [downloadError, setDownloadError] = useState('');
  const [downloading, setDownloading] = useState(false);

  const { data: entries = [], isLoading, isError, error } = useQuery<LibroEntry[]>({
    queryKey: ['libro-compras', empresaId, queryPeriodo],
    queryFn: () => libroService.fetchLibroComprasTxt(empresaId, queryPeriodo),
    enabled: esVenezuela && !!empresaId && !!queryPeriodo,
  });

  function handleConsultar() {
    if (periodo) setQueryPeriodo(periodo);
  }

  async function handleDownload() {
    setDownloadError('');
    setDownloading(true);
    try {
      await libroService.downloadLibroComprasTxt(empresaId, queryPeriodo);
    } catch (e) {
      setDownloadError((e as Error).message);
    } finally {
      setDownloading(false);
    }
  }

  async function handleDownloadPdf() {
    setDownloadError('');
    setDownloading(true);
    try {
      await libroService.downloadLibroComprasPdf(empresaId, queryPeriodo);
    } catch (e) {
      setDownloadError((e as Error).message);
    } finally {
      setDownloading(false);
    }
  }

  const totalBase = sumDecimals(entries.map((e) => e.base_imponible));
  const totalIva = sumDecimals(entries.map((e) => e.iva));
  const totalTotal = sumDecimals(entries.map((e) => e.total));

  const fmt = (v: DecimalInput) => formatoDecimal(v, 2, 2);

  if (!esVenezuela) {
    return <VeOnlyGuard />;
  }

  return (
    <PageContainer>
      <PageHeader
        title="Libro de Compras — SENIAT"
        subtitle="Consulta y exporta el libro de compras en formato TXT SENIAT."
        actions={
          <Stack direction="row" spacing={1}>
            {queryPeriodo && (
              <Button
                variant="outlined"
                startIcon={<PictureAsPdfOutlined />}
                onClick={handleDownloadPdf}
                disabled={downloading}
              >
                Exportar PDF
              </Button>
            )}
            {queryPeriodo && entries.length > 0 && (
              <Button variant="contained" color="success" startIcon={<DownloadIcon />} onClick={handleDownload} disabled={downloading}>
                {downloading ? 'Descargando…' : 'Exportar TXT'}
              </Button>
            )}
          </Stack>
        }
      />

      {/* Filter bar */}
      <Stack direction="row" spacing={1.5} alignItems="flex-end" flexWrap="wrap" useFlexGap mb={3}>
        <TextField
          type="month"
          label="Período (AAAA-MM)"
          value={periodo}
          onChange={(e) => setPeriodo(e.target.value)}
          InputLabelProps={{ shrink: true }}
          size="small"
        />
        <Button variant="contained" onClick={handleConsultar} disabled={!periodo || !empresaId}>
          Consultar
        </Button>
      </Stack>

      {downloadError && <Alert severity="error" sx={{ mb: 2 }}>{downloadError}</Alert>}

      {isLoading && <Box display="flex" justifyContent="center" py={4}><CircularProgress /></Box>}

      {isError && (
        <Alert severity="error">{(error as Error)?.message ?? 'Error al cargar el libro de compras.'}</Alert>
      )}

      {!isLoading && !isError && queryPeriodo && entries.length === 0 && (
        <Typography align="center" color="text.secondary" py={4}>
          No hay facturas de compra en el período {queryPeriodo}.
        </Typography>
      )}

      {entries.length > 0 && (
        <>
          {/* Summary KPIs */}
          <Box sx={{ display: 'grid', gridTemplateColumns: { xs: '1fr 1fr', md: 'repeat(4, 1fr)' }, gap: 2, mb: 3 }}>
            <KpiCard label="Facturas" value={String(entries.length)} icon={<ShoppingCartOutlined />} tone="brand" />
            <KpiCard label="Base imponible" value={fmt(totalBase)} icon={<AttachMoneyOutlined />} tone="success" />
            <KpiCard label="IVA" value={fmt(totalIva)} icon={<PercentOutlined />} tone="warning" />
            <KpiCard label="Total" value={fmt(totalTotal)} icon={<SummarizeOutlined />} tone="tint" />
          </Box>

          {/* Table */}
          <TableContainer component={Paper} variant="outlined" sx={{ width: '100%', overflowX: 'auto' }}>
            <Table size="small" sx={{ minWidth: 700 }}>
              <TableHead>
                <TableRow>
                  <TableCell>{etiquetaFiscal} Emisor</TableCell>
                  <TableCell>{etiquetaFiscal} Receptor</TableCell>
                  <TableCell>Fecha</TableCell>
                  <TableCell align="right">Nro. Control</TableCell>
                  <TableCell align="right">Nro. Factura</TableCell>
                  <TableCell align="right">Base Imponible</TableCell>
                  <TableCell align="right">IVA</TableCell>
                  <TableCell align="right">Total</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {entries.map((e, idx) => (
                  <TableRow key={idx}>
                    <TableCell>{e.rif_emisor}</TableCell>
                    <TableCell>{e.rif_receptor}</TableCell>
                    <TableCell>{e.fecha}</TableCell>
                    <TableCell align="right">{e.nro_ctrl}</TableCell>
                    <TableCell align="right">{e.nro_fac}</TableCell>
                    <TableCell align="right">{fmt(e.base_imponible || '0')}</TableCell>
                    <TableCell align="right">{fmt(e.iva || '0')}</TableCell>
                    <TableCell align="right" sx={{ fontWeight: 600 }}>{fmt(e.total || '0')}</TableCell>
                  </TableRow>
                ))}
                <TableRow sx={{ '& td': { fontWeight: 700 } }}>
                  <TableCell colSpan={5}>TOTALES</TableCell>
                  <TableCell align="right">{fmt(totalBase)}</TableCell>
                  <TableCell align="right">{fmt(totalIva)}</TableCell>
                  <TableCell align="right">{fmt(totalTotal)}</TableCell>
                </TableRow>
              </TableBody>
            </Table>
          </TableContainer>
        </>
      )}
    </PageContainer>
  );
};

export default LibroComprasPage;
