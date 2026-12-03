"""Author the native fixed-value or perspective-slot scale of one Walkbox."""
from dataclasses import dataclass, replace
from struct import unpack_from

from .scumm_assets import RoomAsset, Walkbox
from .scumm_project import GameDocument, canonical_json, parse_document


def _room_and_box(raw: str, room_name: str, number: int) -> tuple[GameDocument, RoomAsset, Walkbox]:
    document = parse_document(raw)
    room = next((item for item in document.rooms if item.name == room_name), None)
    if room is None:
        raise ValueError("Bitte einen vorhandenen Raum wählen.")
    if type(number) is not int or not 1 <= number <= len(room.walkboxes):
        raise ValueError("Bitte eine gespeicherte Walkbox wählen.")
    return document, room, room.walkboxes[number - 1]


def _available_slots(room: RoomAsset) -> tuple[int, ...]:
    if room.scale_slots is None:
        return tuple(sorted(curve.slot for curve in room.scale_curves))
    # v6 SCAL stores two Y endpoints per slot. With X implicitly zero,
    # equal Y endpoints produce the stock ScummVM 'Invalid scale slot'.
    return tuple(index + 1 for index in range(4)
                 if (ends := unpack_from("<4H", room.scale_slots, index * 8))[1] != ends[3])


@dataclass(frozen=True)
class WalkboxScaleSelection:
    room: str
    number: int
    box: Walkbox
    slots: tuple[int, ...]
    scales: tuple | bytes
    mode: str
    value: int


def select_walkbox_scaling(raw: str, room_name: str, number: int) -> WalkboxScaleSelection:
    _, room, box = _room_and_box(raw, room_name, number)
    if box.scale_slot is not None:
        mode, value = "slot", box.scale_slot
    elif box.scale & 0x8000:
        mode, value = "slot", (box.scale & 0x7FFF) + 1
    else:
        mode, value = "fixed", box.scale
    data = room.scale_slots if room.scale_slots is not None else room.scale_curves
    return WalkboxScaleSelection(room_name, number, box, _available_slots(room), data, mode, value)


def author_walkbox_scaling(raw: str, room_name: str, number: int, mode: str, value: int) -> str:
    document, room, box = _room_and_box(raw, room_name, number)
    if type(value) is not int or mode not in ("fixed", "slot"):
        raise ValueError("Festen Wert oder vorhandenen Perspektiv-Slot wählen.")
    if mode == "fixed":
        if not 1 <= value <= 255:
            raise ValueError("Fester Maßstab muss zwischen 1 und 255 liegen.")
        changed = replace(box, scale=value, scale_slot=None)
    else:
        if value not in _available_slots(room):
            raise ValueError("Den Perspektiv-Slot zuerst anlegen: Er benötigt zwei verschiedene Y-Punkte.")
        if room.scale_slots is None:
            changed = replace(box, scale=255, scale_slot=value)
        else:
            changed = replace(box, scale=0x8000 | (value - 1), scale_slot=None)
    selected = replace(room, walkboxes=room.walkboxes[:number - 1] + (changed,) + room.walkboxes[number:])
    result = canonical_json(replace(document, rooms=tuple(
        selected if item.name == room_name else item for item in document.rooms)))
    parse_document(result)
    return result
