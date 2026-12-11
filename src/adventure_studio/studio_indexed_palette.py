"""Palette-index tools for indexed ScummC artwork, without color quantizing."""
from dataclasses import dataclass, replace
from io import BytesIO
from struct import unpack_from

from PIL import Image

from .scumm_assets import _indexed_bmp


@dataclass(frozen=True)
class IndexedArtwork:
    width: int
    height: int
    palette: tuple[tuple[int, int, int], ...]
    indices: bytes

    def bmp(self):
        return _indexed_bmp(self.width, self.height, self.indices, self.palette)

    def preview(self):
        image = Image.frombytes("P", (self.width, self.height), self.indices)
        image.putpalette(bytes(channel for color in self.palette for channel in color))
        image.thumbnail((960, 600), Image.Resampling.NEAREST)
        return image.convert("RGB")


def _read_bmp(data):
    if len(data) < 54:
        raise ValueError("Der BMP-Kopf ist unvollständig.")
    offset, dib = unpack_from("<II", data, 10)
    width, signed_height, planes, depth, compression = unpack_from("<iiHHI", data, 18)
    palette_start = 14 + dib
    count, = unpack_from("<I", data, 46)
    if (dib < 40 or width <= 0 or signed_height == 0 or planes != 1
            or depth not in (1, 4, 8) or compression != 0):
        raise ValueError("Ein unkomprimiertes indiziertes 1-, 4- oder 8-Bit-BMP wählen.")
    count = count or (1 << depth)
    height = abs(signed_height)
    stride = (width * depth + 31) // 32 * 4
    if (count > 1 << depth or offset < palette_start + 4 * count
            or offset + height * stride > len(data)):
        raise ValueError("BMP-Palette oder Pixeldaten sind unvollständig.")
    palette = tuple(tuple(data[i:i+3][::-1]) for i in
                    range(palette_start, palette_start + 4 * count, 4))
    ys = range(height - 1, -1, -1) if signed_height > 0 else range(height)
    rows = (data[offset+y*stride:offset+(y+1)*stride] for y in ys)
    if depth == 8:
        pixels = b"".join(row[:width] for row in rows)
    else:
        mask = (1 << depth) - 1
        pixels = bytes((row[x*depth//8] >> (8 - depth - x*depth % 8)) & mask
                       for row in rows for x in range(width))
    return IndexedArtwork(width, height, palette, pixels)


def _read_png(data):
    try:
        with Image.open(BytesIO(data), formats=["PNG"]) as source:
            if source.mode != "P" or getattr(source, "n_frames", 1) != 1:
                raise ValueError("Ein statisches PNG mit indizierter Palette wählen.")
            alpha = source.info.get("transparency")
            if isinstance(alpha, int) or (alpha is not None and any(a != 255 for a in alpha)):
                raise ValueError("BMP-Ausgabe unterstützt keine Transparenz; ein deckendes Bild wählen.")
            flat = source.getpalette()
            if flat is None or len(flat) % 3:
                raise ValueError("PNG-Palette ist ungültig.")
            palette = tuple(tuple(flat[i:i+3]) for i in range(0, len(flat), 3))
            return IndexedArtwork(source.width, source.height, palette, source.tobytes())
    except (OSError, Image.DecompressionBombError) as error:
        raise ValueError("PNG-Bilddaten sind nicht lesbar.") from error


def _gif_first_palette(data):
    # Pillow may discard an identity grayscale table; BMP still needs its exact size.
    def table(start, flags):
        return data[start:start+(6 << (flags & 7))] if flags & 128 else b""

    global_table = table(13, data[10])
    offset = 13 + len(global_table)
    while data[offset:offset+1] == b"\x21":  # extension label and its data sub-blocks
        offset += 2
        while data[offset]:
            offset += 1 + data[offset]
        offset += 1
    if data[offset:offset+1] != b"\x2c":
        raise ValueError("GIF enthält kein erstes Bild.")
    flags = data[offset+9]
    return table(offset+10, flags) if flags & 128 else global_table


def _read_gif(data):
    try:
        with Image.open(BytesIO(data), formats=["GIF"]) as source:
            flat = _gif_first_palette(data)
            if source.mode not in ("P", "L") or not flat or len(flat) % 3:
                raise ValueError("GIF-Palette ist ungültig.")
            indices = source.tobytes()
            alpha = source.info.get("transparency")
            if alpha is not None and alpha in indices:
                raise ValueError("BMP-Ausgabe unterstützt keine Transparenz; ein deckendes Bild wählen.")
            palette = tuple(tuple(flat[i:i+3]) for i in range(0, len(flat), 3))
            return IndexedArtwork(source.width, source.height, palette, indices)
    except (OSError, EOFError, IndexError, Image.DecompressionBombError) as error:
        raise ValueError("GIF-Bilddaten sind nicht lesbar.") from error


def read_indexed_artwork(data: bytes) -> IndexedArtwork:
    if data.startswith(b"BM"):
        artwork = _read_bmp(data)
    elif data.startswith(b"\x89PNG\r\n\x1a\n"):
        artwork = _read_png(data)
    elif data.startswith((b"GIF87a", b"GIF89a")):
        artwork = _read_gif(data)
    else:
        raise ValueError("Ein indiziertes PNG, BMP oder GIF wählen.")
    # limit: native: indexed SCUMM v6 artwork uses one-byte pixel indices.
    if not artwork.palette or len(artwork.palette) > 256 or max(artwork.indices) >= len(artwork.palette):
        raise ValueError("Mindestens ein Pixel verweist auf einen nicht vorhandenen Palettenplatz.")
    return artwork


def swap_palette_slots(artwork: IndexedArtwork, first: int, second: int) -> IndexedArtwork:
    """Match imgremap: exchange RGB entries and their indices, not image colors."""
    if any(type(slot) is not int or not 0 <= slot < len(artwork.palette)
           for slot in (first, second)):
        raise ValueError(f"Palettenplätze müssen zwischen 0 und {len(artwork.palette)-1} liegen.")
    palette = list(artwork.palette)
    palette[first], palette[second] = palette[second], palette[first]
    lookup = bytearray(range(256))
    lookup[first], lookup[second] = lookup[second], lookup[first]
    return replace(artwork, palette=tuple(palette), indices=artwork.indices.translate(lookup))


def join_artwork_palettes(sources, picture: int = 0) -> IndexedArtwork:
    """Match palcat: concatenate entries exactly, use one source's shifted pixels."""
    if type(picture) is not int or not 0 <= picture < len(sources):
        raise ValueError("Bitte eines der Bilder als Bildquelle wählen.")
    palette = tuple(rgb for source in sources for rgb in source.palette)
    # limit: native: merged palette indices must fit one byte in the BMP and SCUMM v6 room.
    if len(palette) > 256:
        raise ValueError(f"Die gemeinsame Palette hätte {len(palette)} Einträge; v6 erlaubt höchstens 256.")
    prefix = sum(len(source.palette) for source in sources[:picture])
    base = sources[picture]
    return replace(base, palette=palette, indices=bytes(index + prefix for index in base.indices))