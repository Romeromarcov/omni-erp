import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import {
  Alert,
  Box,
  Button,
  FormControlLabel,
  Stack,
  Switch,
  TextField,
  Typography,
} from '@mui/material';
import DownloadIcon from '@mui/icons-material/Download';
import Inventory2Outlined from '@mui/icons-material/Inventory2Outlined';
import CurrencyExchangeOutlined from '@mui/icons-material/CurrencyExchangeOutlined';
import SummarizeOutlined from '@mui/icons-material/SummarizeOutlined';
import { useAuth } from '../../contexts/AuthContext';
import { getEmpresaId } from '../../utils/empresa';
import { useEmpresaActiva } from '../../hooks/useEmpresaActiva';
import VeOnlyGuard from '../../components/VeOnlyGuard';
import { mensajeDeError } from '../../utils/api';
import { formatoDecimal } from '../../lib/decimal';
import { fiscalKeys } from '../../lib/queryKeys';
import { libroInventarioArt177Service, type LibroInventarioArt177Item } from '../../services/fiscalService';
import { triggerBlobDownload } from '../../utils/descarga';
import { AmbitoChip, DataTable, KpiCard, PageContainer, PageHeader, type Column } from '../../components/ui';

function currentPeriodo(): string {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}`;
}

function csvSafeCell(raw: string): string {
  const s = String(raw ?? '');
  const neutralized = /^[=+\-@\t\r]/.test(s) ? `'${s}` : s;
  return `"${neutralized.replace(/"/g, '""')}"`;
}

export default function LibroInventarioArt177Page() {
  const { user } = useAuth();
  const { empresaId: activeEmpresaId, esVenezuela } = useEmpresaActiva();
  const empresaId = activeEmpresaId || getEmpresaId() || user?.empresas?.[0]?.id_empresa || '';

  const [usarRango, setUsarRango] = useState(false);
  const [periodo, setPeriodo] = useState(currentPeriodo());
  const [desde, setDesde] = useState('');
  const [hasta, setHasta] = useState('');
  const [consulta, setConsulta] = useState<{ periodo?: string; desde?: string; hasta?: string }>({
    periodo: currentPeriodo(),
  });

  const { data, isLoading, isError, error } = useQuery({
    queryKey: fiscalKeys.libroArt177(empresaId, consulta.periodo, consulta.desde, consulta.hasta),
    queryFn: () => libroInventarioArt177Service.consultar(empresaId, consulta),
    enabled: esVenezuela && Boolean(empresaId && (consulta.periodo || (consulta.desde && consulta.hasta))),
  });

  function handleConsultar() {
    if (usarRango) {
      if (desde && hasta) setConsulta({ desde, hasta });
    } else if (periodo) {
      setConsulta({ periodo });
    }
  }

  function handleExportCsv() {
    if (!data) return;
    const headers = [
      'SKU',
      'Producto',
      'Existencia Inicial',
      'Entradas',
      'Salidas',
      'Retiros Autoconsumo',
      'Existencia Final',
      'Costo Unitario Fiscal',
      'Valor Final Fiscal',
    ];
    const rows = data.items.map((item) => [
      item.sku,
      item.nombre_producto,
      item.existencia_inicial,
      item.entradas,
      item.salidas,
      item.retiros_autoconsumo,
      item.existencia_final,
      item.costo_unitario_fiscal,
      item.valor_final_fiscal,
    ]);
    const csv = [headers.map(csvSafeCell).join(','), ...rows.map((r) => r.map(csvSafeCell).join(','))].join('\n');
    const blob = new Blob([`\uFEFF${csv}`], { type: 'text/csv;charset=utf-8;' });
    triggerBlobDownload(blob, `libro_inventario_art177_${data.fecha_inicio}_${data.fecha_fin}.csv`);
  }

  const columns: Column<LibroInventarioArt177Item>[] = [
    { key: 'sku', header: 'SKU', render: (i) => i.sku || '—' },
    { key: 'nombre', header: 'Producto', render: (i) => i.nombre_producto },
    { key: 'inicial', header: 'Ex. Inicial', align: 'right', render: (i) => formatoDecimal(i.existencia_inicial) },
    { key: 'entradas', header: 'Entradas', align: 'right', render: (i) => formatoDecimal(i.entradas) },
    { key: 'salidas', header: 'Salidas', align: 'right', render: (i) => formatoDecimal(i.salidas) },
    { key: 'retiros', header: 'Retiros', align: 'right', render: (i) => formatoDecimal(i.retiros_autoconsumo) },
    { key: 'final', header: 'Ex. Final', align: 'right', render: (i) => formatoDecimal(i.existencia_final) },
    { key: 'costo', header: 'Costo Fiscal', align: 'right', render: (i) => formatoDecimal(i.costo_unitario_fiscal) },
    {
      key: 'valor',
      header: 'Valor Final Fiscal',
      align: 'right',
      render: (i) => (
        <Typography variant="body2" fontWeight={600} sx={{ fontVariantNumeric: 'tabular-nums' }}>
          {formatoDecimal(i.valor_final_fiscal)}
        </Typography>
      ),
    },
  ];

  if (!esVenezuela) {
    return <VeOnlyGuard />;
  }

  return (
    <PageContainer>
      <PageHeader
        title="Libro de Inventario Fiscal (Art. 177 LISLR)"
        subtitle="Registro de entradas, salidas, retiros/autoconsumo y valoración en ámbito exclusivamente FISCAL."
        actions={
          <Stack direction="row" spacing={1} alignItems="center">
            <AmbitoChip value="FISCAL" size="medium" />
            <Button
              variant="outlined"
              startIcon={<DownloadIcon />}
              disabled={!data || data.items.length === 0}
              onClick={handleExportCsv}
            >
              Exportar CSV
            </Button>
          </Stack>
        }
      />

      <Stack direction="row" spacing={1.5} alignItems="center" flexWrap="wrap" useFlexGap sx={{ mb: 3 }}>
        <FormControlLabel
          control={<Switch checked={usarRango} onChange={(e) => setUsarRango(e.target.checked)} />}
          label="Rango personalizado"
        />
        {!usarRango ? (
          <TextField
            type="month"
            size="small"
            label="Período (AAAA-MM)"
            InputLabelProps={{ shrink: true }}
            value={periodo}
            onChange={(e) => setPeriodo(e.target.value)}
          />
        ) : (
          <>
            <TextField
              type="date"
              size="small"
              label="Desde"
              InputLabelProps={{ shrink: true }}
              value={desde}
              onChange={(e) => setDesde(e.target.value)}
            />
            <TextField
              type="date"
              size="small"
              label="Hasta"
              InputLabelProps={{ shrink: true }}
              value={hasta}
              onChange={(e) => setHasta(e.target.value)}
            />
          </>
        )}
        <Button
          variant="contained"
          onClick={handleConsultar}
          disabled={!empresaId || (!usarRango ? !periodo : !desde || !hasta)}
        >
          Consultar
        </Button>
      </Stack>

      {isError && (
        <Alert severity="error" sx={{ mb: 2 }}>
          {mensajeDeError(error, 'Error al consultar el Libro de Inventario Art. 177.')}
        </Alert>
      )}

      {data && (
        <Box
          sx={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))',
            gap: 2,
            mb: 3,
          }}
        >
          <KpiCard label="Productos en Libro Fiscal" value={String(data.items.length)} icon={<Inventory2Outlined />} tone="brand" />
          <KpiCard label={`Tasa Fiscal (${data.moneda_pais})`} value={formatoDecimal(data.tasa_fiscal_aplicada, 4, 4)} icon={<CurrencyExchangeOutlined />} tone="tint" />
          <KpiCard label={`Valor Total Fiscal (${data.moneda_pais})`} value={formatoDecimal(data.valor_total_fiscal)} icon={<SummarizeOutlined />} tone="warning" />
        </Box>
      )}

      <DataTable
        columns={columns}
        rows={data?.items ?? []}
        getRowKey={(i) => i.id_producto}
        loading={isLoading}
        emptyMessage="No hay movimientos de inventario en ámbito FISCAL para el período consultado."
      />
    </PageContainer>
  );
}
