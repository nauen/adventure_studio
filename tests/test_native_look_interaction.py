"""The regular Look at verb has an authored response and its original fallback."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, set_sequence_condition
from examples.build_station import EXAMPLE, author_project

ROOM, PANEL = "Service", "StatusPanel"


class NativeLookInteractionTest(unittest.TestCase):
    def test_unconditional_look_replaces_the_default_without_a_fake_guard(self):
        with TemporaryDirectory() as work:
            _story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        updated = append_sequence_step(raw, ROOM, PANEL, "LookAt", "Raummeldung anzeigen",
                                       None, None, None, None, 120, 45, subtitle="CODE 739")
        document = parse_document(updated)
        room = next(room for room in document.rooms if room.name == ROOM)
        emitted = inject_interaction_sequences(scummc_room_source(room), room.name,
                                               document.interaction_sequences,
                                               document.actors, document.costumes, room)
        witness = emitted.split(f"    object {PANEL} {{", 1)[1].split("    object ", 1)[0]
        self.assertEqual(witness.count("case LookAt:"), 1)
        self.assertNotIn("if(None)", witness)
        self.assertIn("CODE 739", witness)

    def test_look_at_guard_keeps_original_description_as_fallback(self):
        with TemporaryDirectory() as work:
            story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        updated = append_sequence_step(raw, ROOM, PANEL, "LookAt", "Raummeldung anzeigen",
                                       None, None, None, None, 120, 45, subtitle="CODE 739")
        updated = set_sequence_condition(updated, f"{ROOM}|{PANEL}|LookAt", "var:CodeVisible", 1)
        story, updated = parse_studio_project(canonical_studio_project(story, updated))
        document = parse_document(updated)
        room = next(room for room in document.rooms if room.name == ROOM)
        start = f"    object {PANEL} {{"
        base = scummc_room_source(room)
        emitted = inject_interaction_sequences(base, room.name, document.interaction_sequences,
                                               document.actors, document.costumes, room)
        original = base.split(start, 1)[1].split("case LookAt:", 1)[1].split("case ", 1)[0].split("return;", 1)[0].strip()
        witness = emitted.split(start, 1)[1].split("    object ", 1)[0]
        self.assertEqual(witness.count("case LookAt:"), 1)
        self.assertIn("if(ASGameVar_CodeVisible == 1)", witness)
        self.assertLess(witness.index('CODE 739'), witness.index(original))
        self.assertLess(witness.index('return;', witness.index('CODE 739')), witness.index(original))

    def test_two_disjoint_compound_responses_keep_the_original_description(self):
        with TemporaryDirectory() as work:
            story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        base_identity = f"{ROOM}|{PANEL}|LookAt"
        updated = raw
        for acknowledged, message in ((0, "ACKNOWLEDGE ALARM"), (1, "ALARM ACKNOWLEDGED")):
            updated = append_sequence_step(updated, ROOM, PANEL, "LookAt", "Raummeldung anzeigen",
                                           None, None, None, None, 120, 45, subtitle=message)
            updated = set_sequence_condition(updated, base_identity, "var:Alarm", 1,
                                             second_target="var:AlarmAcknowledged",
                                             second_value=acknowledged, join="and")
        _, reopened = parse_studio_project(canonical_studio_project(story, updated))
        doc = parse_document(reopened)
        room = next(room for room in doc.rooms if room.name == ROOM)
        emitted = inject_interaction_sequences(scummc_room_source(room), room.name,
                                               doc.interaction_sequences, doc.actors, doc.costumes, room)
        witness = emitted.split(f"    object {PANEL} {{", 1)[1].split("    object ", 1)[0]
        self.assertEqual(witness.count("case LookAt:"), 1)
        for acknowledged, message in ((0, "ACKNOWLEDGE ALARM"), (1, "ALARM ACKNOWLEDGED")):
            branch = f"if((ASGameVar_Alarm == 1) && (ASGameVar_AlarmAcknowledged == {acknowledged}))"
            self.assertIn(branch, witness)
            self.assertLess(witness.index(branch), witness.index(message))
        base = scummc_room_source(room)
        original = base.split(f"    object {PANEL} {{", 1)[1].split("case LookAt:", 1)[1].split("return;", 1)[0].strip()
        self.assertLess(witness.index("ALARM ACKNOWLEDGED"), witness.index(original))

        pending = append_sequence_step(updated, ROOM, PANEL, "LookAt", "Warten",
                                       None, None, None, 1)
        with self.assertRaisesRegex(ValueError, "overlapping conditions"):
            set_sequence_condition(pending, base_identity, "var:Alarm", 1,
                                   second_target="var:AlarmAcknowledged", second_value=0,
                                   second_operator=">=", join="and")

    def test_three_conditions_can_separate_otherwise_identical_look_variants(self):
        with TemporaryDirectory() as work:
            story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        base = f"{ROOM}|{PANEL}|LookAt"
        updated = raw
        for opened, message in ((0, "AIRLOCK STILL CLOSED"), (1, "AIRLOCK IS OPEN")):
            updated = append_sequence_step(updated, ROOM, PANEL, "LookAt", "Raummeldung anzeigen",
                                           None, None, None, None, 120, 45, subtitle=message)
            updated = set_sequence_condition(updated, base, "var:Alarm", 1,
                                             second_target="var:AlarmAcknowledged", second_value=1,
                                             additional_conditions=(("and", "var:AirlockOpened", "==", opened),))
        _, reopened = parse_studio_project(canonical_studio_project(story, updated))
        doc = parse_document(reopened)
        room = next(room for room in doc.rooms if room.name == ROOM)
        emitted = inject_interaction_sequences(scummc_room_source(room), room.name,
                                               doc.interaction_sequences, doc.actors, doc.costumes, room)
        witness = emitted.split(f"    object {PANEL} {{", 1)[1].split("    object ", 1)[0]
        self.assertIn("((ASGameVar_Alarm == 1) && (ASGameVar_AlarmAcknowledged == 1)) && (ASGameVar_AirlockOpened == 0)", witness)
        self.assertIn("((ASGameVar_Alarm == 1) && (ASGameVar_AlarmAcknowledged == 1)) && (ASGameVar_AirlockOpened == 1)", witness)
        pending = append_sequence_step(updated, ROOM, PANEL, "LookAt", "Warten", None, None, None, 1)
        with self.assertRaisesRegex(ValueError, "overlapping conditions"):
            set_sequence_condition(pending, base, "var:Alarm", 1,
                                   second_target="var:AlarmAcknowledged", second_value=1,
                                   additional_conditions=(("and", "var:AirlockOpened", ">=", 0),))

    def test_four_conditions_keep_visible_left_grouping_in_export(self):
        from adventure_studio.studio_sequences import sequence_choices

        with TemporaryDirectory() as work:
            story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        base = f"{ROOM}|{PANEL}|LookAt"
        updated = append_sequence_step(raw, ROOM, PANEL, "LookAt", "Raummeldung anzeigen",
                                       None, None, None, None, 120, 45, subtitle="CHECK")
        updated = set_sequence_condition(updated, base, "var:Alarm", 1,
                                         second_target="var:AlarmAcknowledged", second_value=1,
                                         additional_conditions=(("or", "var:AirlockOpened", "==", 1),
                                                                ("and", "var:MainPower", "==", 1)))
        _, reopened = parse_studio_project(canonical_studio_project(story, updated))
        doc = parse_document(reopened)
        room = next(room for room in doc.rooms if room.name == ROOM)
        emitted = inject_interaction_sequences(scummc_room_source(room), room.name,
                                               doc.interaction_sequences, doc.actors, doc.costumes, room)
        self.assertIn("(((ASGameVar_Alarm == 1) && (ASGameVar_AlarmAcknowledged == 1)) || "
                      "(ASGameVar_AirlockOpened == 1)) && (ASGameVar_MainPower == 1)", emitted)
        label, identity = next((name, value) for name, value in sequence_choices(reopened)
                               if value.startswith(base))
        self.assertIn("((Variable Alarm == 1 UND var:AlarmAcknowledged == 1) ODER var:AirlockOpened == 1) UND var:MainPower == 1", label)
        self.assertTrue(identity.endswith("|or|var:AirlockOpened|==|1|and|var:MainPower|==|1"))
