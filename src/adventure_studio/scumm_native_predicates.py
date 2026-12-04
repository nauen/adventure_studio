"""Typed SCUMM v6 runtime predicates. Projects never supply raw source."""

from dataclasses import dataclass
import re


@dataclass(frozen=True)
class NativePredicate:
    kind: str
    subject: str
    want: bool


def native_predicate_source(predicate: NativePredicate, sound_ids) -> str:
    if (not isinstance(predicate, NativePredicate) or predicate.kind != "sound-active"
            or type(predicate.want) is not bool):
        raise ValueError("Keine unterstützte native Bedingung.")
    if (not isinstance(predicate.subject, str)
            or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", predicate.subject)
            or predicate.subject not in sound_ids):
        raise ValueError(f"Native Sound-Bedingung benötigt einen Sound dieses Raums: {predicate.subject}")
    return f"isSoundRunning({predicate.subject}) {'!=' if predicate.want else '=='} 0"
