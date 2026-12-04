"""Typed SCUMM v6 runtime predicates. Projects never supply raw source."""

from dataclasses import dataclass
import re


@dataclass(frozen=True)
class NativePredicate:
    kind: str
    subject: str
    want: bool


def native_predicate_source(predicate: NativePredicate, sound_ids, *, actor_ids=()) -> str:
    if (not isinstance(predicate, NativePredicate) or predicate.kind not in ("sound-active", "actor-in-current-room")
            or type(predicate.want) is not bool):
        raise ValueError("Keine unterstützte native Bedingung.")
    if (not isinstance(predicate.subject, str)
            or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", predicate.subject)):
        raise ValueError(f"Native Bedingung benötigt eine gültige Ressourcen-ID: {predicate.subject}")
    if predicate.kind == "actor-in-current-room":
        if predicate.subject not in actor_ids:
            raise ValueError(f"Native Figurenbedingung benötigt eine Figur des Projekts: {predicate.subject}")
        return f"getActorRoom({predicate.subject}) {'==' if predicate.want else '!='} VAR_ROOM"
    if predicate.subject not in sound_ids:
        raise ValueError(f"Native Sound-Bedingung benötigt einen Sound dieses Raums: {predicate.subject}")
    return f"isSoundRunning({predicate.subject}) {'!=' if predicate.want else '=='} 0"
