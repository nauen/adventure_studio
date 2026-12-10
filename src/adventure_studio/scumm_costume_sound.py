"""Certified classic COST sound cue names and actor table binding."""

from dataclasses import dataclass
import re

COSTUME_SOUND_SLOTS = range(1, 9)
_IDENTIFIER = re.compile(r"[A-Za-z][A-Za-z0-9_]*")
_SOUND_MARKER = re.compile(r"SOUND\(([1-8])\)")


def costume_sound_slot(command: str) -> int | None:
    match = _SOUND_MARKER.fullmatch(command) if isinstance(command, str) else None
    return int(match[1]) if match else None


def costume_sound_marker(slot: int) -> str:
    if type(slot) is not int or slot not in COSTUME_SOUND_SLOTS:
        raise ValueError("Klassische Kostüm-Tonmarken nutzen die Plätze 1 bis 8.")
    return f"SOUND({slot})"


@dataclass(frozen=True)
class CostumeSoundBinding:
    slot: int
    sound_id: str

    def __post_init__(self):
        costume_sound_marker(self.slot)
        if not isinstance(self.sound_id, str) or not _IDENTIFIER.fullmatch(self.sound_id):
            raise ValueError("Bitte einen vorhandenen Spielton auswählen.")


def actor_costume_sound_symbol(sound_id: str) -> str:
    return 'ASActorTone_' + sound_id


def costume_sound_table(bindings: tuple[CostumeSoundBinding, ...], *, symbol=None) -> str:
    if not isinstance(bindings, tuple) or not all(isinstance(item, CostumeSoundBinding) for item in bindings):
        raise ValueError("Kostümtöne brauchen gültige Tonmarken und zugewiesene Töne.")
    sounds = {item.slot: (symbol(item.sound_id) if symbol else item.sound_id) for item in bindings}
    if len(sounds) != len(bindings):
        raise ValueError("Jeder Tonplatz darf nur einmal belegt sein.")
    if not sounds:
        return ""
    # Classic processSoundQueues ignores zero. Keep sparse slots aligned
    # without replacing unrelated Actor sound table entries past the last cue.
    native = ",".join(sounds.get(i, "0") for i in range(1, max(sounds) + 1))
    return f"setActorSounds([{native}]);"


def validate_costume_sound_track(commands: tuple[str, ...], loop: bool) -> None:
    if len(commands) < 2 or not any(costume_sound_slot(command) is not None for command in commands):
        return

    def consumed(command):
        return command == "COUNT" or costume_sound_slot(command) is not None

    # Classic advanceAnimation continues immediately after a marker. A
    # non-looping edge never advances beyond its last command, and an
    # all-marker loop has no frame to return to the engine. Do not generate
    # a command stream that repeatedly enqueues audio in the same frame.
    if all(consumed(command) for command in commands):
        raise ValueError("Eine Tonspur aus mehreren Marken braucht einen nachfolgenden Animationsschritt.")
    if not loop and consumed(commands[-1]):
        raise ValueError("Nach der letzten Ton- oder Zählmarke muss ein abschließender Animationsschritt folgen.")


def costume_uses_sound_marks(costume) -> bool:
    return any(costume_sound_slot(command) is not None
               for animation in costume.animations for direction in animation.directions
               for sequence in (direction.commands, *(track.commands for track in direction.layers))
               for command in sequence)
