"""One real authored routine can receive a different named value at each call."""
import importlib.util
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import canonical_json, game_variable_names, parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (ROOM_CUE_START, append_sequence_step, edit_room_cue_action,
                                               replace_sequence_step, save_room_cue, set_cue_start_input)
from examples.build_station import EXAMPLE, author_project


class CueCallArgumentsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as work:
            cls.story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        raw, cue = save_room_cue(raw, "Service", None, "Wartungsabfrage")
        raw = edit_room_cue_action(raw, "Service", cue, "steps", "append", kind="Spielwert vom Ablaufstart übernehmen",
                                   source="var:ProbeInput", target_id="var:ProbeResult")
        for verb in ("Open", "Pull", "Close"):
            raw = append_sequence_step(raw, "Service", "StatusPanel", verb, ROOM_CUE_START,
                                       None, None, cue, None)
        cls.raw, cls.cue = raw, cue

    def authored(self, bindings):
        raw = json.loads(self.raw)
        for row in raw["interaction_sequences"]:
            if (row["room"], row["hotspot_id"], row["verb"]) == ("Service", "StatusPanel", "Open"):
                row["steps"][-1]["argument_bindings"] = bindings
            if (row["room"], row["hotspot_id"], row["verb"]) == ("Service", "StatusPanel", "Pull"):
                row["steps"][-1]["argument_bindings"] = [["ProbeInput", "var:OtherValue"]]
        return parse_document(json.dumps(raw))

    def test_constant_override_value_override_and_old_default_share_one_native_cue(self):
        doc = self.authored([["ProbeInput", 7]])
        _, reopened = parse_studio_project(canonical_studio_project(self.story, canonical_json(doc)))
        doc = parse_document(reopened)
        room = next(item for item in doc.rooms if item.name == "Service")
        src = inject_interaction_sequences(scummc_room_source(room), room.name, doc.interaction_sequences,
                                            doc.actors, doc.costumes, room, doc.sound_assets,
                                            inventory_rooms=doc.rooms, room_cues=doc.room_cues)
        self.assertIn("OtherValue", game_variable_names(doc))
        self.assertIn("ASRoomCue0(7);", src)
        self.assertIn("ASRoomCue0(ASGameVar_OtherValue);", src)
        self.assertIn("ASRoomCue0(ASGameVar_ProbeInput);", src)
        self.assertIn("ASGameVar_ProbeResult = ASCueInput0;", src)
        self.assertNotIn("ASGameVar_ProbeInput = 7;", src)

    def test_duplicate_and_unknown_inputs_do_not_silently_disappear(self):
        for bindings in ([["ProbeInput", 1], ["ProbeInput", 2]], [["Missing", 7]]):
            with self.subTest(bindings=bindings), self.assertRaisesRegex(ValueError, "Startwert|Eingabe"):
                self.authored(bindings)

    def test_returning_to_default_restores_the_original_bytes(self):
        identity = "Service|StatusPanel|Open"
        doc = parse_document(self.raw)
        number = next(len(seq.steps) - 1 for seq in doc.interaction_sequences
                      if seq.verb == "Open" and seq.room == "Service" and seq.hotspot_id == "StatusPanel")
        updated = set_cue_start_input(self.raw, identity, number, "ProbeInput", "number", -32768)
        edited = replace_sequence_step(updated, identity, number, ROOM_CUE_START,
                                       None, None, self.cue, None)
        self.assertEqual(updated, edited)
        self.assertEqual(set_cue_start_input(edited, identity, number, "ProbeInput", "default", None), self.raw)
        with self.assertRaisesRegex(ValueError, "Startwert"):
            set_cue_start_input(edited, identity, number, "ProbeInput", "number", 32768)

    @unittest.skipUnless(importlib.util.find_spec("gradio"), "Studio dependencies unavailable")
    def test_regular_form_loads_saves_and_reopens_only_declared_inputs(self):
        import gradio as gr
        from adventure_studio.studio_gradio import make_app
        app = make_app()
        components = {item["props"].get("elem_id"): item["id"] for item in app.config["components"]}
        def handler(name):
            dep, = (dep for dep in app.config["dependencies"]
                    if getattr(app.fns[dep["id"]].fn, "__name__", "") == name)
            return dep, app.fns[dep["id"]].fn

        room, name, verb = "Service", "StatusPanel", "Open"
        identity = f"{room}|{name}|{verb}"
        number = next(len(seq.steps) - 1 for seq in parse_document(self.raw).interaction_sequences
                      if (seq.room, seq.hotspot_id, seq.verb) == (room, name, verb))
        read_dep, read = handler("native_step_update")
        save_dep, save = handler("save_cue_start_value")
        loaded_id = save_dep["inputs"][3]
        state_id = save_dep["inputs"][0]
        form = dict(zip(read_dep["outputs"], read(self.raw, identity, number), strict=True))
        self.assertTrue(form[components["native-cue-start-values"]]["visible"])
        self.assertEqual(form[components["native-cue-start-input"]]["choices"], ("ProbeInput",))
        self.assertEqual(form[components["native-cue-start-source"]]["value"], "default")
        updated = save(self.raw, identity, number, form[loaded_id], "ProbeInput", "number", 7)
        values = {component._id: value for component, value in updated.items()}
        _, reopened = parse_studio_project(canonical_studio_project(self.story, values[state_id]))
        form2 = dict(zip(read_dep["outputs"], read(reopened, identity, number), strict=True))
        self.assertEqual(form2[components["native-cue-start-source"]]["value"], "number")
        self.assertEqual(form2[components["native-cue-start-number"]]["value"], 7)
        blank = dict(zip(read_dep["outputs"], read(reopened, None, None), strict=True))
        self.assertFalse(blank[components["native-cue-start-values"]]["visible"])
        with self.assertRaisesRegex(gr.Error, "abwarten"):
            save(reopened, identity, number, form[loaded_id], "ProbeInput", "number", 8)
