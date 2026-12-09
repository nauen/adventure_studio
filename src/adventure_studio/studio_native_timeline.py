"""Timeline view and targeted edits of the existing native interaction sequence."""

from dataclasses import dataclass
from hashlib import sha256
from html import escape

from .scumm_music_loop import ClearMusicLoopStep, MusicLoopStep, MusicPositionStep
from .scumm_music_queue import ClearMusicQueueStep, QueueMusicStartStep
from .scumm_walk_target import FaceActorTargetStep, PlaceActorAtObjectStep, WalkActorTargetStep
from .scumm_project import (
    ActorAnimationCadenceStep, ActorCostumeStep, ActorDrawLayerStep, ActorElevationStep, ActorPaletteStep, ActorScaleStep,
    ActorTalkColorStep, ActorTalkPositionStep, ActorWalkPaceStep, ActorZClipStep,
    AnimateActorStep, DelayStep, FaceActorStep, FollowActorCameraStep, GameDocument,
    MoveActorStep, SavedActorPositionStep, MusicCueStep, MusicLevelStep, PanCameraStep, RoomColor, RoomCueStep, RoomCycleSpeed,
    RoomLight, RoomPaletteSwitch, ScreenFadeStep, ScreenShakeStep,
    ScreenTransitionStep, SetCameraStep, SoundEffectStep, TransferActorZClipStep, VoiceLineStep,
    WaitActorStep, WaitAnimationMarkerStep, WaitCameraStep, WalkActorStep, parse_document,
)
from .studio_sequences import ROOM_CUE_NAMES, _describe, _identity

_LANES = (
    ("camera", (FollowActorCameraStep, PanCameraStep, SetCameraStep)),
    ("actor", (AnimateActorStep, MoveActorStep, SavedActorPositionStep, WalkActorStep, FaceActorStep,
               TransferActorZClipStep, ActorScaleStep, ActorZClipStep,
               ActorPaletteStep, ActorWalkPaceStep, ActorAnimationCadenceStep,
               ActorTalkColorStep, ActorTalkPositionStep, ActorCostumeStep, ActorDrawLayerStep,
               ActorElevationStep, WalkActorTargetStep, FaceActorTargetStep, PlaceActorAtObjectStep)),
    ("audio", (ClearMusicQueueStep, QueueMusicStartStep, MusicCueStep, MusicLevelStep, MusicLoopStep, ClearMusicLoopStep, MusicPositionStep,
               SoundEffectStep, VoiceLineStep)),
    ("screen", (ScreenFadeStep, ScreenTransitionStep, ScreenShakeStep, RoomColor,
                RoomLight, RoomCycleSpeed, RoomPaletteSwitch)),
    ("sync", (DelayStep, WaitActorStep, WaitAnimationMarkerStep, WaitCameraStep, RoomCueStep)),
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
    labels = {cue.id: cue.label for cue in document.room_cues if cue.room == seq.room}
    cues = []
    for index, step in enumerate(seq.steps):
        lane = ("sync" if isinstance(step, MusicPositionStep) and step.operation == "wait"
                else next((name for name, kinds in _LANES if isinstance(step, kinds)), "result"))
        if visible is not None and lane not in visible:
            continue
        if isinstance(step, RoomCueStep):
            title = f"{ROOM_CUE_NAMES[step.operation]}: {labels[step.cue_id]}"
            if step.operation == "wait":
                title += f", höchstens {step.timeout_seconds} s"
        else:
            title = _describe(step)
        cues.append(CueCard(index, lane, type(step).__name__, title,
                            step.seconds if isinstance(step, DelayStep) else None,
                            f"{revision}:{index}"))
    return Timeline(identity, seq.skippable, tuple(cues))


def resolve_timeline_cue(document: GameDocument, identity: str, token: str) -> int:
    """Resolve a visible card against the current sequence before any mutation."""
    for card in project_timeline(document, identity).cues:
        if card.token == token:
            return card.source_index
    raise ValueError("Die Auswahl der Timeline ist nicht mehr aktuell.")


_LANE_TITLE = {
    "camera": "Kamera", "actor": "Figur", "audio": "Ton", "screen": "Bild",
    "sync": "Wartepunkte", "result": "Ergebnis",
}


def timeline_markup(raw: str | None, identity: str | None) -> str:
    """Expose every real step as a labelled button targeting the same editor."""
    if raw is None or not identity:
        return "<p>Wähle einen Interaktionsablauf.</p>"
    timeline = project_timeline(parse_document(raw), identity)
    if not timeline.cues:
        return "<p>Dieser Ablauf enthält noch keine Schritte.</p>"
    ordered = []
    for cue in timeline.cues:
        title = _LANE_TITLE[cue.lane]
        summary = escape(cue.title)
        if cue.explicit_seconds is not None:
            summary = summary.rsplit(" ", 1)[0] + "&nbsp;s"
        ordered.append(
            f'<li value="{cue.source_index + 1}" class="studio-timeline-cue" '
            f'data-lane="{cue.lane}"><button type="button" data-cue="{cue.token}">'
            f'<strong>{title}</strong> <span>{summary}</span></button></li>'
        )
    return '<ol aria-label="Geordnete Timeline-Schritte">' + "".join(ordered) + "</ol>"
