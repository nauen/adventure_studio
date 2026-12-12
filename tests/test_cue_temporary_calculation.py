"""Existing arithmetic can read and write a routine's own temporary values."""
from unittest import TestCase

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import canonical_json, game_variable_names, parse_document
from adventure_studio.scumm_value_calculation import CALCULATE_GAME_VALUE_KIND
from adventure_studio.studio_sequences import _step_fields, append_sequence_step, edit_room_cue_action
import test_cue_temporary_decisions as fixture

ROOM = fixture.ROOM


class CueTemporaryCalculationTest(TestCase):
    @classmethod
    def setUpClass(cls):
        fixture.CueTemporaryDecisions.setUpClass()
        cls.raw = fixture.CueTemporaryDecisions.raw
        cls.cue = fixture.CueTemporaryDecisions.cue_id

    def change(self, raw, target, left, operator, right, section="steps"):
        return edit_room_cue_action(raw, ROOM, self.cue, section, "append",
                                   kind=CALCULATE_GAME_VALUE_KIND, target_id=target,
                                   source=left, comparison=operator, calculation_right=right)

    def test_roundtrip_compiles_arithmetic_in_real_native_local_slots(self):
        raw = self.change(self.raw, "local:ProbeZwischen", "local:ProbeZwischen", "*", "local:ProbeZiel")
        raw = self.change(raw, "var:Published", "local:ProbeZwischen", "/", "local:ProbeZiel")
        document = parse_document(raw)
        self.assertEqual(raw, canonical_json(document))
        self.assertTrue({"ProbeZwischen", "ProbeZiel"}.isdisjoint(game_variable_names(document)))
        cue = next(c for c in document.room_cues if c.id == self.cue)
        self.assertEqual(_step_fields(cue.steps[-2])[:4], (
            CALCULATE_GAME_VALUE_KIND, "local:ProbeZwischen", "local:ProbeZiel", "local:ProbeZwischen"))
        room = next(room for room in document.rooms if room.name == ROOM)
        text = inject_interaction_sequences(scummc_room_source(room), ROOM, document.interaction_sequences,
                                            document.actors, document.costumes, room, document.sound_assets,
                                            room_cues=document.room_cues)
        self.assertIn("ASCueLocal0 = ASCueLocal0 * ASCueLocal1;", text)
        self.assertIn("if (ASCueLocal1 != 0) { ASGameVar_Published = ASCueLocal0 / ASCueLocal1; }", text)
        self.assertNotIn("ASGameVar_ProbeZwischen", text)
        self.assertNotIn("ASGameVar_ProbeZiel", text)

    def test_missing_and_cancelled_frames_are_not_treated_as_globals(self):
        with self.assertRaisesRegex(ValueError, "temporären Wert dieses Ablaufs"):
            self.change(self.raw, "local:Missing", "local:ProbeZwischen", "+", 1)
        with self.assertRaisesRegex(ValueError, "nicht.*Stoppen"):
            self.change(self.raw, "var:Published", "local:ProbeZwischen", "+", 1, section="on_cancel")

    def test_interaction_does_not_gain_access_to_an_unrelated_local_slot(self):
        with self.assertRaisesRegex(ValueError, "Spielwert"):
            append_sequence_step(self.raw, ROOM, "StatusPanel", "Pull", CALCULATE_GAME_VALUE_KIND,
                                 "local:ProbeZwischen", "1", "var:Published", None, subtitle="+")
