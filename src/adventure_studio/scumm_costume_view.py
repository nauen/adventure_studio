"""Read-only inspection of classic SCUMM v6 COST pictures.

Indexed runs are column-major. Room colors are external to COST: its palette
table identifies room palette slots and does not contain RGB samples.
"""

from dataclasses import dataclass
from struct import unpack_from


@dataclass(frozen=True)
class NativeCostumePicture:
    width: int
    height: int
    x: int
    y: int
    advance_x: int
    advance_y: int
    pixels: bytes
    palette_slots: bytes

    def preview(self, palette):
        from PIL import Image

        if max(self.palette_slots) >= len(palette):
            raise ValueError("Die Raumfarbpalette enthält nicht alle im Kostüm benötigten Plätze.")
        image = Image.frombytes("P", (self.width, self.height), self.pixels)
        image.putpalette(bytes((0, 0, 0)) + bytes(
            channel for slot in self.palette_slots[1:] for channel in palette[slot]))
        image.info["transparency"] = 0
        return image.convert("RGBA")


def read_costume_palette(data: bytes):
    if data.startswith(b"BM"):
        from .studio_indexed_palette import read_indexed_artwork

        return read_indexed_artwork(data).palette
    from .scumm_binary import parse_chunks

    chunks = parse_chunks(data)
    if len(chunks) != 1 or chunks[0].tag != "PALS":
        raise ValueError("Eine native PALS-Datei oder ein indiziertes BMP wählen.")
    wrappers = chunks[0].find("WRAP")
    choices = wrappers[0].find("APAL") if len(wrappers) == 1 else ()
    if not choices or choices[0].size != 8 + 256 * 3:
        raise ValueError("Die native PALS-Grundpalette ist unvollständig.")
    rgb = data[choices[0].offset + 8:choices[0].end]
    return tuple(tuple(rgb[i:i+3]) for i in range(0, len(rgb), 3))


def _picture_offsets(data: bytes):
    if (len(data) < 8 or data[:4] != b"COST"
            or int.from_bytes(data[4:8], "big") != len(data)):
        raise ValueError("Keine vollständige native COST-Ressource.")
    data = memoryview(data)[8:]
    if len(data) < 58 or bytes(data[4:6]) != b"CO":
        raise ValueError("Klassischer COST-Kopf fehlt.")
    stored_size, anim_count, format = int.from_bytes(data[:4], "little"), data[6], data[7] & 0x7f
    if format not in (0x58, 0x59):
        raise ValueError("Dieses COST-Format wird noch nicht in der Vorschau unterstützt.")
    palette_end = 8 + (32 if format & 1 else 16)
    table_end = palette_end + 34 + 2 * (anim_count + bool(stored_size))
    if (stored_size not in (0, len(data)) or table_end > len(data)):
        raise ValueError("COST-Kopf oder Animationstabelle ist unvollständig.")
    command_offset = unpack_from("<H", data, palette_end)[0]
    limbs = unpack_from("<16H", data, palette_end + 2)[::-1]
    tables = sorted(set(limbs) - {0})
    if not tables or not table_end <= command_offset <= tables[0] or tables[-1] + 2 > len(data):
        raise ValueError("COST-Bildtabellen zeigen außerhalb der Ressource.")

    # The limb tables are packed before the first bitmap. Stop scanning as
    # soon as an entry points to the first bitmap, not at a fixed frame count.
    image_start = min(len(data), 0x10000)
    for position in range(tables[0], len(data) - 1, 2):
        if position >= image_start:
            break
        offset = unpack_from("<H", data, position)[0]
        if offset:
            if not tables[-1] + 2 <= offset <= len(data) - 12 or offset <= position:
                raise ValueError("Ungültiger COST-Bildzeiger.")
            image_start = min(image_start, offset)
    offsets = {}
    for limb, head in enumerate(limbs):
        if not head:
            continue
        end = next((p for p in tables if p > head), image_start)
        if end <= head or (end - head) % 2:
            raise ValueError("Ungültige COST-Bildtabelle.")
        # ScummC scc_cost.h represents a picture number as an unsigned byte.
        if (end - head) // 2 > 256:
            raise ValueError("COST-Bildnummer passt nicht in die native Bildtabelle.")
        for picture, position in enumerate(range(head, end, 2)):
            offset = unpack_from("<H", data, position)[0]
            if offset:
                if not image_start <= offset <= len(data) - 12:
                    raise ValueError("Ungültiger COST-Bildzeiger.")
                offsets[limb, picture] = offset
    if not offsets:
        raise ValueError("Keine COST-Bilder gefunden.")
    return data, bytes(data[8:palette_end]), offsets


def costume_pictures(data: bytes) -> tuple[tuple[int, int], ...]:
    return tuple(_picture_offsets(data)[2])


def read_costume_picture(data: bytes, limb: int, picture: int) -> NativeCostumePicture:
    data, slots, offsets = _picture_offsets(data)
    offset = offsets.get((limb, picture))
    if offset is None:
        raise ValueError("Dieses Bild ist im Kostüm nicht vorhanden.")
    stop = min((p for p in offsets.values() if p > offset), default=len(data))
    w, h, x, y, dx, dy = unpack_from("<HHhhhh", data, offset)
    size = w * h
    # Viewing one uploaded picture is bounded separately from the COST format.
    if not size or size > 16 * 1024 * 1024 or size > 255 * (stop - offset - 12):
        raise ValueError("COST-Bildgröße passt nicht in den verfügbaren Vorschaubereich.")
    shift = 3 if len(slots) == 32 else 4
    repeat_mask = (1 << shift) - 1
    columns = bytearray()
    position = offset + 12
    while position < stop and len(columns) < size:
        value = data[position]
        position += 1
        repeat = value & repeat_mask
        if not repeat:
            if position == stop:
                break
            repeat = data[position]
            position += 1
        if not repeat or repeat > size - len(columns):
            raise ValueError("Ungültige Wiederholung in COST-Bilddaten.")
        columns.extend(bytes((value >> shift,)) * repeat)
    if len(columns) != size:
        raise ValueError("COST-Bilddaten sind abgeschnitten.")
    pixels = bytearray(size)
    for column in range(w):
        pixels[column::w] = columns[column * h:(column + 1) * h]
    return NativeCostumePicture(w, h, x, y, dx, dy, bytes(pixels), slots)
