"""A named immediate result is read within the calling script's update."""
import importlib.util
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import canonical_json, game_variable_names, parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import (ROOM_CUE_START, append_sequence_step, edit_room_cue_action,
                                               replace_sequence_step, save_room_cue, set_cue_result_target,
                                               set_room_cue_result)
from examples.build_station import EXAMPLE, author_project

ROOM, HOTSPOT = "Service", "StatusPanel"


class RoomCueImmediateResultTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as work:
            _, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        raw, cue = save_room_cue(raw, ROOM, None, "Wartungsprüfung")
        raw = edit_room_cue_action(raw, ROOM, cue, "steps", "append", kind="Spielwert vom Ablaufstart übernehmen",
                                   source="var:ProbeInput", target_id="var:ProbeRead")
        for verb in ("Open", "Pull", "Close"):
            raw = append_sequence_step(raw, ROOM, HOTSPOT, verb, ROOM_CUE_START, None, None, cue, None)
        cls.original, cls.cue = raw, cue

    def authored(self):
        raw = json.loads(self.original)
        cue = next(cue for cue in raw["room_cues"] if cue["id"] == self.cue and cue["room"] == ROOM)
        cue["result_value"] = "ProbeRead"
        rows = {r["verb"]: r for r in raw["interaction_sequences"]
                if r["room"] == ROOM and r["hotspot_id"] == HOTSPOT}
        for verb, arg, destination in (("Open", 7, "OpenResult"), ("Pull", 31, "PullResult")):
            rows[verb]["steps"][-1].update(argument_bindings=[["ProbeInput", arg]], result_target=destination)
        return raw, cue, rows

    def test_roundtrip_matches_native_start_and_immediate_read(self):
        raw, _, _ = self.authored()
        doc = parse_document(json.dumps(raw))
        self.assertEqual(parse_document(canonical_json(doc)), doc)
        room = next(r for r in doc.rooms if r.name == ROOM)
        src = inject_interaction_sequences(scummc_room_source(room), ROOM, doc.interaction_sequences,
                                            doc.actors, doc.costumes, room, doc.sound_assets,
                                            inventory_rooms=doc.rooms, room_cues=doc.room_cues)
        self.assertIn("return ASGameVar_ProbeRead;", src)
        self.assertRegex(src, r"ASRoomCue0\(7\);\s+ASGameVar_OpenResult = VAR_RETURN;")
        self.assertRegex(src, r"ASRoomCue0\(31\);\s+ASGameVar_PullResult = VAR_RETURN;")
        self.assertIn("ASRoomCue0(ASGameVar_ProbeInput);", src)
        self.assertEqual(src.count("= VAR_RETURN;"), 2)
        self.assertTrue({"OpenResult", "PullResult"} <= set(game_variable_names(doc)))

    def test_waiting_routine_and_no_result_cannot_feed_an_immediate_reader(self):
        raw, cue, _ = self.authored()
        cue["steps"].append({"type": "delay_seconds", "seconds": 1})
        with self.assertRaisesRegex(ValueError, "nicht wartenden"):
            parse_document(json.dumps(raw))
        raw, cue, _ = self.authored()
        del cue["result_value"]
        with self.assertRaisesRegex(ValueError, "Ergebniswert"):
            parse_document(json.dumps(raw))

    def test_normal_edit_helpers_change_only_the_chosen_value_and_keep_it_on_edit(self):
        raw = set_room_cue_result(self.original, ROOM, self.cue, 0)
        identity = f"{ROOM}|{HOTSPOT}|Open"
        selected = next(row for row in parse_document(raw).interaction_sequences
                        if (row.room, row.hotspot_id, row.verb) == (ROOM, HOTSPOT, "Open"))
        number = len(selected.steps) - 1
        updated = set_cue_result_target(raw, identity, number, "ProbeRead")
        self.assertEqual(updated, replace_sequence_step(updated, identity, number, ROOM_CUE_START,
                                                        None, None, self.cue, None))
        self.assertEqual(set_cue_result_target(updated, identity, number, None), raw)
        self.assertEqual(set_room_cue_result(raw, ROOM, self.cue, None), self.original)

    @unittest.skipUnless(importlib.util.find_spec("gradio"), "Studio dependencies unavailable")
    def test_normal_editor_defines_and_reopens_a_result_destination(self):
        import gradio as gr
        from adventure_studio.studio_gradio import make_app

        app = make_app()
        ids = {c["props"].get("elem_id"): c["id"] for c in app.config["components"]}
        def handler(name):
            dep, = (d for d in app.config["dependencies"]
                    if getattr(app.fns[d["id"]].fn, "__name__", "") == name)
            return dep, app.fns[dep["id"]].fn

        room_dep, read_room = handler("select_cue")
        save_room_dep, save_room = handler("save_room_result_value")
        loaded = read_room(self.original, ROOM, self.cue, "steps", None, None, "main")
        room_fields = dict(zip(room_dep["outputs"], loaded, strict=True))
        self.assertEqual(room_fields[ids["room-cue-result-source"]]["value"], "none")
        stored = save_room(self.original, ROOM, self.cue, "steps", None,
                           room_fields[save_room_dep["inputs"][5]], "main", "var:ProbeRead", None)[0]
        self.assertNotEqual(stored, self.original)
        loaded_again = read_room(stored, ROOM, self.cue, "steps", None, None, "main")
        again = dict(zip(room_dep["outputs"], loaded_again, strict=True))
        self.assertEqual(again[ids["room-cue-result-source"]]["value"], "var:ProbeRead")

        identity = f"{ROOM}|{HOTSPOT}|Open"
        selected = next(row for row in parse_document(stored).interaction_sequences
                        if (row.room, row.hotspot_id, row.verb) == (ROOM, HOTSPOT, "Open"))
        number = len(selected.steps) - 1
        call_dep, read_call = handler("native_step_update")
        save_call_dep, save_call = handler("save_cue_result_destination")
        fields = dict(zip(call_dep["outputs"], read_call(stored, identity, number), strict=True))
        choice = fields[ids["native-cue-result-target"]]
        self.assertEqual(choice["label"], "Ergebnis von Wartungsprüfung speichern in")
        self.assertEqual(choice["value"], "")
        staged = fields[save_call_dep["inputs"][3]]
        updated = save_call(stored, identity, number, staged, "ProbeInput")
        values = {component._id: value for component, value in updated.items()}
        reopened = canonical_json(parse_document(values[save_call_dep["inputs"][0]]))
        next_fields = dict(zip(call_dep["outputs"], read_call(reopened, identity, number), strict=True))
        self.assertEqual(next_fields[ids["native-cue-result-target"]]["value"], "ProbeInput")
        with self.assertRaisesRegex(gr.Error, "abwarten"):
            save_call(reopened, identity, number, staged, "ProbeRead")

    def test_absence_preserves_existing_canonical_bytes(self):
        self.assertEqual(canonical_json(parse_document(self.original)), self.original)
        self.assertNotIn('"result_target"', self.original)
        self.assertNotIn('"result_value"', self.original)
