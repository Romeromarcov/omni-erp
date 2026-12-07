import { get, post } from './api';
import { IDEMPOTENCY_HEADER, newIdempotencyKey } from '../lib/idempotency';

export type TipoDocumentoChatter =
  | 'COTIZACION'
  | 'PEDIDO'
  | 'FACTURA'
  | 'NOTA_VENTA'
  | 'COBRANZA'
  | 'DESPACHO'
  | 'TICKET';

export type CanalChatter = 'IN_APP' | 'EMAIL' | 'WHATSAPP';
export type PlantillaWhatsApp = 'libre' | 'cotizacion' | 'cobranza' | 'tracking';

export interface MensajeChatterDocumento {
  id_mensaje: string;
  id_empresa: string;
  tipo_documento: TipoDocumentoChatter;
  documento_id: string;
  autor?: number | null;
  autor_username?: string | null;
  canal: CanalChatter;
  es_nota_interna: boolean;
  destinatario_telefono: string;
  cuerpo: string;
  estado_envio: 'REGISTRADO' | 'SIMULADO' | 'ENVIADO' | 'FALLIDO' | string;
  provider_message_id?: string;
  metadata_json?: Record<string, unknown>;
  fecha_creacion: string;
}

export interface CrearChatterPayload {
  id_empresa?: string | null;
  tipo_documento: TipoDocumentoChatter;
  documento_id: string;
  cuerpo: string;
  es_nota_interna?: boolean;
  canal?: CanalChatter;
  destinatario_telefono?: string;
}

export interface EnviarWhatsAppPayload {
  id_empresa?: string | null;
  tipo_documento: TipoDocumentoChatter;
  documento_id: string;
  telefono: string;
  plantilla?: PlantillaWhatsApp;
  cuerpo?: string;
  contexto?: Record<string, unknown>;
}

const BASE = '/notificaciones/chatter';

export const chatterService = {
  async list(
    tipoDocumento: TipoDocumentoChatter,
    documentoId: string,
    empresaId?: string,
  ): Promise<MensajeChatterDocumento[]> {
    const qs = new URLSearchParams({
      tipo_documento: tipoDocumento,
      documento_id: documentoId,
    });
    if (empresaId) qs.set('empresa', empresaId);
    const resp = await get<{ empresa_id?: string; mensajes?: MensajeChatterDocumento[] }>(
      `${BASE}/?${qs.toString()}`,
    );
    return Array.isArray(resp?.mensajes) ? resp.mensajes : [];
  },

  async crearMensaje(payload: CrearChatterPayload): Promise<MensajeChatterDocumento> {
    return post<MensajeChatterDocumento>(
      `${BASE}/`,
      payload as unknown as Record<string, unknown>,
      { headers: { [IDEMPOTENCY_HEADER]: newIdempotencyKey() } },
    );
  },

  async enviarWhatsApp(payload: EnviarWhatsAppPayload): Promise<MensajeChatterDocumento> {
    return post<MensajeChatterDocumento>(
      `${BASE}/enviar-whatsapp/`,
      payload as unknown as Record<string, unknown>,
      { headers: { [IDEMPOTENCY_HEADER]: newIdempotencyKey() } },
    );
  },
};
