import { useCallback, useMemo } from 'react';
import { isCxcLubrikcaVisible, isModuleEnabled } from '../config/appProfile';
import { CORE_SHELL_MODULES } from '../config/navigation';
import { useAuth } from '../contexts/AuthContext';
import type { EmpresaRef, Usuario } from '../services/users';
import { getEmpresaId } from '../utils/empresa';
import { getFiscalProfile, isPaisVE, normalizarPaisCodigo, type FiscalProfile, type PaisCodigo } from '../utils/localizacion';

/** Normaliza el slug de un micro-módulo (`cxc_lubrikca` → `cxc-lubrikca`, minúsculas). */
export function normalizarSlugModulo(modulo: string | null | undefined): string {
  return String(modulo ?? '')
    .trim()
    .toLowerCase()
    .replace(/_/g, '-');
}

export interface EmpresaActivaState {
  empresa: EmpresaRef | undefined;
  empresaId: string;
  empresaNombre: string;
  paisCodigo: PaisCodigo;
  esVenezuela: boolean;
  etiquetaFiscal: string;
  fiscalProfile: FiscalProfile;
  modulosActivos: string[] | null;
  esSuperusuarioOmni: boolean;
  isModuloActivo: (modulo: string) => boolean;
}

/**
 * Resuelve la empresa activa del usuario autenticado (priorizando `localStorage.id_empresa`)
 * junto con la lista normalizada de `modulos_activos` y el helper `isModuloActivo`.
 *
 * Semántica compatible con fixtures antiguos y ADR-018/019:
 * - Si `modulos_activos` está vacío (`[]`) o ausente (`null`/`undefined`), todos los
 *   módulos estándar están activos, salvo el vertical opt-in `cxc-lubrikca`
 *   (que requiere activación explícita o allowlist/perfil cobranza).
 * - Los módulos core (`inicio`, `dashboard`, `core`, `empresas`, `usuarios`,
 *   `configuracion`, `integraciones`, `notificaciones`, `aprobaciones`,
 *   `personalizacion`, `admin-saas`) permanecen siempre accesibles.
 */
export function useEmpresaActiva(): EmpresaActivaState {
  let user: Usuario | null = null;
  try {
    // eslint-disable-next-line react-hooks/rules-of-hooks -- useAuth() siempre ejecuta useContext() en el mismo orden; el catch solo captura ausencia de AuthProvider en tests aislados.
    user = useAuth().user;
  } catch {
    user = null;
  }

  const storedId = getEmpresaId();
  const empresa = useMemo(
    () => user?.empresas?.find((e) => e.id_empresa === storedId) ?? user?.empresas?.[0],
    [user?.empresas, storedId],
  );

  const empresaId = empresa?.id_empresa || storedId || '';
  const empresaNombre =
    empresa?.nombre_comercial || empresa?.nombre_legal || empresa?.nombre || 'Sin empresa';
  const esSuperusuarioOmni = Boolean(user?.es_superusuario_omni);
  const paisCodigo = normalizarPaisCodigo(empresa?.pais_codigo_iso);
  const esVenezuela = isPaisVE(empresa?.pais_codigo_iso);
  const fiscalProfile = useMemo(() => getFiscalProfile(empresa?.pais_codigo_iso), [empresa?.pais_codigo_iso]);
  const etiquetaFiscal = fiscalProfile.etiquetaFiscal;

  const modulosActivos = useMemo<string[] | null>(() => {
    if (!empresa || !Array.isArray(empresa.modulos_activos)) return null;
    return empresa.modulos_activos.map((m) => normalizarSlugModulo(m)).filter(Boolean);
  }, [empresa]);

  const isModuloActivo = useCallback(
    (modulo: string): boolean => {
      const slug = normalizarSlugModulo(modulo);
      if (!slug) return true;
      if (!isModuleEnabled(slug)) return false;
      if (CORE_SHELL_MODULES.has(slug)) return true;
      if (slug === 'cxc-lubrikca') {
        return isCxcLubrikcaVisible(empresaId, esSuperusuarioOmni, modulosActivos);
      }
      if (!modulosActivos || modulosActivos.length === 0) {
        return true;
      }
      return modulosActivos.includes(slug);
    },
    [empresaId, esSuperusuarioOmni, modulosActivos],
  );

  return {
    empresa,
    empresaId,
    empresaNombre,
    paisCodigo,
    esVenezuela,
    etiquetaFiscal,
    fiscalProfile,
    modulosActivos,
    esSuperusuarioOmni,
    isModuloActivo,
  };
}
