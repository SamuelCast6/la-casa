# La Casa

Una Raspberry Pi 2 convertida en un lugar: el monitor muestra una casita en
pixel art y quien se acerca con el móvil entra como visitante, por Bluetooth
Low Energy.

**Web del móvil:** https://samuelcast6.github.io/la-casa/ (Chrome para Android)

## Cómo funciona

- `pi/`: servidor BLE en Python ([bless](https://pypi.org/project/bless)) que
  publica el servicio de la casa, recibe visitantes y detecta cuándo se van.
- `web/`: página estática con Web Bluetooth para entrar desde el móvil.
- `docs/protocolo.md`: el protocolo entre los dos.

## Arrancar el servidor en la Pi

```bash
cd pi
python3 -m venv --system-site-packages .venv
source .venv/bin/activate
pip install bless pytest
sudo btmgmt le on
python -m la_casa.ble_server
```

Tests: `python -m pytest -q` desde `pi/`.

## Créditos

Avatares en pixel art propios. Fuentes: Press Start 2P e Inter (Google Fonts).
