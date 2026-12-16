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


def preview_costume_step(costume: bytes, palette, slot: int, step: int):
    """Show one visual step from an initially neutral classic-costume preview."""
    if type(step) is not int or step < 0:
        raise ValueError("Die Schrittnummer muss eine nichtnegative ganze Zahl sein.")
    tracks = read_costume_tracks(costume, slot)
    layers = [(track.limb, _visual_frames(track), track.loop) for track in tracks]
    selected = [(limb, frames[step % len(frames) if loop else min(step, len(frames)-1)])
                for limb, frames, loop in layers if frames]
    return render_costume_layers(costume, palette, slot, ((limb, frames) for limb, frames, _ in layers), selected)


def render_costume_layers(costume, palette, slot, possible, selected):
    from PIL import Image, ImageOps

    data, _, offsets = _picture_offsets(costume)
    # Pinned ScummC costview mirrors the west slot unless the COST flags opt out.
    mirror = not (data[7] & 0x80) and slot % 4 == 0
    pictures = {}
    per_limb = {}
    for limb, frames in possible:
        for pic in set(frames) - {0x7B}:
            key = limb, pic
            offset = offsets.get(key)
            if offset is None:
                raise ValueError("Eine Animationsspur verwendet ein fehlendes Kostümbild.")
            pictures[key] = unpack_from("<HHhhhh", data, offset)
            per_limb.setdefault(limb, []).append(pictures[key])
    if not pictures:
        return None, (0, 0)

    # ScummVM walks native limbs rear to front. The asset reader numbers
    # Studio layers in the opposite order. One visible picture contributes
    # its signed advance to later limbs during this draw, not to the next tick.
    lo_x = hi_x = lo_y = hi_y = 0
    bounds = []
    for limb in sorted(per_limb, reverse=True):
        frames = per_limb[limb]
        for w, h, x, y, _, _ in frames:
            left, right = (-w-x-hi_x, -x-lo_x) if mirror else (x+lo_x, x+hi_x+w)
            bounds.append((left, y+lo_y, right, y+hi_y+h))
        # Include the case that an earlier limb stops, is hidden or shows NOP.
        dx = [0, *(frame[4] for frame in frames)]
        dy = [0, *(-frame[5] for frame in frames)]
        lo_x, hi_x = lo_x + min(dx), hi_x + max(dx)
        lo_y, hi_y = lo_y + min(dy), hi_y + max(dy)
    left = min(rect[0] for rect in bounds)
    top = min(rect[1] for rect in bounds)
    right = max(rect[2] for rect in bounds)
    bottom = max(rect[3] for rect in bounds)
    # Same preview resource budget as one decoded COST image; not a format limit.
    if not 0 < (right-left) * (bottom-top) <= 16 * 1024 * 1024:
        raise ValueError("Kostümanimation passt nicht in den verfügbaren Vorschaubereich.")
    canvas = Image.new("RGBA", (right-left, bottom-top))
    dx = dy = 0
    for key in sorted(selected, reverse=True):
        if key[1] == 0x7B:
            continue
        w, _, x, y, dx_next, dy_next = pictures[key]
        x, y = x+dx, y+dy
        picture = read_costume_picture(costume, *key).preview(palette)
        if mirror:
            picture = ImageOps.mirror(picture)
            x = -w-x
        canvas.alpha_composite(picture, (x-left, y-top))
        dx += dx_next
        dy -= dy_next
    return canvas, (left, top)
