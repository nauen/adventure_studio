"""Read-only timing projection for the existing serialized cutscene actions."""
from dataclasses import dataclass
from decimal import Decimal
from types import MappingProxyType


TRACKS = MappingProxyType({
    "walk_actor": "Figuren",
    "animate_actor": "Figuren",
    "face_actor": "Figuren",
    "follow_actor_camera": "Kamera",
    "pan_camera": "Kamera",
    "set_camera": "Kamera",
    "wait_camera": "Kamera",
    "wait_actor": "Figuren",
    "music_cue": "Ton und Musik",
    "sound_effect": "Ton und Musik",
    "voice_line": "Dialog",
    "set_game_variable": "Spielzustand",
    "set_object_state": "Spielzustand",
    "delay_seconds": "Ablauf",
})


@dataclass(frozen=True)
class CutsceneMoment:
    step_index: int
    track: str
    epoch: int
    offset: Decimal
    duration: Decimal | None
    waits_for: str | None


def cutscene_timing(steps) -> tuple[CutsceneMoment, ...]:
    """Use a fresh relative clock after observed event gates, never a fake duration."""
    clock = Decimal(0)
    epoch = 0
    moments = []
    for index, step in enumerate(steps):
        kind = step["type"]
        duration = Decimal(str(step["seconds"])) if kind == "delay_seconds" else None
        waits_for = kind if kind.startswith("wait_") or kind == "voice_line" else None
        moments.append(CutsceneMoment(index, TRACKS.get(kind, "Ablauf"), epoch, clock, duration, waits_for))
        if waits_for:
            epoch += 1
            clock = Decimal(0)
        elif duration is not None:
            clock += duration
    return tuple(moments)
