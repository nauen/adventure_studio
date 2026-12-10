"""One real authored routine can receive a different named value at each call."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import ROOM_CUE_START, append_sequence_step, edit_room_cue_action, save_room_cue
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
        cls.raw = raw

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
        self.assertIn("ASRoomCue0(7);", src)
        self.assertIn("ASRoomCue0(ASGameVar_OtherValue);", src)
        self.assertIn("ASRoomCue0(ASGameVar_ProbeInput);", src)
        self.assertIn("ASGameVar_ProbeResult = ASCueInput0;", src)
        self.assertNotIn("ASGameVar_ProbeInput = 7;", src)

    def test_duplicate_and_unknown_inputs_do_not_silently_disappear(self):
        for bindings in ([["ProbeInput", 1], ["ProbeInput", 2]], [["Missing", 7]]):
            with self.subTest(bindings=bindings), self.assertRaisesRegex(ValueError, "Startwert|Eingabe"):
                self.authored(bindings)
