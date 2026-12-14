// Protocolo v1 de La Casa: mismo formato que pi/la_casa/protocol.py.

export const VERSION = 1;
export const MAX_BYTES = 180;
export const CHUNK_PAYLOAD = 19;
const FIRST = 0x02;
const LAST = 0x01;
const JSON_START = 0x7b; // "{"

const encoder = new TextEncoder();
const decoder = new TextDecoder();

export function encode(data) {
  const bytes = encoder.encode(JSON.stringify({ v: VERSION, ...data }));
  if (bytes.length > MAX_BYTES) {
    throw new Error(`Mensaje de ${bytes.length} bytes; el máximo es ${MAX_BYTES}`);
  }
  return bytes;
}

export function decode(bytes) {
  const data = JSON.parse(decoder.decode(bytes));
  if (data?.v !== VERSION) throw new Error(`Versión ${data?.v} no soportada`);
  return data;
}

/** Trocea un mensaje en tramas de como mucho 20 bytes. */
export function splitFrames(payload) {
  const count = Math.max(1, Math.ceil(payload.length / CHUNK_PAYLOAD));
  const frames = [];
  for (let i = 0; i < count; i++) {
    const part = payload.subarray(i * CHUNK_PAYLOAD, (i + 1) * CHUNK_PAYLOAD);
    const frame = new Uint8Array(part.length + 1);
    frame[0] = (i === 0 ? FIRST : 0) | (i === count - 1 ? LAST : 0);
    frame.set(part, 1);
    frames.push(frame);
  }
  return frames;
}

/** Reconstruye los mensajes que llegan troceados por notificaciones. */
export class FrameAssembler {
  #parts = [];
  #size = 0;

  #reset() {
    this.#parts = [];
    this.#size = 0;
  }

  /** Devuelve el mensaje decodificado cuando está completo, o null. */
  feed(bytes) {
    if (bytes.length === 0) return null;
    if (bytes[0] === JSON_START) {
      this.#reset();
      return decode(bytes);
    }
    const header = bytes[0];
    if (header & FIRST) this.#reset();
    const part = bytes.slice(1);
    this.#parts.push(part);
    this.#size += part.length;
    if (this.#size > MAX_BYTES) {
      this.#reset();
      throw new Error("Mensaje troceado demasiado grande");
    }
    if (!(header & LAST)) return null;

    const message = new Uint8Array(this.#size);
    let offset = 0;
    for (const p of this.#parts) {
      message.set(p, offset);
      offset += p.length;
    }
    this.#reset();
    return decode(message);
  }
}
