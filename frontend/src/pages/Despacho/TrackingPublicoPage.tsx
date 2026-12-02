/**
 * Página pública (AllowAny, sin autenticación) de tracking en tiempo real vía token UUID.
 * Montada en `/tracking/:token` dentro de `router.tsx`.
 */
import { useParams } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import {
  Alert,
  Box,
  Button,
  Card,
  CardContent,
  Container,
  Divider,
  Link,
  Stack,
  Typography,
} from '@mui/material';
import LocalShippingOutlined from '@mui/icons-material/LocalShippingOutlined';
import MapOutlined from '@mui/icons-material/MapOutlined';
import RefreshOutlined from '@mui/icons-material/RefreshOutlined';
import { tmsService } from '../../services/tmsService';
import { safeExternalUrl } from '../../services/portalesService';
import { tmsKeys } from '../../lib/queryKeys';
import { StatusChip } from '../../components/ui';

export default function TrackingPublicoPage() {
  const { token = '' } = useParams<{ token: string }>();

  const { data, isLoading, isError, error, refetch, isFetching } = useQuery({
    queryKey: tmsKeys.trackingPublico(token),
    queryFn: () => tmsService.getTrackingPublico(token),
    enabled: Boolean(token),
    retry: false,
  });

  const mapsUrl =
    data?.vehiculo_lat && data?.vehiculo_lng
      ? safeExternalUrl(
          `https://www.google.com/maps?q=${encodeURIComponent(data.vehiculo_lat)},${encodeURIComponent(data.vehiculo_lng)}`,
        )
      : undefined;
  const trackingExternoUrl = safeExternalUrl(data?.tracking_url_externo);

  return (
    <Container maxWidth="sm" sx={{ py: 5 }}>
      <Card variant="outlined">
        <CardContent>
          <Stack spacing={2.5}>
            <Stack direction="row" justifyContent="space-between" alignItems="center">
              <Stack direction="row" spacing={1} alignItems="center">
                <LocalShippingOutlined color="primary" />
                <Typography variant="h5" fontWeight={700}>
                  Seguimiento de Entrega
                </Typography>
              </Stack>
              <Button
                size="small"
                variant="outlined"
                startIcon={<RefreshOutlined />}
                onClick={() => void refetch()}
                disabled={isFetching || !token}
              >
                Actualizar estado
              </Button>
            </Stack>

            <Divider />

            {!token && (
              <Alert severity="warning">Enlace de seguimiento incompleto o sin token válido.</Alert>
            )}

            {isLoading && (
              <Typography color="text.secondary">Consultando ubicación y estado del envío…</Typography>
            )}

            {isError && (
              <Alert severity="error">
                {error instanceof Error
                  ? error.message
                  : 'No se encontró un seguimiento activo para este enlace.'}
              </Alert>
            )}

            {data && (
              <Stack spacing={2}>
                <Stack direction="row" justifyContent="space-between" alignItems="center">
                  <Box>
                    <Typography variant="caption" color="text.secondary">
                      Despacho
                    </Typography>
                    <Typography variant="h6">{data.numero_despacho}</Typography>
                  </Box>
                  <StatusChip value={data.estado} label={data.estado_display || data.estado} />
                </Stack>

                <Stack direction="row" spacing={3} flexWrap="wrap" useFlexGap>
                  <Box>
                    <Typography variant="caption" color="text.secondary">
                      Ruta
                    </Typography>
                    <Typography variant="body1" fontWeight={600}>
                      {data.ruta_codigo} (Parada #{data.secuencia})
                    </Typography>
                  </Box>
                  <Box>
                    <Typography variant="caption" color="text.secondary">
                      Modalidad
                    </Typography>
                    <Typography variant="body1">{data.proveedor_delivery_externo}</Typography>
                  </Box>
                </Stack>

                {data.eta_estimada && (
                  <Typography variant="body2" color="text.secondary">
                    ETA estimada: {data.eta_estimada}
                  </Typography>
                )}

                {data.fecha_llegada_real && (
                  <Alert severity="success">Entregado el {data.fecha_llegada_real}</Alert>
                )}

                <Stack direction="row" spacing={1} flexWrap="wrap" useFlexGap>
                  {mapsUrl && (
                    <Button
                      component={Link}
                      href={mapsUrl}
                      target="_blank"
                      rel="noopener noreferrer"
                      variant="contained"
                      startIcon={<MapOutlined />}
                    >
                      Ver ubicación GPS en mapa
                    </Button>
                  )}
                  {trackingExternoUrl && (
                    <Button
                      component={Link}
                      href={trackingExternoUrl}
                      target="_blank"
                      rel="noopener noreferrer"
                      variant="outlined"
                    >
                      Tracking proveedor externo
                    </Button>
                  )}
                </Stack>
              </Stack>
            )}
          </Stack>
        </CardContent>
      </Card>
    </Container>
  );
}
