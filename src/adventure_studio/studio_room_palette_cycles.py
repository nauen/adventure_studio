"""Author native CYCL room tracks using the existing export contract."""
from collections import Counter
from dataclasses import replace
from typing import NamedTuple

from PIL import Image

from .palette_animation import PaletteCycle, palette_at_tick
from .scumm_project import canonical_json, parse_document
from .scumm_room_cycle_speed import RoomCycleSpeed


class PaletteTimelinePreview(NamedTuple):
    original: Image.Image
    progressed: Image.Image
    summary: str


def _room(raw, name):
    if not raw:
        raise ValueError("Bitte ein natives Projekt öffnen.")
    document = parse_document(raw)
    room = next((candidate for candidate in document.rooms if candidate.name == name), None)
    if room is None:
        raise ValueError("Bitte einen vorhandenen Raum auswählen.")
    return document, room


def palette_cycles(raw, room_name):
    return _room(raw, room_name)[1].palette_cycles


def _protected(room):
    return {0} | {index for hotspot in room.hotspots for pixels in
                  (hotspot.sprite_pixels, hotspot.open_sprite_pixels, hotspot.third_sprite_pixels)
                  if pixels is not None for index in pixels}


def palette_index_overview(raw, room_name):
    _, room = _room(raw, room_name)
    used = Counter(room.pixels)
    protected = _protected(room)
    return [[index, "#" + "".join(f"{channel:02X}" for channel in rgb),
             used[index], "geschützt" if index in protected else ""]
            for index, rgb in enumerate(room.palette)]


def _candidate(raw, room_name, selected, new):
    document, room = _room(raw, room_name)
    others = list(room.palette_cycles)
    try:
        index = next(i for i, cycle in enumerate(others) if cycle.name == selected)
    except StopIteration:
        index = None
    if selected and index is None:
        raise ValueError("Der ausgewählte Farbzyklus ist nicht mehr in diesem Raum.")
    if new is not None:
        if not 0 <= new.first < new.last < len(room.palette):
            raise ValueError("Zwei aufsteigende, vorhandene Palettenindizes auswählen.")
        if not 1 <= new.period_ticks <= 16384:
            raise ValueError("Das native Farbtempo muss zwischen 1 und 16384 Ticks liegen.")
        if _protected(room).intersection(range(new.first, new.last + 1)):
            raise ValueError("Dieser Bereich berührt den geschützten Index 0 oder Objektfarben.")
        if any(c.name == new.name and i != index for i, c in enumerate(others)):
            raise ValueError("Diesen Farbzyklus-Namen gibt es im Raum schon.")
    if index is None:
        if new is None:
            raise ValueError("Bitte einen gespeicherten Farbzyklus für diesen Raum wählen.")
        others.append(new)
    elif new is None:
        del others[index]
    else:
        others[index] = new
    changed = replace(room, palette_cycles=tuple(others))
    sequences = document.interaction_sequences
    if index is not None and (new is None or new.name != selected):
        def bound(step):
            return isinstance(step, RoomCycleSpeed) and step.name == selected

        if new is None and any(seq.room == room.name and any(map(bound, seq.steps)) for seq in sequences):
            raise ValueError("Der Farbzyklus wird in einer Interaktion benutzt. Entferne zuerst den zugehörigen Schritt.")
        if new is not None:
            sequences = tuple(replace(seq, steps=tuple(
                replace(step, name=new.name) if bound(step) else step for step in seq.steps
            )) if seq.room == room.name else seq for seq in sequences)
    updated = replace(document, rooms=tuple(changed if r is room else r for r in document.rooms),
                      interaction_sequences=sequences)
    return canonical_json(updated), changed


def author_palette_cycle(raw, room_name, selected, name, first, last, period, reverse):
    return _candidate(raw, room_name, selected, PaletteCycle(name, first, last, period, reverse))[0]


def remove_palette_cycle(raw, room_name, selected):
    return _candidate(raw, room_name, selected, None)[0]


def preview_palette_cycle(raw, room_name, selected, name, first, last, period, reverse, tick):
    _, room = _candidate(raw, room_name, selected, PaletteCycle(name, first, last, period, reverse))
    # ScummC writes 16384 // ticks as CYCL frequency, then stock v6
    # derives its actual delay by dividing 16384 by that frequency.
    actual = tuple(replace(cycle, period_ticks=16384 // (16384 // cycle.period_ticks))
                   for cycle in room.palette_cycles)
    advanced = palette_at_tick(room.palette, actual, tick)
    selected_cycle = next(cycle for cycle in actual if cycle.name == name)
    rounding = (f" Natives Intervall: {selected_cycle.period_ticks} Ticks."
                if selected_cycle.period_ticks != period else "")

    def image(palette):
        result = Image.frombytes("P", (room.geometry.room_width, room.geometry.room_height), room.pixels)
        result.putpalette(bytes(channel for color in palette for channel in color))
        return result.convert("RGB")

    return PaletteTimelinePreview(image(room.palette), image(advanced),
                                  f"{room_name}: Hintergrund nach {tick} Ticks, noch nicht gespeichert.{rounding}")
