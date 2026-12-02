import { Chip } from '@mui/material';

export type AmbitoValor = 'FISCAL' | 'GERENCIAL' | string | null | undefined;

interface AmbitoChipProps {
  value: AmbitoValor;
  size?: 'small' | 'medium';
}

export default function AmbitoChip({ value, size = 'small' }: AmbitoChipProps) {
  const norm = (value ?? 'FISCAL').toString().toUpperCase().trim();
  const esGerencial = norm === 'GERENCIAL';
  return (
    <Chip
      size={size}
      label={esGerencial ? 'Gerencial' : 'Fiscal'}
      color={esGerencial ? 'warning' : 'primary'}
      variant={esGerencial ? 'filled' : 'outlined'}
    />
  );
}
