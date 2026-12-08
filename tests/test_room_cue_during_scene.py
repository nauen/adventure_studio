"""Background cues can opt into native continuation without changing ordinary starts."""
import json
import unittest

from adventure_studio.scumm_assets import destination_fixture, scrolling_fixture, scummc_room_source
from adventure_studio.scumm_bootstrap import inject_game_start_cues, inject_interaction_sequences
from adventure_studio.scumm_project import GameDocument, canonical_json, parse_document
from adventure_studio.studio_sequences import ROOM_CUE_START, append_sequence_step, edit_room_cue_action, save_room_cue


class CueDuringSceneTest(unittest.TestCase):
    def setUp(self):
        self.room = scrolling_fixture()
        self.before = canonical_json(GameDocument("HarborAdventure", (self.room, destination_fixture())))

    def test_flag_is_independent_preserved_and_strictly_boolean(self):
        raw, cue = save_room_cue(self.before, "Harbor", None, "Ablauf", continue_during_scene=True)
        raw, _ = save_room_cue(raw, "Harbor", cue, "Anderer Name")
        self.assertTrue(parse_document(raw).room_cues[0].continue_during_scene)
        self.assertEqual(raw, canonical_json(parse_document(raw)))
        damaged = json.loads(raw)
        damaged["room_cues"][0]["continue_during_scene"] = 1
        with self.assertRaisesRegex(ValueError, "Szenenpause"):
            parse_document(json.dumps(damaged))
        raw, _ = save_room_cue(raw, "Harbor", cue, "Anderer Name", continue_during_scene=False)
        self.assertNotIn("continue_during_scene", json.loads(raw)["room_cues"][0])

    def test_same_no_double_start_guard_and_captured_inputs_at_each_entry(self):
        for mode in ("manual", "entry", "game", "exit"):
            with self.subTest(mode=mode):
                raw, cue = save_room_cue(self.before, "Harbor", None, "Ablauf",
                                         scope="game" if mode in ("game", "exit") else "room",
                                         continue_during_scene=True,
                                         **({} if mode=="manual" else {"start_on_"+mode: True}))
                raw = edit_room_cue_action(raw, "Harbor", cue, "steps", "append",
                                           kind="Spielwert vom Ablaufstart übernehmen",
                                           target_id="var:Result", source="var:Code")
                if mode=="manual":
                    raw = append_sequence_step(raw, "Harbor", "Key", "Close", ROOM_CUE_START,
                                               None, None, cue, None)
                doc = parse_document(raw)
                symbol = "Harbor::ASGlobalCue_"+cue if mode in ("game", "exit") else "ASRoomCue0"
                if mode=="game":
                    source = inject_game_start_cues("startRoom(Harbor);", "Harbor",
                                                   ((symbol, ("ASGameVar_Code",), True),))
                else:
                    source = inject_interaction_sequences(scummc_room_source(self.room), "Harbor",
                                                           doc.interaction_sequences, (), (),
                                                           room_asset=self.room, room_cues=doc.room_cues)
                    if mode!="manual":
                        source = source.split(f"local script {mode}()")[1]
                self.assertIn(f"if (!isScriptRunning({symbol})) startScript(1,{symbol},[ASGameVar_Code]);", source)


if __name__ == "__main__":
    unittest.main()
