import { Chip } from '@mui/material';
import { resolverMetaTasaVE } from '../../utils/tasasVE';

interface TasaTipoChipProps {
  codigo?: string | null;
  nombre?: string | null;
  size?: 'small' | 'medium';
}

export default function TasaTipoChip({ codigo, nombre, size = 'small' }: TasaTipoChipProps) {
  const meta = resolverMetaTasaVE(codigo, nombre);
  return (
    <Chip
      size={size}
      label={meta.label}
      color={meta.color}
      variant={meta.esFiscal ? 'filled' : 'outlined'}
    />
  );
}
