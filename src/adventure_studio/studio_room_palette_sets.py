"""Edit named palette overrides without touching room pixel indices."""

from dataclasses import replace
import re

from PIL import Image

from .scumm_project import canonical_json, parse_document
from .scumm_room_palette_sets import RoomPaletteSet, RoomPaletteSwitch, preview_room_palette_set


def _room(raw, name):
    if not raw:
        raise ValueError("Bitte ein natives Projekt öffnen.")
    document = parse_document(raw)
    room = next((item for item in document.rooms if item.name == name), None)
    if room is None:
        raise ValueError("Bitte einen vorhandenen Raum auswählen.")
    return document, room


def room_palette_sets(raw, room_name):
    return _room(raw, room_name)[1].palette_sets


def palette_set_fields(raw, room_name, selected):
    variant = next((item for item in room_palette_sets(raw, room_name) if item.name == selected), None)
    if variant is None:
        return "Palettensatz", ""
    return variant.name, "\n".join(f"{index}=#{bytes(color).hex().upper()}" for index, color in variant.changes)


def _candidate(raw, room_name, selected, new_name, changes):
    document, room = _room(raw, room_name)
    variants = list(room.palette_sets)
    index = next((i for i, item in enumerate(variants) if item.name == selected), None)
    if selected and index is None:
        raise ValueError("Der ausgewählte Palettensatz ist nicht mehr in diesem Raum.")
    if new_name is None:
        if index is None:
            raise ValueError("Bitte einen gespeicherten Palettensatz auswählen.")
        variant = None
        del variants[index]
    else:
        entries = []
        for line in changes.splitlines():
            if not line.strip():
                continue
            match = re.fullmatch(r"\s*([0-9]{1,3})\s*=\s*#([0-9a-fA-F]{6})\s*", line)
            if not match:
                raise ValueError("Jede Zeile braucht einen Farbplatz und #RRGGBB, z. B. 6=#403060.")
            entries.append((int(match[1]), tuple(bytes.fromhex(match[2]))))
        variant = RoomPaletteSet(new_name.strip(), tuple(sorted(entries)))
        if index is None:
            variants.append(variant)
        else:
            variants[index] = variant

    sequences = document.interaction_sequences
    if index is not None and (variant is None or selected != variant.name):
        def bound(step):
            return isinstance(step, RoomPaletteSwitch) and step.name == selected

        if variant is None:
            if any(seq.room == room_name and any(map(bound, seq.steps)) for seq in sequences):
                raise ValueError("Der Palettensatz wird in einer Interaktion benutzt. Entferne zuerst den zugehörigen Schritt.")
        else:
            sequences = tuple(replace(seq, steps=tuple(
                replace(step, name=variant.name) if bound(step) else step for step in seq.steps
            )) if seq.room == room_name else seq for seq in sequences)
    changed = replace(room, palette_sets=tuple(variants))
    updated = replace(document, rooms=tuple(changed if r is room else r for r in document.rooms),
                      interaction_sequences=sequences)
    return canonical_json(updated), room, variant


def edit_room_palette_set(raw, room_name, selected, name, changes):
    return _candidate(raw, room_name, selected, name, changes)[0]


def preview_room_palette(raw, room_name, selected, name, changes):
    _, room, variant = _candidate(raw, room_name, selected, name, changes)
    base = room.palette
    palette = preview_room_palette_set(base, base, variant)

    def image(colors):
        out = Image.frombytes("P", (room.geometry.room_width, room.geometry.room_height), room.pixels)
        out.putpalette(bytes(channel for color in colors for channel in color))
        return out.convert("RGB")

    count = len(variant.changes)
    slots = "Farbplatz" if count == 1 else "Farbplätze"
    return (f"{variant.name}: {count} {slots}. Vorschau ohne laufende Effekte.",
            image(base), image(palette))
