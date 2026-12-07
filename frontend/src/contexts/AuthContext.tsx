// Context files intentionally export both the provider component and the hook.
// react-refresh/only-export-components is a dev-HMR concern; does not affect production.
/* eslint-disable react-refresh/only-export-components -- Contexto exporta AuthProvider y hook useAuth (solo dev HMR) */
import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';
import type { Usuario } from '../services/users';
import type { DispositivoInfo } from '../types/dispositivos';
import * as authService from '../services/auth';
import type { HydrateSessionResult } from '../services/auth';
import {
  getAccessToken,
  setUnauthorizedHandler,
} from '../services/api';
import {
  setSessionUser,
  setSessionDispositivoInfo,
  setSessionCajaFisica,
  clearSession,
  type CajaFisicaSel,
} from '../services/session';
import { queryClient } from '../lib/queryClient';
import { clearPersistedQueryCache } from '../lib/idbPersister';
import { clearOutbox } from '../lib/salesOutbox';
import { clearDomainOutbox } from '../lib/domainOutbox';
import { clearSyncConflicts } from '../lib/syncConflictQueue';
import { clearSyncedCatalogStore } from '../lib/syncCatalogStore';
import {
  OFFLINE_SESSION_META_KEY,
  clearOfflineSessionMeta,
  offlineMetaToUsuario,
  readOfflineSessionMeta,
  saveOfflineSessionMeta,
} from '../lib/offlineSessionMeta';

interface AuthContextType {
  user: Usuario | null;
  token: string | null;
  cajaFisica: CajaFisicaSel | null;
  dispositivoInfo: DispositivoInfo | null;
  isLoading: boolean;
  isOfflineSession: boolean;
  login: (username: string, password: string) => Promise<DispositivoInfo | null>;
  verifyMfaLogin: (mfaToken: string, codigo: string) => Promise<DispositivoInfo | null>;
  logout: () => void;
  refreshUser: () => Promise<void>;
  setDispositivoInfo: (info: DispositivoInfo | null) => void;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

const AUTH_SCOPE_KEY = 'pos_auth_scope';

function buildAuthScope(usuario: Usuario): string {
  const empresaId = usuario.empresas?.[0]?.id_empresa ?? '';
  return `${String(usuario.id)}:${empresaId}`;
}

function purgeOfflineLocalState(): void {
  Object.keys(localStorage)
    .filter((k) => k.startsWith('pos_cliente_mostrador_') || k.startsWith('pos_almacen_'))
    .forEach((k) => localStorage.removeItem(k));
  // Offline réplica local (CTF-008): purgar caché en memoria, IndexedDB y cola
  // outbox para evitar fugas entre usuarios/tenants en terminales compartidos (R-CODE-1).
  queryClient.clear();
  void clearPersistedQueryCache();
  void clearOutbox();
  void clearDomainOutbox();
  clearSyncConflicts();
  clearSyncedCatalogStore();
}

function purgeSwCachesBestEffort(): void {
  const exportedKeys = Object.keys(authService);
  if (
    exportedKeys.includes('clearServiceWorkerCaches') &&
    typeof authService.clearServiceWorkerCaches === 'function'
  ) {
    authService.clearServiceWorkerCaches();
    return;
  }
  if (typeof caches !== 'undefined') {
    void caches.delete('api-cache').catch(() => undefined);
    void caches.delete('img-cache').catch(() => undefined);
  }
}

function purgeAllSessionLocalState(): void {
  localStorage.removeItem('id_empresa');
  localStorage.removeItem('id_sucursal');
  localStorage.removeItem(AUTH_SCOPE_KEY);
  clearOfflineSessionMeta();
  purgeOfflineLocalState();
}

// FE-HIGH-13 migration shim: remove any legacy token/PII left in localStorage
// by previous versions. Only non-PII UI selection keys are allowed to remain.
function purgeLegacyAuthStorage(): void {
  ['token', 'usuario', 'empresa', 'sucursal', 'roles', 'permisos', 'id_usuario',
    'caja_fisica', 'dispositivo_info'].forEach((k) => localStorage.removeItem(k));
}

type ResolvedHydration =
  | HydrateSessionResult
  | { status: 'network_error' }
  | { status: 'server_error' };

async function resolveHydration(): Promise<ResolvedHydration> {
  try {
    const exportedKeys = Object.keys(authService);
    if (exportedKeys.includes('hydrateSessionDetailed') && typeof authService.hydrateSessionDetailed === 'function') {
      return await authService.hydrateSessionDetailed();
    }
    if (exportedKeys.includes('hydrateSessionResult') && typeof authService.hydrateSessionResult === 'function') {
      return await authService.hydrateSessionResult();
    }
    const usuario = await authService.hydrateSession();
    return usuario ? { status: 'ok', usuario } : { status: 'rejected' };
  } catch (err) {
    return err instanceof TypeError
      ? { status: 'network_error' }
      : { status: 'transient_error' };
  }
}

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<Usuario | null>(null);
  // Token lives in api.ts memory; this is a render-trigger mirror only.
  const [token, setTokenState] = useState<string | null>(null);
  const [cajaFisica, setCajaFisicaState] = useState<CajaFisicaSel | null>(null);
  const [dispositivoInfo, setDispositivoInfoState] = useState<DispositivoInfo | null>(null);
  // Start in loading state: on mount we attempt to rehydrate from the refresh cookie.
  const [isLoading, setIsLoading] = useState(true);
  const [isOfflineSession, setIsOfflineSession] = useState(false);

  const setDispositivoInfo = useCallback((info: DispositivoInfo | null) => {
    setSessionDispositivoInfo(info);
    setDispositivoInfoState(info);
  }, []);

  const applyAuthenticatedScope = useCallback((usuario: Usuario, purgeOnMismatch = true) => {
    const nextScope = buildAuthScope(usuario);
    const prevScope = localStorage.getItem(AUTH_SCOPE_KEY);
    if (purgeOnMismatch && prevScope && prevScope !== nextScope) {
      purgeAllSessionLocalState();
    }
    localStorage.setItem(AUTH_SCOPE_KEY, nextScope);
  }, []);

  const hydrateFromOfflineMeta = useCallback((): boolean => {
    const hadStoredMeta = localStorage.getItem(OFFLINE_SESSION_META_KEY) !== null;
    const meta = readOfflineSessionMeta();
    if (!meta) {
      if (hadStoredMeta) {
        // Sesión offline expirada (> 24h) o corrupta: purga fail-closed completa.
        purgeAllSessionLocalState();
        purgeSwCachesBestEffort();
      }
      return false;
    }
    const offlineUser = offlineMetaToUsuario(meta);
    if (!localStorage.getItem('id_empresa') && meta.activeEmpresaId) {
      localStorage.setItem('id_empresa', meta.activeEmpresaId);
    }
    applyAuthenticatedScope(offlineUser);
    setSessionUser(offlineUser);
    setUser(offlineUser);
    setTokenState(null);
    setIsOfflineSession(true);
    return true;
  }, [applyAuthenticatedScope]);

  const logout = useCallback(() => {
    authService.logoutSession();
    setTokenState(null);
    setUser(null);
    setCajaFisicaState(null);
    setDispositivoInfoState(null);
    setIsOfflineSession(false);
    clearSession();
    // Drop UI selection too — it is per-session and may leak across users.
    purgeAllSessionLocalState();
  }, []);

  const refreshUser = useCallback(async () => {
    const res = await resolveHydration();
    if (res.status === 'ok') {
      applyAuthenticatedScope(res.usuario);
      saveOfflineSessionMeta(res.usuario);
      setUser(res.usuario);
      setTokenState(getAccessToken());
      setIsOfflineSession(false);
    } else if (res.status === 'rejected') {
      logout();
    }
    // Ante 'transient_error' / 'network_error' / 'server_error' NO llamar a logout():
    // preserva outbox, caché local y pos_auth_scope hasta recuperar conexión.
  }, [applyAuthenticatedScope, logout]);

  const esRutaPublicaSinSesion = (): boolean => {
    if (typeof window === 'undefined') return false;
    const path = window.location.pathname || '';
    const hash = window.location.hash || '';
    const normalizedHash = hash.startsWith('#') ? hash.slice(1) : hash;
    const matches = (target: string) =>
      target === '/c' ||
      target.startsWith('/c/') ||
      target.startsWith('/login') ||
      target.startsWith('/signup');
    return matches(path) || matches(normalizedHash);
  };

  // FE-HIGH-11/13: wire the api layer's unauthorized handler to context logout.
  useEffect(() => {
    setUnauthorizedHandler(() => {
      logout();
      if (typeof window !== 'undefined' && !esRutaPublicaSinSesion()) {
        window.location.href = '/login';
      }
    });
    return () => setUnauthorizedHandler(null);
  }, [logout]);

  // On mount: purge legacy storage and try to rehydrate via the refresh cookie
  // (or from valid 24h offlineSessionMeta when booting offline / network failure).
  useEffect(() => {
    let cancelled = false;
    purgeLegacyAuthStorage();
    if (esRutaPublicaSinSesion()) {
      setIsLoading(false);
      return;
    }
    (async () => {
      const navigatorOffline = typeof navigator !== 'undefined' && navigator.onLine === false;
      if (navigatorOffline) {
        if (!hydrateFromOfflineMeta()) {
          setTokenState(null);
          setUser(null);
          setIsOfflineSession(false);
        }
        if (!cancelled) setIsLoading(false);
        return;
      }

      const res = await resolveHydration();
      if (cancelled) return;
      if (res.status === 'ok') {
        applyAuthenticatedScope(res.usuario);
        saveOfflineSessionMeta(res.usuario);
        setUser(res.usuario);
        setTokenState(getAccessToken());
        setIsOfflineSession(false);
      } else if (res.status === 'rejected') {
        // Sin sesión válida confirmada (401/403/400 o refresh sin token): purgar
        // datos/ventas offline, offlineSessionMeta y caches del Service Worker.
        authService.logoutSession();
        purgeAllSessionLocalState();
        purgeSwCachesBestEffort();
        setTokenState(null);
        setUser(null);
        setIsOfflineSession(false);
      } else if (res.status === 'network_error') {
        // F5 con error estricto de red aunque navigator.onLine fuera true:
        // hidratar desde offlineSessionMeta vigente (< 24h) si existe.
        if (!hydrateFromOfflineMeta()) {
          setTokenState(null);
          setUser(null);
          setIsOfflineSession(false);
        }
      } else {
        // 5xx transitorio estando online: limpiar memoria y preservar outbox/scope.
        setTokenState(null);
        setUser(null);
        setIsOfflineSession(false);
      }
      setIsLoading(false);
    })();
    return () => {
      cancelled = true;
    };
  }, [applyAuthenticatedScope, hydrateFromOfflineMeta]);

  // Al recuperar red tras arranque en frío offline, revalidar contra el backend:
  // si la sesión sigue vigente se obtiene JWT real; si fue revocada (401/403) se purga y expulsa.
  useEffect(() => {
    if (!isOfflineSession || typeof window === 'undefined') return;
    const onOnline = () => {
      void refreshUser();
    };
    window.addEventListener('online', onOnline);
    return () => window.removeEventListener('online', onOnline);
  }, [isOfflineSession, refreshUser]);

  const aplicarSesionAutenticada = (
    newToken: string,
    usuario: Usuario,
    dispositivo?: DispositivoInfo,
  ): DispositivoInfo | null => {
    applyAuthenticatedScope(usuario);

    setTokenState(newToken);
    setUser(usuario);
    setIsOfflineSession(false);

    if (dispositivo) {
      setDispositivoInfo(dispositivo);
    }

    // Si se abrió sesión automáticamente, actualizar caja física (en memoria).
    if (dispositivo?.sesion_abierta) {
      const caja: CajaFisicaSel = {
        id_caja_fisica: dispositivo.sesion_abierta.caja_fisica.id_caja_fisica,
        nombre: dispositivo.sesion_abierta.caja_fisica.nombre,
        tipo_caja: 'VENTA',
      };
      setSessionCajaFisica(caja);
      setCajaFisicaState(caja);
    }

    // UI selection (non-PII) — first empresa/sucursal as defaults.
    if (usuario.empresas && usuario.empresas.length > 0) {
      localStorage.setItem('id_empresa', usuario.empresas[0].id_empresa);
    }
    if (usuario.sucursales && usuario.sucursales.length > 0) {
      localStorage.setItem('id_sucursal', usuario.sucursales[0].id_sucursal);
    }
    saveOfflineSessionMeta(usuario);

    return dispositivo || null;
  };

  const login = async (username: string, password: string): Promise<DispositivoInfo | null> => {
    // OJO: NO tocar `isLoading` aquí. Ese flag protege solo la rehidratación
    // inicial; mientras está en true AppRouter desmonta el árbol completo
    // (incluida LoginPage), lo que reseteaba el paso de selección de
    // empresa/sucursal tras el login (bug detectado por el E2E de TEST-6).
    // El spinner del formulario lo maneja LoginPage con su estado local.
    // SEC-03: `refresh` is no longer returned — it arrives as an httpOnly cookie.
    const { token: newToken, usuario, dispositivo } = await authService.loginAndFetchUser(username, password);
    return aplicarSesionAutenticada(newToken, usuario, dispositivo);
  };

  const verifyMfaLogin = async (mfaToken: string, codigo: string): Promise<DispositivoInfo | null> => {
    const { token: newToken, usuario, dispositivo } = await authService.verifyMfaAndFetchUser(mfaToken, codigo);
    return aplicarSesionAutenticada(newToken, usuario, dispositivo);
  };

  return (
    <AuthContext.Provider value={{ user, token, cajaFisica, dispositivoInfo, isLoading, isOfflineSession, login, verifyMfaLogin, logout, refreshUser, setDispositivoInfo }}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within AuthProvider');
  }
  return context;
};
