"""Typed SCUMM v6 runtime predicates. Projects never supply raw source."""

from dataclasses import dataclass
import re


@dataclass(frozen=True)
class NativePredicate:
    kind: str
    subject: str
    want: bool
    box_index: int | None = None


def has_assigned_walkbox(sequence, room):
    predicate = sequence.condition_native
    return (sequence.room == room and predicate is not None
            and predicate.kind == "actor-on-walkbox")


def native_predicate_target(predicate: NativePredicate) -> str:
    base = f"native:{predicate.kind}:{predicate.subject}"
    return f"{base}:{predicate.box_index}" if predicate.box_index is not None else base


def native_predicate_dict(predicate: NativePredicate) -> dict:
    fields = {"kind": predicate.kind, "subject": predicate.subject, "want": predicate.want}
    if predicate.box_index is not None:
        fields["box_index"] = predicate.box_index
    return fields


def native_predicate_source(predicate: NativePredicate, sound_ids, *, actor_ids=(), walkbox_count=0) -> str:
    if (not isinstance(predicate, NativePredicate) or predicate.kind not in (
                "sound-active", "actor-in-current-room", "actor-on-walkbox")
            or type(predicate.want) is not bool):
        raise ValueError("Keine unterstützte native Bedingung.")
    if (not isinstance(predicate.subject, str)
            or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", predicate.subject)):
        raise ValueError(f"Native Bedingung benötigt eine gültige Ressourcen-ID: {predicate.subject}")
    if predicate.kind == "actor-on-walkbox":
        if predicate.subject not in actor_ids:
            raise ValueError(f"Native Figurenbedingung benötigt eine Figur des Projekts: {predicate.subject}")
        if type(predicate.box_index) is not int or not 1 <= predicate.box_index <= walkbox_count:
            raise ValueError("Native Laufbox-Bedingung benötigt die Nummer einer vorhandenen Laufbox dieses Raums")
        subject = predicate.subject
        condition = f"(getActorRoom({subject}) == VAR_ROOM && getActorWalkBox({subject}) == {predicate.box_index})"
        return condition if predicate.want else f"!{condition}"
    if predicate.box_index is not None:
        raise ValueError("Nur eine Laufbox-Bedingung kann eine Laufbox-Nummer enthalten")
    if predicate.kind == "actor-in-current-room":
        if predicate.subject not in actor_ids:
            raise ValueError(f"Native Figurenbedingung benötigt eine Figur des Projekts: {predicate.subject}")
        return f"getActorRoom({predicate.subject}) {'==' if predicate.want else '!='} VAR_ROOM"
    if predicate.subject not in sound_ids:
        raise ValueError(f"Native Sound-Bedingung benötigt einen Sound dieses Raums: {predicate.subject}")
    return f"isSoundRunning({predicate.subject}) {'!=' if predicate.want else '=='} 0"
