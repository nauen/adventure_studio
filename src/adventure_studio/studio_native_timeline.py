"""Read-only timeline projection of the native interaction sequence."""

from dataclasses import dataclass
from hashlib import sha256

from .scumm_project import (
    ActorAnimationCadenceStep, ActorPaletteStep, ActorScaleStep,
    ActorTalkColorStep, ActorTalkPositionStep, ActorWalkPaceStep, ActorZClipStep,
    AnimateActorStep, DelayStep, FaceActorStep, FollowActorCameraStep, GameDocument,
    MoveActorStep, MusicCueStep, PanCameraStep, RoomColor, RoomCycleSpeed,
    RoomLight, RoomPaletteSwitch, ScreenFadeStep, ScreenShakeStep,
    ScreenTransitionStep, SoundEffectStep, TransferActorZClipStep, VoiceLineStep,
    WaitActorStep, WaitCameraStep, WalkActorStep,
)
from .studio_sequences import _describe, _identity

_LANES = (
    ("camera", (FollowActorCameraStep, PanCameraStep)),
    ("actor", (AnimateActorStep, MoveActorStep, WalkActorStep, FaceActorStep,
               TransferActorZClipStep, ActorScaleStep, ActorZClipStep,
               ActorPaletteStep, ActorWalkPaceStep, ActorAnimationCadenceStep,
               ActorTalkColorStep, ActorTalkPositionStep)),
    ("audio", (MusicCueStep, SoundEffectStep, VoiceLineStep)),
    ("screen", (ScreenFadeStep, ScreenTransitionStep, ScreenShakeStep, RoomColor,
                RoomLight, RoomCycleSpeed, RoomPaletteSwitch)),
    ("sync", (DelayStep, WaitActorStep, WaitCameraStep)),
)
_PINNED_LANES = ("sync", "result")


@dataclass(frozen=True)
class CueCard:
    source_index: int
    lane: str
    step_type: str
    title: str
    explicit_seconds: int | None
    token: str


@dataclass(frozen=True)
class Timeline:
    identity: str
    skippable: bool
    cues: tuple[CueCard, ...]


def project_timeline(document: GameDocument, identity: str, *, lanes=None) -> Timeline:
    """Keep authoring order, including waits and game state, across lane filtering."""
    seq = next((item for item in document.interaction_sequences
                if _identity(item) == identity and not item.story_generated), None)
    if seq is None:
        return Timeline(identity, False, ())
    visible = None if lanes is None else frozenset(lanes) | frozenset(_PINNED_LANES)
    # Opaque UI state; no persisted indices or assumptions about other sequences.
    revision = sha256(repr((identity, seq.steps)).encode("utf-8")).hexdigest()
    cues = []
    for index, step in enumerate(seq.steps):
        lane = next((name for name, kinds in _LANES if isinstance(step, kinds)), "result")
        if visible is not None and lane not in visible:
            continue
        cues.append(CueCard(index, lane, type(step).__name__, _describe(step),
                            step.seconds if isinstance(step, DelayStep) else None,
                            f"{revision}:{index}"))
    return Timeline(identity, seq.skippable, tuple(cues))


def resolve_timeline_cue(document: GameDocument, identity: str, token: str) -> int:
    """Resolve a visible card against the current sequence before any mutation."""
    for card in project_timeline(document, identity).cues:
        if card.token == token:
            return card.source_index
    raise ValueError("Die Auswahl der Timeline ist nicht mehr aktuell.")
