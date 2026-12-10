"""One real animation cue per authored action plus a silent control."""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory

from adventure_studio.scumm_project import SoundAsset, canonical_json, parse_document
from adventure_studio.scumm_voc_fixture import original_voc_effect
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step
from adventure_studio.studio_actors import set_costume_animation
from examples.build_station import EXAMPLE, author_project

ACTOR, COSTUME = "SpeakerTechnician", "StationTechnicianCostume"
ROOM, PANEL = "Service", "StatusPanel"
DIRECTION = "E"
SOUNDS = {1: ("CueFootstep", 431), 8: ("CueLatch", 1131)}
ACTIONS = (("Pull", "cueSilent", 28, None), ("Open", "cueFootstep", 32, 1),
           ("Close", "cueLatch", 36, 8))


def seed():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    doc = parse_document(raw)
    actor = next(a for a in doc.actors if a.id == ACTOR)
    assert (actor.room, actor.costume, actor.direction) == (ROOM, COSTUME, DIRECTION)
    sound_assets = tuple(SoundAsset(name, ROOM, original_voc_effect(frequency, 850))
                         for name, frequency in SOUNDS.values())
    raw = canonical_json(replace(doc, sound_assets=(*doc.sound_assets, *sound_assets)))
    for verb, name, index, _ in ACTIONS:
        raw = set_costume_animation(raw, COSTUME, name, index, DIRECTION, "Pose0,Pose0,Pose0", False)
        raw = append_sequence_step(raw, ROOM, PANEL, verb, "Actor animieren", ACTOR, name, None, None)
    return story, raw
