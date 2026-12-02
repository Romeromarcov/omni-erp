import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { Button, FormControl, InputLabel, MenuItem, Select, Stack } from '@mui/material';
import AddIcon from '@mui/icons-material/Add';
import { notaDebitoFiscalService, type PaginatedResponse } from '../../../services/ventas';
import type { MotivoNotaDebitoFiscal, NotaDebitoFiscal } from '../../../types/ventas';
import { ventasKeys } from '../../../lib/queryKeys';
import Pagination from '../../../components/Pagination';
import { AmbitoChip, DataTable, PageContainer, PageHeader, StatusChip, type Column } from '../../../components/ui';
import { formatoDecimal } from '../../../lib/decimal';

const PAGE_SIZE = 20;

const MOTIVO_LABELS = new Map<MotivoNotaDebitoFiscal, string>([
  ['INTERES_MORA', 'Interés de Mora'],
  ['DIFERENCIA_CAMBIARIA', 'Diferencia Cambiaria'],
  ['AJUSTE_PRECIO', 'Ajuste de Precio'],
  ['CARGO_ADICIONAL', 'Cargo Adicional'],
  ['ERROR_FACTURACION', 'Error de Facturación'],
  ['OTRO', 'Otro'],
]);

export default function NotasDebitoFiscalListPage() {
  const navigate = useNavigate();
  const [page, setPage] = useState(1);
  const [estadoFiltro, setEstadoFiltro] = useState('');
  const [motivoFiltro, setMotivoFiltro] = useState('');

  const { data, isLoading } = useQuery<PaginatedResponse<NotaDebitoFiscal>>({
    queryKey: ventasKeys.notasDebitoFiscal.list(page, estadoFiltro || null, motivoFiltro || null),
    queryFn: () =>
      notaDebitoFiscalService.getFilteredPaginated(page, PAGE_SIZE, {
        estado: estadoFiltro || undefined,
        motivo: motivoFiltro || undefined,
      }),
  });

  const notas = data?.results ?? [];
  const count = data?.count ?? 0;

  const columns: Column<NotaDebitoFiscal>[] = [
    {
      key: 'numero',
      header: 'N° Nota Débito',
      render: (n) => n.numero_nota_debito || '(Borrador)',
    },
    { key: 'control', header: 'N° Control', render: (n) => n.numero_control || '—' },
    { key: 'factura', header: 'Factura Origen', render: (n) => n.factura_numero || n.id_factura_origen },
    { key: 'cliente', header: 'Cliente', render: (n) => n.cliente_nombre || n.id_cliente },
    { key: 'fecha', header: 'Fecha Emisión', render: (n) => n.fecha_emision },
    {
      key: 'motivo',
      header: 'Motivo',
      render: (n) => n.motivo_display || MOTIVO_LABELS.get(n.motivo) || n.motivo,
    },
    { key: 'ambito', header: 'Ámbito', render: (n) => <AmbitoChip value={n.ambito} /> },
    { key: 'estado', header: 'Estado', render: (n) => <StatusChip value={n.estado} /> },
    {
      key: 'total',
      header: 'Monto Total',
      align: 'right',
      render: (n) => formatoDecimal(n.monto_total ?? 0),
    },
    {
      key: 'acciones',
      header: 'Acciones',
      align: 'right',
      render: (n) => (
        <Stack direction="row" spacing={1} justifyContent="flex-end" onClick={(e) => e.stopPropagation()}>
          <Button
            size="small"
            variant="outlined"
            onClick={() => navigate(`/ventas/notas-debito-fiscal/${n.id_nota_debito_fiscal}`)}
          >
            Ver
          </Button>
          {n.estado === 'BORRADOR' && (
            <Button
              size="small"
              variant="outlined"
              onClick={() => navigate(`/ventas/notas-debito-fiscal/${n.id_nota_debito_fiscal}/edit`)}
            >
              Editar
            </Button>
          )}
        </Stack>
      ),
    },
  ];

  return (
    <PageContainer>
      <PageHeader
        title="Notas de Débito Fiscal"
        subtitle="Gestión de notas de débito fiscales SENIAT sobre facturas emitidas."
        actions={
          <Button
            variant="contained"
            startIcon={<AddIcon />}
            onClick={() => navigate('/ventas/notas-debito-fiscal/new')}
          >
            Nueva Nota de Débito Fiscal
          </Button>
        }
      />

      <Stack direction="row" spacing={1.5} alignItems="center" flexWrap="wrap" useFlexGap sx={{ mb: 2 }}>
        <FormControl size="small" sx={{ minWidth: 160 }}>
          <InputLabel id="nd-estado-label">Estado</InputLabel>
          <Select
            labelId="nd-estado-label"
            label="Estado"
            value={estadoFiltro}
            onChange={(e) => {
              setEstadoFiltro(e.target.value);
              setPage(1);
            }}
          >
            <MenuItem value="">Todos</MenuItem>
            <MenuItem value="BORRADOR">Borrador</MenuItem>
            <MenuItem value="EMITIDA">Emitida</MenuItem>
            <MenuItem value="APLICADA">Aplicada</MenuItem>
            <MenuItem value="ANULADA">Anulada</MenuItem>
          </Select>
        </FormControl>
        <FormControl size="small" sx={{ minWidth: 200 }}>
          <InputLabel id="nd-motivo-label">Motivo</InputLabel>
          <Select
            labelId="nd-motivo-label"
            label="Motivo"
            value={motivoFiltro}
            onChange={(e) => {
              setMotivoFiltro(e.target.value);
              setPage(1);
            }}
          >
            <MenuItem value="">Todos los motivos</MenuItem>
            {Array.from(MOTIVO_LABELS.entries()).map(([val, lbl]) => (
              <MenuItem key={val} value={val}>
                {lbl}
              </MenuItem>
            ))}
          </Select>
        </FormControl>
      </Stack>

      <DataTable
        columns={columns}
        rows={notas}
        getRowKey={(n) => n.id_nota_debito_fiscal}
        loading={isLoading}
        emptyMessage="No hay notas de débito fiscales registradas."
        onRowClick={(n) => navigate(`/ventas/notas-debito-fiscal/${n.id_nota_debito_fiscal}`)}
      />

      <Pagination
        page={page}
        count={count}
        pageSize={PAGE_SIZE}
        onChange={(p) => {
          setPage(p);
          window.scrollTo(0, 0);
        }}
      />
    </PageContainer>
  );
}
