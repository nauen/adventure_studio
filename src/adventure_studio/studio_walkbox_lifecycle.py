"""Remove native walkboxes without retargeting existing room rules."""

from dataclasses import replace

from .scumm_project import canonical_json, parse_document
from .studio_sequences import _direct_box_links, author_room_box_connections


def remove_room_walkbox(raw: str, room_name: str, index: int) -> str:
    """Remove a saved polygon and preserve the meaning of remaining box IDs."""
    document = parse_document(raw)
    room = next((item for item in document.rooms if item.name == room_name), None)
    if room is None:
        raise ValueError("Bitte einen vorhandenen Raum wählen")
    if type(index) is not int or not 1 <= index <= len(room.walkboxes):
        raise ValueError("Eine vorhandene Walkbox-Nummer wählen")
    gate = next((rule for rule in room.use_rules if rule.unlock_walkbox == index), None)
    if gate is not None:
        raise ValueError(f"Walkbox {index} ist mit {gate.target_id} verknüpft. "
                         "Bitte zuerst die Walkbox-Zuordnung ändern oder entfernen.")
    if len(room.walkboxes) == 1 and room.scale_slots is not None:
        raise ValueError("Die letzte Walkbox wird von importierten SCAL-Daten benötigt.")

    def number(box):
        return box - 1 if box is not None and box > index else box

    def connection_text(links):
        return ";".join(f"{first}-{second}" for first, second in links)

    links = _direct_box_links(room)
    if room.box_routes and len(room.walkboxes) > 1:
        # Only the Studio's regular undirected BOXM graph can be safely
        # reconstructed. Do not silently rewrite an imported custom matrix.
        try:
            rebuilt = author_room_box_connections(raw, room_name, connection_text(links))
            original_graph = next(item.box_routes for item in parse_document(rebuilt).rooms
                                  if item.name == room_name)
        except ValueError as error:
            raise ValueError("Benutzerdefinierte BOXM-Routen konnten nicht sicher erhalten werden.") from error
        if original_graph != room.box_routes:
            raise ValueError("Benutzerdefinierte BOXM-Routen konnten nicht sicher erhalten werden.")
    elif room.box_routes and room.box_routes != ((0, None), (None, 1)):
        raise ValueError("Benutzerdefinierte BOXM-Routen konnten nicht sicher erhalten werden.")

    boxes = room.walkboxes[:index - 1] + room.walkboxes[index:]
    rules = tuple(replace(rule, unlock_walkbox=number(rule.unlock_walkbox))
                  if rule.unlock_walkbox is not None else rule for rule in room.use_rules)
    edited = replace(room, walkboxes=boxes, use_rules=rules, box_routes=())
    raw = canonical_json(replace(document, rooms=tuple(
        edited if item.name == room_name else item for item in document.rooms)))
    if room.box_routes and len(boxes) > 1:
        kept = ((number(first), number(second)) for first, second in links if index not in (first, second))
        raw = author_room_box_connections(raw, room_name, connection_text(kept))
    return raw
