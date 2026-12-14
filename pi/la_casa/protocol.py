"""Formato de los mensajes de La Casa (protocolo v1).

Cada mensaje es JSON compacto en UTF-8 con un campo "v" de versión.

Transporte: una conexión BLE sin ampliar la MTU solo admite 20 bytes por
escritura o notificación. Por eso los mensajes viajan en tramas de hasta
20 bytes: 1 byte de cabecera + hasta 19 bytes de datos.

    cabecera & 0x02  ->  primera trama del mensaje
    cabecera & 0x01  ->  última trama del mensaje

Un mensaje corto ocupa una sola trama con cabecera 0x03. Por comodidad al
probar con nRF Connect, una escritura que empieza por "{" se acepta como
mensaje completo sin trocear.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

VERSION = 1
MAX_BYTES = 180
MAX_NOMBRE = 20

CHUNK_PAYLOAD = 19
FIRST = 0x02
LAST = 0x01
_JSON_START = ord("{")


class ProtocolError(ValueError):
    """Mensaje mal formado, demasiado grande o de otra versión."""


@dataclass(frozen=True)
class Visitante:
    id: str
    nombre: str
    avatar: str = "default"


# Mensajes -------------------------------------------------------------------


def encode(data: dict[str, Any]) -> bytes:
    """Convierte un diccionario en un mensaje listo para enviar."""
    payload = json.dumps(
        {"v": VERSION, **data}, ensure_ascii=False, separators=(",", ":")
    ).encode("utf-8")
    if len(payload) > MAX_BYTES:
        raise ProtocolError(f"Mensaje de {len(payload)} bytes; el máximo es {MAX_BYTES}")
    return payload


def decode(raw: bytes | bytearray) -> dict[str, Any]:
    """Lee un mensaje completo y comprueba que es de nuestra versión."""
    try:
        data = json.loads(bytes(raw).decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ProtocolError(f"No es JSON válido: {exc}") from exc
    if not isinstance(data, dict):
        raise ProtocolError("El mensaje debe ser un objeto JSON")
    if data.get("v") != VERSION:
        raise ProtocolError(f"Versión {data.get('v')!r} no soportada")
    return data


def parse_visitante(raw: bytes | bytearray) -> Visitante:
    """Lee el mensaje de la característica Visitante."""
    data = decode(raw)
    try:
        return Visitante(
            id=str(data["id"]),
            nombre=str(data["nombre"]).strip()[:MAX_NOMBRE] or "Visitante",
            avatar=str(data.get("avatar", "default")),
        )
    except KeyError as exc:
        raise ProtocolError(f"Falta el campo {exc.args[0]!r}") from exc


# Tramas ---------------------------------------------------------------------


def split_frames(payload: bytes) -> list[bytes]:
    """Trocea un mensaje en tramas de como mucho 20 bytes."""
    count = max(1, -(-len(payload) // CHUNK_PAYLOAD))
    frames = []
    for i in range(count):
        header = (FIRST if i == 0 else 0) | (LAST if i == count - 1 else 0)
        part = payload[i * CHUNK_PAYLOAD : (i + 1) * CHUNK_PAYLOAD]
        frames.append(bytes([header]) + part)
    return frames


class FrameAssembler:
    """Reconstruye los mensajes troceados de una característica."""

    def __init__(self) -> None:
        self._buffer = bytearray()

    def feed(self, raw: bytes | bytearray) -> bytes | None:
        """Añade una trama. Devuelve el mensaje cuando está completo."""
        raw = bytes(raw)
        if not raw:
            raise ProtocolError("Trama vacía")
        if raw[0] == _JSON_START:
            self._buffer.clear()
            return raw

        header, part = raw[0], raw[1:]
        if header & ~(FIRST | LAST):
            self._buffer.clear()
            raise ProtocolError(f"Cabecera desconocida 0x{header:02x}")
        if header & FIRST:
            self._buffer.clear()
        self._buffer += part
        if len(self._buffer) > MAX_BYTES:
            self._buffer.clear()
            raise ProtocolError("Mensaje troceado demasiado grande")
        if not header & LAST:
            return None

        message = bytes(self._buffer)
        self._buffer.clear()
        return message
