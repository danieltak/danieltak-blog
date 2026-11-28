"""Simula a leitura de sentenças NMEA 0183 recebidas em bytearrays."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Iterator


@dataclass(frozen=True)
class Position:
    talker: str
    sentence_type: str
    latitude: float
    longitude: float
    utc: str
    detail: str


def nmea_checksum(payload: bytes) -> int:
    """Calcula o XOR dos bytes localizados entre '$' e '*'."""
    checksum = 0
    for byte in payload:
        checksum ^= byte
    return checksum


def make_sentence(payload: str) -> bytearray:
    """Monta uma sentença para a simulação e calcula o checksum."""
    encoded = payload.encode("ascii")
    return bytearray(b"$" + encoded + f"*{nmea_checksum(encoded):02X}\r\n".encode())


def iter_nmea_lines(chunks: Iterable[bytearray]) -> Iterator[bytes]:
    """Reconstrói linhas mesmo quando a leitura termina no meio da sentença."""
    buffer = bytearray()

    for chunk in chunks:
        buffer.extend(chunk)

        while True:
            line_end = buffer.find(b"\r\n")
            if line_end < 0:
                break

            line = bytes(buffer[:line_end])
            del buffer[: line_end + 2]

            start = line.find(b"$")
            if start >= 0:
                yield line[start:]


def validate_sentence(sentence: bytes) -> bytes:
    """Valida delimitadores, ASCII e checksum e devolve somente o payload."""
    if not sentence.startswith(b"$") or b"*" not in sentence:
        raise ValueError("sentença sem os delimitadores '$' e '*'")

    payload, checksum_text = sentence[1:].rsplit(b"*", 1)
    if len(checksum_text) != 2:
        raise ValueError("checksum deve ter dois dígitos hexadecimais")

    try:
        payload.decode("ascii")
        expected = int(checksum_text, 16)
    except (UnicodeDecodeError, ValueError) as error:
        raise ValueError("sentença não contém ASCII/checksum válido") from error

    calculated = nmea_checksum(payload)
    if calculated != expected:
        raise ValueError(
            f"checksum incorreto: recebido {expected:02X}, calculado {calculated:02X}"
        )

    return payload


def parse_nmea_coordinate(
    value: str, hemisphere: str, degree_digits: int
) -> float:
    """Converte DDmm.mmmm ou DDDmm.mmmm para graus decimais."""
    if not value or len(value) < degree_digits + 2:
        raise ValueError("coordenada NMEA vazia ou incompleta")

    try:
        degrees = int(value[:degree_digits])
        minutes = float(value[degree_digits:])
    except ValueError as error:
        raise ValueError("coordenada NMEA não é numérica") from error

    if not 0.0 <= minutes < 60.0:
        raise ValueError("minutos devem estar entre 0 e 60")
    if hemisphere not in {"N", "S", "E", "W"}:
        raise ValueError("hemisfério desconhecido")

    decimal = degrees + minutes / 60.0
    if hemisphere in {"S", "W"}:
        decimal = -decimal
    return decimal


def parse_position(sentence: bytes) -> Position:
    """Interpreta as posições das sentenças RMC e GGA usadas no exemplo."""
    fields = validate_sentence(sentence).decode("ascii").split(",")
    identifier = fields[0]

    if len(identifier) < 5:
        raise ValueError("identificador NMEA incompleto")

    talker = identifier[:2]
    sentence_type = identifier[-3:]

    if sentence_type == "RMC":
        if len(fields) < 10:
            raise ValueError("sentença RMC incompleta")
        if fields[2] != "A":
            raise ValueError("RMC informa que os dados de posição são inválidos")

        latitude = parse_nmea_coordinate(fields[3], fields[4], 2)
        longitude = parse_nmea_coordinate(fields[5], fields[6], 3)
        detail = f"data={fields[9]}, velocidade={fields[7] or '0'} nós"

    elif sentence_type == "GGA":
        if len(fields) < 11:
            raise ValueError("sentença GGA incompleta")
        if fields[6] in {"", "0"}:
            raise ValueError("GGA informa que não existe um fix válido")

        latitude = parse_nmea_coordinate(fields[2], fields[3], 2)
        longitude = parse_nmea_coordinate(fields[4], fields[5], 3)
        detail = (
            f"qualidade={fields[6]}, satélites={fields[7]}, "
            f"HDOP={fields[8]}, altitude={fields[9]} {fields[10]}"
        )

    else:
        raise ValueError(f"tipo {sentence_type!r} não tratado por este exemplo")

    if not -90.0 <= latitude <= 90.0:
        raise ValueError("latitude fora do intervalo válido")
    if not -180.0 <= longitude <= 180.0:
        raise ValueError("longitude fora do intervalo válido")

    return Position(
        talker=talker,
        sentence_type=sentence_type,
        latitude=latitude,
        longitude=longitude,
        utc=fields[1],
        detail=detail,
    )


def decimal_degrees_to_ddm(value: float, *, latitude: bool) -> str:
    """Formata graus decimais como graus e minutos decimais."""
    limit = 90.0 if latitude else 180.0
    if not -limit <= value <= limit:
        raise ValueError("coordenada fora do intervalo válido")

    hemisphere = ("N" if value >= 0 else "S") if latitude else (
        "E" if value >= 0 else "W"
    )
    absolute = abs(value)
    degrees = int(absolute)
    minutes = (absolute - degrees) * 60.0
    return f"{degrees}° {minutes:.6f}' {hemisphere}"


def decimal_degrees_to_dms(value: float, *, latitude: bool) -> str:
    """Formata graus decimais como graus, minutos e segundos."""
    limit = 90.0 if latitude else 180.0
    if not -limit <= value <= limit:
        raise ValueError("coordenada fora do intervalo válido")

    hemisphere = ("N" if value >= 0 else "S") if latitude else (
        "E" if value >= 0 else "W"
    )
    absolute = abs(value)
    degrees = int(absolute)
    minutes_with_fraction = (absolute - degrees) * 60.0
    minutes = int(minutes_with_fraction)
    seconds = (minutes_with_fraction - minutes) * 60.0
    return f'{degrees}° {minutes}\' {seconds:.6f}" {hemisphere}'


def decimal_degrees_to_nmea(value: float, *, latitude: bool) -> tuple[str, str]:
    """Formata graus decimais como campo NMEA e hemisfério."""
    limit = 90.0 if latitude else 180.0
    if not -limit <= value <= limit:
        raise ValueError("coordenada fora do intervalo válido")

    hemisphere = ("N" if value >= 0 else "S") if latitude else (
        "E" if value >= 0 else "W"
    )
    absolute = abs(value)
    degrees = int(absolute)
    minutes = (absolute - degrees) * 60.0
    degree_width = 2 if latitude else 3
    return f"{degrees:0{degree_width}d}{minutes:09.6f}", hemisphere


def print_position(position: Position) -> None:
    latitude_nmea = decimal_degrees_to_nmea(position.latitude, latitude=True)
    longitude_nmea = decimal_degrees_to_nmea(position.longitude, latitude=False)

    print(f"{position.talker}{position.sentence_type} UTC={position.utc}")
    print(f"  {position.detail}")
    print(f"  DD:   {position.latitude:.8f}, {position.longitude:.8f}")
    print(
        "  DDM:  "
        f"{decimal_degrees_to_ddm(position.latitude, latitude=True)}, "
        f"{decimal_degrees_to_ddm(position.longitude, latitude=False)}"
    )
    print(
        "  DMS:  "
        f"{decimal_degrees_to_dms(position.latitude, latitude=True)}, "
        f"{decimal_degrees_to_dms(position.longitude, latitude=False)}"
    )
    print(
        "  NMEA: "
        f"{latitude_nmea[0]},{latitude_nmea[1]},"
        f"{longitude_nmea[0]},{longitude_nmea[1]}"
    )


def split_into_chunks(data: bytearray, sizes: list[int]) -> Iterator[bytearray]:
    """Quebra o fluxo em leituras de tamanhos irregulares."""
    offset = 0
    size_index = 0
    while offset < len(data):
        size = sizes[size_index % len(sizes)]
        yield data[offset : offset + size]
        offset += size
        size_index += 1


def main() -> None:
    rmc = make_sentence(
        "GNRMC,123519.00,A,2333.0312,S,04637.99848,W,0.05,31.66,231126,,,A"
    )
    gga = make_sentence(
        "GNGGA,123519.00,2333.0312,S,04637.99848,W,1,10,0.8,760.0,M,-5.0,M,,"
    )

    corrupted = bytearray(rmc)
    corrupted[10] = ord("9")  # altera o payload, mas mantém o checksum antigo

    stream = bytearray(b"ruido antes da primeira sentenca\r\n") + rmc + gga + corrupted
    chunks = split_into_chunks(stream, [7, 2, 19, 5, 31, 3])

    for sentence in iter_nmea_lines(chunks):
        try:
            print_position(parse_position(sentence))
        except ValueError as error:
            print(f"Descartada {sentence!r}: {error}")


if __name__ == "__main__":
    main()
