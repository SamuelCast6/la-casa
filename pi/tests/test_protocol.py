import pytest

from la_casa.protocol import (
    MAX_BYTES,
    ProtocolError,
    Visitante,
    decode,
    encode,
    parse_visitante,
)


def test_encode_y_decode_ida_y_vuelta():
    assert decode(encode({"tipo": "saludo"})) == {"v": 1, "tipo": "saludo"}


def test_encode_rechaza_mensajes_grandes():
    with pytest.raises(ProtocolError):
        encode({"texto": "x" * MAX_BYTES})


def test_decode_rechaza_otra_version():
    with pytest.raises(ProtocolError):
        decode(b'{"v": 2}')


def test_decode_rechaza_basura():
    with pytest.raises(ProtocolError):
        decode(b"hola")


def test_parse_visitante():
    raw = b'{"v":1,"id":"m1","nombre":"Samu","avatar":"zorro"}'
    assert parse_visitante(raw) == Visitante(id="m1", nombre="Samu", avatar="zorro")


def test_parse_visitante_recorta_nombres_largos():
    raw = encode({"id": "m1", "nombre": "N" * 50})
    assert len(parse_visitante(raw).nombre) == 20


def test_parse_visitante_sin_nombre():
    with pytest.raises(ProtocolError, match="nombre"):
        parse_visitante(b'{"v":1,"id":"m1"}')


# Tramas ---------------------------------------------------------------------

from la_casa.protocol import CHUNK_PAYLOAD, FrameAssembler, split_frames  # noqa: E402


def test_mensaje_corto_ocupa_una_trama():
    tramas = split_frames(b'{"v":1}')
    assert tramas == [b'\x03{"v":1}']


def test_ninguna_trama_pasa_de_20_bytes():
    mensaje = encode({"texto": "x" * 120})
    assert all(len(t) <= CHUNK_PAYLOAD + 1 for t in split_frames(mensaje))


def test_trocear_y_reconstruir():
    mensaje = encode({"id": "m1", "nombre": "Samu", "avatar": "zorro"})
    ensamblador = FrameAssembler()
    resultados = [ensamblador.feed(t) for t in split_frames(mensaje)]
    assert resultados[:-1] == [None] * (len(resultados) - 1)
    assert resultados[-1] == mensaje


def test_una_trama_inicial_descarta_un_mensaje_a_medias():
    ensamblador = FrameAssembler()
    ensamblador.feed(b"\x02basura")
    assert ensamblador.feed(b'\x03{"v":1}') == b'{"v":1}'


def test_json_directo_de_nrf_connect():
    assert FrameAssembler().feed(b'{"v":1}') == b'{"v":1}'


def test_cabecera_desconocida():
    with pytest.raises(ProtocolError):
        FrameAssembler().feed(b"\x80hola")
