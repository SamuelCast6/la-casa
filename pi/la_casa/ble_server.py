"""Servidor BLE de La Casa.

Publica el servicio con sus cuatro características, recibe a los visitantes
y detecta cuándo se van (6 s sin latido).
Ejecución, desde la carpeta pi/:  python -m la_casa.ble_server [--debug]
"""

from __future__ import annotations

import asyncio
import logging
import sys
import time
from typing import Any

from dbus_next.errors import DBusError

from bless import (
    BlessGATTCharacteristic,
    BlessServer,
    GATTAttributePermissions,
    GATTCharacteristicProperties,
)

from .config import load_config
from .protocol import (
    FrameAssembler,
    ProtocolError,
    Visitante,
    decode,
    encode,
    parse_visitante,
    split_frames,
)

log = logging.getLogger("la_casa.ble")

P = GATTCharacteristicProperties
A = GATTAttributePermissions

LATIDO_TIMEOUT = 6.0
REANUNCIO_S = 3.0


class CasaServer:
    """Envuelve BlessServer con el protocolo de La Casa."""

    def __init__(self, config: dict[str, Any]) -> None:
        self.casa = config["casa"]
        self.uuid = {nombre: valor.lower() for nombre, valor in config["ble"].items()}
        self.server: BlessServer | None = None
        self.visitante: Visitante | None = None
        self.ultimo_latido = 0.0
        self._ultimo_intento_anuncio = 0.0
        self._tramas = {
            self.uuid["visitante"]: FrameAssembler(),
            self.uuid["latido"]: FrameAssembler(),
        }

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
            servicio, self.uuid["eventos"], P.read | P.notify, bytearray(), A.readable
        )
        await self.server.add_new_characteristic(
            servicio,
            self.uuid["latido"],
            P.write | P.write_without_response,
            None,
            A.writeable,
        )

        try:
            await self.server.start()
        except DBusError as exc:
            # Suele pasar si un móvil sigue conectado: un dongle BLE 4.0 no
            # puede anunciarse mientras tiene una conexión abierta.
            log.warning("No se pudo anunciar la casa (%s); lo reintento solo", exc)
        else:
            log.info("Anunciando %r como %r", self.casa["nombre"], self.casa["nombre_ble"])

    async def stop(self) -> None:
        if self.server is None:
            return
        try:
            await self.server.stop()
        except DBusError as exc:
            log.debug("Al parar: %s", exc)
        log.info("Servidor detenido")

    async def _asegurar_anuncio(self) -> None:
        """Vuelve a anunciar la casa si BlueZ dejó de hacerlo.

        Tras una conexión, BlueZ puede retirar el anuncio y no reponerlo.
        """
        assert self.server is not None
        app, adaptador = self.server.app, self.server.adapter
        try:
            if await app.is_advertising(adaptador):
                return
            await app.start_advertising(adaptador)
            log.info("La casa vuelve a anunciarse")
        except DBusError as exc:
            log.debug("Aún no se puede anunciar: %s", exc)

    async def vigilar(self) -> None:
        """Detecta cuándo se va el visitante y mantiene la casa anunciada."""
        while True:
            await asyncio.sleep(1)
            ahora = time.monotonic()

            if self.visitante is not None:
                silencio = ahora - self.ultimo_latido
                if silencio > LATIDO_TIMEOUT:
                    log.info("Se va %s (%.0f s sin latido)", self.visitante.nombre, silencio)
                    self.visitante = None

            if (
                self.visitante is None
                and ahora - self._ultimo_intento_anuncio > REANUNCIO_S
            ):
                self._ultimo_intento_anuncio = ahora
                await self._asegurar_anuncio()

    def notify(self, data: dict[str, Any]) -> None:
        """Envía un evento, troceado, a los móviles suscritos a Eventos."""
        assert self.server is not None
        eventos = self.server.get_characteristic(self.uuid["eventos"])
        for trama in split_frames(encode(data)):
            eventos.value = bytearray(trama)
            self.server.update_value(self.uuid["servicio"], self.uuid["eventos"])
        log.info("Evento enviado: %s", data)

    # Lógica de la casa -------------------------------------------------------

    def _llega(self, visitante: Visitante) -> None:
        self.visitante = visitante
        self.ultimo_latido = time.monotonic()
        log.info(
            "Llega %s (id %s, avatar %s)", visitante.nombre, visitante.id, visitante.avatar
        )
        self.notify(
            {
                "tipo": "bienvenida",
                "casa": self.casa["nombre"],
                "habitante": self.casa["habitante"],
                "texto": f"¡Hola, {visitante.nombre}!",
            }
        )

    def _latido(self, data: dict[str, Any]) -> None:
        if self.visitante is None:
            log.debug("Latido sin visitante dentro: %s", data)
            return
        self.ultimo_latido = time.monotonic()
        log.debug("Latido de %s: %s", self.visitante.nombre, data)

    # Callbacks de bless ------------------------------------------------------

    def _on_read(self, characteristic: BlessGATTCharacteristic, **_: Any) -> bytearray:
        return characteristic.value

    def _on_write(
        self, characteristic: BlessGATTCharacteristic, value: Any, **_: Any
    ) -> None:
        uuid = str(characteristic.uuid).lower()
        tramas = self._tramas.get(uuid)
        if tramas is None:
            log.warning("Escritura en característica desconocida %s", uuid)
            return

        try:
            mensaje = tramas.feed(value)
            if mensaje is None:
                return  # faltan tramas
            if uuid == self.uuid["visitante"]:
                self._llega(parse_visitante(mensaje))
            else:
                self._latido(decode(mensaje))
        except ProtocolError as exc:
            log.warning("Mensaje no válido (%s): %r", exc, bytes(value))


async def main() -> None:
    logging.basicConfig(
        level=logging.DEBUG if "--debug" in sys.argv else logging.INFO,
        format="%(asctime)s %(levelname)-7s %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )
    logging.getLogger("dbus_next").setLevel(logging.WARNING)
    casa = CasaServer(load_config())
    await casa.start()
    log.info("Listo. Pulsa Ctrl+C para salir.")
    try:
        await casa.vigilar()
    finally:
        await casa.stop()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
