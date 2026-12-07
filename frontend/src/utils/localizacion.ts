export type PaisCodigo = 'VE' | 'CO' | 'MX' | 'ES' | 'US' | 'GENERIC';

export interface FiscalProfile {
  pais: PaisCodigo;
  etiquetaFiscal: string;
  placeholderFiscal: string;
  helperFiscal: string;
  errorFiscal: string;
  validarFiscal: (valor: string) => boolean;
}

const CO_PESOS_MOD11 = [3, 7, 13, 17, 19, 23, 29, 37, 41, 43, 47, 53, 59, 67, 71];
const ES_DNI_LETRAS = 'TRWAGMYFPDXBNJZSQVHLCKE';
const ES_CIF_LETRAS = 'JABCDEFGHI';

function validarNitCo(raw: string): boolean {
  const compacto = raw.trim().replace(/[.\s]/g, '');
  const m = /^(\d{6,14})-?(\d)$/.exec(compacto);
  if (!m) return false;
  const [, base, dvStr] = m;
  if (/^0+$/.test(base)) return false;
  const rev = base.split('').reverse();
  let suma = 0;
  for (let i = 0; i < rev.length; i += 1) {
    suma += Number(rev.at(i) ?? 0) * (CO_PESOS_MOD11.at(i) ?? 0);
  }
  const residuo = suma % 11;
  const dvEsperado = residuo === 0 || residuo === 1 ? residuo : 11 - residuo;
  return Number(dvStr) === dvEsperado;
}

function validarRfcMx(raw: string): boolean {
  const compacto = raw.trim().toUpperCase().replace(/[-\s]/g, '');
  return /^[A-ZÑ&]{3,4}\d{2}(0[1-9]|1[0-2])(0[1-9]|[12]\d|3[01])[A-Z0-9]{3}$/.test(compacto);
}

function validarNifCifEs(raw: string): boolean {
  const compacto = raw.trim().toUpperCase().replace(/[-\s]/g, '');
  const mDni = /^(\d{8})([A-Z])$/.exec(compacto);
  if (mDni) {
    return ES_DNI_LETRAS[Number(mDni[1]) % 23] === mDni[2];
  }
  const mNie = /^([XYZ])(\d{7})([A-Z])$/.exec(compacto);
  if (mNie) {
    const mapa: Record<string, string> = { X: '0', Y: '1', Z: '2' };
    return ES_DNI_LETRAS[Number(`${mapa[mNie[1]]}${mNie[2]}`) % 23] === mNie[3];
  }
  const mCif = /^([ABCDEFGHJNPQRSUVW])(\d{7})([0-9A-J])$/.exec(compacto);
  if (mCif) {
    const [, letra, digitos, ctrl] = mCif;
    const pares = Number(digitos[1]) + Number(digitos[3]) + Number(digitos[5]);
    let impares = 0;
    for (const idx of [0, 2, 4, 6]) {
      const doble = Number(digitos.charAt(idx)) * 2;
      impares += Math.floor(doble / 10) + (doble % 10);
    }
    const digCtrl = (10 - ((pares + impares) % 10)) % 10;
    const letraCtrl = ES_CIF_LETRAS.charAt(digCtrl);
    if ('ABEH'.includes(letra)) return ctrl === String(digCtrl);
    if ('NPQRSW'.includes(letra)) return ctrl === letraCtrl;
    return ctrl === String(digCtrl) || ctrl === letraCtrl;
  }
  return false;
}

function validarEinUs(raw: string): boolean {
  const limpio = raw.trim();
  const mEin = /^(\d{2})-?(\d{7})$/.exec(limpio);
  if (mEin) {
    return mEin[1] !== '00' && mEin[2] !== '0000000';
  }
  const mTin = /^(\d{3})-?(\d{2})-?(\d{4})$/.exec(limpio);
  if (mTin) {
    const [, g1, g2, g3] = mTin;
    return g1 !== '000' && g1 !== '666' && !g1.startsWith('9') && g2 !== '00' && g3 !== '0000';
  }
  return false;
}

const PROFILES: Record<PaisCodigo, FiscalProfile> = {
  VE: {
    pais: 'VE',
    etiquetaFiscal: 'RIF',
    placeholderFiscal: 'J-12345678',
    helperFiscal: 'Formato válido: V/J/E/G/B/P seguido de guion y números (ej. J-12345678).',
    errorFiscal: 'El RIF debe tener formato V/J/E/G/B/P seguido de guion y números (ej. J-12345678).',
    validarFiscal: (v) => {
      const limpio = v.trim();
      return /^[VEJGPB]-?\d{8}-\d$/i.test(limpio) || /^[VEJGPB]-?\d{8}$/i.test(limpio);
    },
  },
  CO: {
    pais: 'CO',
    etiquetaFiscal: 'NIT',
    placeholderFiscal: '899999068-1',
    helperFiscal: 'Formato NIT colombiano con dígito verificador módulo 11 (ej. 899999068-1).',
    errorFiscal: 'El NIT debe tener dígitos válidos y dígito verificador módulo 11 (ej. 899999068-1).',
    validarFiscal: validarNitCo,
  },
  MX: {
    pais: 'MX',
    etiquetaFiscal: 'RFC',
    placeholderFiscal: 'XAXX010101000',
    helperFiscal: 'RFC mexicano de 12 (moral) o 13 (física) caracteres (ej. XAXX010101000).',
    errorFiscal: 'El RFC debe tener 12 o 13 caracteres válidos (ej. XAXX010101000).',
    validarFiscal: validarRfcMx,
  },
  ES: {
    pais: 'ES',
    etiquetaFiscal: 'NIF/CIF',
    placeholderFiscal: 'A58818501',
    helperFiscal: 'NIF, NIE o CIF español válido (ej. A58818501).',
    errorFiscal: 'El NIF/CIF español no tiene un formato o dígito de control válido.',
    validarFiscal: validarNifCifEs,
  },
  US: {
    pais: 'US',
    etiquetaFiscal: 'EIN/Tax ID',
    placeholderFiscal: '12-3456789',
    helperFiscal: 'EIN o Tax ID estadounidense (ej. 12-3456789).',
    errorFiscal: 'El EIN/Tax ID debe tener formato XX-XXXXXXX o XXX-XX-XXXX.',
    validarFiscal: validarEinUs,
  },
  GENERIC: {
    pais: 'GENERIC',
    etiquetaFiscal: 'ID Fiscal',
    placeholderFiscal: 'TAX-123456',
    helperFiscal: 'Identificador fiscal alfanumérico entre 4 y 32 caracteres.',
    errorFiscal: 'El ID Fiscal debe tener entre 4 y 32 caracteres alfanuméricos o guiones.',
    validarFiscal: (v) => /^[A-Z0-9-]{4,32}$/i.test(v.trim()) && /[A-Z0-9]/i.test(v),
  },
};

export function normalizarPaisCodigo(raw: string | null | undefined): PaisCodigo {
  const limpio = String(raw ?? '').trim().toUpperCase();
  if (!limpio || limpio === 'VE' || limpio === 'VEN') return 'VE';
  if (limpio === 'CO' || limpio === 'COL') return 'CO';
  if (limpio === 'MX' || limpio === 'MEX') return 'MX';
  if (limpio === 'ES' || limpio === 'ESP') return 'ES';
  if (limpio === 'US' || limpio === 'USA') return 'US';
  return 'GENERIC';
}

export function isPaisVE(raw: string | null | undefined): boolean {
  return normalizarPaisCodigo(raw) === 'VE';
}

export function getFiscalProfile(raw: string | null | undefined): FiscalProfile {
  return PROFILES[normalizarPaisCodigo(raw)];
}
