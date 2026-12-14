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
