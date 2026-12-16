"""Edit saved native walkboxes without retargeting existing room rules."""

from dataclasses import replace

from .scumm_native_predicates import has_walkbox_reference
from .scumm_room_box_queries import SampleRoomBoxStep
from .scumm_project import canonical_json, parse_document
from .studio_sequences import _direct_box_links, _shared_walkbox_border, author_room_box_connections


def translate_room_walkboxes(raw: str, room_name: str, indices, dx: int, dy: int) -> str:
    """Move saved polygons together, preserving their IDs and explicit links."""
    document = parse_document(raw)
    room = next((item for item in document.rooms if item.name == room_name), None)
    if room is None:
        raise ValueError("Bitte einen vorhandenen Raum wählen.")
    if not indices or any(type(index) is not int or not 1 <= index <= len(room.walkboxes)
                          for index in indices):
        raise ValueError("Bitte vorhandene Laufbereiche auswählen.")
    if type(dx) is not int or type(dy) is not int:
        raise ValueError("Der Versatz braucht ganze Pixel in X und Y.")
    if dx == dy == 0:
        return raw
    selected = set(indices)
    boxes = tuple(replace(box, corners=tuple((x + dx, y + dy) for x, y in box.corners))
                  if index in selected else box for index, box in enumerate(room.walkboxes, 1))
    width, height = room.geometry.room_width, room.geometry.room_height
    if any(not (0 <= x < width and 0 <= y < height)
           for index in selected for x, y in boxes[index - 1].corners):
        raise ValueError("Mindestens ein Laufbereich läge außerhalb des Raums.")
    for first, second in _direct_box_links(room):
        if (first in selected) == (second in selected):
            continue  # Both or neither moved: their shared border cannot change.
        if (_shared_walkbox_border(room.walkboxes[first - 1], room.walkboxes[second - 1])
                and not _shared_walkbox_border(boxes[first - 1], boxes[second - 1])):
            raise ValueError(f"BOXM-Verbindung {first}-{second} verliert ihre gemeinsame Kante. "
                             "Beide Bereiche auswählen oder zuerst die Verbindung entfernen.")
    updated = replace(room, walkboxes=boxes)
    return canonical_json(replace(document, rooms=tuple(
        updated if item is room else item for item in document.rooms)))


def remove_room_walkbox(raw: str, room_name: str, index: int) -> str:
    """Remove a saved polygon and preserve the meaning of remaining box IDs."""
    document = parse_document(raw)
    room = next((item for item in document.rooms if item.name == room_name), None)
    if room is None:
        raise ValueError("Bitte einen vorhandenen Raum wählen")
    if type(index) is not int or not 1 <= index <= len(room.walkboxes):
        raise ValueError("Eine vorhandene Walkbox-Nummer wählen")
    condition = next((item for item in document.interaction_sequences
                      if has_walkbox_reference(item, room_name) and item.condition_native.box_index == index), None)
    if condition is not None:
        raise ValueError(f"Walkbox {index} wird von {condition.hotspot_id} / {condition.verb} abgefragt. "
                         "Bitte zuerst die Bedingung ändern oder entfernen.")
    for cue in document.room_cues:
        if cue.room == room_name and cue.zone_trigger is not None and cue.zone_trigger.box == index:
            raise ValueError(f"Walkbox {index} startet den Hintergrundablauf „{cue.label}“. "
                             "Bitte zuerst die Zonenauslösung ändern oder entfernen.")
    for item in document.interaction_sequences:
        if item.room == room_name and any(isinstance(step, SampleRoomBoxStep)
                                          and step.query.box == index for step in item.steps):
            raise ValueError(f"Walkbox {index} wird von {item.hotspot_id} / {item.verb} abgefragt. "
                             "Bitte zuerst die Abfrage ändern oder entfernen.")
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
    def reindex(item):
        if has_walkbox_reference(item, room_name):
            item = replace(item, condition_native=replace(item.condition_native, box_index=number(item.condition_native.box_index)))
        if item.room != room_name or not any(isinstance(step, SampleRoomBoxStep) for step in item.steps):
            return item
        return replace(item, steps=tuple(
            replace(step, query=step.query.after_box_removed(index)) if isinstance(step, SampleRoomBoxStep) else step
            for step in item.steps))

    sequences = tuple(map(reindex, document.interaction_sequences))
    cues = tuple(replace(cue, zone_trigger=replace(cue.zone_trigger, box=number(cue.zone_trigger.box)))
                 if cue.room == room_name and cue.zone_trigger is not None and cue.zone_trigger.box > index else cue
                 for cue in document.room_cues)
    raw = canonical_json(replace(document, rooms=tuple(
        edited if item.name == room_name else item for item in document.rooms),
        interaction_sequences=sequences, room_cues=cues))
    if room.box_routes and len(boxes) > 1:
        kept = ((number(first), number(second)) for first, second in links if index not in (first, second))
        raw = author_room_box_connections(raw, room_name, connection_text(kept))
    return raw


def remove_room_walkboxes(raw: str, room_name: str, indices) -> str:
    """Remove selected polygons atomically using the known single-removal rules."""
    document = parse_document(raw)
    room = next((item for item in document.rooms if item.name == room_name), None)
    if room is None:
        raise ValueError("Bitte einen vorhandenen Raum wählen.")
    if not indices or any(type(index) is not int or not 1 <= index <= len(room.walkboxes)
                          for index in indices):
        raise ValueError("Bitte vorhandene Laufbereiche auswählen.")
    # Existing lower box numbers remain stable until they are removed.
    # No intermediate project escapes if a later validation rejects the edit.
    for index in sorted(set(indices), reverse=True):
        raw = remove_room_walkbox(raw, room_name, index)
    return raw


# ScummC boxedit exposes precisely these five independent controls. Preserve
# the directional low bits of the same byte, even on an imported box.
WALKBOX_FLAGS = {
    "x_flip": 0x08,
    "y_flip": 0x10,
    "player_or_scale": 0x20,
    "locked": 0x40,
    "invisible": 0x80,
}


def author_room_walkbox_flag(raw: str, room_name: str, index: int, flag: str, enabled: bool) -> str:
    """Set one BOXD flag without rebuilding geometry, routes or scale data."""
    document = parse_document(raw)
    room = next((item for item in document.rooms if item.name == room_name), None)
    if room is None:
        raise ValueError("Bitte einen vorhandenen Raum wählen")
    if type(index) is not int or not 1 <= index <= len(room.walkboxes):
        raise ValueError("Eine vorhandene Walkbox-Nummer wählen")
    if not isinstance(flag, str) or flag not in WALKBOX_FLAGS or type(enabled) is not bool:
        raise ValueError("Bitte eine gültige Walkbox-Eigenschaft und ihren Zustand wählen")
    bit = WALKBOX_FLAGS[flag]
    if enabled and bit & 0xC0:
        gate = next((rule for rule in room.use_rules if rule.unlock_walkbox == index), None)
        if gate is not None:
            raise ValueError(f"Walkbox {index} wird durch {gate.target_id} geöffnet. "
                             "Eine feste Sperre oder Unsichtbarkeit würde dabei bestehen bleiben.")
    box = room.walkboxes[index - 1]
    flags = (box.flags | bit) if enabled else (box.flags & ~bit)
    boxes = room.walkboxes[:index - 1] + (replace(box, flags=flags),) + room.walkboxes[index:]
    updated = replace(room, walkboxes=boxes)
    return canonical_json(replace(document, rooms=tuple(
        updated if item.name == room_name else item for item in document.rooms)))
