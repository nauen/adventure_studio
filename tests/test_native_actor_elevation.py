"""Height is a render offset, not a walk/teleport or a different scale."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, sequence_step_fields, set_sequence_skippable
from examples.build_station import EXAMPLE, author_project

ROOM, PANEL, ACTOR = "Service", "StatusPanel", "SpeakerRobot"
KIND = "Figur anheben oder absenken"
HEIGHTS = {"Open": 24, "Pull": -8, "Close": 0}


class NativeActorElevationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as work:
            cls.story, cls.original = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))

    def source(self, raw):
        document = parse_document(raw)
        room = next(room for room in document.rooms if room.name == ROOM)
        emitted = inject_interaction_sequences(scummc_room_source(room), room.name,
                                                document.interaction_sequences, document.actors,
                                                document.costumes, room, inventory_rooms=document.rooms)
        return emitted.split(f"object {PANEL} {{", 1)[1].split("    object ", 1)[0]

    def test_raise_lower_and_restore_without_moving_the_floor_coordinates(self):
        raw = self.original
        for verb, height in HEIGHTS.items():
            raw = append_sequence_step(raw, ROOM, PANEL, verb, KIND, ACTOR, None, None, height)
        story, native = parse_studio_project(canonical_studio_project(self.story, raw))
        self.assertEqual(story, self.story)
        source = self.source(native)
        for verb, height in HEIGHTS.items():
            self.assertEqual(sequence_step_fields(native, f"{ROOM}|{PANEL}|{verb}", 0)[:5],
                             (KIND, ACTOR, None, None, height))
            body = source.split(f"case {verb}:", 1)[1].split("case ", 1)[0]
            self.assertIn(f"getActorRoom({ACTOR}) == VAR_ROOM", body)
            self.assertIn(f"setActorElevation({height});", body)
            for forbidden in ("putActorAt(", "walkActorTo(", "setActorScale(", "setActorZClip("):
                self.assertNotIn(forbidden, body)

    def test_signed_literal_boundary_and_escape_final_height(self):
        raw = append_sequence_step(self.original, ROOM, PANEL, "Close", KIND, ACTOR, None, None, -32768)
        raw = append_sequence_step(raw, ROOM, PANEL, "Close", "Warten", None, None, None, 2)
        raw = append_sequence_step(raw, ROOM, PANEL, "Close", KIND, ACTOR, None, None, 32767)
        raw = set_sequence_skippable(raw, f"{ROOM}|{PANEL}|Close", True)
        body = self.source(raw).split("case Close:", 1)[1].split("case ", 1)[0]
        normal, skipped = body.split("} override {", 1)
        self.assertLess(normal.index("setActorElevation(-32768);"), normal.index("delaySeconds(2);"))
        self.assertNotIn("setActorElevation(-32768);", skipped)
        self.assertIn("setActorElevation(32767);", skipped)
        for bad in (-32769, 32768, 0.5, True):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                append_sequence_step(self.original, ROOM, PANEL, "Close", KIND, ACTOR, None, None, bad)
