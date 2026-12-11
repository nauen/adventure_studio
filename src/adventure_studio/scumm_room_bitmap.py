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
    bitmap = Image.frombytes("P", (width, height), decode_room_strips(image[smap.offset:smap.end], width, height))
    bitmap.putpalette(_first_room_palette(rows))
    return bitmap


def _first_room_palette(rows):
    palette = _one(rows, "PALS").data
    pals = _one(parse_chunks(palette), "PALS")
    wrap = _one(pals.children, "WRAP")
    offs = _one(wrap.children, "OFFS")
    first = offs.offset + int.from_bytes(palette[offs.offset + 8:offs.offset + 12], "little")
    banks = [child for child in wrap.children if child.tag == "APAL" and child.offset == first]
    if offs.size < 12 or len(banks) != 1 or banks[0].size != 8 + 3 * 256:
        raise ValueError("PALS: Erste indizierte Raumpalette nicht gefunden.")
    return palette[banks[0].offset + 8:banks[0].end]



def _object_frames(resources, key):
    rows = [row for row in resources if row.key == key and row.in_room and row.tag == "OBIM"]
    if len(rows) != 1:
        raise ValueError("Bitte ein Objektbild aus diesem Spielpaket auswählen.")
    row = rows[0]
    native = _one(parse_chunks(row.data), "OBIM")
    head = _one(native.children, "IMHD")
    payload = row.data[head.offset + 8:head.end]
    if len(payload) < 18 or len(payload) != 18 + 4 * int.from_bytes(payload[16:18], "little"):
        raise ValueError("IMHD: Ungültiger Kopf des Objektbilds.")
    count = int.from_bytes(payload[2:4], "little")
    width, height = (int.from_bytes(payload[start:start + 2], "little") for start in (12, 14))
    if not width or not height:
        raise ValueError("IMHD: Ungültige Abmessungen des Objektbilds.")
    frames = [child for child in native.children if child.tag.startswith("IM") and child.tag[2:].isdigit()]
    by_state = {int(child.tag[2:]): child for child in frames}
    if len(frames) != count or len(by_state) != count or 0 in by_state:
        raise ValueError("OBIM: Fehlende oder doppelte Objektbild-Zustände.")
    return row, width, height, by_state


def object_frame_states(resources, key):
    return tuple(sorted(state for state, frame in _object_frames(resources, key)[3].items()
                        if frame.find("SMAP")))


def _decode_screen_bomp(data: memoryview):
    """Decode the classic-v6 BOMP image, separate from a sibling SMAP."""
    if len(data) < 10:
        raise ValueError("BOMP: Bildkopf ist abgeschnitten.")
    width = int.from_bytes(data[2:4], "little")
    height = int.from_bytes(data[4:6], "little")
    if min(width, height) <= 0 or height > (len(data) - 10) // 4:
        raise ValueError("BOMP: Ungültige Abmessungen oder fehlende Bildzeilen.")
    if Image.MAX_IMAGE_PIXELS is not None and width * height > Image.MAX_IMAGE_PIXELS:
        raise ValueError("BOMP: Das Bild überschreitet die Bildgrößengrenze beim Import.")
    pixels = bytearray()
    position = 10
    for _ in range(height):
        if position + 2 > len(data):
            raise ValueError("BOMP: Zeilenlänge fehlt.")
        end = position + 2 + int.from_bytes(data[position:position + 2], "little")
        position += 2
        if end > len(data):
            raise ValueError("BOMP: Eine Bildzeile reicht über das Bild hinaus.")
        remaining = width
        while remaining:
            if position >= end:
                raise ValueError("BOMP: Die Bildzeile endet vor der gespeicherten Breite.")
            code = data[position]
            position += 1
            count = min((code >> 1) + 1, remaining)
            stored = 1 if code & 1 else count
            if position + stored > end:
                raise ValueError("BOMP: Abgeschnittenes Pixelpaket.")
            if code & 1:
                pixels.extend(bytes((data[position],)) * count)
            else:
                pixels.extend(data[position:position + count])
            position += stored
            remaining -= count
        position = end
    return width, height, bytes(pixels)


def object_screen_frame_states(resources, key):
    """List actual screen-overlay representations, never infer them from SMAP."""
    return tuple(sorted(state for state, frame in _object_frames(resources, key)[3].items()
                        if frame.find("BOMP")))


def object_frame_image(resources, key, state, *, screen_overlay=False):
    row, width, height, frames = _object_frames(resources, key)
    if type(state) is not int or state not in frames:
        raise ValueError("Dieser Bildzustand ist im gewählten Objekt nicht verfügbar.")
    if screen_overlay:
        bomp = _one(frames[state].children, "BOMP")
        width, height, pixels = _decode_screen_bomp(memoryview(row.data)[bomp.offset + 8:bomp.end])
    else:
        smap = _one(frames[state].children, "SMAP")
        pixels = decode_room_strips(row.data[smap.offset:smap.end], width, height)
    palette = _first_room_palette([item for item in resources if item.room == row.room and item.in_room])
    bitmap = Image.frombytes("P", (width, height), pixels)
    bitmap.putpalette(palette)
    if screen_overlay:
        bitmap.info["transparency"] = 255
    return bitmap
