"""Author the optional name that ScummC stores in a named boxd entry."""
from dataclasses import dataclass, replace

from .scumm_assets import RoomAsset, Walkbox
from .scumm_project import GameDocument, canonical_json, game_variable_names, game_variable_symbol, parse_document


def _room_and_box(raw: str, room_name: str, number: int):
    doc = parse_document(raw)
    room = next((item for item in doc.rooms if item.name == room_name), None)
    if room is None:
        raise ValueError("Bitte einen vorhandenen Raum wählen.")
    if type(number) is not int or not 1 <= number <= len(room.walkboxes):
        raise ValueError("Bitte eine gespeicherte Walkbox wählen.")
    return doc, room, room.walkboxes[number - 1]


@dataclass(frozen=True)
class WalkboxNameSelection:
    room: str
    number: int
    raw_name: bytes
    text: str | None
    supports_name: bool
    box: Walkbox


def room_walkbox_name(raw: str, room_name: str, number: int) -> WalkboxNameSelection:
    _, room, box = _room_and_box(raw, room_name, number)
    try:
        display = box.name_bytes.decode("utf-8")
    except UnicodeDecodeError:
        display = None
    if display is not None and "\x00" in display:
        display = None
    return WalkboxNameSelection(room_name, number, box.name_bytes, display, room.native_boxedit is None, box)


def _declared_names(doc: GameDocument, room: RoomAsset) -> set[bytes]:
    # The box resource registers its name in the C compiler's room namespace.
    # Report collisions with exact current room symbols and known globals.
    symbols = {item.name for item in doc.rooms} | {h.id for h in room.hotspots}
    symbols.update(a.id for a in doc.actors)
    symbols.update(c.name for c in doc.costumes)
    symbols.update(game_variable_symbol(v) for v in game_variable_names(doc))
    symbols.update(a.id for a in (*doc.music_assets, *doc.sound_assets))
    return {name.encode("utf-8") for name in symbols}


def name_room_walkbox(raw: str, room_name: str, number: int, name: str) -> str:
    doc, room, box = _room_and_box(raw, room_name, number)
    if room.native_boxedit is not None:
        raise ValueError("Original-BOXD enthält kein Namensfeld. Namen nur in benanntem boxd speichern.")
    if not isinstance(name, str) or "\x00" in name:
        raise ValueError("Bitte einen Text ohne Nullzeichen als Namen eingeben.")
    try:
        encoded = name.encode("utf-8")
    except UnicodeEncodeError as error:
        raise ValueError("Walkbox-Name ist kein gültiger UTF-8-Text.") from error
    # limit: native: the ScummC named boxd format stores its UTF-8 byte length in one byte.
    if len(encoded) > 255:
        raise ValueError("Walkbox-Name darf höchstens 255 UTF-8-Bytes enthalten.")
    if encoded == box.name_bytes:
        return canonical_json(doc)
    names = {item.name_bytes.split(b"\x00", 1)[0] for i, item in enumerate(room.walkboxes, 1)
             if i != number}
    if encoded and encoded in names | _declared_names(doc, room):
        raise ValueError("Dieser Name ist im ScummC-Namensraum bereits belegt.")
    changed = replace(box, name_bytes=encoded)
    updated = replace(room, walkboxes=room.walkboxes[:number - 1] + (changed,) + room.walkboxes[number:])
    result = canonical_json(replace(doc, rooms=tuple(
        updated if item.name == room_name else item for item in doc.rooms)))
    parse_document(result)
    return result
