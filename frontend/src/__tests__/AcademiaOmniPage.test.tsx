import { beforeEach, describe, expect, it, vi } from 'vitest';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, Routes } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';

const mockNavigate = vi.fn();

vi.mock('react-router-dom', async () => {
  const actual = await vi.importActual<typeof import('react-router-dom')>('react-router-dom');
  return {
    ...actual,
    useNavigate: () => mockNavigate,
  };
});

vi.mock('../services/api', () => ({
  get: vi.fn(),
  post: vi.fn(),
  patch: vi.fn(),
  fetchBlob: vi.fn(),
}));

vi.mock('../utils/empresa', () => ({ getEmpresaId: () => 'emp-1' }));

import { fetchBlob, get, patch, post } from '../services/api';
import AcademiaOmniPage from '../pages/Academia/AcademiaOmniPage';
import { academiaRoutes } from '../routes/academiaRoutes';
import {
  academiaService,
  calcularDigitoRifModulo11,
  type CatalogoAcademiaResponse,
  type TableroEquipoAcademia,
} from '../services/academiaService';

const catalogoMock: CatalogoAcademiaResponse = {
  empresa_id: 'emp-1',
  nombre_empresa: 'Lubricantes Oriente C.A.',
  modulos_activos: ['academia', 'ventas', 'crm', 'inventario', 'cobranza', 'fiscal'],
  roles_usuario: ['Administrador'],
  puede_gestionar_academia: true,
  configuracion: {
    id_configuracion: 'cfg-1',
    id_empresa: 'emp-1',
    umbral_aprobacion_examen: 85,
    exigir_certificacion_pos: false,
    habilitar_misiones_reales: true,
    activo: true,
  },
  resumen_usuario: {
    puntos_xp_totales: 285,
    certificados_emitidos: 1,
    rutas_disponibles: 4,
    porcentaje_avance_global: 45,
  },
  rutas: [
    {
      codigo: 'ESENCIAL_OMNI',
      titulo: 'Dominio Esencial de Omni ERP',
      subtitulo: 'Navegación modular, multi-empresa y modo Offline-First',
      modulo_asociado: null,
      icono: 'school',
      color_hex: '#1976D2',
      duracion_estimada_min: 20,
      roles_sugeridos: ['todos'],
      lecciones: [
        {
          codigo: 'ESEN_L1_NAVEGACION',
          titulo: 'Lanzador de Micro-Apps y Trimoneda',
          resumen: 'Navegación rápida en Omni ERP.',
          pasos: ['Abrir Aplicaciones (/inicio).', 'Verificar tasa BCV activa.'],
        },
      ],
      simuladores: [
        {
          codigo: 'SIM_ESEN_ATAJOS',
          tipo_simulador: 'SIM_BUSQUEDA_ATAJOS',
          titulo: 'Simulador 1 — Entrenador de Búsqueda y Atajos',
          descripcion: 'Práctica en memoria.',
          puntaje_minimo: 75,
        },
      ],
      misiones: [
        {
          codigo: 'MISION_ESEN_TAREA_O_CONTACTO',
          titulo: 'Misión Día 1 — Crea una Tarea o Contacto',
          instrucciones: 'Crea una tarea real y verifícala.',
          ruta_frontend: '/tareas',
          estado_usuario: {
            codigo_mision: 'MISION_ESEN_TAREA_O_CONTACTO',
            codigo_ruta: 'ESENCIAL_OMNI',
            estado: 'EN_PROGRESO',
            iniciada_en: '2026-12-11T10:00:00Z',
            completada_en: null,
            evidencia: {},
          },
        },
      ],
      total_preguntas_banco: 8,
      disponible_empresa: true,
      recomendada: true,
      progreso: {
        codigo_ruta: 'ESENCIAL_OMNI',
        lecciones_completadas: [],
        simuladores_completados: [],
        misiones_completadas: [],
        porcentaje_avance: 25,
        puntos_xp: 25,
        certificado_emitido: false,
        codigo_certificado: '',
        fecha_certificacion: null,
        puntaje_mejor_examen: 0,
      },
    },
    {
      codigo: 'CAJERO_POS',
      titulo: 'Cajero POS Trimonetario, Pagos Mixtos e IGTF',
      subtitulo: 'Cobro mixto USD + Bs + 3 modos IGTF 3 %',
      modulo_asociado: 'ventas',
      icono: 'point_of_sale',
      color_hex: '#2E7D32',
      duracion_estimada_min: 25,
      roles_sugeridos: ['cajero'],
      lecciones: [],
      simuladores: [
        {
          codigo: 'SIM_POS_COBRO_MIXTO',
          tipo_simulador: 'SIM_POS_IGTF_MIXTO',
          titulo: 'Simulador 2 — Caja POS Multimoneda + IGTF',
          descripcion: 'Cobro mixto en memoria.',
          puntaje_minimo: 80,
        },
      ],
      misiones: [],
      total_preguntas_banco: 8,
      disponible_empresa: true,
      recomendada: true,
      progreso: {
        codigo_ruta: 'CAJERO_POS',
        lecciones_completadas: [],
        simuladores_completados: ['SIM_POS_COBRO_MIXTO'],
        misiones_completadas: [],
        porcentaje_avance: 100,
        puntos_xp: 260,
        certificado_emitido: true,
        codigo_certificado: 'ACAD-EMP1-CAJERO-USR1',
        fecha_certificacion: '2026-12-11T11:00:00Z',
        puntaje_mejor_examen: 100,
      },
    },
    {
      codigo: 'CONTADOR_FISCAL_VE',
      titulo: 'Contabilidad Dual VEN-NIF y SENIAT 360°',
      subtitulo: 'RIF Módulo 11, IVA quincenal, ISLR 1.808 y Reportes IA',
      modulo_asociado: 'fiscal',
      icono: 'receipt_long',
      color_hex: '#0288D1',
      duracion_estimada_min: 30,
      roles_sugeridos: ['contador'],
      lecciones: [],
      simuladores: [
        {
          codigo: 'SIM_FISC_LABORATORIO_SENIAT',
          tipo_simulador: 'SIM_FISCAL_SENIAT',
          titulo: 'Simulador 3 — Laboratorio Fiscal SENIAT',
          descripcion: 'RIF Módulo 11 y retenciones.',
          puntaje_minimo: 80,
        },
      ],
      misiones: [],
      total_preguntas_banco: 8,
      disponible_empresa: true,
      recomendada: true,
      progreso: {
        codigo_ruta: 'CONTADOR_FISCAL_VE',
        lecciones_completadas: [],
        simuladores_completados: [],
        misiones_completadas: [],
        porcentaje_avance: 0,
        puntos_xp: 0,
        certificado_emitido: false,
        codigo_certificado: '',
        fecha_certificacion: null,
        puntaje_mejor_examen: 0,
      },
    },
    {
      codigo: 'ALMACEN_DESPACHO',
      titulo: 'Galpón, Picking Cajas + Unidades y Despacho TMS',
      subtitulo: 'Empaque logístico y devoluciones en puerta',
      modulo_asociado: 'inventario',
      icono: 'local_shipping',
      color_hex: '#00897B',
      duracion_estimada_min: 25,
      roles_sugeridos: ['almacen'],
      lecciones: [],
      simuladores: [
        {
          codigo: 'SIM_ALM_GALPON_FLUJO',
          tipo_simulador: 'SIM_GALPON_FLUJO',
          titulo: 'Simulador 4 — Galpón Cajas + Unidades',
          descripcion: 'Conversión de cajas y flujo.',
          puntaje_minimo: 80,
        },
      ],
      misiones: [],
      total_preguntas_banco: 8,
      disponible_empresa: true,
      recomendada: false,
      progreso: {
        codigo_ruta: 'ALMACEN_DESPACHO',
        lecciones_completadas: [],
        simuladores_completados: [],
        misiones_completadas: [],
        porcentaje_avance: 0,
        puntos_xp: 0,
        certificado_emitido: false,
        codigo_certificado: '',
        fecha_certificacion: null,
        puntaje_mejor_examen: 0,
      },
    },
  ],
};

const tableroMock: TableroEquipoAcademia = {
  empresa_id: 'emp-1',
  nombre_empresa: 'Lubricantes Oriente C.A.',
  configuracion: catalogoMock.configuracion,
  kpis: {
    usuarios_empresa: 4,
    usuarios_activos_academia: 3,
    porcentaje_avance_promedio: 62,
    total_certificados_emitidos: 2,
    rutas_habilitadas: 4,
  },
  rutas_columnas: [
    { codigo: 'ESENCIAL_OMNI', titulo: 'Esencial', modulo_asociado: null },
    { codigo: 'CAJERO_POS', titulo: 'Cajero POS', modulo_asociado: 'ventas' },
  ],
  leaderboard: [
    {
      posicion: 1,
      usuario_id: 'u-1',
      username: 'ana.cajera',
      nombre_completo: 'Ana Gómez',
      puntos_xp_totales: 285,
      certificados_emitidos: 1,
      porcentaje_avance_promedio: 75,
    },
  ],
  matriz_certificacion: [
    {
      usuario_id: 'u-1',
      username: 'ana.cajera',
      nombre_completo: 'Ana Gómez',
      puntos_xp_totales: 285,
      certificados_emitidos: 1,
      porcentaje_avance_promedio: 75,
      rutas: {
        ESENCIAL_OMNI: {
          porcentaje_avance: 50,
          puntos_xp: 25,
          certificado_emitido: false,
          codigo_certificado: '',
          puntaje_mejor_examen: 0,
        },
        CAJERO_POS: {
          porcentaje_avance: 100,
          puntos_xp: 260,
          certificado_emitido: true,
          codigo_certificado: 'ACAD-EMP1-CAJERO-USR1',
          puntaje_mejor_examen: 100,
        },
      },
    },
  ],
};

function renderPage() {
  const qc = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter initialEntries={['/academia']}>
        <AcademiaOmniPage />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

describe('Academia Omni 360 — Servicio, Simuladores Sandbox y Página', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(get).mockImplementation((url: string) => {
      if (url.includes('/academia/equipo/tablero/')) return Promise.resolve(tableroMock);
      return Promise.resolve(catalogoMock);
    });
    vi.mocked(fetchBlob).mockResolvedValue(new Blob(['%PDF-1.4'], { type: 'application/pdf' }));
  });

  it('cubre academiaService, calcularDigitoRifModulo11 y academiaRoutes', async () => {
    expect(calcularDigitoRifModulo11('J', '30543012')).toBe(8);
    expect(calcularDigitoRifModulo11('J', '00002961')).toBe(0);
    expect(calcularDigitoRifModulo11('C', '12345678')).not.toBeNull();
    expect(calcularDigitoRifModulo11('X', '123')).toBeNull();

    vi.mocked(post).mockResolvedValue({ ok: true });
    vi.mocked(patch).mockResolvedValue({ id_configuracion: 'cfg-1' });

    await academiaService.getCatalogo(true);
    expect(get).toHaveBeenCalledWith('/academia/catalogo/?incluir_inactivas=true');

    await academiaService.completarLeccion({
      codigo_ruta: 'ESENCIAL_OMNI',
      codigo_leccion: 'ESEN_L1_NAVEGACION',
    });
    expect(post).toHaveBeenCalledWith('/academia/progreso/completar-leccion/', {
      codigo_ruta: 'ESENCIAL_OMNI',
      codigo_leccion: 'ESEN_L1_NAVEGACION',
    });

    await academiaService.completarSimulador({
      codigo_ruta: 'CAJERO_POS',
      codigo_simulador: 'SIM_POS_COBRO_MIXTO',
      puntaje_obtenido: 100,
    });
    await academiaService.iniciarMision('MISION_ESEN_TAREA_O_CONTACTO');
    await academiaService.verificarMision('MISION_ESEN_TAREA_O_CONTACTO');
    await academiaService.iniciarExamen('ESENCIAL_OMNI');
    await academiaService.responderExamen('ses-1', { respuestas: { '0': 1 } });
    await academiaService.descargarCertificadoPdf('CAJERO_POS');
    await academiaService.getTableroEquipo();
    await academiaService.guardarConfiguracion(
      {
        umbral_aprobacion_examen: 85,
        exigir_certificacion_pos: true,
        habilitar_misiones_reales: true,
      },
      null,
    );
    expect(post).toHaveBeenCalledWith('/academia/configuracion/', {
      umbral_aprobacion_examen: 85,
      exigir_certificacion_pos: true,
      habilitar_misiones_reales: true,
    });

    await academiaService.guardarConfiguracion(
      {
        umbral_aprobacion_examen: 90,
        exigir_certificacion_pos: true,
        habilitar_misiones_reales: true,
      },
      'cfg-1',
    );
    expect(patch).toHaveBeenCalledWith('/academia/configuracion/cfg-1/', {
      umbral_aprobacion_examen: 90,
      exigir_certificacion_pos: true,
      habilitar_misiones_reales: true,
    });

    const routeEl = render(
      <MemoryRouter initialEntries={['/other']}>
        <Routes>{academiaRoutes()}</Routes>
      </MemoryRouter>,
    );
    expect(routeEl.container).toBeTruthy();
  });

  it('completa lecciones, misiones prácticas, examen anti-trampa y descarga certificado PDF', async () => {
    vi.mocked(post).mockImplementation((url: string) => {
      if (url.includes('/completar-leccion/')) {
        return Promise.resolve({
          ...catalogoMock.rutas[0].progreso,
          lecciones_completadas: ['ESEN_L1_NAVEGACION'],
          porcentaje_avance: 40,
          puntos_xp: 50,
        });
      }
      if (url.includes('/misiones/iniciar/')) {
        return Promise.resolve({
          id_mision_usuario: 'm-1',
          codigo_ruta: 'ESENCIAL_OMNI',
          codigo_mision: 'MISION_ESEN_TAREA_O_CONTACTO',
          estado: 'EN_PROGRESO',
          iniciada_en: '2026-12-11T12:00:00Z',
          instrucciones: 'Ir a tareas',
          ruta_frontend: '/tareas',
        });
      }
      if (url.includes('/misiones/verificar/')) {
        return Promise.resolve({
          cumplida: true,
          estado: 'COMPLETADA',
          mensaje: '¡Tarea operativa verificada exitosamente en tu empresa!',
          evidencia: { tipo_entidad: 'tareas.Tarea' },
          progreso: catalogoMock.rutas[0].progreso,
        });
      }
      if (url.includes('/examenes/iniciar/')) {
        return Promise.resolve({
          id_sesion_examen: 'ses-99',
          codigo_ruta: 'ESENCIAL_OMNI',
          titulo_ruta: 'Dominio Esencial de Omni ERP',
          estado: 'EN_CURSO',
          indice_actual: 0,
          total_preguntas: 2,
          umbral_requerido: 85,
          iniciada_en: '2026-12-11T12:00:00Z',
          expira_en: '2026-12-11T12:45:00Z',
          preguntas: [
            {
              indice: 0,
              tema: 'navegacion',
              pregunta: '¿Dónde ves las micro-apps activas?',
              opciones: ['En /inicio', 'En consola SQL'],
            },
            {
              indice: 1,
              tema: 'offline',
              pregunta: '¿Qué protege reintentos en domainOutbox?',
              opciones: ['Idempotency-Key', 'Nada'],
            },
          ],
        });
      }
      if (url.includes('/examenes/ses-99/responder/')) {
        return Promise.resolve({
          id_sesion_examen: 'ses-99',
          codigo_ruta: 'ESENCIAL_OMNI',
          estado: 'APROBADO',
          finalizado: true,
          aprobado: true,
          aciertos: 2,
          total_preguntas: 2,
          puntaje_porcentaje: 100,
          umbral_requerido: 85,
          certificado_emitido: true,
          codigo_certificado: 'ACAD-EMP1-ESENCI-USR1',
          retroalimentacion: [
            { indice: 0, opcion_elegida: 0, es_correcta: true, explicacion: 'Correcto /inicio.' },
            {
              indice: 1,
              opcion_elegida: 0,
              es_correcta: true,
              explicacion: 'Idempotency-Key evita duplicados.',
            },
          ],
          progreso: {
            ...catalogoMock.rutas[0].progreso,
            porcentaje_avance: 100,
            certificado_emitido: true,
            codigo_certificado: 'ACAD-EMP1-ESENCI-USR1',
          },
        });
      }
      return Promise.resolve({});
    });

    renderPage();

    await waitFor(() =>
      expect(screen.getByText('Rutas de Certificación Adaptadas a tu Empresa')).toBeInTheDocument(),
    );

    // Descargar certificado ya emitido en la tarjeta CAJERO_POS
    fireEvent.click(screen.getByRole('button', { name: /ACAD-EMP1-CAJERO-USR1/i }));
    await waitFor(() => expect(fetchBlob).toHaveBeenCalledWith('/academia/certificados/CAJERO_POS/pdf/'));

    // Completar lección en ESENCIAL_OMNI
    fireEvent.click(screen.getByRole('button', { name: /Marcar lección completada/i }));
    await waitFor(() =>
      expect(post).toHaveBeenCalledWith('/academia/progreso/completar-leccion/', {
        codigo_ruta: 'ESENCIAL_OMNI',
        codigo_leccion: 'ESEN_L1_NAVEGACION',
      }),
    );

    // Misiones reales: reiniciar, navegar y verificar
    fireEvent.click(screen.getByRole('tab', { name: /3\. Misiones Prácticas/i }));
    fireEvent.click(screen.getByRole('button', { name: /Reiniciar marca de tiempo/i }));
    await waitFor(() =>
      expect(post).toHaveBeenCalledWith('/academia/misiones/iniciar/', {
        codigo_mision: 'MISION_ESEN_TAREA_O_CONTACTO',
      }),
    );
    fireEvent.click(screen.getByRole('button', { name: /Ir al módulo/i }));
    expect(mockNavigate).toHaveBeenCalledWith('/tareas');
    fireEvent.click(screen.getByRole('button', { name: /Verificar cumplimiento en servidor/i }));
    await waitFor(() =>
      expect(post).toHaveBeenCalledWith('/academia/misiones/verificar/', {
        codigo_mision: 'MISION_ESEN_TAREA_O_CONTACTO',
      }),
    );

    // Examen final anti-trampa paso a paso
    fireEvent.click(screen.getByRole('tab', { name: /4\. Examen Final Anti-Trampa/i }));
    fireEvent.click(screen.getByRole('button', { name: /Iniciar examen oficial anti-trampa/i }));

    await waitFor(() =>
      expect(screen.getByText('¿Dónde ves las micro-apps activas?')).toBeInTheDocument(),
    );
    fireEvent.click(screen.getByLabelText('En /inicio'));
    fireEvent.click(screen.getByRole('button', { name: /Siguiente pregunta/i }));

    await waitFor(() =>
      expect(screen.getByText('¿Qué protege reintentos en domainOutbox?')).toBeInTheDocument(),
    );
    fireEvent.click(screen.getByLabelText('Idempotency-Key'));
    fireEvent.click(screen.getByRole('button', { name: /Enviar y calificar en servidor/i }));

    await waitFor(() =>
      expect(post).toHaveBeenCalledWith('/academia/examenes/ses-99/responder/', {
        respuestas: { '0': 0, '1': 0 },
      }),
    );
    await waitFor(() =>
      expect(screen.getByText(/Resultado Oficial: 100 %/i)).toBeInTheDocument(),
    );
  });

  it('ejecuta los 4 simuladores sandbox en memoria y el tablero gerencial con políticas', async () => {
    vi.mocked(post).mockResolvedValue({
      aprobado: true,
      validacion: { verificado_servidor: true },
      progreso: catalogoMock.rutas[0].progreso,
    });
    vi.mocked(patch).mockResolvedValue(catalogoMock.configuracion);

    renderPage();
    await waitFor(() =>
      expect(screen.getByText('Rutas de Certificación Adaptadas a tu Empresa')).toBeInTheDocument(),
    );

    // Simulador 1 (ESENCIAL_OMNI): primero intento incompleto (warning), luego filtro exacto?
    fireEvent.click(screen.getByRole('tab', { name: /2\. Simulador Sandbox/i }));
    fireEvent.click(
      screen.getByRole('button', { name: /Validar simulador de búsqueda y atajos/i }),
    );
    expect(screen.getByText(/Filtra únicamente la factura FISCAL/i)).toBeInTheDocument();

    // Simulador 2 (CAJERO_POS — valores por defecto válidos: 60 USD + 2000 Bs, IGTF 1.80, vuelto 10.00)
    fireEvent.click(screen.getByText('Cajero POS Trimonetario, Pagos Mixtos e IGTF'));
    fireEvent.click(screen.getByRole('button', { name: /Validar cobro mixto e IGTF/i }));
    await waitFor(() =>
      expect(post).toHaveBeenCalledWith(
        '/academia/progreso/completar-simulador/',
        expect.objectContaining({
          codigo_ruta: 'CAJERO_POS',
          codigo_simulador: 'SIM_POS_COBRO_MIXTO',
          puntaje_obtenido: 100,
        }),
      ),
    );

    // Simulador 3 (CONTADOR_FISCAL_VE — RIF J-30543012-5 + retención $12 + neto $104)
    fireEvent.click(screen.getByText('Contabilidad Dual VEN-NIF y SENIAT 360°'));
    fireEvent.click(screen.getByRole('button', { name: /Validar RIF Módulo 11 y retenciones/i }));
    await waitFor(() =>
      expect(post).toHaveBeenCalledWith(
        '/academia/progreso/completar-simulador/',
        expect.objectContaining({
          codigo_ruta: 'CONTADOR_FISCAL_VE',
          codigo_simulador: 'SIM_FISC_LABORATORIO_SENIAT',
        }),
      ),
    );

    // Simulador 4 (ALMACEN_DESPACHO — 53 und / 12 = 4 cajas + 5 sueltas)
    fireEvent.click(screen.getByText('Galpón, Picking Cajas + Unidades y Despacho TMS'));
    fireEvent.click(
      screen.getByRole('button', { name: /Validar picking Cajas \+ Unidades y flujo TMS/i }),
    );
    await waitFor(() =>
      expect(post).toHaveBeenCalledWith(
        '/academia/progreso/completar-simulador/',
        expect.objectContaining({
          codigo_ruta: 'ALMACEN_DESPACHO',
          codigo_simulador: 'SIM_ALM_GALPON_FLUJO',
        }),
      ),
    );

    // Pestaña Gerencial: Progreso del Equipo & Políticas
    fireEvent.click(screen.getByRole('tab', { name: /Progreso del Equipo & Políticas/i }));
    await waitFor(() =>
      expect(screen.getByText('Leaderboard del Equipo por XP')).toBeInTheDocument(),
    );
    expect(screen.getAllByText(/Ana Gómez/i).length).toBeGreaterThan(0);

    fireEvent.click(
      screen.getByLabelText(/Exigir certificación CAJERO_POS antes de abrir sesión de caja POS/i),
    );
    fireEvent.click(screen.getByRole('button', { name: /Guardar políticas/i }));
    await waitFor(() =>
      expect(patch).toHaveBeenCalledWith(
        '/academia/configuracion/cfg-1/',
        expect.objectContaining({ exigir_certificacion_pos: true }),
      ),
    );
  });
});
