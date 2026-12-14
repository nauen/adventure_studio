"""Typed engine observations that can feed ordinary Studio game values."""

from dataclasses import dataclass
import re


GAME_STATE_VALUE_KIND = "Spielzustand als Spielwert speichern"
_NAME = r"[A-Za-z][A-Za-z0-9_]*"
_RESOURCE = re.compile(_NAME)
_OBJECT = re.compile(rf"(?:{_NAME}::)?{_NAME}")


def object_state_subject(source):
    if not isinstance(source, str):
        return None
    kind, _, subject = source.partition(":")
    return subject if kind == "object-state" and _OBJECT.fullmatch(subject) else None


def game_state_expression(source):
    if subject := object_state_subject(source):
        return f"getObjectState({subject})"
    if isinstance(source, str):
        kind, _, subject = source.partition(":")
        if kind == "inventory-count" and _RESOURCE.fullmatch(subject):
            return f"getInventoryCount({subject})"
    return None


def game_state_source_choices(document, room_name):
    local = next((room for room in document.rooms if room.name == room_name), None)
    others = (room for room in document.rooms if room.name != room_name and _RESOURCE.fullmatch(room.name))
    return (
        *((f"Objektzustand: {item.label or item.id}", "object-state:" + item.id)
          for item in (() if local is None else local.hotspots) if _RESOURCE.fullmatch(item.id)),
        *((f"Inventaranzahl: {actor.display_name or actor.id}", "inventory-count:" + actor.id)
          for actor in document.actors),
        *((f"Objektzustand ({room.name}): {item.label or item.id}", f"object-state:{room.name}::{item.id}")
          for room in others for item in room.hotspots if _RESOURCE.fullmatch(item.id)),
    )


@dataclass(frozen=True)
class SampleGameStateStep:
    name: str
    source: str

    def __post_init__(self):
        if game_state_expression(self.source) is None:
            raise ValueError("Bitte einen Objektzustand oder die Inventaranzahl einer Figur wählen.")

    def scummc(self):
        return game_state_expression(self.source)
