/**
 * Plan 11 — Ola 4: Pruebas integrales Offline-First Real.
 *
 * Cubre:
 *  1. `offlineSessionMeta`: persistencia sin secretos/tokens, TTL estricto de 24h,
 *     expiración/tampering, actualización de empresa activa.
 *  2. Arranque en frío (`F5`) offline en `AuthContext` + `AuthenticatedApp`:
 *     - `navigator.onLine === false` con meta < 24h hidrata `isOfflineSession = true`.
 *     - Error de red (`TypeError`) en `/auth/token/refresh/` hidrata desde meta < 24h.
 *     - HTTP `401`/`403` o `logout()` purgan `offlineSessionMeta`, `domainOutbox` y
 *       `syncCatalogStore`, redirigiendo a login.
 *     - Reconexión (`window` `online`) revalida sesión y pasa a sesión online real.
 *  3. `domainOutbox`: UUIDv7 (RFC 9562), aislamiento estricto por `empresaId`, backoff
 *     exponencial, clasificación `409` (`CONFLICTO`) y `422` (`REQUIERE_REVISION`).
 *  4. `AppLayout` + `useGlobalSync` + `Topbar` + `OfflineBanner` + `SyncConflictDialog`:
 *     - Flush de outbox + `pullAllDeltas` al reconectar y vía botón manual.
 *     - Resolución de conflictos de `domainOutbox` (reintentar / descartar) desde `AppLayout`.
 */
import React from 'react';
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, waitFor, fireEvent, act } from '@testing-library/react';
import { MemoryRouter, Routes, Route } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';

import { generateUuidV7, newIdempotencyKey } from '../lib/idempotency';
import {
  OFFLINE_SESSION_META_KEY,
  OFFLINE_SESSION_TTL_MS,
  clearOfflineSessionMeta,
  offlineMetaToUsuario,
  readOfflineSessionMeta,
  saveOfflineSessionMeta,
  updateOfflineActiveEmpresa,
} from '../lib/offlineSessionMeta';
import {
  clearDomainOutbox,
  computeOutboxBackoffMs,
  discardDomainOutboxItem,
  enqueueDomainOutbox,
  flushDomainOutbox,
  isTransientOfflineError,
  listDomainOutboxItems,
  listOutboxConflicts,
  listPendingDomainOutbox,
  retryDomainOutboxItem,
} from '../lib/domainOutbox';
import { clearOutbox, enqueueSale, listOutboxItems } from '../lib/salesOutbox';
import {
  clearSyncedCatalogStore,
  getSyncCursor,
  listSyncedCatalogRecords,
  setSyncCursor,
  upsertSyncedCatalogRecords,
} from '../lib/syncCatalogStore';
import { clearSyncConflicts, enqueueSyncConflict, listSyncConflicts } from '../lib/syncConflictQueue';
import * as apiModule from '../services/api';
import * as syncServiceModule from '../services/syncService';
import { hydrateSession, hydrateSessionDetailed, hydrateSessionResult, logoutSession } from '../services/auth';
import { AuthProvider, useAuth } from '../contexts/AuthContext';
import AuthenticatedApp from '../AuthenticatedApp';
import AppLayout from '../components/layout/AppLayout';
import OfflineBanner from '../components/layout/OfflineBanner';
import { ventasRoutes } from '../routes/ventasRoutes';
import { cxcRoutes } from '../routes/cxcRoutes';
import { despachoRoutes } from '../routes/despachoRoutes';
import { inventarioRoutes } from '../routes/inventarioRoutes';
import { escanerRoutes } from '../routes/escanerRoutes';
import * as queryKeysModule from '../lib/queryKeys';
import { isCameraScanSupported, isNfcSupported, readNfcOnce, startCameraScan } from '../services/scannerHardware';
import { conciliacionPagosService } from '../services/conciliacionPagosService';
import { useAssistantChat } from '../hooks/useAssistantChat';
import Markdown from '../components/assistant/Markdown';
import { DeviceActionModal } from '../components/DeviceActionModal';
import { DispositivoService } from '../services/dispositivoService';
import LineasProductoTabla from '../components/Pedidos/LineasProductoTabla';
import {
  devolucionVentaSchema,
  notaCreditoFiscalSchema,
  notaCreditoVentaSchema,
} from '../schemas/ventas.schemas';
import { getDeviceInfo } from '../utils/deviceFingerprint';
import { downloadCsv } from '../utils/csv';
import type { Usuario } from '../services/users';

const BASE_USER: Usuario = {
  id: 'usr-ola4-1',
  username: 'operador.campo',
  email: 'campo@omni.test',
  first_name: 'Carlos',
  last_name: 'Vega',
  is_active: true,
  es_superusuario_omni: false,
  empresas: [
    {
      id_empresa: 'emp-a',
      nombre: 'Empresa Alfa',
      nombre_comercial: 'Alfa',
      modulos_activos: ['ventas', 'cobranza', 'inventario', 'despacho', 'escaner'],
    },
    {
      id_empresa: 'emp-b',
      nombre: 'Empresa Beta',
      nombre_comercial: 'Beta',
      modulos_activos: ['ventas'],
    },
  ],
  sucursales: [{ id_sucursal: 'suc-1', nombre: 'Sede Principal' }],
};

function makeHttpError(status: number, message: string): Error & { status: number } {
  const err = new Error(message) as Error & { status: number };
  err.status = status;
  return err;
}

function setOnline(value: boolean): void {
  vi.spyOn(window.navigator, 'onLine', 'get').mockReturnValue(value);
}

function makeQueryClient() {
  return new QueryClient({
    defaultOptions: {
      queries: { retry: false },
      mutations: { retry: false },
    },
  });
}

function AuthProbe() {
  const { user, token, isLoading, isOfflineSession, logout } = useAuth();
  if (isLoading) return <div>loading</div>;
  return (
    <div>
      <span data-testid="probe-user">{user ? user.username : 'anon'}</span>
      <span data-testid="probe-token">{token ?? 'no-token'}</span>
      <span data-testid="probe-offline">{isOfflineSession ? 'offline-session' : 'online-session'}</span>
      <button type="button" onClick={logout}>
        Salir
      </button>
    </div>
  );
}

describe('Plan 11 Ola 4 — Offline-First Real', () => {
  beforeEach(async () => {
    localStorage.clear();
    apiModule.clearAccessToken();
    clearOfflineSessionMeta();
    await clearDomainOutbox();
    await clearOutbox();
    clearSyncedCatalogStore();
    clearSyncConflicts();
    setOnline(true);
    vi.restoreAllMocks();
  });

  afterEach(() => {
    vi.restoreAllMocks();
    apiModule.clearAccessToken();
  });

  describe('1. offlineSessionMeta (TTL 24h y seguridad)', () => {
    it('persiste metadatos no sensibles y expira estrictamente tras 24h', () => {
      const t0 = Date.now();
      localStorage.setItem('id_empresa', 'emp-a');
      const saved = saveOfflineSessionMeta(BASE_USER, undefined, t0);
      expect(saved).not.toBeNull();
      expect(saved?.activeEmpresaId).toBe('emp-a');
      expect(saved?.modulos_activos).toContain('ventas');

      const raw = localStorage.getItem(OFFLINE_SESSION_META_KEY) || '';
      expect(raw).not.toContain('refresh');
      expect(raw).not.toContain('password');
      expect(raw).not.toContain('campo@omni.test');

      // Vigente justo antes de 24h
      const valid = readOfflineSessionMeta(t0 + OFFLINE_SESSION_TTL_MS - 1000);
      expect(valid?.user.username).toBe('operador.campo');

      // Actualizar empresa activa actualiza modulos_activos offline
      updateOfflineActiveEmpresa('emp-b');
      const switched = readOfflineSessionMeta(t0 + 1000);
      expect(switched?.activeEmpresaId).toBe('emp-b');
      expect(switched?.modulos_activos).toEqual(['ventas']);

      const usuario = offlineMetaToUsuario(switched!);
      expect(usuario.id).toBe('usr-ola4-1');
      expect(usuario.email).toBe('');

      // Expirado exacto a las 24h → se borra inmediatamente
      expect(readOfflineSessionMeta(t0 + OFFLINE_SESSION_TTL_MS)).toBeNull();
      expect(localStorage.getItem(OFFLINE_SESSION_META_KEY)).toBeNull();
    });

    it('rechaza metadatos manipulados con TTL superior a 24h o JSON corrupto', () => {
      const t0 = Date.now();
      localStorage.setItem(
        OFFLINE_SESSION_META_KEY,
        JSON.stringify({
          version: 1,
          user: { id: 'u1', username: 'x', first_name: '', last_name: '', es_superusuario_omni: false },
          activeEmpresaId: 'emp-a',
          empresas: [],
          sucursales: [],
          modulos_activos: [],
          savedAt: t0,
          expiresAt: t0 + OFFLINE_SESSION_TTL_MS * 10,
        }),
      );
      expect(readOfflineSessionMeta(t0 + 1000)).toBeNull();
      expect(localStorage.getItem(OFFLINE_SESSION_META_KEY)).toBeNull();

      localStorage.setItem(OFFLINE_SESSION_META_KEY, '{corrupt');
      expect(readOfflineSessionMeta()).toBeNull();
    });

    it('hydrateSessionDetailed distingue error de red vs 401 vs 503', async () => {
      saveOfflineSessionMeta(BASE_USER);

      const fetcherSpy = vi.spyOn(apiModule, 'fetcher');
      fetcherSpy.mockRejectedValueOnce(new TypeError('Failed to fetch'));
      const netRes = await hydrateSessionDetailed();
      expect(netRes.status).toBe('network_error');
      expect(readOfflineSessionMeta()).not.toBeNull();

      fetcherSpy.mockRejectedValueOnce(makeHttpError(503, 'Service Unavailable'));
      const srvRes = await hydrateSessionDetailed();
      expect(srvRes.status).toBe('server_error');
      expect(readOfflineSessionMeta()).not.toBeNull();

      fetcherSpy.mockRejectedValueOnce(makeHttpError(401, 'Unauthorized'));
      const unauthRes = await hydrateSessionDetailed();
      expect(unauthRes.status).toBe('rejected');
      expect(readOfflineSessionMeta()).toBeNull();

      // hydrateSessionResult y hydrateSession preservan contrato legacy
      fetcherSpy.mockRejectedValueOnce(new TypeError('Failed to fetch'));
      expect((await hydrateSessionResult()).status).toBe('transient_error');
      fetcherSpy.mockResolvedValueOnce({ access: 'jwt-ok' });
      vi.spyOn(apiModule, 'get').mockResolvedValueOnce(BASE_USER).mockResolvedValueOnce([]);
      expect((await hydrateSession())?.username).toBe('operador.campo');
      logoutSession();
      expect(readOfflineSessionMeta()).toBeNull();
    });
  });

  describe('2. Arranque en frío (F5) sin red en AuthContext y AuthenticatedApp', () => {
    it('hidrata sesión offline (<24h) cuando navigator.onLine es false y revalida al volver online', async () => {
      setOnline(false);
      localStorage.setItem('id_empresa', 'emp-a');
      saveOfflineSessionMeta(BASE_USER);

      const fetcherSpy = vi.spyOn(apiModule, 'fetcher');
      const getSpy = vi.spyOn(apiModule, 'get');

      const qc = makeQueryClient();
      render(
        <QueryClientProvider client={qc}>
          <AuthProvider>
            <AuthProbe />
          </AuthProvider>
        </QueryClientProvider>,
      );

      expect(await screen.findByTestId('probe-user')).toHaveTextContent('operador.campo');
      expect(screen.getByTestId('probe-offline')).toHaveTextContent('offline-session');
      expect(screen.getByTestId('probe-token')).toHaveTextContent('no-token');
      expect(fetcherSpy).not.toHaveBeenCalled();

      // Al volver online, revalida obteniendo JWT real
      fetcherSpy.mockResolvedValueOnce({ access: 'jwt-revalidado' });
      getSpy.mockImplementation((url: string) => {
        if (url === '/auth/profile/') return Promise.resolve(BASE_USER);
        return Promise.resolve([]);
      });

      await act(async () => {
        setOnline(true);
        window.dispatchEvent(new Event('online'));
      });

      await waitFor(() => {
        expect(screen.getByTestId('probe-offline')).toHaveTextContent('online-session');
        expect(screen.getByTestId('probe-token')).toHaveTextContent('jwt-revalidado');
      });
    });

    it('arranque offline en AuthenticatedApp mantiene ruta cacheada sin patear a /login y ante 401 posterior purga todo', async () => {
      setOnline(false);
      localStorage.setItem('id_empresa', 'emp-a');
      saveOfflineSessionMeta(BASE_USER);

      // Evitar ruido de fetch de NotificationBell/pullAllDeltas al reconectar
      vi.spyOn(apiModule, 'get').mockResolvedValue([]);
      vi.spyOn(syncServiceModule, 'pullAllDeltas').mockResolvedValue({
        records: [],
        serverTime: '2026-06-01T00:00:00Z',
      });

      const qc = makeQueryClient();
      render(
        <QueryClientProvider client={qc}>
          <MemoryRouter initialEntries={['/cobranza/cuentas']}>
            <AuthProvider>
              <AuthenticatedApp />
            </AuthProvider>
          </MemoryRouter>
        </QueryClientProvider>,
      );

      // No redirige a Login; muestra el indicador global Offline en Topbar
      expect(await screen.findByTestId('global-sync-indicator')).toHaveTextContent('Offline');
      expect(screen.queryByRole('heading', { name: /iniciar sesión/i })).not.toBeInTheDocument();

      // Si al volver online el refresh devuelve 401 → purga offlineSessionMeta y expulsa a login
      vi.spyOn(apiModule, 'fetcher').mockRejectedValueOnce(makeHttpError(401, 'Token revoked'));
      await act(async () => {
        setOnline(true);
        window.dispatchEvent(new Event('online'));
      });

      await waitFor(() => {
        expect(localStorage.getItem(OFFLINE_SESSION_META_KEY)).toBeNull();
      });
    });

    it('purga fail-closed outbox, salesOutbox, catálogo, conflictos y caches SW cuando offlineSessionMeta expiró (>24h) o servidor rechaza 401 al arranque', async () => {
      const deletedCaches: string[] = [];
      const origCaches = (globalThis as { caches?: CacheStorage }).caches;
      Object.defineProperty(globalThis, 'caches', {
        configurable: true,
        value: {
          delete: vi.fn((name: string) => {
            deletedCaches.push(name);
            return Promise.resolve(true);
          }),
        },
      });

      try {
        // Caso A: offlineSessionMeta expirado (>24h) en arranque sin red
        const expiredNow = Date.now() - OFFLINE_SESSION_TTL_MS - 10_000;
        saveOfflineSessionMeta(BASE_USER, 'emp-a', expiredNow);
        localStorage.setItem('id_empresa', 'emp-a');
        await enqueueSale({
          idempotencyKey: '01950000-0000-7000-8000-000000000901',
          endpoint: '/sync/push/ventas/',
          payload: { ok: true },
          createdAt: expiredNow,
          empresaId: 'emp-a',
        });
        upsertSyncedCatalogRecords('emp-a', 'productos', [
          {
            id_producto: 'p-exp',
            nombre_producto: 'Expirado',
            sku: 'EXP',
            precio_venta_sugerido: '1.00',
            costo_promedio: '1.00',
            fecha_actualizacion: '2026-06-01T00:00:00Z',
            activo: true,
          },
        ]);
        enqueueSyncConflict(
          { entity: 'productos', id: 'p-exp', expected_fecha_actualizacion: '2026-06-01T00:00:00Z', cambios: {} },
          {
            codigo: 'CONFLICTO_VERSION',
            error: 'Conflicto',
            entity: 'productos',
            id: 'p-exp',
            registro_servidor: { id_producto: 'p-exp', fecha_actualizacion: '2026-06-02T00:00:00Z', activo: true },
          },
          'emp-a',
        );

        setOnline(false);
        const qcExpired = makeQueryClient();
        const { unmount: unmountExpired } = render(
          <QueryClientProvider client={qcExpired}>
            <AuthProvider>
              <AuthProbe />
            </AuthProvider>
          </QueryClientProvider>,
        );

        await waitFor(() => {
          expect(screen.getByTestId('probe-user')).toHaveTextContent('anon');
        });
        await waitFor(async () => {
          expect(await listDomainOutboxItems()).toEqual([]);
          expect(await listOutboxItems()).toEqual([]);
        });
        expect(listSyncedCatalogRecords('emp-a', 'productos')).toEqual([]);
        expect(listSyncConflicts()).toEqual([]);
        expect(localStorage.getItem('id_empresa')).toBeNull();
        expect(deletedCaches).toContain('api-cache');
        expect(deletedCaches).toContain('img-cache');
        unmountExpired();

        // Caso B: arranque online con rechazo 401/403 (res.status === 'rejected') también limpia SW caches y outbox
        deletedCaches.length = 0;
        setOnline(true);
        saveOfflineSessionMeta(BASE_USER, 'emp-a');
        localStorage.setItem('id_empresa', 'emp-a');
        await enqueueDomainOutbox({
          idempotencyKey: '01950000-0000-7000-8000-000000000902',
          domain: 'cxc',
          action: 'cxc_abono',
          empresaId: 'emp-a',
          endpoint: '/cxc/abonos-cxc/',
          payload: { monto: '10.00' },
          label: 'Rechazo 401 boot',
        });
        vi.spyOn(apiModule, 'fetcher').mockRejectedValueOnce(makeHttpError(401, 'Token revoked'));

        const qcRej = makeQueryClient();
        render(
          <QueryClientProvider client={qcRej}>
            <AuthProvider>
              <AuthProbe />
            </AuthProvider>
          </QueryClientProvider>,
        );

        await waitFor(() => {
          expect(screen.getByTestId('probe-user')).toHaveTextContent('anon');
        });
        await waitFor(async () => {
          expect(await listDomainOutboxItems()).toEqual([]);
        });
        expect(localStorage.getItem(OFFLINE_SESSION_META_KEY)).toBeNull();
        expect(deletedCaches).toContain('api-cache');
        expect(deletedCaches).toContain('img-cache');
      } finally {
        Object.defineProperty(globalThis, 'caches', {
          configurable: true,
          value: origCaches,
        });
      }
    });

    it('F5 online con error de red estricto (TypeError) también cae a modo offline si meta < 24h', async () => {
      setOnline(true);
      saveOfflineSessionMeta(BASE_USER);
      vi.spyOn(apiModule, 'fetcher').mockRejectedValueOnce(new TypeError('net::ERR_INTERNET_DISCONNECTED'));

      const qc = makeQueryClient();
      render(
        <QueryClientProvider client={qc}>
          <AuthProvider>
            <AuthProbe />
          </AuthProvider>
        </QueryClientProvider>,
      );

      expect(await screen.findByTestId('probe-user')).toHaveTextContent('operador.campo');
      expect(screen.getByTestId('probe-offline')).toHaveTextContent('offline-session');
    });

    it('logout() limpia offlineSessionMeta, domainOutbox y syncCatalogStore inmediatamente', async () => {
      setOnline(false);
      localStorage.setItem('id_empresa', 'emp-a');
      saveOfflineSessionMeta(BASE_USER);
      upsertSyncedCatalogRecords('emp-a', 'productos', [
        { id_producto: 'p1', nombre_producto: 'Aceite', fecha_actualizacion: '2026-06-01T00:00:00Z', activo: true },
      ]);
      await enqueueDomainOutbox({
        domain: 'cxc',
        action: 'cxc_abono',
        empresaId: 'emp-a',
        endpoint: '/cxc/abonos-cxc/',
        payload: { cuenta_por_cobrar: 1, monto: '10.00' },
      });

      const qc = makeQueryClient();
      render(
        <QueryClientProvider client={qc}>
          <AuthProvider>
            <AuthProbe />
          </AuthProvider>
        </QueryClientProvider>,
      );

      expect(await screen.findByTestId('probe-user')).toHaveTextContent('operador.campo');
      await act(async () => {
        fireEvent.click(screen.getByRole('button', { name: 'Salir' }));
      });

      expect(screen.getByTestId('probe-user')).toHaveTextContent('anon');
      expect(localStorage.getItem(OFFLINE_SESSION_META_KEY)).toBeNull();
      expect(await listDomainOutboxItems()).toEqual([]);
      expect(listSyncedCatalogRecords('emp-a', 'productos')).toEqual([]);
    });
  });

  describe('3. domainOutbox unificado + aislamiento multi-tenant + conflictos', () => {
    it('genera UUIDv7 RFC 9562 monótonos', () => {
      const a = generateUuidV7(1_700_000_000_000);
      const b = newIdempotencyKey();
      expect(a).toMatch(/^[0-9a-f]{8}-[0-9a-f]{4}-7[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/);
      expect(b).toMatch(/^[0-9a-f]{8}-[0-9a-f]{4}-7[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/);
    });

    it('aísla estrictamente por empresaId y maneja backoff vs 409 CONFLICTO vs 422 REQUIERE_REVISION', async () => {
      await enqueueDomainOutbox({
        idempotencyKey: 'key-a-ok',
        domain: 'cxc',
        action: 'cxc_abono',
        empresaId: 'emp-a',
        endpoint: '/cxc/abonos-cxc/',
        payload: { cuenta_por_cobrar: 10, monto: '25.00' },
      });
      await enqueueDomainOutbox({
        idempotencyKey: 'key-b-other',
        domain: 'pos',
        action: 'pos_venta',
        empresaId: 'emp-b',
        endpoint: '/sync/push/ventas/',
        payload: { client_uuid: 'key-b-other' },
      });
      await enqueueDomainOutbox({
        idempotencyKey: 'key-a-409',
        domain: 'conductor',
        action: 'conductor_epod',
        empresaId: 'emp-a',
        endpoint: '/despacho/portal-conductor/paradas/p1/epod/',
        payload: { estado_entrega: 'ENTREGADO' },
      });
      await enqueueDomainOutbox({
        idempotencyKey: 'key-a-422',
        domain: 'inventario',
        action: 'inventario_ajuste',
        empresaId: 'emp-a',
        endpoint: '/inventario/movimientos-inventario/',
        payload: { cantidad: '10.0000' },
      });

      const poster = vi.fn(async (endpoint: string, _payload: Record<string, unknown>, key: string) => {
        if (key === 'key-a-ok') return { id: 100 };
        if (key === 'key-a-409') {
          throw makeHttpError(409, JSON.stringify({ error: 'Ya fue entregada', codigo: 'CONFLICTO_ESTADO' }));
        }
        if (key === 'key-a-422') {
          throw makeHttpError(422, JSON.stringify({ error: 'Stock insuficiente' }));
        }
        return { endpoint };
      });

      const resA = await flushDomainOutbox(poster, { empresaId: 'emp-a', nowMs: 10_000 });
      expect(resA.enviados).toBe(1);
      expect(resA.conflictos).toBe(1);
      expect(resA.rechazados).toBe(1);
      expect(resA.pendientes).toBe(0);

      // Empresa B NO fue enviada durante flush de Empresa A
      expect(poster).not.toHaveBeenCalledWith(expect.any(String), expect.any(Object), 'key-b-other');

      const pendingB = await listPendingDomainOutbox({ empresaId: 'emp-b' });
      expect(pendingB).toHaveLength(1);
      const conflictsA = await listOutboxConflicts('emp-a');
      expect(conflictsA).toHaveLength(2);

      // Idempotencia al re-encolar la misma clave
      const dup = await enqueueDomainOutbox({
        idempotencyKey: 'key-b-other',
        domain: 'pos',
        action: 'pos_venta',
        empresaId: 'emp-b',
        endpoint: '/sync/push/ventas/',
        payload: { client_uuid: 'key-b-other' },
      });
      expect(dup.idempotencyKey).toBe('key-b-other');

      const allAfter = await listDomainOutboxItems();
      expect(allAfter.find((i) => i.idempotencyKey === 'key-a-409')?.estado).toBe('CONFLICTO');
      expect(allAfter.find((i) => i.idempotencyKey === 'key-a-422')?.estado).toBe('REQUIERE_REVISION');
      expect(allAfter.find((i) => i.idempotencyKey === 'key-b-other')?.estado).toBe('PENDIENTE');

      // Reintento y descarte de conflicto
      await retryDomainOutboxItem('key-a-409');
      expect((await listDomainOutboxItems()).find((i) => i.idempotencyKey === 'key-a-409')?.estado).toBe('PENDIENTE');
      await discardDomainOutboxItem('key-a-422');
      expect((await listDomainOutboxItems()).find((i) => i.idempotencyKey === 'key-a-422')).toBeUndefined();
    });

    it('error transitorio incrementa attempts y respeta backoff exponencial', async () => {
      expect(isTransientOfflineError(new TypeError('Failed to fetch'))).toBe(true);
      expect(isTransientOfflineError(makeHttpError(502, 'Bad Gateway'))).toBe(true);
      expect(isTransientOfflineError(makeHttpError(409, 'Conflict'))).toBe(false);
      expect(computeOutboxBackoffMs(1)).toBe(1000);
      expect(computeOutboxBackoffMs(3)).toBe(4000);

      await enqueueDomainOutbox({
        idempotencyKey: 'key-retry-1',
        domain: 'inventario',
        action: 'inventario_ajuste',
        empresaId: 'emp-a',
        endpoint: '/inventario/movimientos-inventario/',
        payload: { cantidad: '1' },
      });

      const poster = vi
        .fn()
        .mockRejectedValueOnce(new TypeError('Failed to fetch'))
        .mockResolvedValueOnce({ ok: true });
      const first = await flushDomainOutbox(poster, { empresaId: 'emp-a', nowMs: 100_000 });
      expect(first.pendientes).toBe(1);
      expect(first.enviados).toBe(0);

      // Antes del nextRetryAt no reintenta
      const tooSoon = await flushDomainOutbox(poster, { empresaId: 'emp-a', nowMs: 100_500 });
      expect(tooSoon.pendientes).toBe(1);
      expect(poster).toHaveBeenCalledTimes(1);

      // Después del backoff sí reintenta y sincroniza
      const afterBackoff = await flushDomainOutbox(poster, { empresaId: 'emp-a', nowMs: 102_000 });
      expect(afterBackoff.enviados).toBe(1);
      expect(afterBackoff.pendientes).toBe(0);
    });
  });

  describe('4. AppLayout + SyncConflictDialog + pullAllDeltas + sync manual', () => {
    it('monta SyncConflictDialog en AppLayout, sincroniza pullAllDeltas + outbox y resuelve conflictos', async () => {
      localStorage.setItem('id_empresa', 'emp-a');
      setSyncCursor('emp-a', 'productos', '2026-06-01T00:00:00Z');
      vi.spyOn(apiModule, 'fetcher').mockResolvedValue({ access: 'jwt-app' });
      vi.spyOn(apiModule, 'get').mockImplementation((url: string) => {
        if (url === '/auth/profile/') return Promise.resolve(BASE_USER);
        return Promise.resolve([]);
      });

      await enqueueDomainOutbox({
        idempotencyKey: 'outbox-ok-1',
        domain: 'cxc',
        action: 'cxc_abono',
        empresaId: 'emp-a',
        endpoint: '/cxc/abonos-cxc/',
        payload: { cuenta_por_cobrar: 5, monto: '15.00' },
        label: 'Abono CxC #5 ($15.00)',
      });
      await enqueueDomainOutbox({
        idempotencyKey: 'outbox-conflict-1',
        domain: 'conductor',
        action: 'conductor_epod',
        empresaId: 'emp-a',
        endpoint: '/despacho/portal-conductor/paradas/p9/epod/',
        payload: { estado_entrega: 'ENTREGADO' },
        label: 'ePOD Parada p9',
      });

      const postSpy = vi
        .spyOn(apiModule, 'post')
        .mockImplementation((_url: string, _data: unknown, opts?: RequestInit) => {
          const headers = (opts?.headers ?? {}) as Record<string, string>;
          if (headers['Idempotency-Key'] === 'outbox-conflict-1') {
            return Promise.reject(makeHttpError(409, JSON.stringify({ error: 'Parada ya cerrada en servidor' })));
          }
          return Promise.resolve({ ok: true });
        });

      const pullSpy = vi.spyOn(syncServiceModule, 'pullAllDeltas').mockImplementation(async (entity) => {
        if (entity === 'productos') {
          return {
            records: [
              {
                id_producto: 'prod-sync-1',
                nombre_producto: 'Aceite 20W-50 Sync',
                sku: 'ACE-2050',
                precio_venta_sugerido: '18.50',
                costo_promedio: '12.00',
                fecha_actualizacion: '2026-06-02T10:00:00Z',
                activo: true,
              },
            ],
            serverTime: '2026-06-02T10:05:00Z',
          };
        }
        return { records: [], serverTime: '2026-06-02T10:05:00Z' };
      });

      const qc = makeQueryClient();
      render(
        <QueryClientProvider client={qc}>
          <MemoryRouter initialEntries={['/dashboard']}>
            <AuthProvider>
              <Routes>
                <Route element={<AppLayout />}>
                  <Route path="/dashboard" element={<div data-testid="dash-ok">Dashboard listo</div>} />
                </Route>
              </Routes>
            </AuthProvider>
          </MemoryRouter>
        </QueryClientProvider>,
      );

      expect(await screen.findByTestId('dash-ok')).toBeInTheDocument();

      // Al arrancar autenticado online, flushDomainOutbox + pullAllDeltas corren automáticamente
      await waitFor(() => {
        expect(postSpy).toHaveBeenCalled();
        expect(pullSpy).toHaveBeenCalledWith('productos', { desde: '2026-06-01T00:00:00Z' });
      });
      expect(getSyncCursor('emp-a', 'productos')).toBe('2026-06-02T10:05:00Z');
      expect(listSyncedCatalogRecords('emp-a', 'productos')).toHaveLength(1);

      // El conflicto 409 aparece en el Topbar y OfflineBanner y abre SyncConflictDialog
      const conflictsBtn = await screen.findByTestId('global-sync-conflicts-btn');
      expect(conflictsBtn).toHaveTextContent('Conflictos (1)');
      expect(screen.getByTestId('offline-banner-conflicts')).toBeInTheDocument();

      // También probamos botón manual Sincronizar
      const callsBeforeManual = pullSpy.mock.calls.length;
      fireEvent.click(screen.getByTestId('global-sync-indicator'));
      await waitFor(() => {
        expect(pullSpy.mock.calls.length).toBeGreaterThan(callsBeforeManual);
      });

      // Abrimos SyncConflictDialog y descartamos el conflicto de outbox
      fireEvent.click(conflictsBtn);
      expect(await screen.findByTestId('sync-conflict-dialog')).toBeInTheDocument();
      expect(screen.getByText('ePOD Parada p9')).toBeInTheDocument();

      // Añadimos también un conflicto optimista para cubrir ambas secciones del diálogo global
      act(() => {
        enqueueSyncConflict(
          {
            entity: 'productos',
            id: 'p-opt',
            expected_fecha_actualizacion: '2026-06-01T00:00:00Z',
            cambios: { nombre_producto: 'Local' },
          },
          {
            codigo: 'CONFLICTO_VERSION',
            error: 'Versión obsoleta',
            entity: 'productos',
            id: 'p-opt',
            registro_servidor: {
              id_producto: 'p-opt',
              nombre_producto: 'Servidor',
              fecha_actualizacion: '2026-06-02T00:00:00Z',
              activo: true,
            },
          },
        );
      });
      expect(await screen.findByText(/productos · p-opt/)).toBeInTheDocument();

      // Reintentar conflicto de outbox y luego descartarlo
      fireEvent.click(screen.getByTestId('outbox-conflict-retry-outbox-conflict-1'));
      await waitFor(() => {
        expect(screen.getByTestId('outbox-conflict-discard-outbox-conflict-1')).not.toBeDisabled();
      });
      fireEvent.click(screen.getByTestId('outbox-conflict-discard-outbox-conflict-1'));
      await waitFor(() => {
        expect(screen.queryByText('ePOD Parada p9')).not.toBeInTheDocument();
      });

      // Reintentar conflicto optimista (con mock OK) o aceptar servidor
      vi.spyOn(syncServiceModule, 'pushOptimisticUpdate').mockRejectedValueOnce(new Error('Reintento fallido'));
      fireEvent.click(screen.getByTestId('sync-conflict-retry-emp-a:productos:p-opt'));
      expect(await screen.findByTestId('sync-conflict-error')).toHaveTextContent('Reintento fallido');
      fireEvent.click(screen.getByTestId('sync-conflict-discard-emp-a:productos:p-opt'));
      await waitFor(() => {
        expect(screen.queryByText(/productos · p-opt/)).not.toBeInTheDocument();
      });
      fireEvent.click(screen.getByTestId('sync-conflict-close'));
      await waitFor(() => {
        expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
      });

      // Evento online dispara syncNow en useGlobalSync y AppLayout alterna menú / alerta 402
      const beforeOnlinePulls = pullSpy.mock.calls.length;
      await act(async () => {
        window.dispatchEvent(new Event('online'));
      });
      await waitFor(() => {
        expect(pullSpy.mock.calls.length).toBeGreaterThan(beforeOnlinePulls);
      });
      fireEvent.click(screen.getByRole('button', { name: 'Menú' }));
      expect(localStorage.getItem('sidebar_collapsed')).toBe('1');
      act(() => {
        window.dispatchEvent(new CustomEvent(apiModule.SUBSCRIPTION_REQUIRED_EVENT, { detail: { status: 402 } }));
      });
      const subAlert = await screen.findByText(/Tu suscripción está vencida/i);
      expect(subAlert).toBeInTheDocument();
      const closeAlertBtn = subAlert.closest('[role="alert"]')?.querySelector('button');
      if (closeAlertBtn) fireEvent.click(closeAlertBtn);

      // NotificationBell + AssistantDrawer dentro de AppLayout
      fireEvent.click(screen.getAllByLabelText('Notificaciones')[0]);
      expect(await screen.findByText('Sin notificaciones pendientes')).toBeInTheDocument();
      fireEvent.keyDown(screen.getByText('Sin notificaciones pendientes'), { key: 'Escape', code: 'Escape' });
      await waitFor(() => expect(screen.queryByText('Sin notificaciones pendientes')).not.toBeInTheDocument());

      if (!Element.prototype.scrollTo) {
        Element.prototype.scrollTo = vi.fn();
      }
      fireEvent.click(screen.getAllByLabelText('Asistente IA')[0]);
      expect(await screen.findByText('Asistente Omni')).toBeInTheDocument();
      const chatInput = screen.getByPlaceholderText('Escribe tu mensaje…');
      fireEvent.change(chatInput, { target: { value: 'Hola' } });
      fireEvent.keyDown(chatInput, { key: 'Enter', code: 'Enter' });
      fireEvent.keyDown(chatInput, { key: 'Escape', code: 'Escape' });
    }, 15_000);

    it('las rutas de campo (CxC, Despacho, Escáner, Inventario, Ventas) y queryKeys/scannerHardware operan para caché offline', async () => {
      const routeTrees = [cxcRoutes(), despachoRoutes(), escanerRoutes(), inventarioRoutes(), ventasRoutes()];
      const paths: string[] = [];
      const walk = (node: React.ReactNode): void => {
        React.Children.forEach(node, (child) => {
          if (!React.isValidElement(child)) return;
          const props = child.props as { path?: string; children?: React.ReactNode };
          if (typeof props.path === 'string') paths.push(props.path);
          if (props.children) walk(props.children);
        });
      };
      routeTrees.forEach(walk);
      expect(paths).toContain('/cobranza/cuentas');
      expect(paths).toContain('/despacho/portal-conductor');
      expect(paths).toContain('/escaner');
      expect(paths).toContain('/inventario/ajustes');
      expect(paths).toContain('/ventas/pedidos');

      // Todas las fábricas de queryKeys generan llaves deterministas para invalidación/persistencia
      const invokeAllKeys = (obj: Record<string, unknown>) => {
        for (const val of Object.values(obj)) {
          if (typeof val === 'function') {
            const k = (val as (...args: unknown[]) => unknown)('id-1', 'id-2', '2026-01-01');
            expect(Array.isArray(k)).toBe(true);
          } else if (val && typeof val === 'object') {
            invokeAllKeys(val as Record<string, unknown>);
          }
        }
      };
      invokeAllKeys(queryKeysModule as unknown as Record<string, unknown>);

      // Detección y fallback elegante de hardware de escaneo en Web/PWA
      expect(typeof isCameraScanSupported()).toBe('boolean');
      expect(typeof isNfcSupported()).toBe('boolean');
      await expect(readNfcOnce()).rejects.toThrow(/Web NFC/);
      await expect(startCameraScan(document.createElement('video'), 'barcode', vi.fn())).rejects.toThrow(
        /no está soportada/,
      );

      // Simular cámara + BarcodeDetector y NDEFReader con éxito y cancelación
      class FakeDetector {
        detect = vi.fn().mockResolvedValue([{ rawValue: 'CODE-777', format: 'ean_13' }]);
      }
      const trackStop = vi.fn();
      Object.defineProperty(globalThis, 'BarcodeDetector', { value: FakeDetector, configurable: true });
      Object.defineProperty(navigator, 'mediaDevices', {
        value: { getUserMedia: vi.fn().mockResolvedValue({ getTracks: () => [{ stop: trackStop }] }) },
        configurable: true,
      });
      const fakeVideo = document.createElement('video');
      fakeVideo.play = vi.fn().mockResolvedValue(undefined);
      const detected = await new Promise<string>((resolve) => {
        void startCameraScan(fakeVideo, 'barcode', (code) => resolve(code)).then((handle) => {
          setTimeout(() => handle.stop(), 30);
        });
      });
      expect(detected).toBe('CODE-777');

      class FakeNdef {
        listeners = new Map<string, (ev: { serialNumber?: string }) => void>();
        addEventListener = (t: string, cb: (ev: { serialNumber?: string }) => void) => {
          this.listeners.set(t, cb);
        };
        scan = vi.fn().mockImplementation(async () => {
          this.listeners.get('reading')?.({ serialNumber: 'NFC-99' });
        });
      }
      Object.defineProperty(window, 'NDEFReader', { value: FakeNdef, configurable: true });
      expect(await readNfcOnce()).toBe('NFC-99');

      // Cobertura de conciliacionPagosService y useAssistantChat
      vi.spyOn(apiModule, 'get').mockResolvedValue({});
      vi.spyOn(apiModule, 'post').mockResolvedValue({});
      await conciliacionPagosService.obtenerEstadoConciliacionContacto('c-1', 'INGRESO');
      await conciliacionPagosService.sugerirDistribucionPago('p-1', 'CUENTA_POR_COBRAR');
      await conciliacionPagosService.conciliarPagoDocumentos('p-1', { asignaciones: [] }, 'k-1');
      await conciliacionPagosService.crearAsignacionPago(
        { pago: 'p-1', asignaciones: [] },
        'k-2',
      );
      await conciliacionPagosService.revertirAsignacionPago('a-1', 'error', 'k-3');
      await conciliacionPagosService.listarAsignacionesPago({
        pago: 'p-1',
        contacto: 'c-1',
        tipo_documento: 'CUENTA_POR_COBRAR',
        id_documento: 'd-1',
        estado: 'ACTIVA',
        page: 1,
      });

      vi.spyOn(apiModule, 'streamSSE').mockImplementation(async (_u, onEvent) => {
        onEvent({ text: 'Hola ' });
        onEvent({ text: 'mundo' });
      });
      function ChatProbe() {
        const { messages, streaming, error, send, stop, reset } = useAssistantChat();
        return (
          <div>
            <span data-testid="chat-len">{messages.length}</span>
            <span data-testid="chat-text">{messages.map((m) => m.content).join('|')}</span>
            <span data-testid="chat-state">{streaming ? 'on' : 'off'}:{error || ''}</span>
            <button type="button" onClick={() => void send('hola')}>EnviarChat</button>
            <button type="button" onClick={stop}>StopChat</button>
            <button type="button" onClick={reset}>ResetChat</button>
          </div>
        );
      }
      const { unmount } = render(<ChatProbe />);
      fireEvent.click(screen.getByText('EnviarChat'));
      await waitFor(() => expect(screen.getByTestId('chat-text')).toHaveTextContent('hola|Hola mundo'));
      fireEvent.click(screen.getByText('StopChat'));
      fireEvent.click(screen.getByText('ResetChat'));
      expect(screen.getByTestId('chat-len')).toHaveTextContent('0');
      unmount();

      // Cobertura de Markdown, DeviceActionModal y LineasProductoTabla
      const md = [
        '# H1',
        '## H2',
        '### H3',
        'Párrafo **negrita** `inline` [link](https://example.com)',
        '- item a',
        '1. item b',
        '```ts',
        'const x = 1;',
        '```',
        '| Col1 | Col2 |',
        '| --- | --- |',
        '| v1 | v2 |',
      ].join('\n');
      const { unmount: unmountMd } = render(<Markdown>{md}</Markdown>);
      expect(screen.getByText('H1')).toBeInTheDocument();
      unmountMd();

      vi.spyOn(DispositivoService, 'crearCajaFisica').mockResolvedValue({
        success: true,
        mensaje: 'Caja lista',
        sesion: { id_sesion: 's1', caja_fisica: { id_caja_fisica: 'c1', nombre: 'Caja 1' } },
      } as never);
      vi.spyOn(DispositivoService, 'noPreguntarCaja').mockResolvedValue({ success: true, mensaje: 'Omitido' } as never);
      vi.spyOn(DispositivoService, 'abrirSesion').mockResolvedValue({ success: true, mensaje: 'Abierta' } as never);
      const onDone = vi.fn();
      const onClose = vi.fn();
      const { rerender: rerenderDev, unmount: unmountDev } = render(
        <DeviceActionModal
          dispositivoInfo={{
            id_dispositivo: 'd1',
            nombre_dispositivo: 'Terminal POS',
            creado: true,
            accion: 'preguntar_caja',
            mensaje: 'Configura caja',
          }}
          onActionComplete={onDone}
          onClose={onClose}
        />,
      );
      fireEvent.change(screen.getByLabelText('Nombre de la Caja Física'), { target: { value: 'Caja Principal' } });
      fireEvent.change(screen.getByLabelText('Tipo de Caja'), { target: { value: 'MATRIZ' } });
      fireEvent.click(screen.getByRole('button', { name: 'Crear Caja y Abrir Sesión' }));
      await waitFor(() => expect(onDone).toHaveBeenCalled());
      fireEvent.click(screen.getByRole('button', { name: 'No Preguntar Más' }));
      await waitFor(() => expect(onDone).toHaveBeenCalledTimes(2));
      rerenderDev(
        <DeviceActionModal
          dispositivoInfo={{
            id_dispositivo: 'd1',
            nombre_dispositivo: 'Terminal POS',
            creado: false,
            accion: 'abrir_sesion',
            mensaje: 'Abrir',
          }}
          onActionComplete={onDone}
          onClose={onClose}
        />,
      );
      fireEvent.click(screen.getByRole('button', { name: 'Abrir Sesión' }));
      await waitFor(() => expect(onDone).toHaveBeenCalledTimes(3));
      fireEvent.click(screen.getByRole('button', { name: 'Cancelar' }));
      expect(onClose).toHaveBeenCalled();
      unmountDev();

      const { unmount: unmountTab } = render(
        <LineasProductoTabla
          rows={[{ prod: 'Aceite', cant: '2' }]}
          storageKey="test-ola4"
          columns={[
            { key: 'prod', label: 'Producto', always: true, render: (r) => r.prod },
            { key: 'cant', label: 'Cantidad', defaultVisible: true, render: (r) => r.cant },
          ]}
        />,
      );
      fireEvent.click(screen.getByRole('button', { name: /Columnas/i }));
      expect(await screen.findByText('Columnas opcionales')).toBeInTheDocument();
      fireEvent.click(screen.getAllByText('Cantidad').at(-1)!);
      unmountTab();

      // Cobertura de esquemas Zod de ventas (ramas de enum inválido)
      expect(
        notaCreditoVentaSchema.safeParse({
          id_cliente: 'c1',
          fecha_emision: '2026-06-01',
          motivo: 'BAD',
          estado: 'BAD',
          detalles: [],
        }).success,
      ).toBe(false);
      expect(
        notaCreditoFiscalSchema.safeParse({
          id_cliente: 'c1',
          numero_control: 'NC-1',
          fecha_emision: '2026-06-01',
          motivo: 'BAD',
          estado: 'BAD',
          afecta_inventario_fiscal: true,
          detalles: [],
        }).success,
      ).toBe(false);
      expect(
        devolucionVentaSchema.safeParse({
          id_cliente: 'c1',
          fecha_devolucion: '2026-06-01',
          motivo_devolucion: 'BAD',
          estado: 'BAD',
          detalles: [],
        }).success,
      ).toBe(false);

      // Fingerprint de dispositivo con canvas simulado
      const origCreate = document.createElement.bind(document);
      vi.spyOn(document, 'createElement').mockImplementation((tag: string) => {
        const el = origCreate(tag);
        if (tag === 'canvas') {
          (el as HTMLCanvasElement).getContext = vi.fn(() => ({
            textBaseline: 'top',
            font: '',
            fillText: vi.fn(),
          })) as never;
          (el as HTMLCanvasElement).toDataURL = vi.fn(() => 'data:image/png;base64,FP');
        }
        return el;
      });
      const devInfo = getDeviceInfo();
      expect(devInfo.device_fingerprint.length).toBeGreaterThan(0);

      // Cobertura de downloadCsv, useAssistantChat error/reject, NotificationBell con ítems y AppLayout/LineasProductoTabla móvil
      Object.defineProperty(URL, 'createObjectURL', { value: vi.fn(() => 'blob:csv'), configurable: true });
      Object.defineProperty(URL, 'revokeObjectURL', { value: vi.fn(), configurable: true });
      const clickSpy = vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(() => undefined);
      downloadCsv('ola4.csv', ['Col'], [['1']]);
      clickSpy.mockRestore();

      vi.spyOn(apiModule, 'streamSSE').mockRejectedValueOnce(new Error('SSE error'));
      const { unmount: unmountErr } = render(<ChatProbe />);
      fireEvent.click(screen.getByText('EnviarChat'));
      await waitFor(() => expect(screen.getByTestId('chat-state')).toHaveTextContent('off:SSE error'));
      unmountErr();

      Object.defineProperty(window, 'matchMedia', {
        writable: true,
        configurable: true,
        value: vi.fn().mockImplementation((query: string) => ({
          matches: true,
          media: query,
          onchange: null,
          addListener: vi.fn(),
          removeListener: vi.fn(),
          addEventListener: vi.fn(),
          removeEventListener: vi.fn(),
          dispatchEvent: vi.fn(),
        })),
      });
      const { unmount: unmountMobTab } = render(
        <LineasProductoTabla
          rows={[{ prod: 'Aceite', cant: '2' }]}
          storageKey="test-ola4-mob"
          columns={[
            { key: 'prod', label: 'Producto', always: true, render: (r) => r.prod },
            { key: 'cant', label: 'Cantidad', defaultVisible: true, render: (r) => r.cant },
          ]}
        />,
      );
      fireEvent.click(screen.getByRole('button', { name: /Campos/i }));
      expect(await screen.findByText('Columnas opcionales')).toBeInTheDocument();
      fireEvent.click(screen.getAllByText('Cantidad').at(-1)!);
      unmountMobTab();

      vi.spyOn(apiModule, 'fetcher').mockImplementation((url: string) => {
        if (String(url).includes('mis-notificaciones')) {
          return Promise.resolve([
            {
              id_notificacion: 'n-1',
              tipo: 'INFO',
              titulo: 'Sync OK',
              mensaje: 'Catálogo al día',
              leida: false,
              fecha_lectura: null,
              url_accion: '/dashboard',
              fecha_creacion: '2026-06-01T10:00:00Z',
            },
          ]);
        }
        return Promise.resolve({ access: 'jwt-mob' });
      });
      vi.spyOn(apiModule, 'get').mockImplementation((url: string) => {
        if (url === '/auth/profile/') return Promise.resolve(BASE_USER);
        return Promise.resolve([]);
      });
      const qcMob = makeQueryClient();
      const { unmount: unmountMobLayout } = render(
        <QueryClientProvider client={qcMob}>
          <MemoryRouter initialEntries={['/dashboard']}>
            <AuthProvider>
              <Routes>
                <Route element={<AppLayout />}>
                  <Route path="/dashboard" element={<div>MobDash</div>} />
                </Route>
              </Routes>
            </AuthProvider>
          </MemoryRouter>
        </QueryClientProvider>,
      );
      expect(await screen.findByText('MobDash')).toBeInTheDocument();
      fireEvent.click(screen.getByRole('button', { name: 'Menú' }));
      fireEvent.click(screen.getByLabelText('Notificaciones'));
      const notifBtn = await screen.findByText('Sync OK');
      fireEvent.click(notifBtn);
      unmountMobLayout();
    }, 60_000);

    it('api.get no dispara signalLogout ni refresh cuando llega 401 sin token con sesión offline activa y sin red', async () => {
      apiModule.clearAccessToken();
      saveOfflineSessionMeta(BASE_USER, 'emp-a');
      const onUnauth = vi.fn();
      apiModule.setUnauthorizedHandler(onUnauth);

      Object.defineProperty(window.navigator, 'onLine', {
        value: false,
        configurable: true,
      });

      const fetchSpy = vi
        .fn()
        .mockResolvedValue(new Response(JSON.stringify({ detail: 'Unauthorized' }), { status: 401 }));
      vi.stubGlobal('fetch', fetchSpy);

      try {
        await expect(apiModule.get('/cxc/cuentas-por-cobrar/')).rejects.toThrow(
          /Sin conexión — sesión offline activa/,
        );
        expect(onUnauth).not.toHaveBeenCalled();
        expect(fetchSpy).toHaveBeenCalledTimes(1);
        expect(readOfflineSessionMeta()).not.toBeNull();
      } finally {
        apiModule.setUnauthorizedHandler(null);
        vi.unstubAllGlobals();
        Object.defineProperty(window.navigator, 'onLine', {
          value: true,
          configurable: true,
        });
      }
    });

    it('aislamiento multi-tenant fail-closed en domainOutbox, OfflineBanner y syncConflictQueue', async () => {
      // Ítem sin empresaId NO debe filtrarse ni enviarse cuando activeEmpresaId está fijado
      await enqueueDomainOutbox({
        idempotencyKey: '01950000-0000-7000-8000-000000000801',
        domain: 'cxc',
        action: 'cxc_abono',
        empresaId: '',
        endpoint: '/cxc/abonos-cxc/',
        payload: { monto: '5.00' },
        label: 'Huérfano sin tenant',
      });
      await enqueueDomainOutbox({
        idempotencyKey: '01950000-0000-7000-8000-000000000802',
        domain: 'cxc',
        action: 'cxc_abono',
        empresaId: 'emp-a',
        endpoint: '/cxc/abonos-cxc/',
        payload: { monto: '12.00' },
        label: 'Abono Tenant A',
      });

      const pendingA = await listPendingDomainOutbox({ empresaId: 'emp-a' });
      expect(pendingA).toHaveLength(1);
      expect(pendingA.map((i) => i.empresaId)).toEqual(['emp-a']);
      expect(await listPendingDomainOutbox({ empresaId: '' })).toHaveLength(1);

      const postSpy = vi.fn().mockResolvedValue({ ok: true });
      const flushRes = await flushDomainOutbox(postSpy, { empresaId: 'emp-a' });
      expect(flushRes.enviados).toBe(1);
      expect(postSpy).toHaveBeenCalledTimes(1);

      // Conflicto optimista 409 en emp-a no se expone cuando id_empresa es emp-b o ''
      localStorage.setItem('id_empresa', 'emp-a');
      enqueueSyncConflict(
        {
          entity: 'productos',
          id: 'p-iso',
          expected_fecha_actualizacion: '2026-06-01T00:00:00Z',
          cambios: { nombre_producto: 'A' },
        },
        {
          codigo: 'CONFLICTO_VERSION',
          error: 'Conflicto A',
          entity: 'productos',
          id: 'p-iso',
          registro_servidor: { id_producto: 'p-iso', fecha_actualizacion: '2026-06-02T00:00:00Z', activo: true },
        },
      );
      expect(listSyncConflicts('emp-a')).toHaveLength(1);
      expect(listSyncConflicts('emp-b')).toHaveLength(0);
      expect(listSyncConflicts('')).toHaveLength(0);

      // OfflineBanner con id_empresa vacío no desactiva el filtro multi-tenant ni filtra ítems de emp-a
      await enqueueDomainOutbox({
        idempotencyKey: '01950000-0000-7000-8000-000000000803',
        domain: 'cxc',
        action: 'cxc_abono',
        empresaId: 'emp-a',
        endpoint: '/cxc/abonos-cxc/',
        payload: { monto: '99.00' },
        label: 'Pendiente A oculto',
      });
      localStorage.removeItem('id_empresa');
      setOnline(false);

      const qcBanner = makeQueryClient();
      render(
        <QueryClientProvider client={qcBanner}>
          <OfflineBanner />
        </QueryClientProvider>,
      );

      expect(await screen.findByText(/Sin conexión/)).toBeInTheDocument();
      expect(screen.queryByTestId('offline-banner-conflicts')).not.toBeInTheDocument();
      expect(screen.queryByTestId('offline-banner-pending')).not.toBeInTheDocument();
    });
  });
});
