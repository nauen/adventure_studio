"""Read the live draw scale without duplicating a game variable."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (append_sequence_step, duplicate_sequence_variant,
                                                sequence_condition_form, sequence_choices,
                                                set_sequence_condition)
from examples.build_station import EXAMPLE, author_project

ROOM, PANEL, VERB = "Service", "StatusPanel", "LookAt"
CONDITION = "native:actor-scale-x:SpeakerRobot"
BASE = f"{ROOM}|{PANEL}|{VERB}"


class NativeActorCurrentScaleConditionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as work:
            cls.story, native = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        cls.original = append_sequence_step(native, ROOM, PANEL, VERB, "Raummeldung anzeigen",
                                            None, None, None, None, 120, 28, subtitle="Scale read")

    def test_live_scale_comparisons_are_independent_after_saving_and_actually_export_the_vm_query(self):
        raw = set_sequence_condition(self.original, BASE, CONDITION, 255)
        first = f"{BASE}|{CONDITION}|255|=="
        for value in (127, 0):
            raw = duplicate_sequence_variant(raw, first, CONDITION, value)
        reopened_story, updated = parse_studio_project(canonical_studio_project(self.story, raw))
        self.assertEqual(reopened_story, self.story)
        doc = parse_document(updated)
        for value in (255, 127, 0):
            identity = f"{BASE}|{CONDITION}|{value}|=="
            self.assertIn(identity, {key for _, key in sequence_choices(updated)})
            self.assertEqual(sequence_condition_form(doc, identity)[:3], (CONDITION, value, "=="))
        room = next(item for item in doc.rooms if item.name == ROOM)
        emitted = inject_interaction_sequences(scummc_room_source(room), room.name,
                                              doc.interaction_sequences, doc.actors, doc.costumes,
                                              room, doc.sound_assets, inventory_rooms=doc.rooms)
        panel = emitted.split("object StatusPanel {", 1)[1].split("object Technician {", 1)[0]
        self.assertEqual(panel.count("getActorXScale(SpeakerRobot)"), 3)
        for value in (255, 127, 0):
            self.assertIn(f"getActorRoom(SpeakerRobot) == VAR_ROOM && getActorXScale(SpeakerRobot) == {value}", panel)

    def test_native_byte_range_is_enforced(self):
        for value in (-1, 256):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "0 bis 255"):
                set_sequence_condition(self.original, BASE, CONDITION, value)

    def test_ambiguous_alternatives_and_unknown_actors_are_rejected(self):
        raw = set_sequence_condition(self.original, BASE, CONDITION, 0, ">=")
        with self.assertRaisesRegex(ValueError, "overlap|distinct"):
            duplicate_sequence_variant(raw, f"{BASE}|{CONDITION}|0|>=", CONDITION, 1)
        with self.assertRaisesRegex(ValueError, "Figur des Projekts"):
            set_sequence_condition(self.original, BASE, "native:actor-scale-x:UnknownActor", 0)
