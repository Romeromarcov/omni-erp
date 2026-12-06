// Perfil de producto del build (ADR-008 / Plan D — Fase D4).
//
// El mismo código fuente se empaqueta en dos sabores según VITE_APP_PROFILE:
//   - 'full'      (default): el ERP completo.
//   - 'cobranza'  : standalone de Cobranza — solo {cxc, core, finanzas, auth,
//                   i18n, integraciones, configuracion}. Sin ventas, inventario,
//                   fiscal ni escáner.
//
// Se construye con:  npm run build:cobranza   (vite --mode cobranza → .env.cobranza)

export type AppProfile = 'full' | 'cobranza';

export function getAppProfile(): AppProfile {
  const raw = (import.meta.env.VITE_APP_PROFILE ?? '').toString().toLowerCase();
  return raw === 'cobranza' ? 'cobranza' : 'full';
}

// Módulos (ids de NavSection y de grupos de rutas) habilitados en el perfil
// 'cobranza'. Imprescindibles del standalone: core (empresas/usuarios), finanzas,
// cobranza (cxc), integraciones y configuración. El panel SaaS se mantiene para
// el proveedor (se sigue protegiendo por rol). Todo lo demás queda fuera.
const COBRANZA_MODULES: ReadonlySet<string> = new Set([
  'inicio',
  'dashboard',
  'cobranza',
  'cxc-lubrikca',
  'finanzas',
  'empresas',
  'usuarios',
  'configuracion',
  'integraciones',
  'admin-saas',
]);

/** True si el módulo está habilitado en el perfil de build actual. */
export function isModuleEnabled(moduleId: string): boolean {
  return getAppProfile() === 'full' || COBRANZA_MODULES.has(moduleId);
}

export function isCobranzaStandalone(): boolean {
  return getAppProfile() === 'cobranza';
}

// ── Visibilidad del módulo CxC Lubrikca ─────────────────────────────────────
// CxC Lubrikca es un subproyecto específico de un cliente (Lubrikca). En el build
// 'full' NO debe verse para todas las empresas: solo para las empresas habilitadas
// (allowlist por id, configurable sin recompilar lógica) y para el admin del sistema
// (es_superusuario_omni). En el build standalone 'cobranza' (la app dedicada de
// Lubrikca) siempre está visible.
//
// Config: VITE_CXC_LUBRIKCA_EMPRESAS = CSV de UUIDs de empresa habilitados.

/** Conjunto de ids de empresa habilitados para CxC Lubrikca (env, CSV). */
export function getCxcLubrikcaEmpresas(): ReadonlySet<string> {
  const raw = String(import.meta.env.VITE_CXC_LUBRIKCA_EMPRESAS ?? '');
  return new Set(
    raw
      .split(',')
      .map((s: string) => s.trim())
      .filter(Boolean),
  );
}

/**
 * ¿Debe verse el módulo CxC Lubrikca para esta empresa/usuario?
 * - Standalone 'cobranza' (app de Lubrikca): siempre.
 * - Admin del sistema (es_superusuario_omni): siempre.
 * - Resto: solo si la empresa activa está en la allowlist.
 */
export function isCxcLubrikcaVisible(
  empresaId: string | null | undefined,
  esSuperusuarioOmni: boolean,
  modulosActivos?: string[] | null,
): boolean {
  if (getAppProfile() === 'cobranza') return true;
  const norm = (modulosActivos ?? [])
    .map((m) => String(m ?? '').trim().toLowerCase().replace(/_/g, '-'))
    .filter(Boolean);
  if (norm.includes('cxc-lubrikca')) return true;
  if (norm.length > 0) return false;
  if (esSuperusuarioOmni) return true;
  if (!empresaId) return false;
  return getCxcLubrikcaEmpresas().has(empresaId);
}
