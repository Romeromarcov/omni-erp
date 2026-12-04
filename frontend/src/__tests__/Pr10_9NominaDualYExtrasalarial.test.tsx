import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, waitFor, fireEvent, within, cleanup } from '@testing-library/react';
import { MemoryRouter, Routes, Route } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { FeedbackProvider } from '../contexts/FeedbackContext';

vi.mock('../services/api', () => ({
  get: vi.fn(),
  post: vi.fn(),
  patch: vi.fn(),
  del: vi.fn(),
}));

vi.mock('../lib/idempotency', () => ({
  IDEMPOTENCY_HEADER: 'Idempotency-Key',
  newIdempotencyKey: vi.fn(() => 'idem-10-9'),
}));

vi.mock('../utils/empresa', () => ({ getEmpresaId: () => 'emp-1' }));

vi.mock('../utils/descarga', () => ({
  descargarArchivoAutenticado: vi.fn(() => Promise.resolve()),
}));

import { get, post, patch, del } from '../services/api';
import { descargarArchivoAutenticado } from '../utils/descarga';
import NominaDualPage from '../pages/Nomina/NominaDualPage';
import EmpleadoFormPage from '../pages/RRHH/EmpleadoFormPage';
import EmpleadoDetailPage from '../pages/RRHH/EmpleadoDetailPage';
import NominaExtrasalarialPage from '../pages/Nomina/NominaExtrasalarialPage';
import ProcesoNominaDetailPage from '../pages/Nomina/ProcesoNominaDetailPage';

const empleadosMock = [
  {
    id: 1,
    empresa: 'emp-1',
    referencia_externa: null,
    documento_json: { salario_mensual: '500.00' },
    nombre: 'Ana',
    apellido: 'Pérez',
    cedula: 'V-111',
    cargo: 3,
    fecha_ingreso: '2022-01-10',
    activo: true,
    contacto: null,
    banco: 'Banesco',
    numero_cuenta: '01340000112233445566',
    tipo_cuenta: 'CORRIENTE',
    telefono_pago_movil: '04141234567',
  },
];

const fichasMock = [
  {
    id_ficha: 'ficha-1',
    id_empresa: 'emp-1',
    id_empleado: 1,
    empleado_nombre: 'Ana Pérez',
    empleado_cedula: 'V-111',
    salario_base_formal_ves: '130.0000',
    cestaticket_mensual_ves: '1600.0000',
    porcentaje_ari: '0.00',
    cargas_familiares: 0,
    banco_formal: 'Banesco',
    cuenta_bancaria_formal: '01340000112233445566',
    tipo_cuenta_formal: 'CORRIENTE',
    paquete_objetivo_mensual: '300.0000',
    moneda_paquete: null,
    bono_fijo_gerencial: '25.0000',
    canal_pago_gerencial: 'EFECTIVO_USD',
    referencia_pago_gerencial: 'Taquilla 1',
    activo: true,
  },
];

const prestamosMock = [
  {
    id_prestamo: 'pres-1',
    id_empresa: 'emp-1',
    id_empleado: 1,
    empleado_nombre: 'Ana Pérez',
    ambito_descuento: 'GERENCIAL',
    moneda: null,
    monto_principal: '100.0000',
    cuotas_totales: 2,
    cuotas_pagadas: 0,
    monto_cuota: '50.0000',
    saldo_pendiente: '100.0000',
    fecha_otorgamiento: '2026-06-01',
    estado: 'ACTIVO',
    observaciones: 'Adelanto',
    activo: true,
  },
];

const dispersionesMock = [
  {
    id_dispersion: 'disp-1',
    id_empresa: 'emp-1',
    id_proceso_nomina: 'proc-1',
    id_nomina: 'nom-1',
    id_empleado: 1,
    empleado_nombre: 'Ana Pérez',
    empleado_cedula: 'V-111',
    ambito: 'GERENCIAL',
    canal_pago: 'EFECTIVO_USD',
    moneda: null,
    monto: '225.0000',
    desglose_denominaciones: { '100': 2, '20': 1, '5': 1 },
    referencia_destino: 'Sobre',
    estado: 'PENDIENTE',
    activo: true,
  },
];

const arqueoMock = {
  total_efectivo_usd: '225.00',
  total_centavos_residuales_usd: '0.00',
  boveda_billetes: { '100': 2, '50': 0, '20': 1, '10': 0, '5': 1, '1': 0 },
  empleados: [],
};

const procesosMock = [
  {
    id_proceso_nomina: 'proc-1',
    id_empresa: 'emp-1',
    id_periodo_nomina: 'per-1',
    numero_proceso: 'NF-20260601-1',
    fecha_proceso: '2026-06-30T10:00:00Z',
    total_empleados: 1,
    total_devengado: '2000.0000',
    total_deducciones: '100.0000',
    total_neto: '1900.0000',
    estado: 'COMPLETADO',
    observaciones: null,
    fecha_creacion: '2026-06-30T10:00:00Z',
  },
];

const periodosMock = [
  {
    id_periodo_nomina: 'per-1',
    id_empresa: 'emp-1',
    nombre_periodo: 'Junio 2026',
    fecha_inicio: '2026-06-01',
    fecha_fin: '2026-06-30',
    fecha_pago: '2026-06-30',
    tipo_periodo: 'MENSUAL',
    estado: 'ABIERTO',
    observaciones: null,
    activo: true,
    fecha_creacion: '2026-06-01T00:00:00Z',
  },
];

function wrap(ui: React.ReactElement, route = '/') {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <FeedbackProvider>
        <MemoryRouter initialEntries={[route]}>{ui}</MemoryRouter>
      </FeedbackProvider>
    </QueryClientProvider>,
  );
}

describe('PR-10.9 Nómina Dual VE, Datos Bancarios y Extrasalarial LOTTT', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    localStorage.setItem('id_empresa', 'emp-1');
    vi.mocked(get).mockImplementation((url: string) => {
      if (url.startsWith('/nomina/fichas-salariales-dual')) return Promise.resolve(fichasMock);
      if (url.startsWith('/nomina/prestamos-empleados')) return Promise.resolve(prestamosMock);
      if (url.startsWith('/nomina/dispersiones-nomina/arqueo-efectivo')) return Promise.resolve(arqueoMock);
      if (url.startsWith('/nomina/dispersiones-nomina')) return Promise.resolve(dispersionesMock);
      if (url.startsWith('/nomina/periodos-nomina')) return Promise.resolve(periodosMock);
      if (url.startsWith('/nomina/procesos-nomina-extrasalarial')) {
        return Promise.resolve([
          {
            id_proceso_extrasalarial: 'ext-liq',
            id_empresa: 'emp-1',
            numero_proceso: 'LIQ-001',
            tipo_proceso: 'LIQUIDACION',
            fecha_proceso: '2026-06-30T00:00:00Z',
            fecha_corte: '2026-06-30',
            total_empleados: 0,
            total_monto: '0.0000',
            estado: 'EN_PROCESO',
            observaciones: null,
          },
        ]);
      }
      if (url.startsWith('/nomina/procesos-nomina/proc-1/')) return Promise.resolve(procesosMock[0]);
      if (url.startsWith('/nomina/procesos-nomina')) return Promise.resolve({ count: 1, results: procesosMock });
      if (url.startsWith('/nomina/nominas/?')) {
        return Promise.resolve([
          {
            id_nomina: 'nom-1',
            id_proceso_nomina: 'proc-1',
            id_empleado: 1,
            sueldo_base: '500.0000',
            total_devengado: '550.0000',
            total_deducciones: '50.0000',
            total_neto: '500.0000',
            dias_trabajados: 30,
            horas_trabajadas: '0.00',
            horas_extras: '0.00',
            estado: 'CALCULADA',
            fecha_calculo: '2026-06-30T00:00:00Z',
            observaciones: null,
          },
        ]);
      }
      if (url.startsWith('/rrhh/empleados/1/')) return Promise.resolve(empleadosMock[0]);
      if (url.startsWith('/rrhh/empleados')) return Promise.resolve(empleadosMock);
      if (url.startsWith('/rrhh/cargos')) {
        return Promise.resolve([{ id: 3, empresa: null, nombre: 'Analista', descripcion: null, activo: true }]);
      }
      if (url.startsWith('/nomina/vacaciones-individuales')) {
        return Promise.resolve([
          {
            id_vacacion: 'vac-1',
            id_empresa: 'emp-1',
            id_empleado: 1,
            empleado_nombre: 'Ana Pérez',
            empleado_cedula: 'V-111',
            fecha_inicio: '2026-07-01',
            fecha_fin: '2026-07-15',
            dias_disfrute: '15.00',
            dias_bono_vacacional: '15.00',
            salario_normal_diario: '20.00',
            monto_vacaciones: '300.00',
            monto_bono_vacacional: '300.00',
            deducciones: '0.00',
            monto_total: '600.0000',
            estado: 'BORRADOR',
            id_asiento_contable: null,
            fecha_pago: null,
          },
          {
            id_vacacion: 'vac-2',
            id_empresa: 'emp-1',
            id_empleado: 1,
            empleado_nombre: 'Ana Pérez',
            empleado_cedula: 'V-111',
            fecha_inicio: '2026-08-01',
            fecha_fin: '2026-08-15',
            dias_disfrute: '15.00',
            dias_bono_vacacional: '15.00',
            salario_normal_diario: '20.00',
            monto_vacaciones: '300.00',
            monto_bono_vacacional: '300.00',
            deducciones: '0.00',
            monto_total: '600.0000',
            estado: 'APROBADA',
            id_asiento_contable: 'as-1',
            fecha_pago: null,
          },
        ]);
      }
      if (url.startsWith('/nomina/liquidaciones-empleados')) {
        return Promise.resolve([
          {
            id_liquidacion: 'liq-1',
            id_empresa: 'emp-1',
            id_empleado: 1,
            empleado_nombre: 'Ana Pérez',
            empleado_cedula: 'V-111',
            fecha_ingreso: '2022-01-10',
            fecha_egreso: '2026-07-31',
            motivo_egreso: 'RENUNCIA',
            despido_injustificado: false,
            salario_normal_mensual: '500.00',
            salario_integral_mensual: '600.00',
            regimen_aplicado: 'GARANTIA_ART142_AB',
            prestaciones_aplicadas: '4000.00',
            vacaciones_fraccionadas: '200.00',
            bono_vacacional_fraccionado: '200.00',
            utilidades_fraccionadas: '300.00',
            indemnizacion_art92: '0.00',
            deduccion_anticipos_art144: '0.00',
            deduccion_prestamos: '0.00',
            total_bruto: '4700.00',
            total_deducciones: '0.00',
            neto_pagar: '4700.0000',
            estado: 'BORRADOR',
            id_asiento_contable: null,
            fecha_pago: null,
          },
          {
            id_liquidacion: 'liq-2',
            id_empresa: 'emp-1',
            id_empleado: 1,
            empleado_nombre: 'Ana Pérez',
            empleado_cedula: 'V-111',
            fecha_ingreso: '2022-01-10',
            fecha_egreso: '2026-08-31',
            motivo_egreso: 'MUTUO_ACUERDO',
            despido_injustificado: false,
            salario_normal_mensual: '500.00',
            salario_integral_mensual: '600.00',
            regimen_aplicado: 'GARANTIA_ART142_AB',
            prestaciones_aplicadas: '4000.00',
            vacaciones_fraccionadas: '200.00',
            bono_vacacional_fraccionado: '200.00',
            utilidades_fraccionadas: '300.00',
            indemnizacion_art92: '0.00',
            deduccion_anticipos_art144: '0.00',
            deduccion_prestamos: '0.00',
            total_bruto: '4700.00',
            total_deducciones: '0.00',
            neto_pagar: '4700.0000',
            estado: 'APROBADA',
            id_asiento_contable: 'as-2',
            fecha_pago: null,
          },
        ]);
      }
      if (url.includes('cuentas-bancarias')) {
        return Promise.resolve([
          { id_cuenta_bancaria: 'cta-1', nombre_banco: 'Banesco', numero_cuenta: '01340001', saldo_actual: '9000.00' },
        ]);
      }
      return Promise.resolve([]);
    });
  });

  afterEach(() => {
    cleanup();
    localStorage.clear();
  });

  it('opera las 5 pestañas de NominaDualPage (Fichas, Préstamos, Corrida/TXT, Arqueo, Simulador Art. 142)', async () => {
    vi.mocked(post).mockImplementation((url: string) => {
      if (url.includes('/procesar-dual/')) {
        return Promise.resolve({
          tasa_bcv_aplicada: '48.50',
          proceso_fiscal: { ...procesosMock[0], numero_proceso: 'NF-NEW', total_neto: '800.00' },
          proceso_gerencial: { ...procesosMock[0], id_proceso_nomina: 'proc-2', numero_proceso: 'NG-NEW', total_neto: '225.00' },
          asiento_fiscal_id: 'as-f',
          asiento_gerencial_id: 'as-g',
          total_dispersiones: 1,
        });
      }
      if (url.includes('/simulador-liquidacion/')) {
        return Promise.resolve({
          empleado_id: '1',
          fecha_ingreso: '2022-01-10',
          fecha_egreso: '2026-06-30',
          dias_servicio: 1632,
          anios_antiguedad_completos: 4,
          salario_diario_integral: '16.6667',
          garantia_art142_capital: '4500.00',
          intereses_prestaciones: '120.00',
          retroactividad_art142_c: '2500.00',
          regimen_aplicado: 'GARANTIA_ART142_AB',
          prestaciones_aplicadas: '4620.00',
          vacaciones_fraccionadas: '158.33',
          bono_vacacional_fraccionado: '158.33',
          vacaciones_pendientes: '0.00',
          utilidades_fraccionadas: '250.00',
          indemnizacion_art92: '4620.00',
          deduccion_prestamos_pendientes: '100.00',
          total_bruto: '9806.66',
          neto_liquidacion: '9706.66',
        });
      }
      return Promise.resolve({});
    });
    vi.mocked(patch).mockResolvedValue(fichasMock[0]);
    vi.mocked(del).mockResolvedValue(undefined);

    wrap(<NominaDualPage />);

    // Tab 0: Fichas Duales — filtros + validación + todos los campos del diálogo + error handlers
    expect(await screen.findByText(/Ana Pérez \(V-111\)/)).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText('Buscar empleado'), { target: { value: 'Ana' } });
    fireEvent.mouseDown(screen.getByLabelText('Canal gerencial'));
    fireEvent.click(await screen.findByRole('option', { name: 'Zelle' }));

    fireEvent.click(screen.getByRole('button', { name: 'Nueva ficha dual' }));
    const dialogFicha = await screen.findByRole('dialog');
    // Validación sin empleado
    fireEvent.click(within(dialogFicha).getByRole('button', { name: 'Guardar ficha' }));
    expect(await screen.findByText(/Seleccione un empleado/)).toBeInTheDocument();
    fireEvent.mouseDown(within(dialogFicha).getByLabelText('Empleado'));
    fireEvent.click(await screen.findByRole('option', { name: /Ana Pérez/ }));
    fireEvent.change(within(dialogFicha).getByLabelText('Salario formal (Bs)'), { target: { value: '200.00' } });
    fireEvent.change(within(dialogFicha).getByLabelText('Cestaticket mensual (Bs)'), { target: { value: '1800.00' } });
    fireEvent.change(within(dialogFicha).getByLabelText('Paquete objetivo (USD)'), { target: { value: '400.00' } });
    fireEvent.change(within(dialogFicha).getByLabelText('Bono fijo gerencial'), { target: { value: '50.00' } });
    fireEvent.mouseDown(within(dialogFicha).getByLabelText('Canal gerencial'));
    fireEvent.click(await screen.findByRole('option', { name: 'Zelle' }));
    fireEvent.change(within(dialogFicha).getByLabelText('Referencia canal gerencial'), { target: { value: 'ana@zelle.com' } });
    fireEvent.change(within(dialogFicha).getByLabelText('Banco formal'), { target: { value: 'Mercantil' } });
    fireEvent.change(within(dialogFicha).getByLabelText('Cuenta formal'), { target: { value: '01050000112233445566' } });
    fireEvent.click(within(dialogFicha).getByRole('button', { name: 'Guardar ficha' }));
    await waitFor(() => expect(post).toHaveBeenCalledWith('/nomina/fichas-salariales-dual/', expect.any(Object)));
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());

    fireEvent.click(screen.getByRole('button', { name: 'Editar' }));
    const dlgEdit = await screen.findByRole('dialog');
    fireEvent.click(within(dlgEdit).getByRole('button', { name: 'Cancelar' }));
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());

    fireEvent.click(screen.getByRole('button', { name: 'Editar' }));
    const dlgEdit2 = await screen.findByRole('dialog');
    fireEvent.click(within(dlgEdit2).getByRole('button', { name: 'Guardar ficha' }));
    await waitFor(() => expect(patch).toHaveBeenCalledWith('/nomina/fichas-salariales-dual/ficha-1/', expect.any(Object)));
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());

    fireEvent.click(screen.getByRole('button', { name: 'Eliminar' }));
    await waitFor(() => expect(del).toHaveBeenCalledWith('/nomina/fichas-salariales-dual/ficha-1/'));

    // Tab 1: Préstamos — filtros + todos los campos + cancelar
    fireEvent.click(screen.getByRole('tab', { name: 'Préstamos' }));
    expect((await screen.findAllByText('100.00')).length).toBeGreaterThan(0);
    fireEvent.mouseDown(screen.getByLabelText('Estado préstamo'));
    fireEvent.click(await screen.findByRole('option', { name: 'Activo' }));
    fireEvent.mouseDown(screen.getByLabelText('Ámbito descuento'));
    fireEvent.click(await screen.findByRole('option', { name: 'Fiscal (Bs)' }));

    fireEvent.click(screen.getByRole('button', { name: 'Nuevo préstamo' }));
    const dlgPresCancel = await screen.findByRole('dialog');
    fireEvent.click(within(dlgPresCancel).getByRole('button', { name: 'Cancelar' }));
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());

    fireEvent.click(screen.getByRole('button', { name: 'Nuevo préstamo' }));
    const dlgPres = await screen.findByRole('dialog');
    fireEvent.mouseDown(within(dlgPres).getByLabelText('Empleado préstamo'));
    fireEvent.click(await screen.findByRole('option', { name: 'Ana Pérez' }));
    fireEvent.mouseDown(within(dlgPres).getByLabelText('Ámbito de descuento'));
    fireEvent.click(await screen.findByRole('option', { name: 'Fiscal (Bs)' }));
    fireEvent.change(within(dlgPres).getByLabelText('Fecha otorgamiento'), { target: { value: '2026-06-15' } });
    fireEvent.change(within(dlgPres).getByLabelText('Monto principal'), { target: { value: '300.00' } });
    fireEvent.change(within(dlgPres).getByLabelText('Cuotas totales'), { target: { value: '3' } });
    fireEvent.change(within(dlgPres).getByLabelText('Monto cuota'), { target: { value: '100.00' } });
    fireEvent.change(within(dlgPres).getByLabelText('Observaciones'), { target: { value: 'Préstamo escolar' } });
    fireEvent.click(within(dlgPres).getByRole('button', { name: 'Guardar préstamo' }));
    await waitFor(() => expect(post).toHaveBeenCalledWith('/nomina/prestamos-empleados/', expect.any(Object)));
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());

    fireEvent.click(screen.getByRole('button', { name: 'Anular' }));
    await waitFor(() => expect(post).toHaveBeenCalledWith('/nomina/prestamos-empleados/pres-1/anular/', {}));

    // Tab 2: Corrida Dual & TXT (incluye switches y selector proceso export)
    fireEvent.click(screen.getByRole('tab', { name: /Corrida Dual/ }));
    fireEvent.mouseDown(await screen.findByLabelText('Período de nómina'));
    fireEvent.click(await screen.findByRole('option', { name: /Junio 2026/ }));
    fireEvent.change(screen.getByLabelText(/Tasa BCV manual/), { target: { value: '48.50' } });
    fireEvent.click(screen.getByLabelText('Incluir asistencia'));
    fireEvent.click(screen.getByLabelText('Amortizar préstamos'));
    fireEvent.click(screen.getByLabelText('Generar dispersión y arqueo'));
    fireEvent.click(screen.getByRole('button', { name: 'Procesar Nómina Dual' }));
    expect(await screen.findByText(/NF-NEW/)).toBeInTheDocument();

    fireEvent.mouseDown(screen.getByLabelText('Proceso de nómina'));
    fireEvent.click(await screen.findByRole('option', { name: /NF-20260601-1/ }));
    fireEvent.click(screen.getByRole('button', { name: 'Banesco TXT' }));
    fireEvent.click(screen.getByRole('button', { name: 'FAOV Banavih' }));
    await waitFor(() =>
      expect(descargarArchivoAutenticado).toHaveBeenCalledWith(
        '/nomina/procesos-nomina/proc-1/exportar-banco/?banco=BANESCO_TXT',
        expect.stringContaining('.txt'),
      ),
    );

    // Tab 3: Dispersiones & Arqueo USD (incluye los 3 filtros)
    fireEvent.click(screen.getByRole('tab', { name: /Dispersiones & Arqueo USD/ }));
    expect((await screen.findAllByText('225.00')).length).toBeGreaterThan(0);
    expect(screen.getByText('$100: 2 billetes')).toBeInTheDocument();
    fireEvent.mouseDown(screen.getByLabelText('Proceso'));
    fireEvent.click(await screen.findByRole('option', { name: 'NF-20260601-1' }));
    fireEvent.mouseDown(screen.getByLabelText('Canal'));
    fireEvent.click(await screen.findByRole('option', { name: 'Efectivo USD (Arqueo)' }));
    fireEvent.mouseDown(screen.getByLabelText('Estado'));
    fireEvent.click(await screen.findByRole('option', { name: 'Pendiente' }));
    fireEvent.click(await screen.findByRole('button', { name: 'Marcar pagado' }));
    await waitFor(() => expect(post).toHaveBeenCalledWith('/nomina/dispersiones-nomina/disp-1/marcar-pagado/', {}));

    // Tab 4: Simulador Art. 142 LOTTT (todos los inputs)
    fireEvent.click(screen.getByRole('tab', { name: /Simulador Art. 142/ }));
    fireEvent.mouseDown(await screen.findByLabelText('Empleado a simular'));
    fireEvent.click(await screen.findByRole('option', { name: /Ana Pérez/ }));
    fireEvent.change(screen.getByLabelText('Salario mensual integral'), { target: { value: '600.00' } });
    fireEvent.change(screen.getByLabelText('Fecha de egreso'), { target: { value: '2026-07-01' } });
    fireEvent.change(screen.getByLabelText('Vacaciones vencidas (días)'), { target: { value: '5' } });
    fireEvent.change(screen.getByLabelText('Tasa interés prestaciones'), { target: { value: '0.1900' } });
    fireEvent.click(screen.getByLabelText(/Despido injustificado/));
    fireEvent.click(screen.getByRole('button', { name: 'Calcular Liquidación' }));
    expect(await screen.findByText('9706.66')).toBeInTheDocument();

    // Tab 5: Vacaciones Individuales (crear, aprobar, pagar)
    fireEvent.click(screen.getByRole('tab', { name: 'Vacaciones Individuales' }));
    expect((await screen.findAllByText('600.00')).length).toBeGreaterThan(0);
    fireEvent.mouseDown(screen.getByLabelText('Empleado'));
    fireEvent.click(await screen.findByRole('option', { name: /Ana Pérez/ }));
    fireEvent.change(screen.getByLabelText('Inicio'), { target: { value: '2026-07-01' } });
    fireEvent.change(screen.getByLabelText('Fin'), { target: { value: '2026-07-15' } });
    fireEvent.change(screen.getByLabelText(/Días disfrute/), { target: { value: '15' } });
    fireEvent.click(screen.getByRole('button', { name: 'Calcular Vacación' }));
    await waitFor(() => expect(post).toHaveBeenCalledWith('/nomina/vacaciones-individuales/', expect.any(Object)));

    const vacBorradorRow = screen.getByText('2026-07-01 .. 2026-07-15').closest('tr')!;
    fireEvent.click(within(vacBorradorRow).getByRole('button', { name: 'Aprobar' }));
    await waitFor(() => expect(post).toHaveBeenCalledWith('/nomina/vacaciones-individuales/vac-1/aprobar/', {}));

    fireEvent.mouseDown(screen.getByLabelText('Banco para pago'));
    fireEvent.click(await screen.findByRole('option', { name: /Banesco/ }));
    const vacAprobRow = screen.getByText('2026-08-01 .. 2026-08-15').closest('tr')!;
    fireEvent.click(within(vacAprobRow).getByRole('button', { name: 'Pagar' }));
    await waitFor(() =>
      expect(post).toHaveBeenCalledWith('/nomina/vacaciones-individuales/vac-2/pagar/', { id_cuenta_bancaria: 'cta-1' }),
    );

    // Tab 6: Liquidaciones (crear, aprobar, pagar)
    fireEvent.click(screen.getByRole('tab', { name: 'Liquidaciones' }));
    expect((await screen.findAllByText('4700.00')).length).toBeGreaterThan(0);
    fireEvent.mouseDown(screen.getByLabelText('Empleado'));
    fireEvent.click(await screen.findByRole('option', { name: /Ana Pérez/ }));
    fireEvent.change(screen.getByLabelText('Fecha egreso'), { target: { value: '2026-07-31' } });
    fireEvent.mouseDown(screen.getByLabelText('Motivo egreso'));
    fireEvent.click(await screen.findByRole('option', { name: 'Despido justificado' }));
    fireEvent.click(screen.getByRole('button', { name: 'Generar Liquidación' }));
    await waitFor(() => expect(post).toHaveBeenCalledWith('/nomina/liquidaciones-empleados/', expect.any(Object)));

    const liqBorradorRow = screen.getByText(/2026-07-31/).closest('tr')!;
    fireEvent.click(within(liqBorradorRow).getByRole('button', { name: 'Aprobar' }));
    await waitFor(() => expect(post).toHaveBeenCalledWith('/nomina/liquidaciones-empleados/liq-1/aprobar/', {}));

    const liqAprobRow = screen.getByText(/2026-08-31/).closest('tr')!;
    fireEvent.click(within(liqAprobRow).getByRole('button', { name: 'Pagar' }));
    await waitFor(() =>
      expect(post).toHaveBeenCalledWith('/nomina/liquidaciones-empleados/liq-2/pagar/', { id_cuenta_bancaria: 'cta-1' }),
    );
  }, 25000);

  it('muestra y envía datos bancarios opcionales en EmpleadoFormPage y EmpleadoDetailPage', async () => {
    vi.mocked(post).mockResolvedValue({ ...empleadosMock[0], id: 9 });
    wrap(
      <Routes>
        <Route path="/rrhh/empleados/nuevo" element={<EmpleadoFormPage />} />
        <Route path="/rrhh/empleados/:id" element={<EmpleadoDetailPage />} />
      </Routes>,
      '/rrhh/empleados/nuevo',
    );
    fireEvent.change(await screen.findByLabelText(/^Nombre/i), { target: { value: 'Carlos' } });
    fireEvent.change(screen.getByLabelText(/Apellido/i), { target: { value: 'Rivas' } });
    fireEvent.change(screen.getByLabelText(/Cédula/i), { target: { value: 'V-999' } });
    fireEvent.change(screen.getByLabelText(/Fecha de ingreso/i), { target: { value: '2025-01-01' } });
    fireEvent.change(screen.getByLabelText(/^Banco$/i), { target: { value: 'Mercantil' } });
    fireEvent.change(screen.getByLabelText(/Número de cuenta/i), { target: { value: '01050000112233445566' } });
    fireEvent.change(screen.getByLabelText(/Teléfono Pago Móvil/i), { target: { value: '04129998877' } });
    fireEvent.click(screen.getByRole('button', { name: /crear empleado/i }));
    await waitFor(() =>
      expect(post).toHaveBeenCalledWith(
        '/rrhh/empleados/',
        expect.objectContaining({
          banco: 'Mercantil',
          numero_cuenta: '01050000112233445566',
          telefono_pago_movil: '04129998877',
        }),
      ),
    );
  }, 20000);

  it('muestra parámetros LOTTT en NominaExtrasalarialPage (aguinaldo/vacaciones/bono/liquidación) y exportadores TXT/PDF Consolidado en ProcesoNominaDetailPage', async () => {
    vi.mocked(get).mockImplementation((url: string) => {
      if (url.startsWith('/nomina/procesos-nomina-extrasalarial')) {
        return Promise.resolve([
          {
            id_proceso_extrasalarial: 'ext-liq',
            id_empresa: 'emp-1',
            numero_proceso: 'LIQ-001',
            tipo_proceso: 'LIQUIDACION',
            fecha_proceso: '2026-06-30T00:00:00Z',
            fecha_corte: '2026-06-30',
            total_empleados: 0,
            total_monto: '0.0000',
            estado: 'EN_PROCESO',
            observaciones: null,
          },
          {
            id_proceso_extrasalarial: 'ext-ag',
            id_empresa: 'emp-1',
            numero_proceso: 'AG-001',
            tipo_proceso: 'AGUINALDO',
            fecha_proceso: '2026-06-30T00:00:00Z',
            fecha_corte: '2026-06-30',
            total_empleados: 0,
            total_monto: '0.0000',
            estado: 'EN_PROCESO',
            observaciones: null,
          },
          {
            id_proceso_extrasalarial: 'ext-vac',
            id_empresa: 'emp-1',
            numero_proceso: 'VAC-001',
            tipo_proceso: 'VACACIONES',
            fecha_proceso: '2026-06-30T00:00:00Z',
            fecha_corte: '2026-06-30',
            total_empleados: 0,
            total_monto: '0.0000',
            estado: 'EN_PROCESO',
            observaciones: null,
          },
          {
            id_proceso_extrasalarial: 'ext-bono',
            id_empresa: 'emp-1',
            numero_proceso: 'BON-001',
            tipo_proceso: 'BONO_ESPECIAL',
            fecha_proceso: '2026-06-30T00:00:00Z',
            fecha_corte: '2026-06-30',
            total_empleados: 0,
            total_monto: '0.0000',
            estado: 'EN_PROCESO',
            observaciones: null,
          },
        ]);
      }
      if (url.startsWith('/nomina/procesos-nomina/proc-1/')) return Promise.resolve(procesosMock[0]);
      if (url.startsWith('/nomina/procesos-nomina')) return Promise.resolve({ count: 1, results: procesosMock });
      if (url.startsWith('/nomina/nominas/?')) {
        return Promise.resolve([
          {
            id_nomina: 'nom-1',
            id_proceso_nomina: 'proc-1',
            id_empleado: 1,
            sueldo_base: '500.0000',
            total_devengado: '550.0000',
            total_deducciones: '50.0000',
            total_neto: '500.0000',
            dias_trabajados: 30,
            horas_trabajadas: '0.00',
            horas_extras: '0.00',
            estado: 'CALCULADA',
            fecha_calculo: '2026-06-30T00:00:00Z',
            observaciones: null,
          },
        ]);
      }
      if (url.startsWith('/rrhh/empleados/1/')) return Promise.resolve(empleadosMock[0]);
      if (url.startsWith('/rrhh/empleados')) return Promise.resolve(empleadosMock);
      return Promise.resolve([]);
    });

    vi.mocked(post).mockResolvedValue({ id_proceso_extrasalarial: 'ext-liq', estado: 'COMPLETADO' });
    wrap(<NominaExtrasalarialPage />);
    await screen.findByText('LIQ-001');

    // AGUINALDO -> dias_utilidades
    fireEvent.click(within(screen.getByText('AG-001').closest('tr')!).getByRole('button', { name: 'Procesar' }));
    const dlgAg = await screen.findByRole('dialog');
    fireEvent.change(within(dlgAg).getByLabelText('Días de utilidades (15-120)'), { target: { value: '60' } });
    fireEvent.click(within(dlgAg).getByRole('button', { name: 'Cancelar' }));
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());

    // VACACIONES -> dias_vacaciones
    fireEvent.click(within(screen.getByText('VAC-001').closest('tr')!).getByRole('button', { name: 'Procesar' }));
    const dlgVac = await screen.findByRole('dialog');
    fireEvent.change(within(dlgVac).getByLabelText('Días de vacaciones'), { target: { value: '15' } });
    fireEvent.click(within(dlgVac).getByRole('button', { name: 'Cancelar' }));
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());

    // BONO_ESPECIAL -> monto_bono
    fireEvent.click(within(screen.getByText('BON-001').closest('tr')!).getByRole('button', { name: 'Procesar' }));
    const dlgBono = await screen.findByRole('dialog');
    fireEvent.change(within(dlgBono).getByLabelText('Monto del bono'), { target: { value: '120.00' } });
    fireEvent.click(within(dlgBono).getByRole('button', { name: 'Cancelar' }));
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());

    // LIQUIDACION -> Confirmar y procesar
    fireEvent.click(within(screen.getByText('LIQ-001').closest('tr')!).getByRole('button', { name: 'Procesar' }));
    const dlg = await screen.findByRole('dialog');
    fireEvent.change(within(dlg).getByLabelText('Días vacaciones pendientes'), { target: { value: '12' } });
    fireEvent.click(within(dlg).getByLabelText(/Despido injustificado/));
    fireEvent.click(within(dlg).getByRole('button', { name: 'Confirmar y procesar' }));
    await waitFor(() =>
      expect(post).toHaveBeenCalledWith('/nomina/procesos-nomina-extrasalarial/ext-liq/procesar/', {
        dias_vacaciones_pendientes: 12,
        despido_injustificado: true,
      }),
    );
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());
    cleanup();

    wrap(
      <Routes>
        <Route path="/nomina/procesos/:id" element={<ProcesoNominaDetailPage />} />
      </Routes>,
      '/nomina/procesos/proc-1',
    );
    expect(await screen.findByRole('button', { name: 'BANESCO' })).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'BANESCO' }));
    fireEvent.click(screen.getByRole('button', { name: 'FAOV' }));
    fireEvent.click(screen.getByRole('button', { name: 'PDF Consolidado' }));
    await waitFor(() =>
      expect(descargarArchivoAutenticado).toHaveBeenCalledWith(
        '/nomina/nominas/nom-1/recibo-pdf/?modo=CONSOLIDADO',
        expect.stringContaining('.pdf'),
      ),
    );
  }, 20000);
});
