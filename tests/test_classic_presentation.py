"""One project presentation, including newly generated Story rooms."""
import dataclasses
import unittest
from pathlib import Path

from adventure_studio.scumm_verb_presentation import ClassicPresentation
from adventure_studio.scumm_room_palette_actions import RoomColor
from adventure_studio.story_document import parse_story_document, canonical_story_json
from adventure_studio.story import Scene, Puzzle
from adventure_studio.studio_sequences import compose_story_project
from adventure_studio.story_to_scumm import compile_story_to_scumm
from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project


class ClassicPresentationTest(unittest.TestCase):
    def test_project_profile_reaches_generated_room_and_roundtrip(self):
        story_raw = Path(__import__("adventure_studio").__file__).with_name("starter_story.json").read_text()
        story = parse_story_document(story_raw)
        baseline = compile_story_to_scumm(story)
        profile = ClassicPresentation("mit", "Zurueck", "Zurueck zum vorigen Raum.", (RoomColor(0,32,42,51),))
        doc = compile_story_to_scumm(story, classic_presentation=profile)
        assert parse_document(canonical_json(doc)) == doc
        assert doc.classic_presentation == profile
        # The image, palettes, positions and scripts stay unchanged; the
        # global room-entry colors are applied at native runtime.
        for old, new in zip(baseline.rooms, doc.rooms):
            assert (old.name, old.palette, old.pixels) == (new.name, new.palette, new.pixels)
            assert "setRoomColor(32,42,51,0);" in scummc_room_source(new, classic_presentation=profile)
        saved = canonical_studio_project(story_raw, canonical_json(doc))
        _, reopened = parse_studio_project(saved)
        assert parse_document(reopened).classic_presentation == profile
        assert canonical_studio_project(story_raw, reopened) == saved
        assert canonical_json(baseline) == canonical_json(compile_story_to_scumm(story))
        extended = dataclasses.replace(story,
            scenes=(*story.scenes, Scene("Quay", "intro", "Kai", "Ein weiterer begehbarer Ort.")),
            puzzles=(*story.puzzles, Puzzle("QuayRoute", "Zum Kai", "Harbor", (), "Quay")))
        new = parse_document(compose_story_project(canonical_story_json(extended), reopened))
        room = next(r for r in new.rooms if r.name == "Quay")
        assert any(h.exit_destination == "Harbor" and h.label.startswith("Zurueck") for h in room.hotspots)
        assert not any(c.room == "Quay" for c in new.room_cues)
        assert "setRoomColor(32,42,51,0);" in scummc_room_source(room, classic_presentation=new.classic_presentation)
        assert new.classic_presentation == profile
