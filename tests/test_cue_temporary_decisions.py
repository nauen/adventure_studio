"""A background instance may decide using values in its own local frame."""
from unittest import TestCase

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_cue_condition import BRANCH_CUE_KIND, CONTINUE_CUE_KIND
from adventure_studio.scumm_project import canonical_json, game_variable_names, parse_document
from adventure_studio.studio_sequences import edit_room_cue_action, save_room_cue
from station_live_cue_condition_fixture import ROOM, seed


class CueTemporaryDecisions(TestCase):
    @classmethod
    def setUpClass(cls):
        _, raw = seed()
        raw, cls.cue_id = save_room_cue(raw, ROOM, None, "Wartungsprüfung", allow_parallel_starts=True)
        for name, value in (("ProbeZwischen", 8), ("ProbeZiel", 20)):
            raw = edit_room_cue_action(raw, ROOM, cls.cue_id, "steps", "append",
                                       kind="Temporären Ablaufwert setzen", target_id=name, amount=value)
        cls.raw = raw

    def test_existing_if_else_compares_two_local_values_in_the_same_frame(self):
        raw = edit_room_cue_action(self.raw, ROOM, self.cue_id, "steps", "append",
                                   kind=BRANCH_CUE_KIND, comparison="<",
                                   target_id="local:ProbeZwischen", source="local:ProbeZiel")
        raw = edit_room_cue_action(raw, ROOM, self.cue_id, "steps", "append",
                                   branch_path=((2, "when_true"),), kind="Warten", amount=1)
        doc = parse_document(raw)
        self.assertEqual(raw, canonical_json(doc))
        self.assertTrue({"ProbeZwischen", "ProbeZiel"}.isdisjoint(game_variable_names(doc)))
        room = next(room for room in doc.rooms if room.name == ROOM)
        text = inject_interaction_sequences(scummc_room_source(room), ROOM, doc.interaction_sequences,
                                            doc.actors, doc.costumes, room, doc.sound_assets,
                                            room_cues=doc.room_cues)
        self.assertIn("if (ASCueLocal0 < ASCueLocal1)", text)
        self.assertNotIn("ASGameVar_ProbeZwischen", text)
        self.assertNotIn("ASGameVar_ProbeZiel", text)

    def test_guard_compares_a_local_with_a_literal_and_does_not_create_new_storage(self):
        raw = edit_room_cue_action(self.raw, ROOM, self.cue_id, "steps", "append",
                                   kind=CONTINUE_CUE_KIND, comparison=">=",
                                   target_id="local:ProbeZwischen", amount=8)
        doc = parse_document(raw)
        room = next(room for room in doc.rooms if room.name == ROOM)
        text = inject_interaction_sequences(scummc_room_source(room), ROOM, doc.interaction_sequences,
                                            doc.actors, doc.costumes, room, doc.sound_assets,
                                            room_cues=doc.room_cues)
        self.assertIn("unless (ASCueLocal0 >= 8) return;", text)
        with self.assertRaisesRegex(ValueError, "temporären Wert dieses Ablaufs"):
            edit_room_cue_action(self.raw, ROOM, self.cue_id, "steps", "append",
                                 kind=CONTINUE_CUE_KIND, target_id="local:NichtVorhanden", amount=8)

    def test_local_case_roundtrips_and_scope_choices_distinguish_same_global_name(self):
        from adventure_studio.scumm_cue_cases import CASES_CUE_KIND
        from adventure_studio.studio_room_cue_controls import cue_decision_choices
        from adventure_studio.studio_sequences import _step_fields

        raw = edit_room_cue_action(self.raw, ROOM, self.cue_id, "steps", "append",
                                   kind="Spielvariable setzen", target_id="var:ProbeZwischen", amount=99)
        raw = edit_room_cue_action(raw, ROOM, self.cue_id, "steps", "append",
                                   kind=CASES_CUE_KIND, target_id="local:ProbeZwischen", subtitle="8, 42")
        raw = edit_room_cue_action(raw, ROOM, self.cue_id, "steps", "append",
                                   branch_path=((3, "case=8"),), kind="Warten", amount=2)
        doc = parse_document(raw)
        self.assertEqual(raw, canonical_json(doc))
        cue = next(cue for cue in doc.room_cues if cue.id == self.cue_id)
        self.assertEqual(_step_fields(cue.steps[3])[3], "local:ProbeZwischen")
        choices = dict(cue_decision_choices(doc, ROOM, cue.id))
        self.assertEqual(choices["ProbeZwischen"], "var:ProbeZwischen")
        self.assertEqual(choices["Temporär: ProbeZwischen"], "local:ProbeZwischen")
        self.assertNotIn("Temporär: ProbeZwischen", dict(cue_decision_choices(doc, ROOM, "AnotherCue")))
        room = next(room for room in doc.rooms if room.name == ROOM)
        text = inject_interaction_sequences(scummc_room_source(room), ROOM, doc.interaction_sequences,
                                            doc.actors, doc.costumes, room, doc.sound_assets,
                                            room_cues=doc.room_cues)
        self.assertIn("switch (ASCueLocal0)", text)
        self.assertIn("ASGameVar_ProbeZwischen = 99;", text)
        self.assertNotIn("switch (ASGameVar_ProbeZwischen)", text)
