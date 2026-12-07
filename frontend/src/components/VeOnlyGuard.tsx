import React from 'react';
import { Alert, AlertTitle, Button, Stack } from '@mui/material';
import { useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { PageContainer } from './ui';
import { useEmpresaActiva } from '../hooks/useEmpresaActiva';

interface VeOnlyGuardProps {
  children?: React.ReactNode;
}

export const VeOnlyGuard: React.FC<VeOnlyGuardProps> = ({ children }) => {
  const { esVenezuela, paisCodigo } = useEmpresaActiva();
  const { t } = useTranslation();
  const navigate = useNavigate();

  if (esVenezuela) {
    return <>{children}</>;
  }

  return (
    <PageContainer maxWidth={720}>
      <Alert severity="info" data-testid="ve-only-guard-alert">
        <AlertTitle>
          {t('fiscal.soloVenezuelaTitle', 'Módulo exclusivo para localización Venezuela (VE)')}
        </AlertTitle>
        <Stack spacing={1.5} sx={{ mt: 0.5 }}>
          <span>
            {t(
              'fiscal.soloVenezuelaDesc',
              'Esta vista tributaria SENIAT / Art. 72 / Art. 177 / IGTF VE aplica únicamente a empresas con localización Venezuela (VE).',
            )}{' '}
            ({paisCodigo})
          </span>
          <div>
            <Button size="small" variant="outlined" onClick={() => navigate('/configuracion/fiscal')}>
              {t('fiscal.volverConfig', 'Ir a Configuración Fiscal')}
            </Button>
          </div>
        </Stack>
      </Alert>
    </PageContainer>
  );
};

export default VeOnlyGuard;
