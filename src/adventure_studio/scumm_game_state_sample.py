"""Typed engine observations that can feed ordinary Studio game values."""

from dataclasses import dataclass
import re


GAME_STATE_VALUE_KIND = "Spielzustand als Spielwert speichern"
_RESOURCE = re.compile(r"[A-Za-z][A-Za-z0-9_]*")
_READERS = {"object-state": "getObjectState", "inventory-count": "getInventoryCount"}


def game_state_expression(source):
    if not isinstance(source, str):
        return None
    kind, _, subject = source.partition(":")
    if kind in _READERS and _RESOURCE.fullmatch(subject):
        return f"{_READERS[kind]}({subject})"
    return None


def game_state_source_choices(document, room_name):
    room = next((area for area in document.rooms if area.name == room_name), None)
    return (
        *((f"Objektzustand: {item.label or item.id}", "object-state:" + item.id)
          for item in (() if room is None else room.hotspots) if _RESOURCE.fullmatch(item.id)),
        *((f"Inventaranzahl: {actor.display_name or actor.id}", "inventory-count:" + actor.id)
          for actor in document.actors),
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
