import type { ReactNode } from 'react';
import { Link as RouterLink, Outlet } from 'react-router-dom';
import { Alert, Box, Button, Card, CardContent, Stack, Typography } from '@mui/material';
import LockOutlined from '@mui/icons-material/LockOutlined';
import SettingsOutlined from '@mui/icons-material/SettingsOutlined';
import RocketLaunchOutlined from '@mui/icons-material/RocketLaunchOutlined';
import { useEmpresaActiva } from '../hooks/useEmpresaActiva';

interface ModuleGuardProps {
  /** Identificador canónico del micro-módulo (p. ej. `ventas`, `inventario`, `cxc-lubrikca`). */
  modulo: string;
  /** Nombre legible opcional para mostrar en la vista de bloqueo. */
  nombreModulo?: string;
  /** Contenido protegido (si se omite, renderiza `<Outlet />` para uso como ruta padre). */
  children?: ReactNode;
}

/**
 * Guardia de ruta de micro-app (Plan 11 — Ola 3).
 *
 * Impide montar páginas hijas (evitando peticiones innecesarias al backend) cuando la
 * empresa activa no tiene habilitado el módulo indicado en `modulos_activos`.
 */
export default function ModuleGuard({ modulo, nombreModulo, children }: ModuleGuardProps) {
  const { isModuloActivo, empresaNombre } = useEmpresaActiva();

  if (isModuloActivo(modulo)) {
    return <>{children ?? <Outlet />}</>;
  }

  const tituloModulo = nombreModulo || modulo;

  return (
    <Box
      data-testid={`module-guard-blocked-${modulo}`}
      sx={{
        display: 'flex',
        justifyContent: 'center',
        alignItems: 'center',
        minHeight: '60vh',
        p: 3,
      }}
    >
      <Card variant="outlined" sx={{ maxWidth: 520, width: '100%' }}>
        <CardContent sx={{ p: 3.5 }}>
          <Stack spacing={2.2}>
            <Stack direction="row" spacing={1.5} alignItems="center">
              <LockOutlined color="warning" fontSize="large" />
              <Box>
                <Typography variant="h6" fontWeight={700}>
                  Módulo no activado
                </Typography>
                <Typography variant="body2" color="text.secondary">
                  {tituloModulo} · {empresaNombre}
                </Typography>
              </Box>
            </Stack>

            <Alert severity="info">
              La micro-app <strong>{tituloModulo}</strong> no se encuentra habilitada en la
              configuración actual de esta empresa. Actívala desde el asistente de onboarding o
              configuración para empezar a usarla.
            </Alert>

            <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1.5}>
              <Button
                component={RouterLink}
                to="/onboarding"
                variant="contained"
                startIcon={<RocketLaunchOutlined />}
              >
                Activar módulos
              </Button>
              <Button
                component={RouterLink}
                to="/configuracion"
                variant="outlined"
                startIcon={<SettingsOutlined />}
              >
                Ir a configuración
              </Button>
            </Stack>
          </Stack>
        </CardContent>
      </Card>
    </Box>
  );
}
