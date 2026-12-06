"""Station scenes must wait for actual markers, with a finite fallback."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from examples.build_station import EXAMPLE, author_project
from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    append_sequence_step, append_selected_sequence_step, sequence_step_fields, set_sequence_skippable,
)


KIND = "Auf Animationsmarker warten"
PANEL = ("Service", "StatusPanel", "Close")
IDENTITY = "|".join(PANEL)
ACTOR = "SpeakerRobot"


class WaitAnimationMarkerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as work:
            cls.story, cls.original = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))

    def test_wait_round_trips_and_skip_still_applies_final_effect(self):
        raw = append_sequence_step(self.original, *PANEL, KIND, ACTOR, None, None, 2, x=10)
        raw = append_selected_sequence_step(raw, IDENTITY, "Raumfarbe setzen", None, None, None, 9,
                                            subtitle="#ec356b")
        raw = set_sequence_skippable(raw, IDENTITY, True)
        after_story, after_native = parse_studio_project(canonical_studio_project(self.story, raw))
        self.assertEqual(after_story, self.story)
        self.assertEqual(sequence_step_fields(after_native, IDENTITY, 0)[:6],
                         (KIND, ACTOR, None, None, 2, 10))
        doc = parse_document(after_native)
        room = next(item for item in doc.rooms if item.name == "Service")
        source = inject_interaction_sequences(scummc_room_source(room), room.name,
                                             doc.interaction_sequences, doc.actors, doc.costumes, room,
                                             (*doc.sound_assets, *doc.device_sound_assets), inventory_rooms=doc.rooms)
        close = source.split("case Close:", 1)[1]
        self.assertIn(f"getActorRoom({ACTOR}) == VAR_ROOM", close)
        self.assertIn(f"getActorAnimCounter1({ACTOR}) < 2", close)
        self.assertIn("ASAnimationWaitLeft = 10 * 60;", close)
        self.assertIn("ASAnimationWaitLeft -= VAR_TIMER;", close)
        self.assertIn("breakScript();", close)
        self.assertEqual(close.count("setRoomColor("), 2)
        self.assertEqual(close.count("ASAnimationWaitLeft = 10 * 60;"), 1)

    def test_invalid_threshold_deadline_and_actor_are_rejected(self):
        for actor, marker, seconds, message in (
            (ACTOR, -1, 10, "Animationsmarker"),
            (ACTOR, 65536, 10, "Animationsmarker"),
            (ACTOR, 2, 0, "Wartezeit"),
            (ACTOR, 2, 1.5, "Wartezeit"),
            ("MissingActor", 2, 10, "Figur"),
        ):
            with self.subTest(actor=actor, marker=marker, seconds=seconds):
                with self.assertRaisesRegex(ValueError, message):
                    append_sequence_step(self.original, *PANEL, KIND, actor, None, None, marker, x=seconds)
