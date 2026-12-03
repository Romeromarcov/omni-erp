import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, Routes } from 'react-router-dom';

const uuidV7 = '0195f8d0-1234-7abc-8000-000000000042';
const empresaUuid = '0195f8d0-1234-7abc-8000-000000000099';

const capturedProps: Array<{ userId: unknown; empresa: unknown }> = [];

vi.mock('../services/session', () => ({
  getSessionUser: () => ({
    id: uuidV7,
    username: 'founder',
    email: 'founder@test.com',
    first_name: 'Ada',
    last_name: 'Lovelace',
    is_staff: false,
    es_superusuario_omni: false,
    empresas: [{ id_empresa: empresaUuid, nombre_legal: 'Empresa Demo' }],
    sucursales: [{ id_sucursal: 's1', nombre: 'Principal' }],
  }),
  getSessionRoles: () => [{ id: 1, name: 'Administrador' }],
}));

vi.mock('../pages/Core/Login/DashboardUserPage', () => ({
  default: (props: { user: { id: unknown; first_name: string }; empresa: unknown }) => {
    capturedProps.push({ userId: props.user.id, empresa: props.empresa });
    return (
      <div data-testid="dashboard-user-mock">
        id={String(props.user.id)} nombre={props.user.first_name}
      </div>
    );
  },
}));

import { coreRoutes } from '../routes/coreRoutes';

describe('coreRoutes DashboardRoute UUIDv7 handling', () => {
  beforeEach(() => {
    capturedProps.length = 0;
    localStorage.setItem('id_empresa', empresaUuid);
  });

  it('pasa el UUIDv7 completo como string a DashboardUserPage (sin Number() -> NaN)', async () => {
    render(
      <MemoryRouter initialEntries={['/dashboard']}>
        <Routes>{coreRoutes()}</Routes>
      </MemoryRouter>,
    );

    await waitFor(() => {
      expect(screen.getByTestId('dashboard-user-mock')).toBeInTheDocument();
    });
    expect(capturedProps[0].userId).toBe(uuidV7);
    expect(typeof capturedProps[0].userId).toBe('string');
  });
});
