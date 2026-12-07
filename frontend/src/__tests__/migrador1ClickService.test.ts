import { beforeEach, describe, expect, it, vi } from 'vitest';

vi.mock('../services/api', () => ({
  get: vi.fn(),
  post: vi.fn(),
  patch: vi.fn(),
  del: vi.fn(),
}));

import { get, post } from '../services/api';
import { migrador1ClickService } from '../services/migracionDatosService';

describe('migrador1ClickService', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('consulta formatos solo lectura, ejecuta preview y migración 1-click con idempotencia', async () => {
    vi.mocked(get).mockResolvedValueOnce({
      odoo_solo_lectura: true,
      odoo_metodos_permitidos: ['search_read', 'read'],
      fuentes: [{ codigo: 'ODOO' }, { codigo: 'SAINT' }],
      entidades: ['contactos'],
      columnas_canonicas: {},
    });
    const fmt = await migrador1ClickService.getFormatos();
    expect(get).toHaveBeenCalledWith('/migracion-datos/migrador-1click/formatos/');
    expect(fmt.odoo_solo_lectura).toBe(true);

    vi.mocked(post).mockResolvedValueOnce({ dry_run: true, validos: 2, invalidos: 0, total_detectados: 2 });
    const prev = await migrador1ClickService.preview({
      fuente: 'SAINT',
      entidad: 'contactos',
      contenido_csv: 'nombre,rif\nCliente A,J-12345678-9',
    });
    expect(post).toHaveBeenCalledWith(
      '/migracion-datos/migrador-1click/preview/',
      expect.objectContaining({ fuente: 'SAINT', entidad: 'contactos' }),
    );
    expect(prev.validos).toBe(2);

    vi.mocked(post).mockResolvedValueOnce({
      id_proceso_migracion: 'proc-1',
      estado_proceso: 'COMPLETADO',
      creados: 2,
      actualizados: 0,
      total_fallidos: 0,
    });
    const execRes = await migrador1ClickService.ejecutar({
      fuente: 'ODOO',
      entidad: 'productos',
      id_conector: 'con-1',
    });
    expect(post).toHaveBeenCalledWith(
      '/migracion-datos/migrador-1click/ejecutar/',
      expect.objectContaining({ fuente: 'ODOO', entidad: 'productos', id_conector: 'con-1' }),
      expect.objectContaining({ headers: expect.objectContaining({ 'Idempotency-Key': expect.any(String) }) }),
    );
    expect(execRes.estado_proceso).toBe('COMPLETADO');
  });
});
