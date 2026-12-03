"""Read indexed glyph sheets with ScummC's border convention before conversion."""

from dataclasses import dataclass
from struct import pack, unpack_from


@dataclass(frozen=True)
class BitmapGlyphSlot:
    slot: int
    x: int
    y: int
    width: int
    height: int


@dataclass(frozen=True)
class BitmapCharsetPlan:
    width: int
    height: int
    colors: int
    base_slot: int
    glyphs: tuple[BitmapGlyphSlot, ...]


def _indexed(data: bytes):
    if not isinstance(data, bytes) or len(data) < 54 or not data.startswith(b"BM"):
        raise ValueError("Keine lesbare BMP-Glyphentabelle.")
    pixel_offset, dib_size = unpack_from("<II", data, 10)
    width, height, planes, depth, compression = unpack_from("<iiHHI", data, 18)
    palette_offset = 14 + dib_size
    if (dib_size < 40 or width <= 0 or height < 2 or planes != 1
            or depth not in {4, 8} or compression != 0):
        raise ValueError("Bitte ein unkomprimiertes indiziertes 4- oder 8-Bit-BMP (unten beginnend) wählen.")
    colors, = unpack_from("<I", data, 46)
    colors = colors or (1 << depth)
    if 6 <= colors <= 9:
        raise ValueError("ScummC erzeugt aus 6–9 Palettenfarben eine nicht schreibbare CHAR-Farbtiefe.")
    if not 3 <= colors <= min(17, 1 << depth):
        raise ValueError("Die Glyphentabelle braucht 3–5 oder 10–17 definierte Palettenfarben.")
    if pixel_offset < palette_offset + 4 * colors or pixel_offset > len(data):
        raise ValueError("Die BMP-Farbpalette ist unvollständig.")
    stride = ((width * depth + 31) // 32) * 4
    if stride * height > len(data) - pixel_offset:
        raise ValueError("Die BMP-Bilddaten sind unvollständig.")
    palette = data[palette_offset:palette_offset + colors * 4]
    rows = []
    for y in range(height - 1, -1, -1):
        start = pixel_offset + stride * y
        raw = data[start:start + stride]
        row = (raw[:width] if depth == 8 else bytes(
            raw[x // 2] >> 4 if x % 2 == 0 else raw[x // 2] & 15 for x in range(width)
        ))
        if max(row) >= colors:
            raise ValueError("Das BMP benutzt undefinierte Palettenfarben.")
        rows.append(row)
    return width, height, colors, palette, rows


def _scan(rows, width, height, border, start_slot):
    glyphs = []
    for y in range(1, height):
        x = 0
        while x < width:
            if rows[y][x] != border or rows[y - 1][x] == border:
                x += 1
                continue
            right = x + 1
            while right < width and rows[y][right] == border:
                right += 1
            bottom = y + 1
            while bottom < height and rows[bottom][x] == border:
                bottom += 1
            w, h = right - x - 2, bottom - y - 2
            if w < 0 or h < 0:
                x += 1
                continue
            if not 1 <= w <= 255 or not 1 <= h <= 255:
                raise ValueError("Die sichtbare ScummC-Glyphe benötigt 1–255 Pixel Breite und Höhe.")
            slot = start_slot + len(glyphs)
            if slot > 255:
                raise ValueError("Die letzte Glyphe überschreitet den SCUMM-v6-Slot 255.")
            if any(border in rows[yy][x + 1:x + 1 + w] for yy in range(y + 1, y + 1 + h)):
                raise ValueError(f"Die Führungslinie ist in Slot {slot} als Glyphenfarbe verwendet.")
            glyphs.append(BitmapGlyphSlot(slot, x + 1, y + 1, w, h))
            x = right
    if not glyphs:
        raise ValueError("Die letzte Palettenfarbe markiert keine Glyphen im BMP.")
    return tuple(glyphs)


def _prepared(data, start_slot):
    if type(start_slot) is not int or not 0 <= start_slot <= 255:
        raise ValueError("Der Startslot muss zwischen 0 bis 255 liegen.")
    width, height, colors, palette, rows = _indexed(data)
    shape = _scan(rows, width, height, colors - 1, start_slot)
    return BitmapCharsetPlan(width, height, colors, start_slot, shape), palette, rows


def inspect_scumm_charset_bitmap(data: bytes, start_slot: int) -> BitmapCharsetPlan:
    return _prepared(data, start_slot)[0]


def canonical_scumm_charset_bitmap(data: bytes, start_slot: int) -> tuple[BitmapCharsetPlan, bytes]:
    """Pass only a simple 8-bit BMP to native ScummC, keeping colors and pixels."""
    plan, palette, rows = _prepared(data, start_slot)
    stride = (plan.width + 3) & ~3
    pixels = b"".join(row.ljust(stride, b"\0") for row in reversed(rows))
    offset = 14 + 40 + len(palette)
    return plan, (pack("<2sIII", b"BM", offset + len(pixels), 0, offset)
                  + pack("<IiiHHIIiiII", 40, plan.width, plan.height, 1, 8, 0,
                         len(pixels), 0, 0, plan.colors, 0) + palette + pixels)
