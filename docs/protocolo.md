# Protocolo BLE de La Casa (v1)

La Raspberry Pi publica un servicio GATT propio. El móvil se conecta, envía su
avatar y manda un latido cada 2 s mientras está dentro.

| Característica | UUID | Propiedades | Quién escribe | Contenido |
| --- | --- | --- | --- | --- |
| Servicio | `9ff9a9e5-5b08-4c56-98ee-c137dcb65d69` | | | |
| Casa | `ee4dbd94-b20c-4f39-b048-38e7e6b5a95f` | read | Pi | `{"v":1,"nombre":…,"habitante":…}` |
| Visitante | `dacc883b-9211-4652-a20a-ce0203e09735` | write | Móvil | `{"v":1,"id":…,"nombre":…,"avatar":…}` |
| Eventos | `5b5615ce-06ce-4237-9e24-95e7b363bb8f` | read, notify | Pi | `{"v":1,"tipo":"bienvenida","casa":…,"habitante":…,"texto":…}` |
| Latido | `f1716fe9-b59e-4932-beba-f522f11b7122` | write, write without response | Móvil | `{"v":1}` cada 2 s |

## Mensajes

- JSON compacto en UTF-8, siempre con `"v": 1`.
- Máximo 180 bytes por mensaje.
- Si la Pi pasa 6 s sin latido, da al visitante por ido.

## Tramas

Sin ampliar la MTU, BLE solo admite 20 bytes por escritura o notificación, y
el servidor (bless) no gestiona las escrituras y lecturas largas. Por eso cada
mensaje viaja en tramas de hasta 20 bytes:

```
[cabecera: 1 byte][datos: hasta 19 bytes]

cabecera & 0x02  primera trama
cabecera & 0x01  última trama
```

Un mensaje corto ocupa una trama con cabecera `0x03`. Una trama marcada como
primera descarta cualquier mensaje que hubiera a medias.

Para probar a mano con nRF Connect, una escritura que empieza por `{` se acepta
como mensaje completo sin trocear (amplía antes la MTU a 247).

La implementación está duplicada a propósito en `pi/la_casa/protocol.py` y
`web/protocol.js`, y los tests de `pi/tests/` cubren el formato.
