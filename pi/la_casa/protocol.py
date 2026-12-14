"""Formato de los mensajes de La Casa (protocolo v1).

Todos los mensajes son JSON compacto en UTF-8 con un campo "v" de versión.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

VERSION = 1
MAX_BYTES = 180
MAX_NOMBRE = 20


class ProtocolError(ValueError):
    """Mensaje mal formado, demasiado grande o de otra versión."""


@dataclass(frozen=True)
class Visitante:
    id: str
    nombre: str
    avatar: str = "default"


def encode(data: dict[str, Any]) -> bytes:
    """Convierte un diccionario en un mensaje listo para enviar."""
    payload = json.dumps(
        {"v": VERSION, **data}, ensure_ascii=False, separators=(",", ":")
    ).encode("utf-8")
    if len(payload) > MAX_BYTES:
        raise ProtocolError(f"Mensaje de {len(payload)} bytes; el máximo es {MAX_BYTES}")
    return payload


def decode(raw: bytes | bytearray) -> dict[str, Any]:
    """Lee un mensaje recibido y comprueba que es de nuestra versión."""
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
            nombre=str(data["nombre"])[:MAX_NOMBRE],
            avatar=str(data.get("avatar", "default")),
        )
    except KeyError as exc:
        raise ProtocolError(f"Falta el campo {exc.args[0]!r}") from exc
