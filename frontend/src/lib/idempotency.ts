/**
 * Claves de idempotencia para mutaciones de pago (PR #86, backend
 * `apps/core/idempotency.py`): el backend deduplica POSTs que llegan con el
 * mismo header `Idempotency-Key`.
 *
 * Punto de extensión offline Nivel 1: la clave se genera UNA vez por
 * operación lógica (al construir el payload, no por intento HTTP), de modo
 * que los reintentos automáticos de TanStack Query (`mutationRetry` en
 * `lib/queryClient.ts`) reutilizan la misma clave y no pueden duplicar el
 * pago aunque el primer intento sí hubiera llegado al servidor.
 */
export const IDEMPOTENCY_HEADER = 'Idempotency-Key';

let lastV7Timestamp = 0;

function randomBytes16(): Uint8Array {
  const c = globalThis.crypto;
  if (c && typeof c.getRandomValues === 'function') {
    const bytes = new Uint8Array(16);
    c.getRandomValues(bytes);
    return bytes;
  }
  return Uint8Array.from({ length: 16 }, () => Math.floor(Math.random() * 256));
}

/**
 * Genera un identificador UUIDv7 (RFC 9562) ordenable por tiempo en milisegundos.
 * Se usa como clave de idempotencia estable para el outbox offline y mutaciones.
 */
export function generateUuidV7(nowMs = Date.now()): string {
  const ts = nowMs > lastV7Timestamp ? nowMs : lastV7Timestamp + 1;
  lastV7Timestamp = ts;

  const bytes = randomBytes16();
  // 48-bit big-endian Unix timestamp in ms (bytes 0..5)
  const tsBig = BigInt(ts);
  bytes[0] = Number((tsBig >> 40n) & 0xffn);
  bytes[1] = Number((tsBig >> 32n) & 0xffn);
  bytes[2] = Number((tsBig >> 24n) & 0xffn);
  bytes[3] = Number((tsBig >> 16n) & 0xffn);
  bytes[4] = Number((tsBig >> 8n) & 0xffn);
  bytes[5] = Number(tsBig & 0xffn);

  // Version 7 (0111xxxx)
  bytes[6] = (bytes[6] & 0x0f) | 0x70;
  // Variant RFC 4122/9562 (10xxxxxx)
  bytes[8] = (bytes[8] & 0x3f) | 0x80;

  const hex = Array.from(bytes, (b) => b.toString(16).padStart(2, '0')).join('');
  return `${hex.slice(0, 8)}-${hex.slice(8, 12)}-${hex.slice(12, 16)}-${hex.slice(16, 20)}-${hex.slice(20, 32)}`;
}

export function newIdempotencyKey(): string {
  return generateUuidV7();
}
