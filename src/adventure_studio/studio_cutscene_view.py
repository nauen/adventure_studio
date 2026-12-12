"""Presentation data for the normal timeline, derived from the selected interaction."""
from dataclasses import dataclass
import json

from .scumm_project import parse_document
from .studio_cutscene_timing import CutsceneMoment, cutscene_timing
from .studio_sequences import _describe, _identity


@dataclass(frozen=True)
class CutsceneCard:
    timing: CutsceneMoment
    label: str


@dataclass(frozen=True)
class CutsceneTrack:
    label: str
    cards: tuple[CutsceneCard, ...]


def cutscene_tracks(raw: str, selection: str | None) -> tuple[CutsceneTrack, ...]:
    """Keep the editor step index on every card, even when grouped into tracks."""
    if not selection:
        return ()
    document = parse_document(raw)
    for index, sequence in enumerate(document.interaction_sequences):
        if not sequence.story_generated and _identity(sequence) == selection:
            break
    else:
        return ()
    steps = sequence.steps
    raw_steps = json.loads(raw)["interaction_sequences"][index]["steps"]
    tracks: dict[str, list[CutsceneCard]] = {}
    for step, timing in zip(steps, cutscene_timing(raw_steps), strict=True):
        tracks.setdefault(timing.track, []).append(CutsceneCard(timing, _describe(step)))
    return tuple(CutsceneTrack(track, tuple(cards)) for track, cards in tracks.items())
