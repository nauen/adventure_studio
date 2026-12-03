"""Ordered visual cues for in-engine SCUMM v6 sequences.

Tracks are views of the authored script, not independent clocks. Positions in
the view refer to real action indices, so editing can use the existing Studio
sequence operations and preserve game logic and native override behavior.
"""
from typing import NamedTuple

from .scumm_project import (
    ActorTalkColorStep, ActorTalkPositionStep, ActorZClipStep, AnimateActorStep,
    ChangeRoomStep, CombineInventoryStep, DelayStep, EndGameStep, FaceActorStep,
    FollowActorCameraStep, InteractionSequence, MoveActorStep, MoveObjectStep,
    MusicCueStep, ObjectClassStep, ObjectStateStep, PanCameraStep, PickupObjectStep,
    SetGameVariableStep, SoundEffectStep, TimedObjectStateStep, TransferActorZClipStep,
    VoiceLineStep, WaitActorStep, WaitCameraStep, WalkActorStep,
)


class TimelineCue(NamedTuple):
    index: int
    track: str
    waits: bool


def timeline_cues(sequence: InteractionSequence) -> tuple[TimelineCue, ...]:
    """Project every real action, including awaits and the final commit."""
    result = []
    for index, step in enumerate(sequence.steps):
        if isinstance(step, (FollowActorCameraStep, PanCameraStep, WaitCameraStep)):
            track = "Kamera"
        elif isinstance(step, (AnimateActorStep, MoveActorStep, WalkActorStep, WaitActorStep,
                               FaceActorStep, TransferActorZClipStep, ActorZClipStep,
                               ActorTalkColorStep, ActorTalkPositionStep)):
            track = "Figuren"
        elif isinstance(step, (MusicCueStep, SoundEffectStep, VoiceLineStep)):
            track = "Ton"
        elif isinstance(step, DelayStep):
            track = "Ablauf"
        elif isinstance(step, (ObjectStateStep, SetGameVariableStep, ObjectClassStep, MoveObjectStep,
                               PickupObjectStep, CombineInventoryStep, ChangeRoomStep, EndGameStep,
                               TimedObjectStateStep)):
            track = "Spielzustand"
        else:
            track = "Weitere Aktionen"
        result.append(TimelineCue(index, track, isinstance(step, (DelayStep, WaitActorStep, WaitCameraStep))))
    return tuple(result)
