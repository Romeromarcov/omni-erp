import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { get, put } from '../../../services/api';
import { toList } from '../../../utils/api';
import PageLayout from '../../../components/PageLayout';
import { useSnackbar } from '../../../contexts/feedbackTypes';
import { finanzasKeys } from '../../../lib/queryKeys';
import { Alert, Box, Button, CircularProgress, Divider, MenuItem, Paper, Stack, TextField, Typography } from '@mui/material';
import { PageHeader } from '../../../components/ui';
import { descargarArchivoAutenticado } from '../../../utils/descarga';
import { getFiscalProfile } from '../../../utils/localizacion';

interface Empresa {
  id_empresa: string;
  nombre_legal: string;
  nombre_comercial: string;
  identificador_fiscal: string;
  pais_codigo_iso?: string | null;
  email_contacto: string;
  activo: boolean;
  fecha_registro: string;
  id_moneda_base: string;
  direccion_fiscal?: string;
  telefono?: string;
  web_url?: string;
  logo_url?: string;
  color_primario_pdf?: string;
  slogan_pdf?: string;
  pie_pagina_pdf?: string;
}

interface Moneda {
  id_moneda: string;
  nombre: string;
  codigo_iso: string;
}

type MonedaApiResponse = Moneda[] | { results: Moneda[] };

const CompanyDetailPage: React.FC = () => {
  const { id_empresa } = useParams<{ id_empresa: string }>();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const snackbar = useSnackbar();
  const cleanId = id_empresa?.replace(':', '') || '';

  const [localEmpresa, setLocalEmpresa] = useState<Empresa | null>(null);
  const [previewLoading, setPreviewLoading] = useState(false);

  const { data: empresaData, isLoading: loadingEmpresa } = useQuery<Empresa>({
    queryKey: ['/core/empresas/', cleanId],
    queryFn: () => get<Empresa>(`/core/empresas/${cleanId}/`),
    enabled: !!cleanId,
  });

  useEffect(() => {
    if (empresaData) {
      setLocalEmpresa({
        ...empresaData,
        activo: Boolean(empresaData.activo),
        id_moneda_base: empresaData.id_moneda_base ?? '',
        direccion_fiscal: empresaData.direccion_fiscal ?? '',
        telefono: empresaData.telefono ?? '',
        web_url: empresaData.web_url ?? '',
        logo_url: empresaData.logo_url ?? '',
        color_primario_pdf: empresaData.color_primario_pdf || '#1B365D',
        slogan_pdf: empresaData.slogan_pdf ?? '',
        pie_pagina_pdf: empresaData.pie_pagina_pdf ?? '',
      });
    }
  }, [empresaData]);

  const { data: monedas = [] } = useQuery<MonedaApiResponse, Error, Moneda[]>({
    queryKey: finanzasKeys.monedas.activas(),
    queryFn: () => get<MonedaApiResponse>('/finanzas/monedas/activas/'),
    select: toList,
  });

  const updateMutation = useMutation({
    mutationFn: (data: Empresa) => put<Empresa>(`/core/empresas/${cleanId}/`, { ...data, activo: !!data.activo }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['/core/empresas/', cleanId] });
      queryClient.invalidateQueries({ queryKey: ['/core/empresas/'] });
      snackbar.success('Empresa actualizada');
    },
    onError: () => snackbar.error('Error al actualizar'),
  });

  const handleChange = (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) => {
    if (!localEmpresa) return;
    const { name, value } = e.target;
    if (name === 'activo') {
      setLocalEmpresa({ ...localEmpresa, activo: value === 'true' });
    } else if (name === 'id_moneda_base') {
      setLocalEmpresa({ ...localEmpresa, id_moneda_base: value.toString() });
    } else {
      setLocalEmpresa({ ...localEmpresa, [name]: value });
    }
  };

  const handleSave = () => {
    if (!localEmpresa) return;
    updateMutation.mutate(localEmpresa);
  };

  const handlePreviewPdf = async () => {
    if (!cleanId) return;
    setPreviewLoading(true);
    try {
      await descargarArchivoAutenticado(
        `/core/empresas/${cleanId}/preview-membrete-pdf/`,
        `membrete-${cleanId}.pdf`,
      );
      snackbar.success('Vista previa PDF descargada');
    } catch {
      snackbar.error('No se pudo generar la vista previa PDF');
    } finally {
      setPreviewLoading(false);
    }
  };

  if (loadingEmpresa) {
    return (
      <PageLayout maxWidth={680}>
        <Box display="flex" justifyContent="center" py={4}><CircularProgress /></Box>
      </PageLayout>
    );
  }

  if (!localEmpresa) {
    return (
      <PageLayout maxWidth={680}>
        <Alert severity="warning">Empresa no encontrada.</Alert>
      </PageLayout>
    );
  }

  const colorActivo = /^#[0-9A-Fa-f]{6}$/.test(localEmpresa.color_primario_pdf || '')
    ? (localEmpresa.color_primario_pdf as string).toUpperCase()
    : '#1B365D';
  const nombreVisible = localEmpresa.nombre_comercial || localEmpresa.nombre_legal || 'Empresa';
  const partesNombre = nombreVisible.trim().split(/\s+/).filter(Boolean);
  const iniciales = partesNombre.length >= 2
    ? `${partesNombre[0][0]}${partesNombre[1][0]}`.toUpperCase()
    : nombreVisible.slice(0, 2).toUpperCase() || 'OM';

  return (
    <PageLayout maxWidth={680}>
      <PageHeader title="Detalle de empresa" subtitle={localEmpresa.nombre_legal || undefined} />
      {(!monedas || monedas.length === 0) && (
        <Alert severity="warning" sx={{ mb: 2 }}>No se encontraron monedas disponibles.</Alert>
      )}
      <Box component="form" onSubmit={(e) => { e.preventDefault(); handleSave(); }}>
        <Stack spacing={2}>
          <TextField name="nombre_legal" label="Nombre legal" value={localEmpresa.nombre_legal} onChange={handleChange} fullWidth />
          <TextField name="nombre_comercial" label="Nombre comercial" value={localEmpresa.nombre_comercial} onChange={handleChange} fullWidth />
          <TextField name="identificador_fiscal" label={`${getFiscalProfile(localEmpresa.pais_codigo_iso).etiquetaFiscal} / Identificador fiscal`} value={localEmpresa.identificador_fiscal} onChange={handleChange} fullWidth />
          <TextField name="email_contacto" type="email" label="Email contacto" value={localEmpresa.email_contacto} onChange={handleChange} fullWidth />
          <TextField select name="activo" label="Activo" value={localEmpresa.activo ? 'true' : 'false'} onChange={handleChange} fullWidth>
            <MenuItem value="true">Sí</MenuItem>
            <MenuItem value="false">No</MenuItem>
          </TextField>
          <TextField select name="id_moneda_base" label="Moneda base" value={localEmpresa.id_moneda_base?.toString() ?? ''} onChange={handleChange} fullWidth>
            <MenuItem value="">Seleccione moneda</MenuItem>
            {(Array.isArray(monedas) ? monedas : []).map(moneda => (
              <MenuItem key={moneda.id_moneda} value={moneda.id_moneda}>{moneda.nombre} ({moneda.codigo_iso})</MenuItem>
            ))}
          </TextField>

          <Paper variant="outlined" sx={{ p: 2 }}>
            <Stack spacing={2}>
              <Typography variant="h6">Identidad Visual y Membrete PDF</Typography>
              <TextField name="direccion_fiscal" label="Dirección fiscal" value={localEmpresa.direccion_fiscal ?? ''} onChange={handleChange} fullWidth multiline minRows={2} />
              <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
                <TextField name="telefono" label="Teléfono" value={localEmpresa.telefono ?? ''} onChange={handleChange} fullWidth />
                <TextField name="web_url" label="Sitio web" value={localEmpresa.web_url ?? ''} onChange={handleChange} fullWidth />
              </Stack>
              <TextField name="logo_url" label="URL del logotipo" value={localEmpresa.logo_url ?? ''} onChange={handleChange} fullWidth />
              <Stack direction="row" spacing={1.5} alignItems="center">
                <input
                  type="color"
                  aria-label="Selector color primario PDF"
                  value={colorActivo}
                  onChange={(e) => setLocalEmpresa({ ...localEmpresa, color_primario_pdf: e.target.value.toUpperCase() })}
                  style={{ width: 44, height: 40, border: 'none', background: 'transparent', cursor: 'pointer' }}
                />
                <TextField
                  name="color_primario_pdf"
                  label="Color primario PDF (#RRGGBB)"
                  value={localEmpresa.color_primario_pdf ?? '#1B365D'}
                  onChange={handleChange}
                  fullWidth
                />
              </Stack>
              <TextField name="slogan_pdf" label="Eslogan para reportes PDF" value={localEmpresa.slogan_pdf ?? ''} onChange={handleChange} fullWidth />
              <TextField name="pie_pagina_pdf" label="Pie de página institucional PDF" value={localEmpresa.pie_pagina_pdf ?? ''} onChange={handleChange} fullWidth />

              <Divider />
              <Box
                data-testid="membrete-live-preview"
                sx={{
                  border: 1,
                  borderColor: 'divider',
                  borderTop: `4px solid ${colorActivo}`,
                  borderRadius: 1,
                  p: 1.5,
                  bgcolor: 'background.default',
                }}
              >
                <Stack direction="row" spacing={1.5} alignItems="center">
                  <Box
                    sx={{
                      width: 44,
                      height: 44,
                      borderRadius: 1,
                      bgcolor: colorActivo,
                      color: '#fff',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      fontWeight: 700,
                      flexShrink: 0,
                    }}
                  >
                    {iniciales}
                  </Box>
                  <Box sx={{ minWidth: 0 }}>
                    <Typography variant="subtitle2" sx={{ color: colorActivo, fontWeight: 700 }}>
                      {nombreVisible}
                    </Typography>
                    {localEmpresa.slogan_pdf && (
                      <Typography variant="caption" color="text.secondary" display="block">
                        {localEmpresa.slogan_pdf}
                      </Typography>
                    )}
                    <Typography variant="caption" color="text.secondary" display="block">
                      {getFiscalProfile(localEmpresa.pais_codigo_iso).etiquetaFiscal}: {localEmpresa.identificador_fiscal || 'N/A'}
                      {localEmpresa.direccion_fiscal ? ` — ${localEmpresa.direccion_fiscal}` : ''}
                    </Typography>
                    {(localEmpresa.telefono || localEmpresa.email_contacto || localEmpresa.web_url) && (
                      <Typography variant="caption" color="text.secondary" display="block">
                        {[localEmpresa.telefono, localEmpresa.email_contacto, localEmpresa.web_url]
                          .filter(Boolean)
                          .join(' | ')}
                      </Typography>
                    )}
                  </Box>
                </Stack>
                {localEmpresa.pie_pagina_pdf && (
                  <Typography variant="caption" color="text.secondary" display="block" sx={{ mt: 1, textAlign: 'center', borderTop: '1px solid', borderColor: 'divider', pt: 0.5 }}>
                    {localEmpresa.pie_pagina_pdf}
                  </Typography>
                )}
              </Box>
            </Stack>
          </Paper>

          <Stack direction="row" spacing={1} justifyContent="flex-end" flexWrap="wrap">
            <Button variant="outlined" onClick={() => navigate('/empresas')}>Volver a la lista</Button>
            <Button variant="outlined" onClick={handlePreviewPdf} disabled={previewLoading}>
              {previewLoading ? 'Generando PDF…' : 'Vista previa PDF'}
            </Button>
            <Button type="submit" variant="contained" disabled={updateMutation.isPending}>
              {updateMutation.isPending ? 'Guardando…' : 'Guardar cambios'}
            </Button>
          </Stack>
        </Stack>
      </Box>
    </PageLayout>
  );
};

export default CompanyDetailPage;
