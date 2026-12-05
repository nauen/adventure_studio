"""Typed SCUMM v6 runtime predicates. Projects never supply raw source."""

from dataclasses import dataclass
import re


INVENTORY_COUNT = "inventory-count"
INVENTORY_COUNT_TARGET = f"native:{INVENTORY_COUNT}:Ego"
INVENTORY_POSSESSED = "inventory-possessed"
ACTOR_COSTUME = "actor-costume"
ACTOR_MOVING = "actor-moving"
ASSIGNED_WALKBOX = "actor-on-walkbox"
GEOMETRIC_WALKBOX = "actor-geometrically-in-walkbox"
WALKBOX_PREDICATES = (ASSIGNED_WALKBOX, GEOMETRIC_WALKBOX)


@dataclass(frozen=True)
class NativePredicate:
    kind: str
    subject: str
    want: bool
    box_index: int | None = None


@dataclass(frozen=True)
class InventoryCountPredicate:
    operator: str
    value: int

    kind = INVENTORY_COUNT
    subject = "Ego"

    def __post_init__(self):
        if self.operator not in ("==", "!=", "<", "<=", ">", ">="):
            raise ValueError("Bitte einen Vergleich für die Inventaranzahl wählen.")
        # limit: native: stock SCUMM v6's signed comparison operands.
        if type(self.value) is not int or not 0 <= self.value <= 32767:
            raise ValueError("Inventaranzahl benötigt eine ganze Zahl zwischen 0 und 32767.")


@dataclass(frozen=True)
class ActorCostumePredicate:
    subject: str
    costume: str
    want: bool

    kind = ACTOR_COSTUME


RuntimePredicate = NativePredicate | InventoryCountPredicate | ActorCostumePredicate


def has_walkbox_reference(sequence, room):
    predicate = sequence.condition_native
    return (sequence.room == room and predicate is not None
            and predicate.kind in WALKBOX_PREDICATES)


def native_predicate_target(predicate: RuntimePredicate) -> str:
    if isinstance(predicate, InventoryCountPredicate):
        return INVENTORY_COUNT_TARGET
    base = f"native:{predicate.kind}:{predicate.subject}"
    if isinstance(predicate, ActorCostumePredicate):
        return f"{base}:{predicate.costume}"
    return f"{base}:{predicate.box_index}" if predicate.box_index is not None else base


def native_predicate_dict(predicate: RuntimePredicate) -> dict:
    if isinstance(predicate, InventoryCountPredicate):
        return {"kind": predicate.kind, "operator": predicate.operator, "value": predicate.value}
    fields = {"kind": predicate.kind, "subject": predicate.subject, "want": predicate.want}
    if isinstance(predicate, ActorCostumePredicate):
        return {**fields, "costume": predicate.costume}
    if predicate.box_index is not None:
        fields["box_index"] = predicate.box_index
    return fields


def native_predicate_source(predicate: RuntimePredicate, sound_ids, *, actor_ids=(), walkbox_count=0,
                            inventory_rooms=(), room_name=None, costume_ids=()) -> str:
    if isinstance(predicate, InventoryCountPredicate):
        return f"getInventoryCount(VAR_EGO) {predicate.operator} {predicate.value}"
    if isinstance(predicate, ActorCostumePredicate):
        if (not isinstance(predicate.subject, str) or predicate.subject not in actor_ids
                or not isinstance(predicate.costume, str) or predicate.costume not in costume_ids
                or type(predicate.want) is not bool):
            raise ValueError("Kostümbedingung benötigt eine Figur und ein Kostüm des Projekts.")
        return (f"getActorCostume({predicate.subject}) "
                f"{'==' if predicate.want else '!='} ResRoom::{predicate.costume}Cost")
    if (not isinstance(predicate, NativePredicate) or predicate.kind not in (
                "sound-active", "actor-in-current-room", ACTOR_MOVING, INVENTORY_POSSESSED, *WALKBOX_PREDICATES)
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
    if predicate.kind == INVENTORY_POSSESSED:
        origin = next((room.name for room in inventory_rooms
                       if any(item.pickup and item.id == predicate.subject for item in room.hotspots)), None)
        if origin is None or room_name is None:
            raise ValueError(f"Inventarbedingung benötigt einen Inventargegenstand des Projekts: {predicate.subject}")
        # Inventory IDs are global; object symbols in a foreign room are scoped.
        symbol = predicate.subject if origin == room_name else f"{origin}::{predicate.subject}"
        return f"getObjectOwner({symbol}) {'==' if predicate.want else '!='} VAR_EGO"
    if predicate.kind == ACTOR_MOVING:
        if predicate.subject not in actor_ids:
            raise ValueError(f"Native Figurenbedingung benötigt eine Figur des Projekts: {predicate.subject}")
        actor = predicate.subject
        return f"(getActorRoom({actor}) == VAR_ROOM && isActorMoving({actor}) {'!=' if predicate.want else '=='} 0)"
    if predicate.kind == "actor-in-current-room":
        if predicate.subject not in actor_ids:
            raise ValueError(f"Native Figurenbedingung benötigt eine Figur des Projekts: {predicate.subject}")
        return f"getActorRoom({predicate.subject}) {'==' if predicate.want else '!='} VAR_ROOM"
    if predicate.subject not in sound_ids:
        raise ValueError(f"Native Sound-Bedingung benötigt einen Sound dieses Raums: {predicate.subject}")
    return f"isSoundRunning({predicate.subject}) {'!=' if predicate.want else '=='} 0"
