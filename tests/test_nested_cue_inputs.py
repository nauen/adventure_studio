from unittest import TestCase

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_cue_condition import BRANCH_CUE_KIND
from adventure_studio.scumm_project import game_variable_names, parse_document
from adventure_studio.studio_nested_cue_inputs import nested_cue_input_selection, save_nested_cue_input
from adventure_studio.studio_sequences import ROOM_CUE_START, edit_room_cue_action
from test_room_cue_composition import RoomCueCompositionTest


class NestedCueInputsTest(TestCase):
    @classmethod
    def setUpClass(cls):
        RoomCueCompositionTest.setUpClass()
        donor = RoomCueCompositionTest
        cls.owner, cls.worker = donor.coordinator, donor.worker
        raw = edit_room_cue_action(donor.base, "Service", cls.worker, "steps", "append",
                                   kind="Spielwert vom Ablaufstart übernehmen", source="var:Messwert", target_id="var:Anzeige")
        raw = edit_room_cue_action(raw, "Service", cls.owner, "steps", "append",
                                   kind="Temporären Ablaufwert setzen", target_id="Prüfwert", amount=37)
        raw = edit_room_cue_action(raw, "Service", cls.owner, "steps", "append",
                                   kind=BRANCH_CUE_KIND, target_id="local:Prüfwert", amount=37)
        cls.path = ((1, "when_true"),)
        cls.raw = edit_room_cue_action(raw, "Service", cls.owner, "steps", "append",
                                       branch_path=cls.path, kind=ROOM_CUE_START, target_id=cls.worker)

    def test_temporary_operand_is_compiled_from_caller_frame_not_global(self):
        target = "Service", self.owner, self.path, 0
        current = nested_cue_input_selection(self.raw, *target)
        self.assertIn(("Temporärer Wert: Prüfwert", "local:Prüfwert"), current[4])
        saved = save_nested_cue_input(self.raw, *target, current[-1], "Messwert", "local:Prüfwert", None)
        doc = parse_document(saved)
        self.assertNotIn("Prüfwert", game_variable_names(doc))
        room = next(item for item in doc.rooms if item.name == "Service")
        src = inject_interaction_sequences(scummc_room_source(room), room.name, doc.interaction_sequences,
                                            doc.actors, doc.costumes, room, doc.sound_assets,
                                            inventory_rooms=doc.rooms, room_cues=doc.room_cues)
        self.assertIn("ASRoomCue1(ASCueLocal0);", src)
        self.assertIn("ASGameVar_Anzeige = ASCueInput0;", src)
        latest = nested_cue_input_selection(saved, *target)
        self.assertEqual(latest[2].argument_bindings, (("Messwert", "local:Prüfwert"),))
        self.assertEqual(save_nested_cue_input(saved, *target, latest[-1], "Messwert", "default", None), self.raw)

    def test_stale_step_and_out_of_scope_local_are_rejected(self):
        target = "Service", self.owner, self.path, 0
        checked = nested_cue_input_selection(self.raw, *target)[-1]
        with self.assertRaisesRegex(ValueError, "erneut wählen"):
            save_nested_cue_input(self.raw + "\n", *target, checked, "Messwert", "number", 19)
        with self.assertRaisesRegex(ValueError, "vorhandenen Wert"):
            save_nested_cue_input(self.raw, *target, checked, "Messwert", "local:AndererAblauf", None)
        with self.assertRaisesRegex(ValueError, "Wertebereich"):
            save_nested_cue_input(self.raw, *target, checked, "Messwert", "number", 32768)
