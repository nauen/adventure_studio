"""A named immediate result is read within the calling script's update."""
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

    def test_absence_preserves_existing_canonical_bytes(self):
        self.assertEqual(canonical_json(parse_document(self.original)), self.original)
        self.assertNotIn('"result_target"', self.original)
        self.assertNotIn('"result_value"', self.original)
