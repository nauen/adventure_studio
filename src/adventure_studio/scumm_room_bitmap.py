"""Indexed pixels from the four opaque RMIM strip codecs the pinned ScummC emits."""
from PIL import Image

from .scumm_binary import _offsets, parse_chunks


def _strip(data: memoryview, count: int) -> bytes:
    code, color = data[:2]
    family, bits_per_color = divmod(code, 10)
    if family not in (1, 2, 6, 10) or not 4 <= bits_per_color <= 8:
        raise ValueError(f"Dieser Raum verwendet einen nicht unterstützten SMAP-Codec ({code}).")
    byte_index, buffer, available = 2, 0, 0

    def read(count):
        nonlocal byte_index, buffer, available
        while available < count:
            if byte_index >= len(data):
                raise ValueError("Ein SMAP-Streifen ist abgeschnitten.")
            buffer |= data[byte_index] << available
            available += 8
            byte_index += 1
        value = buffer & ((1 << count) - 1)
        buffer >>= count
        available -= count
        return value

    result = bytearray((color,))
    delta = -1
    while len(result) < count:
        if read(1):
            if not read(1):
                color, delta = read(bits_per_color), -1
            elif family in (1, 2):
                if read(1):
                    delta = -delta
                color = (color + delta) & 255
            else:
                change = read(3) - 4
                if change:
                    color = (color + change) & 255
                else:
                    repeat = read(8) if family == 10 else 0
                    if not 1 <= repeat <= count - len(result):
                        raise ValueError("Ein SMAP-Streifen enthält eine ungültige Lauflänge.")
                    result.extend(bytes((color,)) * repeat)
                    continue
        result.append(color)
    return bytes(result)


def decode_room_strips(smap: bytes, width: int, height: int) -> bytes:
    if type(width) is not int or type(height) is not int or width <= 0 or height <= 0 or width % 8:
        raise ValueError("Ungültige Abmessungen für ein SCUMM-Raumbild.")
    if Image.MAX_IMAGE_PIXELS is not None and width * height > Image.MAX_IMAGE_PIXELS:
        raise ValueError("Das Raumbild überschreitet die Bildgrößengrenze beim Import.")
    chunks = parse_chunks(smap)
    if len(chunks) != 1 or chunks[0].tag != "SMAP":
        raise ValueError("Ein gültiger SMAP-Bildblock fehlt.")
    stripes = width // 8
    _offsets(smap, chunks[0], stripes, 4, zero_ok=False)
    offsets = [int.from_bytes(smap[i:i + 4], "little") for i in range(8, 8 + 4 * stripes, 4)]
    offsets.append(len(smap))
    pixels = bytearray(width * height)
    for i, (start, end) in enumerate(zip(offsets, offsets[1:])):
        data = memoryview(smap)[start:end]
        if len(data) < 2:
            raise ValueError("Ein SMAP-Streifen ist abgeschnitten.")
        decoded = _strip(data, 8 * height)
        if data[0] // 10 == 1:  # The vertical codec writes columns, not rows.
            for x in range(8):
                begin = i * 8 + x
                pixels[begin::width] = decoded[x * height:(x + 1) * height]
        else:
            for y in range(height):
                begin = y * width + i * 8
                pixels[begin:begin + 8] = decoded[y * 8:(y + 1) * 8]
    return bytes(pixels)


def _one(chunks, tag):
    matches = [chunk for chunk in chunks if chunk.tag == tag]
    if len(matches) != 1:
        raise ValueError(f"{tag}: Der Raum benötigt genau einen passenden Bildblock.")
    return matches[0]


def room_background_image(resources, room_number):
    """Rebuild the indexed background using the room's first native palette."""
    rows = [r for r in resources if r.room == room_number and r.in_room]
    header = _one(rows, "RMHD").data
    if len(header) < 12:
        raise ValueError("RMHD: Raumbildgröße fehlt.")
    width = int.from_bytes(header[8:10], "little")
    height = int.from_bytes(header[10:12], "little")
    image = _one(rows, "RMIM").data
    wrapper = _one(parse_chunks(image), "RMIM")
    im00 = _one(wrapper.children, "IM00")
    smap = _one(im00.children, "SMAP")
    palette = _one(rows, "PALS").data
    pals = _one(parse_chunks(palette), "PALS")
    wrap = _one(pals.children, "WRAP")
    offs = _one(wrap.children, "OFFS")
    first = offs.offset + int.from_bytes(palette[offs.offset + 8:offs.offset + 12], "little")
    banks = [child for child in wrap.children if child.tag == "APAL" and child.offset == first]
    if offs.size < 12 or len(banks) != 1 or banks[0].size != 8 + 3 * 256:
        raise ValueError("PALS: Erste indizierte Raumpalette nicht gefunden.")
    colors = palette[banks[0].offset + 8:banks[0].end]
    bitmap = Image.frombytes("P", (width, height), decode_room_strips(image[smap.offset:smap.end], width, height))
    bitmap.putpalette(colors)
    return bitmap
