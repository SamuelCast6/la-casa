"""Servidor BLE de La Casa (fase 1).

Publica el servicio con sus cuatro características y registra lo que llega.
Ejecución, desde la carpeta pi/:  python -m la_casa.ble_server
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any

from bless import (
    BlessGATTCharacteristic,
    BlessServer,
    GATTAttributePermissions,
    GATTCharacteristicProperties,
)

from .config import load_config
from .protocol import ProtocolError, decode, encode, parse_visitante

log = logging.getLogger("la_casa.ble")

P = GATTCharacteristicProperties
A = GATTAttributePermissions


class CasaServer:
    """Envuelve BlessServer con el protocolo de La Casa."""

    def __init__(self, config: dict[str, Any]) -> None:
        self.casa = config["casa"]
        self.uuid = {nombre: valor.lower() for nombre, valor in config["ble"].items()}
        self.server: BlessServer | None = None

    async def start(self) -> None:
        self.server = BlessServer(
            name=self.casa["nombre_ble"], loop=asyncio.get_running_loop()
        )
        self.server.read_request_func = self._on_read
        self.server.write_request_func = self._on_write

        servicio = self.uuid["servicio"]
        await self.server.add_new_service(servicio)

        perfil = bytearray(
            encode({"nombre": self.casa["nombre"], "habitante": self.casa["habitante"]})
        )
        await self.server.add_new_characteristic(
            servicio, self.uuid["casa"], P.read, perfil, A.readable
        )
        await self.server.add_new_characteristic(
            servicio, self.uuid["visitante"], P.write, None, A.writeable
        )
        await self.server.add_new_characteristic(
            servicio,
            self.uuid["eventos"],
            P.read | P.notify,
            bytearray(encode({"tipo": "vacia"})),
            A.readable,
        )
        await self.server.add_new_characteristic(
            servicio,
            self.uuid["latido"],
            P.write | P.write_without_response,
            None,
            A.writeable,
        )

        await self.server.start()
        log.info("Anunciando %r como %r", self.casa["nombre"], self.casa["nombre_ble"])

    async def stop(self) -> None:
        if self.server is not None:
            await self.server.stop()
            log.info("Servidor detenido")

    def notify(self, data: dict[str, Any]) -> None:
        """Envía un evento a los móviles suscritos a Eventos."""
        assert self.server is not None
        eventos = self.server.get_characteristic(self.uuid["eventos"])
        eventos.value = bytearray(encode(data))
        self.server.update_value(self.uuid["servicio"], self.uuid["eventos"])
        log.info("Evento enviado: %s", data)

    # Callbacks de bless ------------------------------------------------------

    def _on_read(self, characteristic: BlessGATTCharacteristic, **_: Any) -> bytearray:
        return characteristic.value

    def _on_write(
        self, characteristic: BlessGATTCharacteristic, value: Any, **_: Any
    ) -> None:
        characteristic.value = value
        uuid = str(characteristic.uuid).lower()

        if uuid == self.uuid["visitante"]:
            try:
                visitante = parse_visitante(value)
            except ProtocolError as exc:
                log.warning("Visitante no válido (%s): %r", exc, bytes(value))
                return
            log.info(
                "Llega %s (id %s, avatar %s)",
                visitante.nombre,
                visitante.id,
                visitante.avatar,
            )
            self.notify({"tipo": "saludo", "texto": f"Hola, {visitante.nombre}"})

        elif uuid == self.uuid["latido"]:
            try:
                log.info("Latido: %s", decode(value))
            except ProtocolError as exc:
                log.warning("Latido no válido (%s): %r", exc, bytes(value))

        else:
            log.warning("Escritura en característica desconocida %s", uuid)


async def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)-7s %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )
    casa = CasaServer(load_config())
    await casa.start()
    log.info("Listo. Pulsa Ctrl+C para salir.")
    try:
        await asyncio.Event().wait()
    finally:
        await casa.stop()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
