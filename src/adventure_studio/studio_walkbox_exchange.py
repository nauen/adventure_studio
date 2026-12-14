"""Preview and apply room walkbox resources without mutating other authoring data."""
from dataclasses import dataclass, replace
from hashlib import sha256

from .scumm_assets import (RoomAsset, Walkbox, _native_box_file, _room_scale_bytes,
                           _validate_native_gate_routes)
from .scumm_boxedit_compiler import NativeBoxeditLayout
from .scumm_boxedit_io import BoxEditResource, read_boxedit, write_boxedit
from .scumm_native_predicates import has_walkbox_reference
from .scumm_room_box_queries import SampleRoomBoxStep
from .scumm_project import GameDocument, canonical_json, parse_document


@dataclass(frozen=True)
class RoomWalkboxExchange:
    room_name: str
    document_sha256: str
    resource: BoxEditResource
    original_count: int
    imported_count: int
    changed_boxes: tuple[int, ...]
    routes_changed: bool
    scales_changed: bool
    protected_gates: tuple[str, ...]


def _signature(raw: str) -> str:
    return sha256(raw.encode("utf-8")).hexdigest()


def _room(document: GameDocument, name: str) -> RoomAsset:
    room = next((room for room in document.rooms if room.name == name), None)
    if room is None:
        raise ValueError("Bitte einen vorhandenen Raum wählen")
    return room


def _native_properties(box: Walkbox) -> tuple:
    scale = (0x8000 | (box.scale_slot - 1)) if box.scale_slot is not None else box.scale
    return (box.corners, box.mask, box.flags, scale)


def _exchange_candidate(room: RoomAsset, resource: BoxEditResource) -> RoomAsset:
    if resource.variant == "SCAL":
        if not room.walkboxes:
            raise ValueError("Eigenständiges SCAL benötigt vorhandene Walkboxen")
        boxes = tuple(replace(box, scale=_native_properties(box)[3], scale_slot=None)
                      if box.scale_slot is not None else box for box in room.walkboxes)
        return replace(room, walkboxes=boxes, scale_slots=resource.scale_bytes, scale_curves=())

    layout = None
    if (resource.variant == "BOXD" and resource.reserved_zero is not None
            and resource.matrix is not None and resource.scale_bytes is not None):
        layout = NativeBoxeditLayout(resource.reserved_zero, resource.trailing_order)
    if (layout is None and not resource.compiler_bundle) or not resource.boxes:
        raise ValueError("Zum Übernehmen wird eine boxd- oder BOXD-Datei mit BOXM und SCAL benötigt")
    boxes = tuple(Walkbox(box.corners, box.mask, box.flags, box.scale_word,
                          name_bytes=box.name) for box in resource.boxes)
    for rule in room.use_rules:
        index = rule.unlock_walkbox
        if index is None:
            continue
        if (index > len(boxes) or boxes[index - 1].corners != room.walkboxes[index - 1].corners
                or boxes[index - 1].flags & 0xC0):
            raise ValueError(f"Import würde die Walkbox der Rätselsperre {rule.target_id} ändern")
    updated = replace(room, walkboxes=boxes, box_routes=resource.matrix,
                      box_matrix_bytes=resource.matrix_bytes, scale_slots=resource.scale_bytes,
                      scale_curves=(), native_boxedit=layout)
    _validate_native_gate_routes(updated)
    return updated


def _checked_document(document: GameDocument, updated: RoomAsset) -> str:
    original = next(room for room in document.rooms if room.name == updated.name)
    for item in document.interaction_sequences:
        references = ({item.condition_native.box_index} if has_walkbox_reference(item, updated.name) else set())
        if item.room == updated.name:
            references.update(step.query.box for step in item.steps
                              if isinstance(step, SampleRoomBoxStep) and step.query.box is not None)
        for index in sorted(references):
            old = original.walkboxes[index - 1]
            new = updated.walkboxes[index - 1] if index <= len(updated.walkboxes) else None
            ambiguous = any(sum(box.corners == old.corners for box in boxes) > 1
                            for boxes in (original.walkboxes, updated.walkboxes))
            if (new is None or old.corners != new.corners
                    or (ambiguous and (_native_properties(old) != _native_properties(new)
                                       or (old.name_bytes and new.name_bytes and old.name_bytes != new.name_bytes)))):
                raise ValueError(f"Import würde die Walkbox der Bedingung {item.hotspot_id} / {item.verb} ändern")
    for cue in document.room_cues:
        if cue.room != updated.name or cue.zone_trigger is None:
            continue
        index = cue.zone_trigger.box
        old = original.walkboxes[index - 1]
        new = updated.walkboxes[index - 1] if index <= len(updated.walkboxes) else None
        ambiguous = any(sum(box.corners == old.corners for box in boxes) > 1
                        for boxes in (original.walkboxes, updated.walkboxes))
        if (new is None or old.corners != new.corners
                or (ambiguous and (_native_properties(old) != _native_properties(new)
                                   or (old.name_bytes and new.name_bytes and old.name_bytes != new.name_bytes)))):
            raise ValueError(f"Import würde den Laufbereich für den Hintergrundablauf „{cue.label}“ ändern.")
    raw = canonical_json(replace(document, rooms=tuple(
        updated if room.name == updated.name else room for room in document.rooms)))
    parse_document(raw)
    return raw


def preview_room_walkbox_exchange(raw: str, room_name: str, payload: bytes) -> RoomWalkboxExchange:
    document = parse_document(raw)
    room = _room(document, room_name)
    resource = read_boxedit(payload)
    updated = _exchange_candidate(room, resource)
    _checked_document(document, updated)
    old = tuple(map(_native_properties, room.walkboxes))
    new = tuple(map(_native_properties, updated.walkboxes))
    changed = tuple(i + 1 for i in range(max(len(old), len(new)))
                    if i >= min(len(old), len(new)) or old[i] != new[i])
    return RoomWalkboxExchange(room_name, _signature(raw), resource,
                               len(old), len(new), changed,
                               updated.box_routes != room.box_routes,
                               _room_scale_bytes(updated) != _room_scale_bytes(room),
                               tuple(rule.target_id for rule in room.use_rules
                                     if rule.unlock_walkbox is not None))


def apply_room_walkbox_exchange(raw: str, room_name: str, preview: RoomWalkboxExchange) -> str:
    if room_name != preview.room_name or preview.document_sha256 != _signature(raw):
        raise ValueError("Raum oder Projekt geändert. Bitte die Vorschau neu laden.")
    document = parse_document(raw)
    return _checked_document(document, _exchange_candidate(_room(document, room_name),
                                                            preview.resource))


def export_room_walkbox_exchange(raw: str, room_name: str, *, scale_only: bool = False) -> bytes:
    room = _room(parse_document(raw), room_name)
    if not room.walkboxes:
        raise ValueError("Der gewählte Raum enthält keine Walkboxen")
    if scale_only:
        return write_boxedit(BoxEditResource("SCAL", scale_bytes=_room_scale_bytes(room)))
    return _native_box_file(room)
