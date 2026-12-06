"""Read existing classic COST animation tracks without rewriting the resource."""

from dataclasses import dataclass
from struct import unpack_from

from .scumm_costume_view import _picture_offsets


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
