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


def room_palette_set_index(name: str | None, variants: tuple[RoomPaletteSet, ...]) -> int:
    if name is None:
        return 0
    for index, variant in enumerate(variants, 1):
        if variant.name == name:
            return index
    raise ValueError(f"Palettensatz {name} existiert nicht im Raum.")


def preview_room_palette_set(base, current, variant: RoomPaletteSet | None):
    """Compare room colors in the classic v6 profile, without runtime cycles."""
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
    if len({item.name for item in variants}) != len(variants):
        raise ValueError("Die Namen der Palettensätze müssen im Raum eindeutig sein.")
    if len(variants) > 32767:
        raise ValueError("Die zusätzlichen SCUMM-v6-Palettenslots brauchen Indizes von 1 bis 32767.")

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
