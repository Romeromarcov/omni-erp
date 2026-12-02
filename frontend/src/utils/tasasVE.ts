export type TasaChipColor = 'default' | 'primary' | 'secondary' | 'success' | 'warning' | 'error' | 'info';

export interface MetaTasaVE {
  label: string;
  color: TasaChipColor;
  esFiscal: boolean;
}

const TASAS_VE_META = new Map<string, MetaTasaVE>([
  ['OFICIAL_BCV', { label: 'Tasa Oficial BCV (Fiscal)', color: 'success', esFiscal: true }],
  ['BCV', { label: 'Tasa Oficial BCV (Fiscal)', color: 'success', esFiscal: true }],
  ['PROMEDIO_MERCADO', { label: 'Tasa Mercado / Paralela (Ref.)', color: 'warning', esFiscal: false }],
  ['PARALELA', { label: 'Tasa Mercado / Paralela (Ref.)', color: 'warning', esFiscal: false }],
  ['PARALELO', { label: 'Tasa Mercado / Paralela (Ref.)', color: 'warning', esFiscal: false }],
  ['USDT', { label: 'Tasa USDT / Cripto (Ref.)', color: 'info', esFiscal: false }],
  ['BINANCE', { label: 'Tasa USDT / Cripto (Ref.)', color: 'info', esFiscal: false }],
  ['CRIPTO', { label: 'Tasa USDT / Cripto (Ref.)', color: 'info', esFiscal: false }],
  ['ESPECIAL_USUARIO', { label: 'Tasa Especial / Personalizada', color: 'secondary', esFiscal: false }],
  ['PERSONALIZADA', { label: 'Tasa Especial / Personalizada', color: 'secondary', esFiscal: false }],
  ['FIJA', { label: 'Tasa Fija', color: 'default', esFiscal: false }],
]);

export const OPCIONES_TIPO_TASA_VE = [
  { value: 'OFICIAL_BCV', label: 'Tasa Oficial BCV (Fiscal)' },
  { value: 'PROMEDIO_MERCADO', label: 'Tasa Mercado / Paralela (Ref.)' },
  { value: 'ESPECIAL_USUARIO', label: 'Tasa Especial Usuario' },
  { value: 'PERSONALIZADA', label: 'Tasa Personalizada (USDT / Brecha / Contrato)' },
  { value: 'FIJA', label: 'Tasa Fija' },
] as const;

export function resolverMetaTasaVE(
  codigo?: string | null,
  nombrePersonalizado?: string | null,
): MetaTasaVE {
  const key = (codigo ?? '').toString().trim().toUpperCase();
  const encontrada = TASAS_VE_META.get(key);
  if (encontrada) {
    return nombrePersonalizado && key !== 'OFICIAL_BCV' && key !== 'BCV'
      ? { ...encontrada, label: `${nombrePersonalizado} (${key})` }
      : encontrada;
  }
  if (nombrePersonalizado && key) {
    return { label: `${nombrePersonalizado} (${key})`, color: 'secondary', esFiscal: false };
  }
  return {
    label: nombrePersonalizado || key || 'Tasa sin clasificar',
    color: 'default',
    esFiscal: false,
  };
}
