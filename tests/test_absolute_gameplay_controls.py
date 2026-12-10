from unittest import TestCase

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import gameplay_control_action, inject_gameplay_controls, inject_interaction_sequences
from adventure_studio.scumm_project import GameplayControlStep, parse_document
from adventure_studio.studio_sequences import append_sequence_step, sequence_scene_input_context, set_sequence_scene_input, set_sequence_skippable
from test_global_puzzle_routine import authored_diagnosis


class AbsoluteGameplayControls(TestCase):
    def test_native_scope_and_legacy_source(self):
        source = """bit verbsOn,cursorOn,cursorLoaded;
    // setup the cursor
        cursorOn();
        userPutOn();
        cursorOff();
        userPutOff();
        VAR_CUTSCENE_START_SCRIPT = cutsceneStart;
"""
        soft, _ = inject_gameplay_controls(source, "room ResRoom {}")
        hard, header = inject_gameplay_controls(source, "room ResRoom {}", absolute=True)
        self.assertNotIn("ASControlEpoch", soft)
        self.assertIn("int ASControlEpochPointer;", header)
        self.assertIn("ASRoadHoldPointer(0);", hard)
        self.assertIn("ASRoadHoldingInput = 1;\n        ASRoadHoldingPointer = 1;\n        VAR_CUTSCENE_START_SCRIPT", hard)
        pointer = hard.split("script ASSetPointer", 1)[1]
        self.assertIn("ASHoldingPointer = 0;", pointer)
        self.assertIn("ASRoadHoldingPointer = 0;", pointer)
        self.assertNotIn("ASHoldingInput = 0;", pointer)
        for channel, target in (("input", "Input"), ("cursor", "Pointer")):
            for state, value in (("on", 1), ("off", 0)):
                self.assertEqual(gameplay_control_action(GameplayControlStep(f"hard_{channel}_{state}")),
                                 f"ResRoom::ASSet{target}({value});")

    def test_scene_leases_are_local_and_escape_releases_only_a_current_lease(self):
        _, raw, _ = authored_diagnosis()
        key = "Service|StatusPanel|Open"
        raw = append_sequence_step(raw, "Service", "StatusPanel", "Open", "Warten", None, None, None, 2)
        raw = append_sequence_step(raw, "Service", "StatusPanel", "Open",
                                   "Spieleingabe verbindlich freigeben", None, None, None, None)
        raw = set_sequence_skippable(raw, key, True)
        raw = set_sequence_scene_input(raw, key, True, True, sequence_scene_input_context(raw, key))
        doc = parse_document(raw)
        room = next(item for item in doc.rooms if item.name == "Service")
        src = inject_interaction_sequences(scummc_room_source(room), room.name, doc.interaction_sequences,
                                           doc.actors, doc.costumes, room, doc.sound_assets,
                                           inventory_rooms=doc.rooms, room_cues=doc.room_cues,
                                           absolute_controls=True)
        self.assertIn("int ASSceneLeaseInput;", src)
        self.assertIn("int ASSceneLeasePointer;", src)
        self.assertIn("ASSceneLeaseInput = ASControlEpochInput;", src)
        self.assertEqual(src.count("if (ASSceneLeaseInput == ASControlEpochInput) softUserPutOn();"), 1)
        self.assertEqual(src.count("if (ASSceneLeasePointer == ASControlEpochPointer) softCursorOn();"), 1)
        skip = src.split("case Open:", 1)[1].split("} override {", 1)[1]
        self.assertLess(skip.index("ResRoom::ASSetInput(1);"), skip.index("if (ASSceneLeaseInput"))
