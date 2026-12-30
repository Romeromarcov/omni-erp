/**
 * TEST-6 — Test de hook con MSW (red real, sin mockear services/api).
 *
 * `useEmpresas` → `fetchEmpresas` (services/empresas.ts) → `get` (services/api.ts)
 * → `fetch` interceptado por MSW. Verifica el camino completo de datos: el hook
 * no se mockea; la única frontera falsa es la respuesta HTTP.
 */
import { describe, it, expect } from 'vitest';
import { renderHook, waitFor } from '@testing-library/react';
import React from 'react';
import { http, HttpResponse } from 'msw';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { useEmpresas } from '../hooks/useEmpresas';
import { fetchRoles } from '../services/roles';
import { fetchUsuarioRoles } from '../services/usuarioRoles';
import { server } from '../test/server';
import { apiUrl } from '../test/handlers';

function wrapper({ children }: { children: React.ReactNode }) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return <QueryClientProvider client={client}>{children}</QueryClientProvider>;
}

describe('useEmpresas (MSW)', () => {
  it('carga las empresas desde el endpoint real /core/empresas/', async () => {
    const { result } = renderHook(() => useEmpresas(), { wrapper });

    expect(result.current.isLoading).toBe(true);
    await waitFor(() => expect(result.current.isSuccess).toBe(true));

    expect(result.current.data).toHaveLength(1);
    expect(result.current.data?.[0].nombre_comercial).toBe('Demo');
    expect(result.current.data?.[0].id_empresa).toBe('emp-1');
  });

  it('desempaqueta respuesta paginada DRF {count, results} en /core/empresas/', async () => {
    server.use(
      http.get(apiUrl('/core/empresas/'), () =>
        HttpResponse.json({
          count: 2,
          next: null,
          previous: null,
          results: [
            { id_empresa: 'emp-1', nombre_legal: 'Innova C.A.', nombre_comercial: 'Innova', identificador_fiscal: 'J-50290185-0', email_contacto: 'a@b.com', activo: true, fecha_registro: '2026-01-01' },
            { id_empresa: 'emp-2', nombre_legal: 'Tapinnova C.A.', nombre_comercial: 'Tapinnova', identificador_fiscal: '', email_contacto: '', activo: true, fecha_registro: '2026-01-02' },
          ],
        }),
      ),
    );

    const { result } = renderHook(() => useEmpresas(), { wrapper });

    await waitFor(() => expect(result.current.isSuccess).toBe(true));
    expect(Array.isArray(result.current.data)).toBe(true);
    expect(result.current.data).toHaveLength(2);
    expect(result.current.data?.[1].nombre_comercial).toBe('Tapinnova');
  });

  it('desempaqueta respuestas paginadas DRF en fetchRoles y fetchUsuarioRoles', async () => {
    server.use(
      http.get(apiUrl('/core/roles/'), () =>
        HttpResponse.json({
          count: 1,
          next: null,
          previous: null,
          results: [{ id_rol: 'rol-1', nombre_rol: 'Admin', descripcion: 'Admin', activo: true }],
        }),
      ),
      http.get(apiUrl('/core/usuario_roles/'), () =>
        HttpResponse.json({
          count: 1,
          next: null,
          previous: null,
          results: [{ id_usuario_rol: 'ur-1', id_usuario: 'u-1', id_rol: 'rol-1', fecha_asignacion: '2026-01-01', id_rol_nombre: 'Admin' }],
        }),
      ),
    );

    const roles = await fetchRoles();
    const uRoles = await fetchUsuarioRoles('u-1');
    expect(roles).toHaveLength(1);
    expect(roles[0].nombre_rol).toBe('Admin');
    expect(uRoles).toHaveLength(1);
    expect(uRoles[0].id_rol_nombre).toBe('Admin');
  });

  it('propaga el error cuando el backend responde 500', async () => {
    server.use(
      http.get(apiUrl('/core/empresas/'), () =>
        HttpResponse.json({ error: 'boom' }, { status: 500 }),
      ),
    );

    const { result } = renderHook(() => useEmpresas(), { wrapper });

    await waitFor(() => expect(result.current.isError).toBe(true));
    expect(result.current.data).toBeUndefined();
  });
});
