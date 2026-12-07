import { describe, it, expect, vi, beforeEach } from 'vitest';

vi.mock('../services/api', () => ({
  get: vi.fn(),
  post: vi.fn(),
}));

import { get, post } from '../services/api';
import { IDEMPOTENCY_HEADER } from '../lib/idempotency';
import { chatterService } from '../services/chatterService';

beforeEach(() => {
  vi.clearAllMocks();
});

const idempotencyOpts = {
  headers: { [IDEMPOTENCY_HEADER]: expect.any(String) },
};

describe('chatterService', () => {
  it('list consulta con y sin empresaId y normaliza respuestas malformadas', async () => {
    vi.mocked(get)
      .mockResolvedValueOnce({ empresa_id: 'emp-1', mensajes: [{ id_mensaje: 'm1', cuerpo: 'Hola' }] })
      .mockResolvedValueOnce({} as never);

    const m1 = await chatterService.list('PEDIDO', 'ped-1', 'emp-1');
    expect(get).toHaveBeenNthCalledWith(
      1,
      '/notificaciones/chatter/?tipo_documento=PEDIDO&documento_id=ped-1&empresa=emp-1',
    );
    expect(m1).toHaveLength(1);

    const m2 = await chatterService.list('COTIZACION', 'cot-1');
    expect(get).toHaveBeenNthCalledWith(
      2,
      '/notificaciones/chatter/?tipo_documento=COTIZACION&documento_id=cot-1',
    );
    expect(m2).toEqual([]);
  });

  it('crearMensaje y enviarWhatsApp envían idempotency header y payloads exactos', async () => {
    vi.mocked(post)
      .mockResolvedValueOnce({ id_mensaje: 'm-in', canal: 'IN_APP', estado_envio: 'REGISTRADO' })
      .mockResolvedValueOnce({ id_mensaje: 'm-wa', canal: 'WHATSAPP', estado_envio: 'SIMULADO' });

    await chatterService.crearMensaje({
      id_empresa: 'emp-1',
      tipo_documento: 'PEDIDO',
      documento_id: 'ped-1',
      canal: 'IN_APP',
      es_nota_interna: true,
      cuerpo: 'Revisar despacho',
    });
    expect(post).toHaveBeenNthCalledWith(
      1,
      '/notificaciones/chatter/',
      expect.objectContaining({ tipo_documento: 'PEDIDO', cuerpo: 'Revisar despacho' }),
      idempotencyOpts,
    );

    const wa = await chatterService.enviarWhatsApp({
      id_empresa: 'emp-1',
      tipo_documento: 'COTIZACION',
      documento_id: 'cot-1',
      telefono: '+584141234567',
      plantilla: 'cotizacion',
      cuerpo: 'Adjunto cotización',
    });
    expect(post).toHaveBeenNthCalledWith(
      2,
      '/notificaciones/chatter/enviar-whatsapp/',
      expect.objectContaining({ telefono: '+584141234567', plantilla: 'cotizacion' }),
      idempotencyOpts,
    );
    expect(wa.estado_envio).toBe('SIMULADO');
  });
});
