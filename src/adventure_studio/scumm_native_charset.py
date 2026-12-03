"""Read the standalone CHAR written by ScummC for an offline glyph preview.

Layout: char.c:charmap_to_char, ScummC 2f61ce0f7b50. Signed position
bytes follow stock ScummVM's CharsetRendererClassic. This is not a
parser for NUT, pre-v6 fonts, or container files from original games.
"""
from dataclasses import dataclass
from struct import unpack_from


@dataclass(frozen=True)
class NativeGlyph:
    width: int
    height: int
    x_offset: int
    y_offset: int
    pixels: bytes  # one palette index per pixel, in native row order


@dataclass(frozen=True)
class NativeCharset:
    bits_per_pixel: int
    height: int
    palette: tuple[int, ...]
    glyphs: tuple[NativeGlyph | None, ...]


def parse_scummc_charset(data: bytes) -> NativeCharset:
    if len(data) < 33 or not data.startswith(b"CHAR"):
        raise ValueError("Keine eigenständige ScummC-CHAR-Datei.")
    outer_size, = unpack_from(">I", data, 4)
    inner_size, version = unpack_from("<IH", data, 8)
    if outer_size != len(data) or inner_size != len(data) - 23:
        raise ValueError("Die gespeicherte CHAR-Länge stimmt nicht.")
    if version != 0x0363:
        raise ValueError("Die CHAR-Kennung entspricht nicht dem ScummC-Format.")
    font_base = 29
    depth, height, count = unpack_from("<BBH", data, font_base)
    if depth not in {1, 2, 4}:
        raise ValueError("Die CHAR-Farbtiefe muss 1, 2 oder 4 Bit betragen.")
    if height < 1:
        raise ValueError("Die CHAR-Schrifthöhe muss größer als Null sein.")
    table_end = font_base + 4 + 4 * count
    if not 1 <= count <= 256 or table_end > len(data):
        raise ValueError("Die CHAR-Zeichentabelle ist unvollständig oder zu groß für v6.")

    glyphs = []
    records = {}
    ranges = []
    mask = (1 << depth) - 1
    for slot in range(count):
        relative, = unpack_from("<I", data, font_base + 4 + 4 * slot)
        if relative == 0:
            glyphs.append(None)
            continue
        pos = font_base + relative
        if pos in records:
            glyphs.append(records[pos])
            continue
        if pos < table_end or pos + 4 > len(data):
            raise ValueError(f"Ungültiger CHAR-Offset für Zeichen {slot}.")
        width, rows, x, y = unpack_from("<BBbb", data, pos)
        if width == 0 or rows == 0:
            raise ValueError(f"Ungültige Bildmaße für CHAR-Zeichen {slot}.")
        bit_count = width * rows * depth
        end = pos + 4 + (bit_count + 7) // 8
        if end > len(data):
            raise ValueError(f"Unvollständige Bilddaten für CHAR-Zeichen {slot}.")
        ranges.append((pos, end))
        pixels = bytes(
            (data[pos + 4 + (bit // 8)] >> (8 - depth - (bit % 8))) & mask
            for bit in range(0, bit_count, depth)
        )
        records[pos] = NativeGlyph(width, rows, x, y, pixels)
        glyphs.append(records[pos])

    occupied = sorted(ranges)
    if any(first_end > second_start for (_, first_end), (second_start, _) in zip(occupied, occupied[1:])):
        raise ValueError("CHAR-Zeichendaten überlappen sich.")
    if not records:
        raise ValueError("Die CHAR-Datei enthält keine Glyphen.")
    return NativeCharset(depth, height, tuple(data[14:29]), tuple(glyphs))
