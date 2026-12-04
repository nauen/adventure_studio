"""Append named SCUMM v6 APAL variants to a compiler-generated PALS chunk."""

from dataclasses import dataclass
from struct import pack


@dataclass(frozen=True)
class RoomPaletteSet:
    name: str
    changes: tuple[tuple[int, tuple[int, int, int]], ...]

    def __post_init__(self):
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("Der Palettensatz braucht einen Namen.")
        seen = set()
        for index, rgb in self.changes:
            if type(index) is not int or not 0 <= index <= 255 or index in seen:
                raise ValueError("Ein eindeutiger Palettenplatz von 0 bis 255 ist erforderlich.")
            if (not isinstance(rgb, tuple) or len(rgb) != 3
                    or any(type(channel) is not int or not 0 <= channel <= 255 for channel in rgb)):
                raise ValueError("Eine Palettenfarbe braucht drei ganze RGB-Werte von 0 bis 255.")
            seen.add(index)


@dataclass(frozen=True)
class RoomPaletteSwitch:
    name: str | None = None

    def __post_init__(self):
        if self.name is not None and (not isinstance(self.name, str) or not self.name.strip()):
            raise ValueError("Bitte einen Palettensatz oder die Grundpalette wählen.")


def validate_room_palette_sets(variants, palette_size):
    # limit: native: the room palette selector uses signed 16-bit script operands, index 0 is the base.
    if len(variants) > 32767:
        raise ValueError("Die zusätzlichen SCUMM-v6-Palettenslots brauchen Indizes von 1 bis 32767.")
    if any(not isinstance(variant, RoomPaletteSet) for variant in variants):
        raise ValueError("Ungültiger Palettensatz.")
    if len({item.name for item in variants}) != len(variants):
        raise ValueError("Die Namen der Palettensätze müssen im Raum eindeutig sein.")
    if any(index >= palette_size for variant in variants for index, _ in variant.changes):
        raise ValueError("Ein Palettensatz darf nur vorhandene Farbplätze ändern.")


def room_palette_set_index(name: str | None, variants: tuple[RoomPaletteSet, ...]) -> int:
    if name is None:
        return 0
    for index, variant in enumerate(variants, 1):
        if variant.name == name:
            return index
    raise ValueError(f"Palettensatz {name} existiert nicht im Raum.")


def preview_room_palette_set(base, current, variant: RoomPaletteSet | None):
    """Compare room colors in the classic v6 profile, without runtime cycles."""
    # limit: native: classic v6 palette entries are addressed with one byte.
    if not 1 <= len(base) <= 256 or not 1 <= len(current) <= 256:
        raise ValueError("Eine native Palette enthält zwischen 1 und 256 Farben.")
    planned = [*base, *((0, 0, 0),) * (256 - len(base))]
    previous = (*current, *((0, 0, 0),) * (256 - len(current)))
    if variant is not None:
        for index, color in variant.changes:
            planned[index] = color
    # In classic v6 uniform near-white values above slot 15 mark unused colors.
    return tuple(color if index < 16 or min(color) < 252 else previous[index]
                 for index, color in enumerate(planned))


def _chunk(tag, data):
    return tag + pack(">I", 8 + len(data)) + data


def append_room_palette_sets(pals: bytes, variants: tuple[RoomPaletteSet, ...]) -> bytes:
    """Preserve the exact base palette, including linker-prepared icon colors."""
    if not variants:
        return pals
    # The pinned ScummC writer emits one complete 256-color APAL in this layout.
    header = (b"PALS" + pack(">I", 804) + b"WRAP" + pack(">I", 796)
              + b"OFFS" + pack(">I", 12) + pack("<I", 12) + b"APAL" + pack(">I", 776))
    if len(pals) != 804 or not pals.startswith(header):
        raise ValueError("Erwartet wurde genau eine kanonische PALS-Palette von ScummC.")
    validate_room_palette_sets(variants, 256)
    base = pals[36:]
    apals = [_chunk(b"APAL", base)]
    for variant in variants:
        palette = bytearray(base)
        for index, rgb in variant.changes:
            palette[index * 3:index * 3 + 3] = bytes(rgb)
        apals.append(_chunk(b"APAL", palette))
    count = len(apals)
    # Offsets point from the OFFS payload to the RGB data (not the APAL tag).
    offs = b"".join(pack("<I", 4 * count + 8 + 776 * i) for i in range(count))
    return _chunk(b"PALS", _chunk(b"WRAP", _chunk(b"OFFS", offs) + b"".join(apals)))


def install_room_palette_sets(room_object: bytes, variants: tuple[RoomPaletteSet, ...]) -> bytes:
    """Replace only the PALS chunk before ScummC links the room."""
    if not variants:
        return room_object
    if (len(room_object) < 9 or room_object[:4] != b"room" or room_object[8] != 6
            or int.from_bytes(room_object[4:8], "big") != len(room_object)):
        raise ValueError("Ungültiges ScummC-v6-Raumobjekt.")
    found = None
    pos = 9  # version byte after room header
    while pos < len(room_object):
        size = int.from_bytes(room_object[pos+4:pos+8], "big")
        if size < 8 or pos + size > len(room_object):
            raise ValueError("Ungültiger ScummC-v6-Raumabschnitt.")
        if room_object[pos:pos+4] == b"PALS":
            if found is not None:
                raise ValueError("Mehr als ein PALS-Raumabschnitt.")
            found = (pos, pos + size)
        pos += size
    if found is None:
        raise ValueError("PALS-Raumabschnitt fehlt.")
    first, end = found
    palette = append_room_palette_sets(room_object[first:end], variants)
    return _chunk(b"room", room_object[8:first] + palette + room_object[end:])
