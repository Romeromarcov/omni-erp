import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';

const loginMock = vi.fn();
const navigateMock = vi.fn();

vi.mock('../contexts/AuthContext', () => ({
  useAuth: () => ({ login: loginMock }),
}));

vi.mock('react-router-dom', async (importOriginal) => {
  const actual = await importOriginal<typeof import('react-router-dom')>();
  return { ...actual, useNavigate: () => navigateMock };
});

vi.mock('../services/saasService', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../services/saasService')>();
  return { ...actual, signup: vi.fn() };
});

import { signup } from '../services/saasService';
import SignupPage from '../pages/Core/Signup/SignupPage';

function renderPage() {
  return render(
    <MemoryRouter>
      <SignupPage />
    </MemoryRouter>,
  );
}

describe('SignupPage', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('renderiza el formulario de registro', () => {
    renderPage();
    expect(screen.getByText(/crea tu cuenta/i)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /crear cuenta y empezar/i })).toBeInTheDocument();
  });

  it('rechaza contraseñas menores de 12 caracteres alineado con PASSWORD_MIN_LENGTH del backend', async () => {
    renderPage();
    fireEvent.change(screen.getByLabelText(/nombre legal/i), { target: { value: 'Prospecto SA' } });
    fireEvent.change(screen.getByLabelText(/^usuario/i), { target: { value: 'admin' } });
    fireEvent.change(screen.getByLabelText(/^email/i), { target: { value: 'a@b.com' } });
    fireEvent.change(screen.getByLabelText(/^contraseña/i), { target: { value: 'Clave10chr' } });
    fireEvent.change(screen.getByLabelText(/confirmar contraseña/i), { target: { value: 'Clave10chr' } });

    fireEvent.click(screen.getByRole('button', { name: /crear cuenta y empezar/i }));

    await waitFor(() => {
      expect(screen.getByText(/al menos 12 caracteres/i)).toBeInTheDocument();
    });
    expect(signup).not.toHaveBeenCalled();
  });

  it('valida que las contraseñas coincidan antes de llamar al backend', async () => {
    renderPage();
    fireEvent.change(screen.getByLabelText(/nombre legal/i), { target: { value: 'Prospecto SA' } });
    fireEvent.change(screen.getByLabelText(/^usuario/i), { target: { value: 'admin' } });
    fireEvent.change(screen.getByLabelText(/^email/i), { target: { value: 'a@b.com' } });
    fireEvent.change(screen.getByLabelText(/^contraseña/i), { target: { value: 'ContraseñaSegura123' } });
    fireEvent.change(screen.getByLabelText(/confirmar contraseña/i), { target: { value: 'otra-distinta' } });

    fireEvent.click(screen.getByRole('button', { name: /crear cuenta y empezar/i }));

    await waitFor(() => {
      expect(screen.getByText(/no coinciden/i)).toBeInTheDocument();
    });
    expect(signup).not.toHaveBeenCalled();
  });

  it('envía el registro con país y perfil, guarda id_empresa y redirige a /onboarding', async () => {
    localStorage.removeItem('id_empresa');
    vi.mocked(signup).mockResolvedValue({
      empresa_id: 'e1', usuario_id: 'u1', username: 'admin', suscripcion_id: 's1',
      plan: 'Free', estado: 'TRIAL', trial_fin: '2026-07-07',
      codigo_pais: 'CO', perfil_operativo: 'MICROAPP_STANDALONE',
    });
    loginMock.mockResolvedValue(null);
    renderPage();

    fireEvent.change(screen.getByLabelText(/nombre legal/i), { target: { value: 'Prospecto SA' } });
    fireEvent.mouseDown(screen.getByLabelText(/^país/i));
    fireEvent.click(await screen.findByRole('option', { name: /Colombia/i }));
    fireEvent.mouseDown(screen.getByLabelText(/perfil operativo/i));
    fireEvent.click(await screen.findByRole('option', { name: /Microapp \/ POS Standalone/i }));
    fireEvent.change(screen.getByLabelText(/^usuario/i), { target: { value: 'admin' } });
    fireEvent.change(screen.getByLabelText(/^email/i), { target: { value: 'a@b.com' } });
    fireEvent.change(screen.getByLabelText(/^contraseña/i), { target: { value: 'ContraseñaSegura123' } });
    fireEvent.change(screen.getByLabelText(/confirmar contraseña/i), { target: { value: 'ContraseñaSegura123' } });

    fireEvent.click(screen.getByRole('button', { name: /crear cuenta y empezar/i }));

    await waitFor(() => {
      expect(signup).toHaveBeenCalledWith(
        expect.objectContaining({
          empresa_nombre_legal: 'Prospecto SA',
          codigo_pais: 'CO',
          perfil_operativo: 'MICROAPP_STANDALONE',
        }),
      );
      expect(localStorage.getItem('id_empresa')).toBe('e1');
      expect(loginMock).toHaveBeenCalledWith('admin', 'ContraseñaSegura123');
      expect(navigateMock).toHaveBeenCalledWith('/onboarding');
    });
  });
});
