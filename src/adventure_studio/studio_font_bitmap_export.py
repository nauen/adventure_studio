"""Write an indexed, editable BMP contact sheet from a native charset."""
from dataclasses import dataclass
from struct import pack

from .scumm_native_charset import parse_scummc_charset


# The standard ScummC reference colors are for editing, not the room palette.
_RGB = bytes.fromhex("000000 ffffff 0000ad 00aa00 00aaad ad0000 ad00ad ad5500 "
                     "adaaad 525552 5255ff 52ff52 52ffff ff5552 ff5555 ffff52")
_MAX_BYTES = 64 * 1024 * 1024


@dataclass(frozen=True)
class FontBitmapSheet:
    bmp: bytes
    width: int
    height: int
    columns: int
    colors: int
    populated_slots: tuple[int, ...]


def render_native_font_bitmap(data: bytes, width: int = 800, space: int = 8,
                              palette_size: int | None = None) -> FontBitmapSheet:
    """Keep slot positions and signed bearings in a bounded indexed image.

    The native char tool's reverse layout can underrun at an exact row
    boundary or when signed bearings extend outside its calculated cells.
    Count all slots and allocate their complete signed bounds first.
    """
    charset = parse_scummc_charset(data)
    if type(width) is not int or not 1 <= width <= 10000:
        raise ValueError("Die Bitmap-Breite muss zwischen 1 und 10000 Pixeln liegen.")
    if type(space) is not int or not 3 <= space <= 10000:
        raise ValueError("Der Bitmap-Abstand muss zwischen 3 und 10000 Pixeln liegen.")
    minimum_colors = (1 << charset.bits_per_pixel) + 1
    colors = minimum_colors if palette_size is None else palette_size
    if type(colors) is not int or not minimum_colors <= colors <= 256:
        raise ValueError(f"Die Palette braucht mindestens {minimum_colors} und höchstens 256 Farben.")

    occupied = tuple((index, glyph) for index, glyph in enumerate(charset.glyphs)
                     if glyph is not None)
    left = min(0, *(glyph.x_offset for _, glyph in occupied))
    top = min(0, *(glyph.y_offset for _, glyph in occupied))
    right = max(1, *(glyph.x_offset + glyph.width for _, glyph in occupied))
    bottom = max(charset.height, *(glyph.y_offset + glyph.height for _, glyph in occupied))
    inner_w, inner_h = right - left, bottom - top
    cell_w, cell_h = inner_w + 2 * space, inner_h + 2 * space
    columns = width // cell_w
    if not columns:
        raise ValueError(f"Die Bitmap ist zu schmal; die Glyphen benötigen {cell_w} Pixel Breite.")
    rows = (len(charset.glyphs) + columns - 1) // columns
    height = rows * cell_h
    stride = (width + 3) & ~3
    if stride * height > _MAX_BYTES:
        raise ValueError("Die gewählte Bitmap-Geometrie würde mehr als 64 MiB Bildebenen benötigen.")

    border = colors - 1
    pixels = bytearray(stride * height)

    def locate(x, y):
        return (height - 1 - y) * stride + x

    # Empty slots stay empty rather than being renumbered; only actual glyphs
    # get an editable red frame. Keep the bbox/bearings independent of palette.
    for slot, glyph in occupied:
        x = slot % columns * cell_w + space
        y = slot // columns * cell_h + space
        glyph_x = x + glyph.x_offset - left
        glyph_y = y + glyph.y_offset - top
        frame = bytes((border,)) * (inner_w + 2)
        for border_y in (y - 1, y + inner_h):
            start = locate(x - 1, border_y)
            pixels[start:start + len(frame)] = frame
        for line in range(y, y + inner_h):
            pixels[locate(x - 1, line)] = border
            pixels[locate(x + inner_w, line)] = border
        for line in range(glyph.height):
            start = locate(glyph_x, glyph_y + line)
            pixels[start:start + glyph.width] = glyph.pixels[line*glyph.width:(line+1)*glyph.width]

    palette = bytearray(colors * 4)
    for index in range(min(colors - 1, 16)):
        r, g, b = _RGB[index*3:index*3+3]
        palette[index*4:index*4+4] = bytes((b, g, r, 0))
    palette[border*4:border*4+4] = b"\0\0\xff\0"
    offset = 54 + len(palette)
    bitmap = (pack("<2sIII", b"BM", offset + len(pixels), 0, offset)
              + pack("<IiiHHIIiiII", 40, width, height, 1, 8, 0, len(pixels), 0, 0, colors, 0)
              + palette + pixels)
    return FontBitmapSheet(bitmap, width, height, columns, colors,
                           tuple(slot for slot, _ in occupied))
