"""Read existing classic COST animation tracks without rewriting the resource."""

from dataclasses import dataclass
from struct import unpack_from

from .scumm_costume_view import _picture_offsets, read_costume_picture


@dataclass(frozen=True)
class NativeCostumeTrack:
    limb: int
    commands: tuple[int, ...]
    loop: bool


def costume_step_label(command: int) -> str:
    if 0 <= command <= 0x70:
        return f"Bild {command}"
    if 0x71 <= command <= 0x78:
        return f"Figurenton {command - 0x70}"
    return {
        0x79: "Ebene ausblenden",
        0x7A: "Ebene einblenden",
        0x7B: "Leeres Bild",
        0x7C: "Animationszähler erhöhen",
    }.get(command, "Nicht unterstützter Animationsschritt")


def _animation_index(costume: bytes):
    payload, palette, _ = _picture_offsets(costume)
    control = 8 + len(palette)
    count = payload[6] + bool(int.from_bytes(payload[:4], "little"))
    table_start = control + 34
    table_end = table_start + 2 * count
    slots = unpack_from(f"<{count}H", payload, table_start)
    command_start = unpack_from("<H", payload, control)[0]
    command_end = min(x for x in unpack_from("<16H", payload, control + 2) if x)
    if any(not table_end <= pointer <= command_start - 2 for pointer in slots if pointer):
        raise ValueError("COST-Animationszeiger zeigt außerhalb des Animationsbereichs.")
    return payload, slots, command_start, command_end


def costume_animation_slots(costume: bytes) -> tuple[int, ...]:
    _, slots, _, _ = _animation_index(costume)
    return tuple(i for i, pointer in enumerate(slots) if pointer)


def read_costume_tracks(costume: bytes, slot: int) -> tuple[NativeCostumeTrack, ...]:
    data, slots, command_start, command_end = _animation_index(costume)
    if type(slot) is not int or not 0 <= slot < len(slots) or not slots[slot]:
        raise ValueError("Diese Richtung der COST-Animation ist nicht vorhanden.")
    cursor = slots[slot]
    limit = min((pointer for pointer in slots if pointer > cursor), default=command_start)
    mask = unpack_from("<H", data, cursor)[0]
    cursor += 2
    tracks = []
    for limb in range(15, -1, -1):
        if not mask & (1 << limb):
            continue
        if cursor + 2 > limit:
            raise ValueError("COST-Animationsspur ist abgeschnitten.")
        start = unpack_from("<H", data, cursor)[0]
        cursor += 2
        if start == 0xFFFF:
            tracks.append(NativeCostumeTrack(limb, (), False))
            continue
        if cursor >= limit:
            raise ValueError("COST-Animationsmodus fehlt.")
        flags = data[cursor]
        cursor += 1
        end = command_start + start + (flags & 0x7f) + 1
        if end > command_end:
            raise ValueError("COST-Animationsspur verweist auf fehlende Kommandos.")
        tracks.append(NativeCostumeTrack(limb, tuple(data[command_start + start:end]), not flags & 0x80))
    return tuple(tracks)

def _visual_frames(track: NativeCostumeTrack):
    if not track.commands:
        return ()
    if track.commands[0] in (0x79, 0x7A):
        raise ValueError("Dieser Ablauf setzt eine vorherige Pose voraus. "
                         "Die Vorschau startet mit einem neutralen Kostüm.")
    if any(c in (0x79, 0x7A) or c > 0x7C for c in track.commands):
        raise ValueError("Die Folge enthält einen nicht unterstützten Zustandswechsel.")
    return tuple(c for c in track.commands if c <= 0x70 or c == 0x7B)


def costume_preview_length(costume: bytes, slot: int):
    tracks = tuple((track.loop, _visual_frames(track)) for track in read_costume_tracks(costume, slot))
    if any(loop and frames for loop, frames in tracks):
        return None
    return max((len(frames) for _, frames in tracks), default=0)


def preview_costume_step(costume: bytes, palette, slot: int, step: int):
    """Show one visual step from an initially neutral classic-costume preview."""
    from PIL import Image, ImageOps

    if type(step) is not int or step < 0:
        raise ValueError("Die Schrittnummer muss eine nichtnegative ganze Zahl sein.")
    tracks = read_costume_tracks(costume, slot)
    data, _, offsets = _picture_offsets(costume)
    # Pinned ScummC costview mirrors the west slot unless the COST flags opt out.
    mirror = not (data[7] & 0x80) and slot % 4 == 0
    bounds = {}
    selected = []
    for track in tracks:
        frames = _visual_frames(track)
        if not frames:
            continue
        for pic in set(frames) - {0x7B}:
            key = (track.limb, pic)
            offset = offsets.get(key)
            if offset is None:
                raise ValueError("Eine Animationsspur verwendet ein fehlendes Kostümbild.")
            w, h, x, y = unpack_from("<HHhh", data, offset)
            bounds[key] = (-w-x if mirror else x, y, w, h)
        number = frames[step % len(frames) if track.loop else min(step, len(frames)-1)]
        if number != 0x7B:
            selected.append((track.limb, number))
    if not bounds:
        return None, (0, 0)

    left = min(x for x, _, _, _ in bounds.values())
    top = min(y for _, y, _, _ in bounds.values())
    right = max(x + w for x, _, w, _ in bounds.values())
    bottom = max(y + h for _, y, _, h in bounds.values())
    # Same preview resource budget as one decoded COST image; not a format limit.
    if not 0 < (right-left) * (bottom-top) <= 16 * 1024 * 1024:
        raise ValueError("Kostümanimation passt nicht in den verfügbaren Vorschaubereich.")
    canvas = Image.new("RGBA", (right-left, bottom-top))
    for key in selected:
        picture = read_costume_picture(costume, *key).preview(palette)
        if mirror:
            picture = ImageOps.mirror(picture)
        x, y, _, _ = bounds[key]
        canvas.alpha_composite(picture, (x-left, y-top))
    return canvas, (left, top)
