"""Prepare a native palette cycle from pixels in an existing painted background."""
from dataclasses import dataclass, replace
from hashlib import sha256
from itertools import chain

from PIL import Image, ImageDraw, ImageFilter

from .scumm_actor_palette_mapping import ActorPaletteStep
from .scumm_charset_switch import TextCharsetColorsStep
from .scumm_cue_condition import walk_cue_actions
from .scumm_palette_transition import RoomPaletteTransition
from .scumm_project import ActorTalkColorStep, DrawScreenRectangleStep, canonical_json, parse_document, _align_costume_room_palettes
from .scumm_room_notice import RoomNoticeStep
from .scumm_room_palette_actions import RoomColor, RoomLight, RoomPaletteTransfer
from .scumm_verb_presentation import VerbPresentationStep
from .studio_room_palette_cycles import _protected, _room, author_palette_cycle, preview_palette_cycle


@dataclass(frozen=True)
class PaintedCyclePreview:
    project: str
    before: Image.Image
    after: Image.Image
    selection: Image.Image
    selected_count: int
    first: int
    last: int
    ticket: tuple


def painted_background(room):
    image = Image.frombytes('P', (room.geometry.room_width, room.geometry.room_height), room.pixels)
    image.putpalette(bytes(channel for color in room.palette for channel in color))
    return image.convert('RGB')


def _reserved_slots(document, room):
    # The classic UI and linked COSTs occupy the initial palette band; 255
    # has special native meanings. Inventory/verb icons persist across rooms.
    used = set(range(48)) | {255} | set(room.pixels) | _protected(room)
    if document.cursor_appearance is not None:
        used.update(document.cursor_appearance.pixels)
        used.add(document.cursor_appearance.transparent)
    if room.room_trns_index is not None:
        used.add(room.room_trns_index)
    used.update(index for cycle in room.palette_cycles for index in range(cycle.first, cycle.last + 1))
    used.update(index for variant in room.palette_sets for index, _ in variant.changes)
    icons = {item.item_id for item in document.verb_icons}
    used.update(index for other in document.rooms for obj in other.hotspots
                if obj.pickup or obj.id in icons for _, image in obj.image_states() for index in image.pixels)
    actions = chain((s for seq in document.interaction_sequences for s in walk_cue_actions(seq.steps)),
                    (s for cue in document.room_cues for s in walk_cue_actions((*cue.steps, *cue.on_cancel))))
    for action in actions:
        if isinstance(action, (RoomLight, RoomPaletteTransition)):
            used.update(range(action.first, action.last + 1))
        elif isinstance(action, RoomColor):
            used.add(action.index)
        elif isinstance(action, RoomPaletteTransfer):
            used.update((action.source, action.target))
        elif isinstance(action, (ActorPaletteStep, ActorTalkColorStep)):
            used.add(action.color)
        elif isinstance(action, TextCharsetColorsStep):
            used.update(action.palette_indices)
        elif isinstance(action, DrawScreenRectangleStep):
            used.add(action.palette_index)
        elif isinstance(action, RoomNoticeStep):
            used.add(action.color_index)
        elif isinstance(action, VerbPresentationStep):
            used.add(action.background_index)
    return used


def _ticket(raw, room_name, polygon, sample, tolerance, contrast, name, period, phases, extend_name):
    return (sha256(raw.encode('utf-8')).hexdigest(), room_name, tuple(map(tuple, polygon)),
            tuple(sample), tolerance, contrast, name, period, phases, extend_name)


def prepare_painted_cycle(raw, room_name, polygon, sample, tolerance, contrast, name, period, phases=8, *, extend_name=""):
    document, room = _room(raw, room_name)
    before = painted_background(room)
    width, height = before.size
    if len(polygon) < 3 or any(len(point) != 2 or not all(type(v) is int for v in point)
                               or not (0 <= point[0] < width and 0 <= point[1] < height)
                               for point in (*polygon, sample)):
        raise ValueError('Mindestens drei Punkte im Raum und einen Farbpunkt wählen.')
    if any(type(v) is not int or not 0 <= v <= 255 for v in (tolerance, contrast)):
        raise ValueError('Farbtoleranz und lokaler Helligkeitskontrast müssen zwischen 0 und 255 liegen.')
    ticket = _ticket(raw, room_name, polygon, sample, tolerance, contrast, name, period, phases, extend_name)
    existing = next((cycle for cycle in room.palette_cycles if cycle.name == extend_name), None)
    if extend_name and existing is None:
        raise ValueError("Der gewählte Farbzyklus ist nicht mehr in diesem Raum.")
    if existing is None and (type(phases) is not int or phases < 2):
        raise ValueError('Mindestens zwei Farben für die Animation wählen.')
    area = Image.new('L', before.size)
    ImageDraw.Draw(area).polygon(polygon, fill=255)
    sample_color = before.getpixel(sample)
    neighborhood = before.filter(ImageFilter.BoxBlur(2)) if contrast else None
    selected = []
    colors = []
    for i, (inside, rgb) in enumerate(zip(area.getdata(), before.getdata())):
        if inside and max(abs(a - b) for a, b in zip(rgb, sample_color)) <= tolerance:
            if neighborhood is not None and sum(rgb) - sum(neighborhood.getpixel((i % width, i // width))) < contrast * 3:
                continue
            selected.append(i)
            colors.append(rgb)
    animated = {index for cycle in room.palette_cycles if cycle is not existing
                for index in range(cycle.first, cycle.last + 1)}
    if any(room.pixels[i] in animated for i in selected):
        raise ValueError('Die Auswahl enthält bereits animierte Pixel. Diesen Farbzyklus zuerst anpassen oder entfernen.')
    palette = list(room.palette)
    reverse = False
    if existing is not None:
        first, last = existing.first, existing.last
        name, period, reverse = existing.name, existing.period_ticks, existing.reverse
        # Already animated paint must retain its exact original phase.
        new = [(index, rgb) for index, rgb in zip(selected, colors)
               if not first <= room.pixels[index] <= last]
        if not new:
            raise ValueError('Keine neuen gemalten Pixel für diesen Farbzyklus ausgewählt.')
        selected, colors = map(list, zip(*new))
        ramp = palette[first:last + 1]
    else:
        if not selected or len(set(colors)) < 2:
            raise ValueError('Die Auswahl braucht mindestens zwei gemalte Farbtöne. Bereich oder Toleranz anpassen.')
        used = _reserved_slots(document, room)
        max_colors = min(phases, len(set(colors)))
        first = next((i for i in range(48, 256 - max_colors)
                      if all(slot not in used for slot in range(i, i + max_colors))), None)
        if first is None:
            raise ValueError('Kein zusammenhängender freier Palettenbereich. Weniger Animationsfarben wählen.')
        # Quantize only the selected paint, never the rest of the room. Ordering
        # alternate shades up and down softens the transition at the loop seam.
        if len(set(colors)) > max_colors:
            strip = Image.new('RGB', (len(colors), 1))
            strip.putdata(colors)
            quantized = strip.quantize(colors=max_colors, method=Image.Quantize.MEDIANCUT)
            flat = quantized.getpalette()
            ramp = [tuple(flat[slot * 3:slot * 3 + 3]) for slot in sorted(set(quantized.getdata()))]
        else:
            ramp = list(set(colors))
        ramp.sort(key=lambda rgb: (sum(rgb), rgb))
        ramp = ramp[::2] + ramp[1::2][::-1]
        if len(ramp) < 2:
            raise ValueError('Die Farbauswahl enthält nach der Vorbereitung nur einen Farbton.')
        last = first + len(ramp) - 1
        palette.extend([(0, 0, 0)] * max(0, last + 1 - len(palette)))
        palette[first:last + 1] = ramp
    lookup = {rgb: first + min(range(len(ramp)), key=lambda index: sum(
        (a - b) ** 2 for a, b in zip(rgb, ramp[index]))) for rgb in set(colors)}
    pixels = bytearray(room.pixels)
    mask = Image.new('L', before.size)
    for index, rgb in zip(selected, colors):
        pixels[index] = lookup[rgb]
        mask.putpixel((index % width, index // width), 160)
    changed = replace(room, pixels=bytes(pixels), palette=tuple(palette), authored_background=True)
    prepared = canonical_json(replace(document, rooms=tuple(changed if other is room else other for other in document.rooms)))
    project = prepared if existing is not None else author_palette_cycle(prepared, room_name, '', name, first, last, period, False)
    # The reviewed painting must still leave a valid native COST palette.
    _align_costume_room_palettes(parse_document(project))
    # Isolate the selected cycle in the preview; existing cycles are kept in the saved project.
    still = canonical_json(replace(document, rooms=tuple(replace(changed, palette_cycles=())
                           if other is room else other for other in document.rooms)))
    preview = preview_palette_cycle(still, room_name, '', name, first, last, period, reverse,
                                    16384 // (16384 // period))
    selection = Image.composite(Image.new('RGB', before.size, '#facc15'), before, mask)
    return PaintedCyclePreview(project, before, preview.progressed, selection, len(selected), first, last,
                               ticket)


def apply_painted_cycle(raw, room_name, polygon, sample, tolerance, contrast, name, period, ticket, phases=8, *, extend_name=""):
    if ticket != _ticket(raw, room_name, polygon, sample, tolerance, contrast, name, period, phases, extend_name):
        raise ValueError('Bitte aktuelle Auswahl erneut prüfen.')
    return prepare_painted_cycle(raw, room_name, polygon, sample, tolerance, contrast, name, period, phases, extend_name=extend_name).project
