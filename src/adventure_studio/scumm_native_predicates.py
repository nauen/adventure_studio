"""Typed SCUMM v6 runtime predicates. Projects never supply raw source."""

from collections.abc import Mapping
from dataclasses import dataclass
import re

from .scumm_actor_movement_animation import movement_animation_choices
from .scumm_direction import ACTOR_FACING_ANGLES, actor_facing_angle
from .scumm_player_switch import ORIGINAL_PLAYER
from .scumm_proximity import DistancePredicate, distance_source, relative_distance_target
from .scumm_room_membership import ROOM_OBJECT_MEMBERSHIP_KIND, room_object_membership_expression


INVENTORY_COUNT = "inventory-count"
INVENTORY_COUNT_TARGET = f"native:{INVENTORY_COUNT}:Ego"
INVENTORY_POSITION = "inventory-position"
INVENTORY_POSITION_PREFIX = f"native:{INVENTORY_POSITION}:"
EMPTY_INVENTORY_POSITION = "@empty"
INVENTORY_POSSESSED = "inventory-possessed"
INVENTORY_POSSESSED_PREFIX = f"native:{INVENTORY_POSSESSED}:"
INVENTORY_OWNER_SUFFIX = ":actor:"
ACTOR_COSTUME = "actor-costume"
ACTOR_CURRENT_ANIMATION = "actor-current-animation"
ACTOR_MOVING = "actor-moving"
ACTIVE_PLAYER = "active-player"
ACTOR_IN_ROOM = "actor-in-current-room"
ACTOR_ANIMATION_COUNT = "actor-animation-count"
ACTOR_ANIMATION_COUNT_PREFIX = f"native:{ACTOR_ANIMATION_COUNT}:"
ACTOR_LAYER = "actor-layer"
ACTOR_LAYER_PREFIX = f"native:{ACTOR_LAYER}:"
ACTOR_ELEVATION = "actor-elevation"
ACTOR_ELEVATION_PREFIX = f"native:{ACTOR_ELEVATION}:"
ACTOR_SCALE_X = "actor-scale-x"
ACTOR_SCALE_X_PREFIX = f"native:{ACTOR_SCALE_X}:"
ROOM_CUE_RUNNING = "room-cue-running"
ROOM_OBJECT_SCRIPT_RUNNING = "room-object-script-running"
OBJECT_CLASS = "object-class"
UNTOUCHABLE_CLASS = 32
ACTOR_FACING = "actor-facing"
ACTOR_FACING_LABELS = {"N": "Norden", "E": "Osten", "S": "Süden", "W": "Westen"}
ROOM_POSITION = {f"{subject}-position-{axis}": (subject, axis, query)
                 for subject in ("actor", "object")
                 for axis, query in (("x", "getObjectX"), ("y", "getObjectY"))}
ROOM_POSITION_PREFIXES = tuple(f"native:{kind}:" for kind in ROOM_POSITION)
ASSIGNED_WALKBOX = "actor-on-walkbox"
GEOMETRIC_WALKBOX = "actor-geometrically-in-walkbox"
WALKBOX_PREDICATES = (ASSIGNED_WALKBOX, GEOMETRIC_WALKBOX)


@dataclass(frozen=True)
class NativePredicate:
    kind: str
    subject: str
    want: bool
    box_index: int | None = None
    owner: str | None = None
    target_room: str | None = None

    def __post_init__(self):
        if self.target_room is not None and self.kind != ACTOR_IN_ROOM:
            raise ValueError("Nur die Aufenthaltsbedingung kann einen Zielraum wählen.")
        if self.owner is not None and self.kind != INVENTORY_POSSESSED:
            raise ValueError("Nur eine Inventarbedingung kann einen Besitzer wählen.")


@dataclass(frozen=True)
class InventoryCountPredicate:
    operator: str
    value: int
    owner: str | None = None

    kind = INVENTORY_COUNT
    subject = "Ego"

    def __post_init__(self):
        if self.operator not in ("==", "!=", "<", "<=", ">", ">="):
            raise ValueError("Bitte einen Vergleich für die Inventaranzahl wählen.")
        # limit: native: stock SCUMM v6's signed comparison operands.
        if type(self.value) is not int or not 0 <= self.value <= 32767:
            raise ValueError("Inventaranzahl benötigt eine ganze Zahl zwischen 0 und 32767.")


@dataclass(frozen=True)
class InventoryPositionPredicate:
    subject: str
    operator: str
    value: int
    owner: str | None = None

    kind = INVENTORY_POSITION

    def __post_init__(self):
        if (self.subject != EMPTY_INVENTORY_POSITION
                and (not isinstance(self.subject, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", self.subject))):
            raise ValueError("Für den Inventarplatz einen Gegenstand oder „leer“ wählen.")
        if self.operator not in ("==", "!=") or type(self.value) is not int or not 1 <= self.value <= 32767:
            raise ValueError("Ein Inventarplatz benötigt eine ganze Position ab 1 und den Vergleich gleich oder ungleich.")


@dataclass(frozen=True)
class ActorAnimationCountPredicate:
    subject: str
    operator: str
    value: int

    kind = ACTOR_ANIMATION_COUNT

    def __post_init__(self):
        if self.operator not in ("==", "!=", "<", "<=", ">", ">="):
            raise ValueError("Animationsmarker benötigt einen Vergleich.")
        # Classic COST increments the engine's unsigned 16-bit counter.
        if type(self.value) is not int or not 0 <= self.value <= 65535:
            raise ValueError("Animationsmarker benötigen eine ganze Zahl zwischen 0 und 65535.")


@dataclass(frozen=True)
class ActorLayerPredicate:
    subject: str
    operator: str
    value: int

    kind = ACTOR_LAYER
    label = "Zeichenebene"
    getter = "getActorLayer"

    def __post_init__(self):
        if self.operator not in ("==", "!=", "<", "<=", ">", ">="):
            raise ValueError(f"{self.label} benötigt einen Vergleich.")
        # One signed ScummC immediate, as in the authored layer action.
        # The value read from the interpreter may occupy a wider integer.
        if type(self.value) is not int or not -32768 <= self.value <= 32767:
            raise ValueError(f"{self.label} benötigt einen vorzeichenbehafteten SCUMM-Wert.")


@dataclass(frozen=True)
class ActorElevationPredicate(ActorLayerPredicate):
    kind = ACTOR_ELEVATION
    label = "Höhe über dem Boden"
    getter = "getActorElevation"


@dataclass(frozen=True)
class ActorCurrentScalePredicate(ActorLayerPredicate):
    kind = ACTOR_SCALE_X
    label = "Aktuelle Figurengröße"
    getter = "getActorXScale"

    def __post_init__(self):
        if type(self.value) is not int or not 0 <= self.value <= 255:
            raise ValueError(f"{self.label} benötigt einen Wert von 0 bis 255.")
        super().__post_init__()


@dataclass(frozen=True)
class ActorCostumePredicate:
    subject: str
    costume: str
    want: bool

    kind = ACTOR_COSTUME


@dataclass(frozen=True)
class ActorCurrentAnimationPredicate:
    subject: str
    costume: str
    animation: str
    want: bool

    kind = ACTOR_CURRENT_ANIMATION


def actor_animation_index(costume, name):
    animation = next((item for item in movement_animation_choices(costume) if item.name == name), None)
    if animation is None:
        raise ValueError("Bitte eine native Kostümanimation dieses Kostüms wählen.")
    return animation.index


@dataclass(frozen=True)
class RoomPositionPredicate:
    kind: str
    subject: str
    operator: str
    value: int

    def __post_init__(self):
        if not isinstance(self.kind, str) or self.kind not in ROOM_POSITION or self.operator not in ("==", "!=", "<", "<=", ">", ">="):
            raise ValueError("Raumposition benötigt eine Achse und einen Vergleich.")
        # limit: native: stock SCUMM v6 uses signed 16-bit comparison operands.
        if type(self.value) is not int or not -32768 <= self.value <= 32767:
            raise ValueError("Raumkoordinate benötigt eine ganze Zahl zwischen -32768 und 32767.")


@dataclass(frozen=True)
class ActorFacingPredicate:
    subject: str
    direction: str

    kind = ACTOR_FACING

    def __post_init__(self):
        if not isinstance(self.direction, str) or self.direction not in ACTOR_FACING_ANGLES:
            raise ValueError("Blickrichtung benötigt Norden, Osten, Süden oder Westen.")


@dataclass(frozen=True)
class ObjectClassPredicate:
    subject: str
    class_id: int
    want: bool

    kind = OBJECT_CLASS

    def __post_init__(self):
        # limit: native: ScummVM 2.8 object.cpp getClass asserts 1 through 32.
        if type(self.class_id) is not int or not 1 <= self.class_id <= 32 or type(self.want) is not bool:
            raise ValueError("Objektklasse benötigt eine ganze Klassen-ID von 1 bis 32 und einen Klassenwert.")


RuntimePredicate = (NativePredicate | InventoryCountPredicate | InventoryPositionPredicate | ActorCostumePredicate | ActorCurrentAnimationPredicate
                    | RoomPositionPredicate | ActorAnimationCountPredicate | ActorLayerPredicate | ActorFacingPredicate | ObjectClassPredicate | DistancePredicate)


def has_walkbox_reference(sequence, room):
    predicate = sequence.condition_native
    return (sequence.room == room and predicate is not None
            and predicate.kind in WALKBOX_PREDICATES)


def native_predicate_target(predicate: RuntimePredicate) -> str:
    if isinstance(predicate, DistancePredicate):
        return relative_distance_target(predicate)
    if isinstance(predicate, InventoryCountPredicate):
        return inventory_condition_target(INVENTORY_COUNT_TARGET, predicate.owner)
    base = f"native:{predicate.kind}:{predicate.subject}"
    if isinstance(predicate, InventoryPositionPredicate):
        return inventory_condition_target(base, predicate.owner)
    if isinstance(predicate, NativePredicate) and predicate.kind == INVENTORY_POSSESSED:
        return inventory_condition_target(base, predicate.owner)
    if isinstance(predicate, NativePredicate) and predicate.kind == ACTIVE_PLAYER:
        return f"{base}:{'is' if predicate.want else 'is-not'}"
    if isinstance(predicate, NativePredicate) and predicate.target_room is not None:
        return f"{base}:{predicate.target_room}"
    if isinstance(predicate, ActorCurrentAnimationPredicate):
        return f"{base}:{predicate.costume}:{predicate.animation}"
    if isinstance(predicate, ActorCostumePredicate):
        return f"{base}:{predicate.costume}"
    if isinstance(predicate, ActorFacingPredicate):
        return f"{base}:{predicate.direction}"
    if isinstance(predicate, ObjectClassPredicate):
        if predicate.class_id == UNTOUCHABLE_CLASS:
            return f"{base}:{'untouchable' if predicate.want else 'clickable'}"
        return f"{base}:{'has' if predicate.want else 'lacks'}"
    if isinstance(predicate, (RoomPositionPredicate, ActorAnimationCountPredicate, ActorLayerPredicate)):
        return base
    if isinstance(predicate, NativePredicate) and predicate.kind == ROOM_OBJECT_MEMBERSHIP_KIND:
        return f"{base}:{'loaded' if predicate.want else 'absent'}"
    return f"{base}:{predicate.box_index}" if predicate.box_index is not None else base


def native_predicate_dict(predicate: RuntimePredicate) -> dict:
    if isinstance(predicate, DistancePredicate):
        target = predicate.right
        endpoint = {"target_point": list(target.point)} if target.kind == "point" else {"target_id": target.resource}
        subject_kind = {} if predicate.left.kind == "actor" else {"subject_kind": predicate.left.kind}
        return {"kind": predicate.kind, "subject": predicate.subject, "target_kind": target.kind,
                "operator": predicate.operator, "value": predicate.value, **endpoint, **subject_kind}
    if isinstance(predicate, (InventoryCountPredicate, InventoryPositionPredicate)):
        return {"kind": predicate.kind, "operator": predicate.operator, "value": predicate.value,
                **({"subject": predicate.subject} if isinstance(predicate, InventoryPositionPredicate) else {}),
                **({"owner": predicate.owner} if predicate.owner is not None else {})}
    if isinstance(predicate, (RoomPositionPredicate, ActorAnimationCountPredicate, ActorLayerPredicate)):
        return {"kind": predicate.kind, "subject": predicate.subject,
                "operator": predicate.operator, "value": predicate.value}
    if isinstance(predicate, ActorFacingPredicate):
        return {"kind": predicate.kind, "subject": predicate.subject, "direction": predicate.direction}
    if isinstance(predicate, ObjectClassPredicate):
        return {"kind": predicate.kind, "subject": predicate.subject,
                "class_id": predicate.class_id, "want": predicate.want}
    fields = {"kind": predicate.kind, "subject": predicate.subject, "want": predicate.want}
    if isinstance(predicate, ActorCurrentAnimationPredicate):
        return {**fields, "costume": predicate.costume, "animation": predicate.animation}
    if isinstance(predicate, ActorCostumePredicate):
        return {**fields, "costume": predicate.costume}
    if predicate.box_index is not None:
        fields["box_index"] = predicate.box_index
    if isinstance(predicate, NativePredicate) and predicate.owner is not None:
        fields["owner"] = predicate.owner
    if isinstance(predicate, NativePredicate) and predicate.target_room is not None:
        fields["target_room"] = predicate.target_room
    return fields


def is_inventory_condition(target) -> bool:
    return isinstance(target, str) and (
        target == INVENTORY_COUNT_TARGET or target.startswith((INVENTORY_POSSESSED_PREFIX, INVENTORY_POSITION_PREFIX)))


def inventory_condition_target(base: str, owner: str | None) -> str:
    return base if owner is None else base + INVENTORY_OWNER_SUFFIX + owner


def inventory_owner_symbol(owner, actor_ids):
    if owner is None:
        return "VAR_EGO"
    if not isinstance(owner, str) or owner not in actor_ids:
        raise ValueError("Für die Inventarbedingung eine vorhandene Figur wählen.")
    return owner


def inventory_condition_item(subject, inventory_rooms, room_name):
    origin = next((room.name for room in inventory_rooms
                   if any(item.pickup and item.id == subject for item in room.hotspots)), None)
    if origin is None or room_name is None:
        raise ValueError(f"Inventarbedingung benötigt ein aufnehmbares Objekt: {subject}")
    # Inventory ownership is global, but foreign ScummC symbols need the room.
    return subject if origin == room_name else f"{origin}::{subject}"


def _require_room_object(subject, inventory_rooms, room_name):
    if not isinstance(subject, str) or not any(
            room.name == room_name and any(item.id == subject for item in room.hotspots)
            for room in inventory_rooms):
        raise ValueError(f"Die Objektbedingung benötigt ein Objekt aus diesem Raum: {subject}")


def native_predicate_source(predicate: RuntimePredicate, sound_ids, *, actor_ids=(), walkbox_count=0,
                            inventory_rooms=(), room_name=None, costume_ids=(), cue_symbols=None) -> str:
    if isinstance(predicate, DistancePredicate):
        room = next((area for area in inventory_rooms if area.name == room_name), None)
        if room is None:
            raise ValueError("Eine Abstandsbedingung benötigt einen Raum.")
        return distance_source(predicate, actor_ids=actor_ids, object_ids={item.id for item in room.hotspots},
                               width=room.geometry.room_width, height=room.geometry.room_height)
    if isinstance(predicate, InventoryCountPredicate):
        owner = inventory_owner_symbol(predicate.owner, actor_ids)
        return f"getInventoryCount({owner}) {predicate.operator} {predicate.value}"
    if isinstance(predicate, InventoryPositionPredicate):
        owner = inventory_owner_symbol(predicate.owner, actor_ids)
        item = ("0" if predicate.subject == EMPTY_INVENTORY_POSITION
                else inventory_condition_item(predicate.subject, inventory_rooms, room_name))
        return f"findInventory({owner},{predicate.value}) {predicate.operator} {item}"
    if isinstance(predicate, ActorLayerPredicate):
        if not isinstance(predicate.subject, str) or predicate.subject not in actor_ids:
            raise ValueError(f"Native Figurenbedingung benötigt eine Figur des Projekts: {predicate.subject}")
        query = f"{predicate.getter}({predicate.subject}) {predicate.operator} {predicate.value}"
        if isinstance(predicate, ActorCurrentScalePredicate):
            return f"(getActorRoom({predicate.subject}) == VAR_ROOM && {query})"
        return query
    if isinstance(predicate, ActorAnimationCountPredicate):
        if not isinstance(predicate.subject, str) or predicate.subject not in actor_ids:
            raise ValueError(f"Native Figurenbedingung benötigt eine Figur des Projekts: {predicate.subject}")
        actor = predicate.subject
        marker = f"getActorAnimCounter1({actor})"
        value = predicate.value
        if value > 32767:
            # The getter pushes an unsigned value, but each ScummC literal is signed.
            marker, value = f"({marker} - 32767 - 1)", value - 32768
        return f"(getActorRoom({actor}) == VAR_ROOM && {marker} {predicate.operator} {value})"
    if isinstance(predicate, ActorFacingPredicate):
        if not isinstance(predicate.subject, str) or predicate.subject not in actor_ids:
            raise ValueError(f"Native Figurenbedingung benötigt eine Figur des Projekts: {predicate.subject}")
        actor, angle = predicate.subject, actor_facing_angle(predicate.direction)
        return f"(getActorRoom({actor}) == VAR_ROOM && getObjectNewDir({actor}) == {angle})"
    if isinstance(predicate, ObjectClassPredicate):
        _require_room_object(predicate.subject, inventory_rooms, room_name)
        flag = predicate.class_id | (128 if predicate.want else 0)
        return f"isObjectOfClass({predicate.subject},[{flag}])"
    if isinstance(predicate, RoomPositionPredicate):
        subject = predicate.subject
        resource, _, builtin = ROOM_POSITION[predicate.kind]
        if resource == "actor":
            if not isinstance(subject, str) or subject not in actor_ids:
                raise ValueError(f"Native Figurenbedingung benötigt eine Figur des Projekts: {subject}")
            present = f"getActorRoom({subject}) == VAR_ROOM"
        else:
            _require_room_object(subject, inventory_rooms, room_name)
            # ScummVM 2.8 scumm.cpp:1483–1486: v6 room ownership is 0x0F.
            # Otherwise getObjectX/Y may report a carrier's location.
            present = f"getObjectOwner({subject}) == 0xF"
        return f"({present} && {builtin}({subject}) {predicate.operator} {predicate.value})"
    if isinstance(predicate, ActorCurrentAnimationPredicate):
        costume = (costume_ids.get(predicate.costume)
                   if isinstance(costume_ids, Mapping) and isinstance(predicate.costume, str) else None)
        if (not isinstance(predicate.subject, str) or predicate.subject not in actor_ids
                or costume is None or type(predicate.want) is not bool):
            raise ValueError("Animationsbedingung benötigt eine Figur und ein Kostüm des Projekts.")
        index = actor_animation_index(costume, predicate.animation)
        actor = predicate.subject
        query = (f"(getActorRoom({actor}) == VAR_ROOM && "
                 f"getActorCostume({actor}) == ResRoom::{predicate.costume}Cost && "
                 f"getActorFrame({actor}) == {index})")
        return query if predicate.want else "!" + query
    if isinstance(predicate, ActorCostumePredicate):
        if (not isinstance(predicate.subject, str) or predicate.subject not in actor_ids
                or not isinstance(predicate.costume, str) or predicate.costume not in costume_ids
                or type(predicate.want) is not bool):
            raise ValueError("Kostümbedingung benötigt eine Figur und ein Kostüm des Projekts.")
        return (f"getActorCostume({predicate.subject}) "
                f"{'==' if predicate.want else '!='} ResRoom::{predicate.costume}Cost")
    if isinstance(predicate, NativePredicate) and predicate.kind == ROOM_OBJECT_MEMBERSHIP_KIND:
        if not isinstance(predicate.subject, str) or predicate.box_index is not None:
            raise ValueError("Für die Raumprüfung ein vorhandenes Objekt wählen.")
        origin, separator, name = predicate.subject.partition("::")
        if not separator:
            origin, name = room_name, origin
        elif origin == room_name:
            raise ValueError("Die Raumprüfung verwendet für lokale Objekte ihren Namen ohne Raumpräfix.")
        _require_room_object(name, inventory_rooms, origin)
        return room_object_membership_expression(predicate.subject, predicate.want)
    if (not isinstance(predicate, NativePredicate) or predicate.kind not in (
                "sound-active", ACTOR_IN_ROOM, ACTOR_MOVING, ACTIVE_PLAYER, ROOM_CUE_RUNNING, ROOM_OBJECT_SCRIPT_RUNNING,
                INVENTORY_POSSESSED, *WALKBOX_PREDICATES)
            or type(predicate.want) is not bool):
        raise ValueError("Keine unterstützte native Bedingung.")
    if (not isinstance(predicate.subject, str)
            or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", predicate.subject)):
        raise ValueError(f"Native Bedingung benötigt eine gültige Ressourcen-ID: {predicate.subject}")
    if predicate.kind in WALKBOX_PREDICATES:
        if predicate.subject not in actor_ids:
            raise ValueError(f"Native Figurenbedingung benötigt eine Figur des Projekts: {predicate.subject}")
        if type(predicate.box_index) is not int or not 1 <= predicate.box_index <= walkbox_count:
            raise ValueError("Native Laufbox-Bedingung benötigt die Nummer einer vorhandenen Laufbox dieses Raums")
        subject = predicate.subject
        check = (f"getActorWalkBox({subject}) == {predicate.box_index}"
                 if predicate.kind == ASSIGNED_WALKBOX else
                 f"isActorInBox({subject}, {predicate.box_index})")
        condition = f"(getActorRoom({subject}) == VAR_ROOM && {check})"
        return condition if predicate.want else f"!{condition}"
    if predicate.box_index is not None:
        raise ValueError("Nur eine Laufbox-Bedingung kann eine Laufbox-Nummer enthalten")
    if predicate.kind == ROOM_OBJECT_SCRIPT_RUNNING:
        _require_room_object(predicate.subject, inventory_rooms, room_name)
        # Native v6 checks the object ID in WIO_ROOM, not local/global cue slots.
        return f"isRoomScriptRunning({predicate.subject}) {'!=' if predicate.want else '=='} 0"
    if predicate.kind == ROOM_CUE_RUNNING:
        native = (cue_symbols or {}).get(predicate.subject)
        if native is None:
            raise ValueError(f"Wähle einen Hintergrundablauf dieses Raums: {predicate.subject}")
        return f"isScriptRunning({native}) {'!=' if predicate.want else '=='} 0"
    if predicate.kind == INVENTORY_POSSESSED:
        symbol = inventory_condition_item(predicate.subject, inventory_rooms, room_name)
        owner = inventory_owner_symbol(predicate.owner, actor_ids)
        return f"getObjectOwner({symbol}) {'==' if predicate.want else '!='} {owner}"
    if predicate.kind == ACTOR_MOVING:
        if predicate.subject not in actor_ids:
            raise ValueError(f"Native Figurenbedingung benötigt eine Figur des Projekts: {predicate.subject}")
        actor = predicate.subject
        return f"(getActorRoom({actor}) == VAR_ROOM && isActorMoving({actor}) {'!=' if predicate.want else '=='} 0)"
    if predicate.kind == ACTIVE_PLAYER:
        if predicate.subject != ORIGINAL_PLAYER and predicate.subject not in actor_ids:
            raise ValueError(f"Bitte eine Spielfigur des Projekts wählen: {predicate.subject}")
        return f"VAR_EGO {'==' if predicate.want else '!='} {predicate.subject}"
    if predicate.kind == ACTOR_IN_ROOM:
        if predicate.subject not in actor_ids:
            raise ValueError(f"Native Figurenbedingung benötigt eine Figur des Projekts: {predicate.subject}")
        room = predicate.target_room
        if room is not None and (not isinstance(room, str)
                or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", room)
                or room not in {item.name for item in inventory_rooms}):
            raise ValueError("Bitte einen vorhandenen Raum für den Figurenaufenthalt wählen.")
        return f"getActorRoom({predicate.subject}) {'==' if predicate.want else '!='} {room or 'VAR_ROOM'}"
    if predicate.subject not in sound_ids:
        raise ValueError(f"Native Sound-Bedingung benötigt einen Sound dieses Raums: {predicate.subject}")
    return f"isSoundRunning({predicate.subject}) {'!=' if predicate.want else '=='} 0"
