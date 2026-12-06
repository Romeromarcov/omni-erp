import type { EmpresaRef, Usuario } from '../services/users';

export const OFFLINE_SESSION_META_KEY = 'offlineSessionMeta';
export const OFFLINE_SESSION_TTL_MS = 24 * 60 * 60 * 1000;

export interface OfflineSessionMeta {
  version: 1;
  user: {
    id: string;
    username: string;
    first_name: string;
    last_name: string;
    es_superusuario_omni: boolean;
  };
  activeEmpresaId: string;
  empresas: EmpresaRef[];
  sucursales: Array<{ id_sucursal: string; nombre: string }>;
  modulos_activos: string[];
  savedAt: number;
  expiresAt: number;
}

function getSafeLocalStorage(): Storage | null {
  try {
    return typeof window !== 'undefined' && window.localStorage ? window.localStorage : null;
  } catch {
    return null;
  }
}

export function clearOfflineSessionMeta(): void {
  const ls = getSafeLocalStorage();
  if (!ls) return;
  try {
    ls.removeItem(OFFLINE_SESSION_META_KEY);
  } catch {
    /* noop */
  }
}

export function updateOfflineActiveEmpresa(empresaId: string): void {
  if (!empresaId) return;
  const meta = readOfflineSessionMeta();
  if (!meta) return;
  const empresaActiva = meta.empresas.find((e) => e.id_empresa === empresaId);
  const next: OfflineSessionMeta = {
    ...meta,
    activeEmpresaId: empresaId,
    modulos_activos: Array.isArray(empresaActiva?.modulos_activos)
      ? [...empresaActiva.modulos_activos]
      : meta.modulos_activos,
  };
  const ls = getSafeLocalStorage();
  if (!ls) return;
  try {
    ls.setItem(OFFLINE_SESSION_META_KEY, JSON.stringify(next));
  } catch {
    /* noop */
  }
}

/**
 * Persiste únicamente metadatos no sensibles de sesión para permitir arranque en frío
 * (F5) sin red durante un máximo de 24 horas. Nunca guarda tokens ni contraseñas.
 */
export function saveOfflineSessionMeta(
  usuario: Usuario,
  activeEmpresaIdOverride?: string,
  nowMs = Date.now(),
): OfflineSessionMeta | null {
  const ls = getSafeLocalStorage();
  if (!ls || !usuario?.id) return null;

  const empresas: EmpresaRef[] = (usuario.empresas ?? []).map((emp) => ({
    id_empresa: emp.id_empresa,
    nombre: emp.nombre || emp.nombre_comercial || emp.nombre_legal || '',
    ...(emp.nombre_legal ? { nombre_legal: emp.nombre_legal } : {}),
    ...(emp.nombre_comercial ? { nombre_comercial: emp.nombre_comercial } : {}),
    ...(Array.isArray(emp.modulos_activos) ? { modulos_activos: [...emp.modulos_activos] } : {}),
    ...(typeof emp.onboarding_completado === 'boolean' ? { onboarding_completado: emp.onboarding_completado } : {}),
  }));

  const storedEmpresa = activeEmpresaIdOverride || ls.getItem('id_empresa') || '';
  const empresaActiva =
    empresas.find((e) => e.id_empresa === storedEmpresa) ?? empresas[0];
  const activeEmpresaId = empresaActiva?.id_empresa ?? '';
  const modulosActivos = Array.isArray(empresaActiva?.modulos_activos)
    ? [...empresaActiva.modulos_activos]
    : [];

  const meta: OfflineSessionMeta = {
    version: 1,
    user: {
      id: String(usuario.id),
      username: usuario.username || '',
      first_name: usuario.first_name || '',
      last_name: usuario.last_name || '',
      es_superusuario_omni: Boolean(usuario.es_superusuario_omni),
    },
    activeEmpresaId,
    empresas,
    sucursales: (usuario.sucursales ?? []).map((s) => ({
      id_sucursal: s.id_sucursal,
      nombre: s.nombre || '',
    })),
    modulos_activos: modulosActivos,
    savedAt: nowMs,
    expiresAt: nowMs + OFFLINE_SESSION_TTL_MS,
  };

  try {
    ls.setItem(OFFLINE_SESSION_META_KEY, JSON.stringify(meta));
    return meta;
  } catch {
    return null;
  }
}

/**
 * Lee y valida `offlineSessionMeta` respetando estrictamente el TTL de 24h.
 * Si expiró o es inválido, lo borra de inmediato y retorna null.
 */
export function readOfflineSessionMeta(nowMs = Date.now()): OfflineSessionMeta | null {
  const ls = getSafeLocalStorage();
  if (!ls) return null;
  try {
    const raw = ls.getItem(OFFLINE_SESSION_META_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as Partial<OfflineSessionMeta>;
    if (
      !parsed ||
      parsed.version !== 1 ||
      !parsed.user?.id ||
      typeof parsed.savedAt !== 'number' ||
      typeof parsed.expiresAt !== 'number' ||
      !Array.isArray(parsed.empresas)
    ) {
      clearOfflineSessionMeta();
      return null;
    }
    if (nowMs >= parsed.expiresAt || parsed.expiresAt - parsed.savedAt > OFFLINE_SESSION_TTL_MS + 1000) {
      clearOfflineSessionMeta();
      return null;
    }
    return parsed as OfflineSessionMeta;
  } catch {
    clearOfflineSessionMeta();
    return null;
  }
}

export function offlineMetaToUsuario(meta: OfflineSessionMeta): Usuario {
  return {
    id: meta.user.id,
    username: meta.user.username,
    email: '',
    first_name: meta.user.first_name,
    last_name: meta.user.last_name,
    is_active: true,
    es_superusuario_omni: meta.user.es_superusuario_omni,
    empresas: meta.empresas,
    sucursales: meta.sucursales ?? [],
  };
}
