"""Decode a standalone SCUMM v6 ZP0n mask without changing the game palette."""

from dataclasses import dataclass
from io import BytesIO
from struct import iter_unpack, unpack_from

from PIL import Image

from .scumm_assets import _binary_mask_bmp


# The expanded bitmap and the preview each hold one byte per pixel.
MAX_DECODE_PIXELS = 64 * 1024 * 1024
_BYTE_MASKS = tuple(bytes((n >> offset) & 1 for offset in range(7, -1, -1)) for n in range(256))


@dataclass(frozen=True)
class ZPlaneMask:
    index: int
    width: int
    height: int
    pixels: bytes

    def bmp(self) -> bytes:
        return _binary_mask_bmp(self.width, self.height, self.pixels)

    def png(self) -> bytes:
        image = Image.frombytes("L", (self.width, self.height), self.pixels.translate(_BLACK_WHITE))
        out = BytesIO()
        image.save(out, format="PNG")
        return out.getvalue()


_BLACK_WHITE = bytes(255 if n else 0 for n in range(256))


def _strip(data: bytes, offset: int, height: int) -> bytes:
    rows = bytearray()
    while len(rows) < height:
        if offset >= len(data):
            raise ValueError("Z-Ebene endet mitten in einem Streifen.")
        token = data[offset]
        offset += 1
        # The format stores each strip vertically. Native unsigned-byte run
        # counters interpret an encoded zero as 256, not a terminator.
        take = min((token & 127) or 256, height - len(rows))
        if token & 128:
            if offset >= len(data):
                raise ValueError("Der Wert eines wiederholten Z-Streifens fehlt.")
            rows.extend(bytes((data[offset],)) * take)
            offset += 1
        else:
            if offset + take > len(data):
                raise ValueError("Die Reihe eines Z-Streifens ist unvollständig.")
            rows.extend(data[offset:offset+take])
            offset += take
    return bytes(rows)


def decode_zplane(data: bytes, width: int, height: int) -> ZPlaneMask:
    """Decode a whole ZP00–ZP09 chunk; the enclosing resource provides dimensions."""
    if (type(width) is not int or type(height) is not int or not 1 <= width <= 65535
            or not 1 <= height <= 65535 or width % 8):
        raise ValueError("Breite muss ein positives Vielfaches von 8 sein; Höhe 1 bis 65535.")
    if width * height > MAX_DECODE_PIXELS:
        raise ValueError("Die entpackte Z-Maske überschreitet das Speicherbudget von 64 MiB pro Bild.")
    if len(data) < 8 or data[:3] != b"ZP0" or data[3] not in b"0123456789":
        raise ValueError("Eine native ZP00–ZP09-Datei auswählen.")
    if unpack_from(">I", data, 4)[0] != len(data):
        raise ValueError("Die native Z-Ebene hat nicht die angegebene Chunk-Länge.")

    columns = width // 8
    first_strip = 8 + columns * 2
    if len(data) < first_strip:
        raise ValueError("Die Streifen-Tabelle der Z-Ebene ist unvollständig.")
    pixels = bytearray(width * height)
    for column, (offset,) in enumerate(iter_unpack("<H", data[8:first_strip])):
        if offset == 0:
            continue
        if not first_strip <= offset < len(data):
            raise ValueError("Ein Z-Streifen verweist außerhalb des Bildblocks.")
        left = column * 8
        for y, bits in enumerate(_strip(data, offset, height)):
            start = y * width + left
            pixels[start:start+8] = _BYTE_MASKS[bits]
    return ZPlaneMask(data[3] - ord("0"), width, height, bytes(pixels))
