import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import {
  get,
  post,
  setAccessToken,
  clearAccessToken,
  setUnauthorizedHandler,
} from '../services/api';
import {
  upsertSyncedCatalogRecords,
  listSyncedCatalogRecords,
  setSyncCursor,
  getSyncCursor,
  clearSyncedCatalogStore,
  hydrateSyncedCatalogStore,
  flushSyncedCatalogPersistence,
  resetSyncedCatalogDBForTests,
} from '../lib/syncCatalogStore';
import {
  createIdbOutboxStorage,
  resetDomainOutboxStorageForTests,
  enqueueDomainOutbox,
  listDomainOutboxItems,
  flushDomainOutbox,
  discardDomainOutboxItem,
  retryDomainOutboxItem,
  clearDomainOutbox,
} from '../lib/domainOutbox';

interface FakeStoreTx {
  store: {
    put: (val: unknown, key: string) => Promise<void>;
    delete: (key: string) => Promise<void>;
    clear: () => Promise<void>;
  };
  done: Promise<void>;
}

interface FakeIdbDatabase {
  objectStoreNames: { contains: (name: string) => boolean };
  createObjectStore: (name: string) => void;
  get: (store: string, key: string) => Promise<unknown>;
  put: (store: string, val: unknown, key: string) => Promise<void>;
  delete: (store: string, key: string) => Promise<void>;
  clear: (store: string) => Promise<void>;
  getAll: (store: string) => Promise<unknown[]>;
  getAllKeys: (store: string) => Promise<string[]>;
  transaction: (store: string, mode: string) => FakeStoreTx;
}

const fakeDatabases = new Map<string, Map<string, Map<string, unknown>>>();

function openFakeDB(
  name: string,
  _version?: number,
  options?: { upgrade?: (db: FakeIdbDatabase) => void },
): Promise<FakeIdbDatabase> {
  let stores = fakeDatabases.get(name);
  if (!stores) {
    stores = new Map<string, Map<string, unknown>>();
    fakeDatabases.set(name, stores);
  }
  const ensureStore = (storeName: string): Map<string, unknown> => {
    let st = stores.get(storeName);
    if (!st) {
      st = new Map<string, unknown>();
      stores.set(storeName, st);
    }
    return st;
  };
  const db: FakeIdbDatabase = {
    objectStoreNames: {
      contains: (storeName: string) => stores.has(storeName),
    },
    createObjectStore: (storeName: string) => {
      ensureStore(storeName);
    },
    get: async (storeName: string, key: string) => ensureStore(storeName).get(key),
    put: async (storeName: string, val: unknown, key: string) => {
      ensureStore(storeName).set(key, structuredClone(val));
    },
    delete: async (storeName: string, key: string) => {
      ensureStore(storeName).delete(key);
    },
    clear: async (storeName: string) => {
      ensureStore(storeName).clear();
    },
    getAll: async (storeName: string) =>
      [...ensureStore(storeName).values()].map((v) => structuredClone(v)),
    getAllKeys: async (storeName: string) => [...ensureStore(storeName).keys()],
    transaction: (storeName: string) => {
      const st = ensureStore(storeName);
      return {
        store: {
          put: async (val: unknown, key: string) => {
            st.set(key, structuredClone(val));
          },
          delete: async (key: string) => {
            st.delete(key);
          },
          clear: async () => {
            st.clear();
          },
        },
        done: Promise.resolve(),
      };
    },
  };
  if (options?.upgrade) {
    options.upgrade(db);
  }
  return Promise.resolve(db);
}

vi.mock('idb', () => ({
  openDB: (
    name: string,
    version?: number,
    options?: { upgrade?: (db: FakeIdbDatabase) => void },
  ) => openFakeDB(name, version, options),
}));

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  });
}

describe('Ola F2 — Multi-Empresa X-Empresa-ID en api.ts ([A2-P0-3])', () => {
  beforeEach(() => {
    localStorage.clear();
    clearAccessToken();
    setUnauthorizedHandler(null);
    vi.restoreAllMocks();
  });

  afterEach(() => {
    localStorage.clear();
    clearAccessToken();
    setUnauthorizedHandler(null);
  });

  it('inyecta X-Empresa-ID automáticamente cuando id_empresa está seleccionada en sesión', async () => {
    localStorage.setItem('id_empresa', '11111111-2222-3333-4444-555555555555');
    setAccessToken('jwt-token-activo');
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse({ results: [] }));
    vi.stubGlobal('fetch', fetchMock);

    await get('/ventas/pedidos/');

    const [, init] = fetchMock.mock.calls[0] as [string, RequestInit];
    const headers = init.headers as Record<string, string>;
    expect(headers['X-Empresa-ID']).toBe('11111111-2222-3333-4444-555555555555');
    expect(headers.Authorization).toBe('Bearer jwt-token-activo');
  });

  it('no inyecta X-Empresa-ID cuando no hay empresa activa ni en endpoints de intercambio de credenciales', async () => {
    setAccessToken('jwt-token-activo');
    const fetchMock = vi.fn().mockImplementation(() => Promise.resolve(jsonResponse({ ok: true })));
    vi.stubGlobal('fetch', fetchMock);

    await get('/ventas/pedidos/');
    const [, initSinEmpresa] = fetchMock.mock.calls[0] as [string, RequestInit];
    expect((initSinEmpresa.headers as Record<string, string>)['X-Empresa-ID']).toBeUndefined();

    localStorage.setItem('id_empresa', 'aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee');
    await post('/auth/login/', { username: 'u', password: 'p' });
    const [, initLogin] = fetchMock.mock.calls[1] as [string, RequestInit];
    expect((initLogin.headers as Record<string, string>)['X-Empresa-ID']).toBeUndefined();
  });

  it('respeta override explícito de x-empresa-id pasado por el llamador', async () => {
    localStorage.setItem('id_empresa', '11111111-1111-1111-1111-111111111111');
    setAccessToken('jwt-token-activo');
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse({ ok: true }));
    vi.stubGlobal('fetch', fetchMock);

    await get('/sync/pull/?entidad=productos', {
      headers: { 'X-Empresa-ID': '22222222-2222-2222-2222-222222222222' },
    });

    const [, init] = fetchMock.mock.calls[0] as [string, RequestInit];
    const headers = init.headers as Record<string, string>;
    expect(headers['x-empresa-id']).toBe('22222222-2222-2222-2222-222222222222');
    expect(headers['X-Empresa-ID']).toBeUndefined();
  });
});

describe('Ola F2 — syncCatalogStore persistido en IndexedDB ([A2-P1-3])', () => {
  const EMP_A = 'emp-aaa-111';
  const EMP_B = 'emp-bbb-222';

  beforeEach(() => {
    fakeDatabases.clear();
    localStorage.clear();
    vi.stubGlobal('indexedDB', {});
    resetSyncedCatalogDBForTests();
    clearSyncedCatalogStore();
  });

  afterEach(async () => {
    await flushSyncedCatalogPersistence();
    vi.unstubAllGlobals();
    fakeDatabases.clear();
    localStorage.clear();
  });

  it('persiste catálogos y cursores en IndexedDB sin dejar payload pesado en localStorage e hidrata tras reinicio', async () => {
    upsertSyncedCatalogRecords(EMP_A, 'productos', [
      {
        id_producto: 'p-1',
        nombre: 'Aceite 20W50',
        activo: true,
        fecha_actualizacion: '2026-12-14T10:00:00Z',
      },
      {
        id_producto: 'p-2',
        nombre: 'Filtro Aire',
        activo: true,
        fecha_actualizacion: '2026-12-14T10:00:00Z',
      },
    ]);
    upsertSyncedCatalogRecords(EMP_B, 'productos', [
      {
        id_producto: 'p-9',
        nombre: 'Bujía B',
        activo: true,
        fecha_actualizacion: '2026-12-14T10:00:00Z',
      },
    ]);
    setSyncCursor(EMP_A, 'productos', '2026-12-14T10:00:00Z');
    await flushSyncedCatalogPersistence();

    expect(localStorage.getItem(`omni_sync_catalog_v1:${EMP_A}:productos`)).toBeNull();

    const idbStore = fakeDatabases.get('omni-erp-sync-catalog')?.get('catalogs');
    expect(idbStore?.get(`omni_sync_catalog_v1:${EMP_A}:productos`)).toHaveLength(2);

    // Simular recarga limpia en memoria conservando IndexedDB subyacente
    const savedDb = fakeDatabases.get('omni-erp-sync-catalog');
    const catalogsCopy = new Map(savedDb?.get('catalogs') ?? []);
    const cursorsCopy = new Map(savedDb?.get('cursors') ?? []);
    clearSyncedCatalogStore();
    await flushSyncedCatalogPersistence();
    localStorage.clear();

    savedDb?.set('catalogs', catalogsCopy);
    savedDb?.set('cursors', cursorsCopy);
    resetSyncedCatalogDBForTests();

    await hydrateSyncedCatalogStore(EMP_A);
    expect(listSyncedCatalogRecords(EMP_A, 'productos')).toHaveLength(2);
    expect(getSyncCursor(EMP_A, 'productos')).toBe('2026-12-14T10:00:00Z');
    // Empresa B no fue hidratada aún cuando se filtró por EMP_A
    expect(listSyncedCatalogRecords(EMP_B, 'productos')).toHaveLength(0);

    await hydrateSyncedCatalogStore();
    expect(listSyncedCatalogRecords(EMP_B, 'productos')).toHaveLength(1);

    // Limpieza selectiva por tenant preserva el otro tenant en IndexedDB
    clearSyncedCatalogStore(EMP_A);
    await flushSyncedCatalogPersistence();
    expect(listSyncedCatalogRecords(EMP_A, 'productos')).toHaveLength(0);
    expect(listSyncedCatalogRecords(EMP_B, 'productos')).toHaveLength(1);
  });
});

describe('Ola F2 — domainOutbox registros por clave en IndexedDB + Web Locks multi-pestaña ([A2-P1-3])', () => {
  const EMP_A = 'emp-outbox-a';

  beforeEach(async () => {
    fakeDatabases.clear();
    localStorage.clear();
    vi.stubGlobal('indexedDB', {});
    resetDomainOutboxStorageForTests(createIdbOutboxStorage());
    await clearDomainOutbox();
  });

  afterEach(async () => {
    Reflect.deleteProperty(navigator, 'locks');
    await clearDomainOutbox();
    vi.unstubAllGlobals();
    fakeDatabases.clear();
    resetDomainOutboxStorageForTests();
  });

  it('almacena cada operación bajo su propio idempotencyKey en IndexedDB y migra blob legado cola_v1', async () => {
    const legacyDb = await openFakeDB('omni-erp-domain-outbox', 2, {
      upgrade(db) {
        if (!db.objectStoreNames.contains('entries')) db.createObjectStore('entries');
      },
    });
    await legacyDb.put(
      'entries',
      [
        {
          idempotencyKey: 'legacy-key-001',
          domain: 'pos',
          action: 'venta_pos',
          empresaId: EMP_A,
          endpoint: '/sync/push/ventas/',
          method: 'POST',
          payload: { total: '25.00' },
          createdAt: 1000,
          estado: 'PENDIENTE',
          attempts: 0,
        },
      ],
      'cola_v1',
    );
    resetDomainOutboxStorageForTests(createIdbOutboxStorage());

    await enqueueDomainOutbox({
      idempotencyKey: 'new-key-002',
      domain: 'cxc',
      action: 'abono_cxc',
      empresaId: EMP_A,
      endpoint: '/cuentas-por-cobrar/abonos/',
      payload: { monto: '10.00' },
      createdAt: 2000,
    });

    const entriesMap = fakeDatabases.get('omni-erp-domain-outbox')?.get('entries');
    expect(entriesMap?.has('cola_v1')).toBe(false);
    expect(entriesMap?.has('legacy-key-001')).toBe(true);
    expect(entriesMap?.has('new-key-002')).toBe(true);

    const items = await listDomainOutboxItems({ empresaId: EMP_A });
    expect(items.map((i) => i.idempotencyKey)).toEqual(['legacy-key-001', 'new-key-002']);

    // Ciclo conflicto 409 -> retry -> discard sobre registro individual
    const poster409 = vi.fn().mockRejectedValueOnce(
      Object.assign(new Error(JSON.stringify({ detail: 'Conflicto', codigo: 'DUP' })), {
        status: 409,
      }),
    );
    poster409.mockResolvedValueOnce({ ok: true });

    const res1 = await flushDomainOutbox(poster409, { empresaId: EMP_A });
    expect(res1.conflictos).toBe(1);
    expect(res1.enviados).toBe(1);

    await retryDomainOutboxItem('legacy-key-001');
    const afterRetry = await listDomainOutboxItems({ empresaId: EMP_A });
    expect(afterRetry.find((x) => x.idempotencyKey === 'legacy-key-001')?.estado).toBe('PENDIENTE');

    await discardDomainOutboxItem('legacy-key-001');
    expect(entriesMap?.has('legacy-key-001')).toBe(false);
  });

  it('coordina escrituras y flush concurrentes mediante navigator.locks sin perder operaciones entre pestañas', async () => {
    const lockCalls: string[] = [];
    const lockChains = new Map<string, Promise<void>>();
    const requestLock = vi.fn(
      <T>(name: string, callback: () => Promise<T>): Promise<T> => {
        lockCalls.push(name);
        const prev = lockChains.get(name) ?? Promise.resolve();
        const run = prev.then(callback, callback);
        lockChains.set(
          name,
          run.then(
            () => undefined,
            () => undefined,
          ),
        );
        return run;
      },
    );
    Object.defineProperty(navigator, 'locks', {
      configurable: true,
      value: { request: requestLock },
    });

    await Promise.all([
      enqueueDomainOutbox({
        idempotencyKey: 'tab-a-key',
        domain: 'pos',
        action: 'venta',
        empresaId: EMP_A,
        endpoint: '/sync/push/ventas/',
        payload: { tab: 'A' },
        createdAt: 100,
      }),
      enqueueDomainOutbox({
        idempotencyKey: 'tab-b-key',
        domain: 'pos',
        action: 'venta',
        empresaId: EMP_A,
        endpoint: '/sync/push/ventas/',
        payload: { tab: 'B' },
        createdAt: 101,
      }),
    ]);

    const items = await listDomainOutboxItems({ empresaId: EMP_A });
    expect(items.map((i) => i.idempotencyKey)).toEqual(['tab-a-key', 'tab-b-key']);
    expect(lockCalls).toContain('omni-domain-outbox');

    const poster = vi.fn().mockResolvedValue({ id_nota_venta: 'nv-1' });
    const flushRes = await flushDomainOutbox(poster, { empresaId: EMP_A });
    expect(flushRes.enviados).toBe(2);
    expect(lockCalls).toContain('omni-domain-outbox-flush');
  });
});
