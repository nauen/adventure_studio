"""Timeline view and targeted edits of the existing native interaction sequence."""

from dataclasses import dataclass
from hashlib import sha256
from html import escape

from .scumm_project import (
    ActorAnimationCadenceStep, ActorPaletteStep, ActorScaleStep,
    ActorTalkColorStep, ActorTalkPositionStep, ActorWalkPaceStep, ActorZClipStep,
    AnimateActorStep, DelayStep, FaceActorStep, FollowActorCameraStep, GameDocument,
    MoveActorStep, MusicCueStep, PanCameraStep, RoomColor, RoomCycleSpeed,
    RoomLight, RoomPaletteSwitch, ScreenFadeStep, ScreenShakeStep,
    ScreenTransitionStep, SetCameraStep, SoundEffectStep, TransferActorZClipStep, VoiceLineStep,
    WaitActorStep, WaitCameraStep, WalkActorStep, parse_document,
)
from .studio_sequences import CAMERA_PAN_KIND, CAMERA_SET_KIND, _describe, _identity, replace_sequence_step

_LANES = (
    ("camera", (FollowActorCameraStep, PanCameraStep, SetCameraStep)),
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


def edit_timeline_value(raw: str, identity: str, token: str, value: int) -> str:
    """Edit a numeric camera target or explicit hold using the native editor's validator."""
    document = parse_document(raw)
    index = resolve_timeline_cue(document, identity, token)
    seq = next(item for item in document.interaction_sequences if _identity(item) == identity)
    step = seq.steps[index]
    if isinstance(step, (PanCameraStep, SetCameraStep)):
        kind = CAMERA_SET_KIND if isinstance(step, SetCameraStep) else CAMERA_PAN_KIND
        return replace_sequence_step(raw, identity, index, kind, None, None, None, 1, x=value)
    if isinstance(step, DelayStep):
        return replace_sequence_step(raw, identity, index, "Warten", None, None, None, value)
    raise ValueError("Für diesen Schritt gibt es keinen numerischen Zielwert.")


_LANE_TITLE = {
    "camera": "Kamera", "actor": "Figur", "audio": "Ton", "screen": "Bild",
    "sync": "Wartepunkte", "result": "Ergebnis",
}


def timeline_view(raw: str | None, identity: str | None) -> tuple[str, list]:
    """Build readable cards and expose only genuinely editable numeric fields."""
    if raw is None or not identity:
        return "<p>Wähle einen Interaktionsablauf.</p>", []
    document = parse_document(raw)
    timeline = project_timeline(document, identity)
    if not timeline.cues:
        return "<p>Dieser Ablauf enthält noch keine Schritte.</p>", []
    sequence = next(item for item in document.interaction_sequences if _identity(item) == identity)
    ordered, editable = [], []
    for cue in timeline.cues:
        title = _LANE_TITLE[cue.lane]
        summary = escape(cue.title)
        if cue.explicit_seconds is not None:
            summary = summary.rsplit(" ", 1)[0] + "&nbsp;s"
        ordered.append(
            f'<li value="{cue.source_index + 1}" class="studio-timeline-cue" '
            f'data-lane="{cue.lane}"><strong>{title}</strong> <span>{summary}</span></li>'
        )
        step = sequence.steps[cue.source_index]
        if isinstance(step, (DelayStep, PanCameraStep, SetCameraStep)):
            value = step.seconds if isinstance(step, DelayStep) else step.x
            editable.append((f"{cue.source_index + 1}. {title}: {cue.title}", cue.token, value))
    return '<ol aria-label="Geordnete Timeline-Schritte">' + "".join(ordered) + "</ol>", editable
