"""Transient, revision-bound selection for a saved room's numbered walkbox."""

from hashlib import sha256

from .scumm_native_predicates import WALKBOX_PREDICATES
from .scumm_project import GameDocument


_PREFIXES = tuple(f"native:{kind}:" for kind in WALKBOX_PREDICATES)


def is_walkbox_condition_target(target):
    return isinstance(target, str) and target.startswith(_PREFIXES)


def _room_revision(room) -> str:
    # Not written to the project. Includes ordered polygons and their metadata.
    return sha256(repr(room.walkboxes).encode("utf-8")).hexdigest()


def walkbox_condition_choices(document: GameDocument, *room_names):
    rooms = {room.name: room for room in document.rooms}
    choices = []
    for name in dict.fromkeys(room_names):
        if name not in rooms:
            continue
        room = rooms[name]
        revision = _room_revision(room)
        for index, box in enumerate(room.walkboxes, 1):
            label = box.name_bytes.split(b"\0", 1)[0].decode("utf-8", "replace")
            choices.append((f"{room.name} / {index}" + (f": {label}" if label else ""),
                            f"{room.name}:{index}:{revision}"))
    return choices


def walkbox_condition_target(document: GameDocument, target: str | None,
                             choice: str | None, room: str | None) -> str | None:
    if not is_walkbox_condition_target(target):
        return target
    for _, candidate in walkbox_condition_choices(document, room):
        if candidate == choice:
            return f"{target}:{candidate.split(':')[1]}"
    raise ValueError("Die Laufbox-Auswahl ist nicht mehr aktuell. Bitte im Interaktionsraum erneut wählen.")
