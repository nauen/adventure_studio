"""Existing verbs keep their identity when their display and key are edited."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, sequence_step_fields, set_sequence_skippable
from examples.build_station import EXAMPLE, author_project

ROOM, PANEL, KIND = "Service", "StatusPanel", "Spielverb beschriften oder Taste ändern"


class NativeVerbPresentationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as work:
            cls.story, cls.raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))

    def test_existing_verb_settings_are_preserved_after_reopening_and_on_escape(self):
        raw = append_sequence_step(self.raw, ROOM, PANEL, "Pull", KIND, None, None,
                                   "verb:Open", None, direction="x", subtitle="Scan")
        raw = append_sequence_step(raw, ROOM, PANEL, "Pull", "Warten", None, None, None, 2)
        raw = append_sequence_step(raw, ROOM, PANEL, "Pull", KIND, None, None,
                                   "verb:Open", None, subtitle="Access")
        raw = set_sequence_skippable(raw, f"{ROOM}|{PANEL}|Pull", True)
        story, raw = parse_studio_project(canonical_studio_project(self.story, raw))
        self.assertEqual(story, self.story)
        self.assertEqual(sequence_step_fields(raw, f"{ROOM}|{PANEL}|Pull", 0)[7:], ("x", "Scan"))
        doc = parse_document(raw)
        room = next(item for item in doc.rooms if item.name == ROOM)
        emitted = inject_interaction_sequences(scummc_room_source(room), room.name,
                                               doc.interaction_sequences, doc.actors, doc.costumes,
                                               room, doc.sound_assets, inventory_rooms=doc.rooms)
        normal, skipped = emitted.split("case Pull:", 1)[1].split("case ", 1)[0].split("override", 1)
        self.assertRegex(normal, r'setCurrentVerb\(Open\);\s+setVerbName\("Scan"\);\s+setVerbKey\(120\);\s+redrawVerb\(\);')
        self.assertRegex(skipped, r'setCurrentVerb\(Open\);\s+setVerbName\("Access"\);\s+setVerbKey\(120\);\s+redrawVerb\(\);')

    def test_verb_availability_is_preserved_in_normal_sequence_and_skip(self):
        raw = append_sequence_step(self.raw, ROOM, PANEL, "Pull", KIND, None, None,
                                   "verb:Open", "hidden")
        raw = append_sequence_step(raw, ROOM, PANEL, "Pull", "Warten", None, None, None, 2)
        raw = append_sequence_step(raw, ROOM, PANEL, "Pull", KIND, None, None,
                                   "verb:Open", "disabled")
        raw = append_sequence_step(raw, ROOM, PANEL, "Pull", KIND, None, None,
                                   "verb:Open", None, subtitle="Access")
        raw = set_sequence_skippable(raw, f"{ROOM}|{PANEL}|Pull", True)
        _, raw = parse_studio_project(canonical_studio_project(self.story, raw))
        fields = sequence_step_fields(raw, f"{ROOM}|{PANEL}|Pull", 0)
        self.assertEqual(fields[4], "hidden")
        doc = parse_document(raw)
        room = next(item for item in doc.rooms if item.name == ROOM)
        emitted = inject_interaction_sequences(scummc_room_source(room), room.name,
                                               doc.interaction_sequences, doc.actors, doc.costumes,
                                               room, doc.sound_assets, inventory_rooms=doc.rooms)
        normal, skipped = emitted.split("case Pull:", 1)[1].split("case ", 1)[0].split("override", 1)
        self.assertIn("ASVerbAvailability[Open] = 2;", normal)
        self.assertIn("ASVerbAvailability[Open] = 1;", normal)
        self.assertNotIn("ASVerbAvailability[Open] = 2;", skipped)
        self.assertIn("ASVerbAvailability[Open] = 1;", skipped)
        self.assertIn('setVerbName("Access");', skipped)
        with self.assertRaisesRegex(ValueError, "Spielverb"):
            append_sequence_step(self.raw, ROOM, PANEL, "Pull", KIND, None, None,
                                 "verb:Open", "nope")

    def test_action_text_background_roundtrips_and_survives_skipping(self):
        raw = append_sequence_step(self.raw, ROOM, PANEL, "Pull", KIND, None, None,
                                   "verb:Open", None, x=14, subtitle="Pruefen")
        raw = append_sequence_step(raw, ROOM, PANEL, "Pull", "Warten", None, None, None, 2)
        raw = append_sequence_step(raw, ROOM, PANEL, "Pull", KIND, None, None,
                                   "verb:Open", None, subtitle="Ja")
        raw = set_sequence_skippable(raw, f"{ROOM}|{PANEL}|Pull", True)
        _, reopened = parse_studio_project(canonical_studio_project(self.story, raw))
        self.assertEqual(sequence_step_fields(reopened, f"{ROOM}|{PANEL}|Pull", 0)[5], 14)
        doc = parse_document(reopened)
        room = next(item for item in doc.rooms if item.name == ROOM)
        emitted = inject_interaction_sequences(scummc_room_source(room), room.name,
                                               doc.interaction_sequences, doc.actors, doc.costumes,
                                               room, doc.sound_assets, inventory_rooms=doc.rooms)
        normal, skipped = emitted.split("case Pull:", 1)[1].split("case ", 1)[0].split("override", 1)
        self.assertRegex(normal, r'setVerbName\("Pruefen"\);\s+setVerbBackColor\(14\);\s+redrawVerb\(\);')
        self.assertRegex(skipped, r'setVerbName\("Ja"\);\s+setVerbBackColor\(14\);\s+redrawVerb\(\);')

    def test_invalid_action_background_is_not_coerced_or_truncated(self):
        for value in (True, -1, 256, 1.5, "pink"):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "Palettenplatz"):
                append_sequence_step(self.raw, ROOM, PANEL, "Pull", KIND, None, None,
                                     "verb:Open", None, x=value, subtitle="Pruefen")

    def test_key_only_can_be_removed_and_unknown_verb_is_refused(self):
        raw = append_sequence_step(self.raw, ROOM, PANEL, "Close", KIND, None, None,
                                   "verb:Open", None, direction="Keine Taste")
        self.assertEqual(sequence_step_fields(raw, f"{ROOM}|{PANEL}|Close", 0)[7], "Keine Taste")
        for unavailable_verb in ("Unknown", "WalkTo"):
            with self.subTest(unavailable_verb=unavailable_verb), self.assertRaises(ValueError):
                append_sequence_step(self.raw, ROOM, PANEL, "Pull", KIND, None, None,
                                     f"verb:{unavailable_verb}", None, direction="x", subtitle="Scan")
