"""Room-scoped undo and redo for authored walkbox edits."""
from dataclasses import dataclass, fields, replace

from .scumm_assets import RoomAsset, _room_matrix_bytes
from .scumm_native_predicates import has_walkbox_reference
from .scumm_room_box_queries import SampleRoomBoxStep
from .scumm_project import InteractionSequence, GameDocument, canonical_json, parse_document
from .scumm_zone_trigger import WalkZoneTrigger


_GEOMETRY_FIELDS = ("walkboxes", "box_routes", "scale_slots", "scale_curves")
_LAYOUT_FIELDS = ("native_boxedit",)


@dataclass(frozen=True)
class RoomWalkboxState:
    values: tuple[tuple[str, object], ...]
    gates: tuple[tuple[tuple[str, str, tuple[str, ...]], int, bool], ...]
    guards: tuple[InteractionSequence, ...] = ()
    queries: tuple[tuple[InteractionSequence, tuple[tuple[int, SampleRoomBoxStep], ...]], ...] = ()
    zones: tuple[tuple[str, WalkZoneTrigger], ...] = ()


@dataclass(frozen=True)
class WalkboxChange:
    room: str
    before: RoomWalkboxState
    after: RoomWalkboxState


@dataclass(frozen=True)
class WalkboxHistory:
    past: tuple[WalkboxChange, ...] = ()
    future: tuple[WalkboxChange, ...] = ()


def _rule_key(rule):
    return rule.item_id, rule.target_id, rule.requires_inventory


def _explicit_box_queries(sequence: InteractionSequence):
    return tuple((index, step) for index, step in enumerate(sequence.steps)
                 if isinstance(step, SampleRoomBoxStep) and step.query.box is not None)


def room_walkbox_state(room: RoomAsset, sequences=(), cues=()) -> RoomWalkboxState:
    supported = {field.name for field in fields(room)}
    values = tuple((name, getattr(room, name)) for name in (*_GEOMETRY_FIELDS, *_LAYOUT_FIELDS)
                   if name in supported)
    values += (("box_matrix_bytes", _room_matrix_bytes(room)),)
    gates = tuple(sorted((_rule_key(rule), rule.unlock_walkbox, rule.reversible_walkbox)
                         for rule in room.use_rules if rule.unlock_walkbox is not None))
    if len({key for key, _, _ in gates}) != len(gates):
        raise ValueError("Rätselsperren dieser Walkbox-Aktion sind nicht eindeutig.")
    # Match the referencing rule but leave independently edited actions untouched.
    guards = tuple(replace(item, steps=()) for item in sequences if has_walkbox_reference(item, room.name))
    queries = tuple((replace(item, steps=()), checks) for item in sequences if item.room == room.name
                    and (checks := _explicit_box_queries(item)))
    zones = tuple(sorted((cue.id, cue.zone_trigger) for cue in cues
                         if cue.room == room.name and cue.zone_trigger is not None))
    return RoomWalkboxState(values, gates, guards, queries, zones)


def _room(document: GameDocument, name: str) -> RoomAsset:
    room = next((room for room in document.rooms if room.name == name), None)
    if room is None:
        raise ValueError("Bitte einen vorhandenen Raum wählen.")
    return room


def record_walkbox_edit(history: WalkboxHistory, before: str, after: str,
                        room_name: str) -> WalkboxHistory:
    old, new = parse_document(before), parse_document(after)
    first = room_walkbox_state(_room(old, room_name), old.interaction_sequences, old.room_cues)
    second = room_walkbox_state(_room(new, room_name), new.interaction_sequences, new.room_cues)
    if first == second:
        return history
    change = WalkboxChange(room_name, first, second)
    return WalkboxHistory(history.past + (change,),
                          tuple(item for item in history.future if item.room != room_name))


def _restore(raw: str, change: WalkboxChange, *, undo: bool) -> str:
    document = parse_document(raw)
    room = _room(document, change.room)
    expected, target = (change.after, change.before) if undo else (change.before, change.after)
    if room_walkbox_state(room, document.interaction_sequences, document.room_cues) != expected:
        raise ValueError("Der Laufzonenstand wurde seit dieser Aktion geändert.")
    current_gates = {key for key, _, _ in expected.gates}
    target_gates = {key: (number, reversible) for key, number, reversible in target.gates}
    keys = current_gates | target_gates.keys()
    if any(sum(_rule_key(rule) == key for rule in room.use_rules) != 1 for key in keys):
        raise ValueError("Rätselsperre der Laufzonenaktion wurde inzwischen geändert.")
    rules = []
    for rule in room.use_rules:
        key = _rule_key(rule)
        if key in keys:
            number, reversible = target_gates.get(key, (None, False))
            rule = replace(rule, unlock_walkbox=number, reversible_walkbox=reversible)
        rules.append(rule)
    updated = replace(room, **dict(target.values), use_rules=tuple(rules))
    references = iter(target.guards)
    query_references = iter(target.queries)

    def restore_references(item):
        if has_walkbox_reference(item, room.name):
            item = replace(item, condition_native=next(references).condition_native)
        if item.room != room.name or not _explicit_box_queries(item):
            return item
        _, target_steps = next(query_references)
        steps = list(item.steps)
        for index, target_step in target_steps:
            # Snapshot comparison above ensures the query's identity and
            # its operands still match. Only restore the renumbered box.
            current = steps[index]
            steps[index] = replace(current, query=replace(current.query, box=target_step.query.box))
        return replace(item, steps=tuple(steps))

    sequences = tuple(restore_references(item) for item in document.interaction_sequences)
    zones = dict(target.zones)
    cues = tuple(replace(cue, zone_trigger=zones[cue.id])
                 if cue.room == room.name and cue.id in zones else cue
                 for cue in document.room_cues)
    output = canonical_json(replace(document, rooms=tuple(
        updated if item.name == room.name else item for item in document.rooms),
        interaction_sequences=sequences, room_cues=cues))
    parse_document(output)
    return output


def _last(stack: tuple[WalkboxChange, ...], room_name: str) -> tuple[WalkboxChange, tuple[WalkboxChange, ...]]:
    for index in range(len(stack) - 1, -1, -1):
        if stack[index].room == room_name:
            return stack[index], stack[:index] + stack[index + 1:]
    raise ValueError("Keine gespeicherte Laufzonenaktion für diesen Raum vorhanden.")


def undo_walkbox_edit(history: WalkboxHistory, raw: str, room_name: str) -> tuple[str, WalkboxHistory]:
    change, rest = _last(history.past, room_name)
    return _restore(raw, change, undo=True), WalkboxHistory(rest, history.future + (change,))


def redo_walkbox_edit(history: WalkboxHistory, raw: str, room_name: str) -> tuple[str, WalkboxHistory]:
    change, rest = _last(history.future, room_name)
    return _restore(raw, change, undo=False), WalkboxHistory(history.past + (change,), rest)
