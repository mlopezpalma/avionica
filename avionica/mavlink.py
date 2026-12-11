"""MAVLink 2 mínimo: tramas, suma de control y carga de un enlace.

Lo justo para entender el protocolo de los autopilotos abiertos (PX4,
ArduPilot): cabecera de 10 bytes que empieza por 0xFD, identificador
de mensaje de 3 bytes, carga útil de hasta 255 bytes sin los ceros
del final, suma CRC-16/MCRF4XX (la X.25 de MAVLink) que acumula al
final un byte CRC_EXTRA propio de cada mensaje, y firma opcional de
13 bytes. Fuente: mavlink.io (guía de serialización) y common.xml.

Los campos de cada mensaje se ordenan por tamaño de tipo, de mayor a
menor, y el CRC_EXTRA se calcula a partir del nombre, los tipos y los
nombres de los campos: si emisor y receptor no tienen la misma
definición, la suma no cuadra y la trama se descarta.
"""
import struct

STX2 = 0xFD
CABECERA = 10            # bytes, con el STX: 1 + 9
SUMA = 2                 # bytes de CRC
FIRMA = 13               # bytes, solo si la trama va firmada

TIPOS = {   # tipo MAVLink -> (formato struct, bytes)
    "uint64_t": ("Q", 8), "int64_t": ("q", 8), "double": ("d", 8),
    "uint32_t": ("I", 4), "int32_t": ("i", 4), "float": ("f", 4),
    "uint16_t": ("H", 2), "int16_t": ("h", 2),
    "uint8_t": ("B", 1), "int8_t": ("b", 1), "char": ("c", 1),
}

# Definiciones de common.xml en el orden del XML: (tipo, nombre)
MENSAJES = {
    "HEARTBEAT": (0, [
        ("uint8_t", "type"), ("uint8_t", "autopilot"),
        ("uint8_t", "base_mode"), ("uint32_t", "custom_mode"),
        ("uint8_t", "system_status"), ("uint8_t", "mavlink_version")]),
    "ATTITUDE": (30, [
        ("uint32_t", "time_boot_ms"), ("float", "roll"),
        ("float", "pitch"), ("float", "yaw"), ("float", "rollspeed"),
        ("float", "pitchspeed"), ("float", "yawspeed")]),
    "GLOBAL_POSITION_INT": (33, [
        ("uint32_t", "time_boot_ms"), ("int32_t", "lat"),
        ("int32_t", "lon"), ("int32_t", "alt"),
        ("int32_t", "relative_alt"), ("int16_t", "vx"),
        ("int16_t", "vy"), ("int16_t", "vz"), ("uint16_t", "hdg")]),
}


def x25(datos, crc=0xFFFF):
    """CRC-16/MCRF4XX byte a byte, como en mavlink.io."""
    for b in datos:
        t = (b ^ crc) & 0xFF
        t = (t ^ (t << 4)) & 0xFF
        crc = ((crc >> 8) ^ (t << 8) ^ (t << 3) ^ (t >> 4)) & 0xFFFF
    return crc


def orden_cable(campos):
    """Orden en el cable: por tamaño de tipo, de mayor a menor."""
    return sorted(campos, key=lambda c: -TIPOS[c[0]][1])


def crc_extra(nombre):
    """Byte CRC_EXTRA: resume la definición del mensaje."""
    _, campos = MENSAJES[nombre]
    txt = nombre + " "
    for tipo, campo in orden_cable(campos):
        txt += tipo + " " + campo + " "
    c = x25(txt.encode("ascii"))
    return (c & 0xFF) ^ (c >> 8)


def longitud(nombre):
    """Bytes de la carga útil completa (sin truncar)."""
    return sum(TIPOS[t][1] for t, _ in MENSAJES[nombre][1])


def empaquetar(nombre, valores, seq=0, sys_id=1, comp_id=1):
    """Trama MAVLink 2 sin firmar. valores: dict campo -> número."""
    msg_id, campos = MENSAJES[nombre]
    fmt = "<" + "".join(TIPOS[t][0] for t, _ in orden_cable(campos))
    carga = struct.pack(fmt, *(valores.get(c, 0)
                               for _, c in orden_cable(campos)))
    carga = carga.rstrip(b"\0") or b"\0"   # MAVLink 2 trunca ceros
    cab = bytes([len(carga), 0, 0, seq & 0xFF, sys_id, comp_id]) \
        + msg_id.to_bytes(3, "little")
    crc = x25(bytes([crc_extra(nombre)]), x25(cab + carga))
    return bytes([STX2]) + cab + carga + crc.to_bytes(2, "little")


def desempaquetar(trama):
    """Devuelve (nombre, valores) o lanza ValueError si no cuadra."""
    if trama[0] != STX2:
        raise ValueError("no empieza por 0xFD")
    n = trama[1]
    msg_id = int.from_bytes(trama[7:10], "little")
    nombre = next(k for k, v in MENSAJES.items() if v[0] == msg_id)
    cab, carga = trama[1:10], trama[10:10 + n]
    crc = int.from_bytes(trama[10 + n:12 + n], "little")
    if x25(bytes([crc_extra(nombre)]), x25(cab + carga)) != crc:
        raise ValueError("suma de control incorrecta")
    _, campos = MENSAJES[nombre]
    carga = carga.ljust(longitud(nombre), b"\0")
    fmt = "<" + "".join(TIPOS[t][0] for t, _ in orden_cable(campos))
    vals = struct.unpack(fmt, carga)
    return nombre, dict(zip((c for _, c in orden_cable(campos)), vals))


def bytes_trama(nombre, firmada=False, carga=None):
    """Bytes que ocupa una trama en el cable (carga sin truncar)."""
    n = longitud(nombre) if carga is None else carga
    return CABECERA + n + SUMA + (FIRMA if firmada else 0)


def carga_enlace(flujo, baudios, bits_byte=10, firmada=False):
    """Fracción de un enlace serie que ocupa un flujo de telemetría.

    flujo: dict nombre -> mensajes por segundo. Un byte por un puerto
    serie 8N1 son 10 bits (inicio, 8 de datos y parada).
    """
    bps = sum(hz * bytes_trama(m, firmada) * bits_byte
              for m, hz in flujo.items())
    return bps / baudios
