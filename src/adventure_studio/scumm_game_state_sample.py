"""Typed engine observations that can feed ordinary Studio game values."""

from dataclasses import dataclass
import re


GAME_STATE_VALUE_KIND = "Spielzustand als Spielwert speichern"
_NAME = r"[A-Za-z][A-Za-z0-9_]*"
_RESOURCE = re.compile(_NAME)
_OBJECT = re.compile(rf"(?:{_NAME}::)?{_NAME}")


_ACTOR_READERS = {
    "actor-position-x": ("Figur: Position X im eigenen Raum", "getObjectX"),
    "actor-position-y": ("Figur: Position Y im eigenen Raum", "getObjectY"),
    "actor-moving": ("Figur: in Bewegung (1 = ja, 0 = nein)", "isActorMoving"),
}


def actor_state_subject(source):
    if isinstance(source, str):
        kind, _, actor = source.partition(":")
        if kind in _ACTOR_READERS and _RESOURCE.fullmatch(actor):
            return actor
    return None


def game_state_description(source):
    if subject := sound_state_subject(source):
        return f"Laufender Ton: {subject}"
    if subject := object_state_subject(source):
        return f"Objektzustand {subject}"
    if actor := actor_state_subject(source):
        return f"{_ACTOR_READERS[source.split(':', 1)[0]][0]}: {actor}"
    if game_state_expression(source) is not None:
        return "Inventaranzahl " + source.split(":", 1)[1]
    return None


def object_state_subject(source):
    if not isinstance(source, str):
        return None
    kind, _, subject = source.partition(":")
    return subject if kind == "object-state" and _OBJECT.fullmatch(subject) else None


def sound_state_subject(source):
    if not isinstance(source, str):
        return None
    kind, _, subject = source.partition(":")
    return subject if kind == "sound-active" and _RESOURCE.fullmatch(subject) else None


def game_state_expression(source):
    if subject := sound_state_subject(source):
        return f"(isSoundRunning({subject}) != 0)"
    if subject := object_state_subject(source):
        return f"getObjectState({subject})"
    if actor := actor_state_subject(source):
        kind = source.split(":", 1)[0]
        expression = f"{_ACTOR_READERS[kind][1]}({actor})"
        return f"({expression} != 0)" if kind == "actor-moving" else expression
    if isinstance(source, str):
        kind, _, subject = source.partition(":")
        if kind == "inventory-count" and _RESOURCE.fullmatch(subject):
            return f"getInventoryCount({subject})"
    return None


def game_state_source_choices(document, room_name, *, actor_motion=True):
    local = next((room for room in document.rooms if room.name == room_name), None)
    others = (room for room in document.rooms if room.name != room_name and _RESOURCE.fullmatch(room.name))
    return (
        *((f"Laufender Ton: {sound.id}", f"sound-active:{sound.id}")
          for sound in document.sound_assets if sound.room == room_name),
        *((f"Objektzustand: {item.label or item.id}", "object-state:" + item.id)
          for item in (() if local is None else local.hotspots) if _RESOURCE.fullmatch(item.id)),
        *((f"Inventaranzahl: {actor.display_name or actor.id}", "inventory-count:" + actor.id)
          for actor in document.actors),
        *((f"{label}: {actor.display_name or actor.id}", f"{kind}:{actor.id}")
          for actor in document.actors for kind, (label, _) in _ACTOR_READERS.items()
          if actor_motion),
        *((f"Objektzustand ({room.name}): {item.label or item.id}", f"object-state:{room.name}::{item.id}")
          for room in others for item in room.hotspots if _RESOURCE.fullmatch(item.id)),
    )


@dataclass(frozen=True)
class SampleGameStateStep:
    name: str
    source: str

    def __post_init__(self):
        if game_state_expression(self.source) is None:
            raise ValueError("Bitte einen vorhandenen Spielzustand aus der Liste wählen.")

    def scummc(self):
        return game_state_expression(self.source)
