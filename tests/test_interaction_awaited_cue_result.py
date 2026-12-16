"""Normal object actions wait on their own called routine and use the result."""
import json
import unittest

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.studio_sequences import cue_result_form, set_cue_result_target, set_room_cue_result
import test_room_cue_immediate_result as immediate


class InteractionAwaitedCueResultTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        immediate.RoomCueImmediateResultTest.setUpClass()
        fixture = immediate.RoomCueImmediateResultTest()
        raw, cue, rows = fixture.authored()
        cue["steps"].insert(0, {"type": "delay_seconds", "seconds": 2})
        for row in rows.values():
            row["steps"][-1].pop("result_target", None)
        cls.raw = canonical_json(parse_document(json.dumps(raw)))
        cls.identity, cls.number = f"{immediate.ROOM}|{immediate.HOTSPOT}|Open", len(rows["Open"]["steps"]) - 1
        cls.pull_identity, cls.pull_number = f"{immediate.ROOM}|{immediate.HOTSPOT}|Pull", len(rows["Pull"]["steps"]) - 1
        cls.cue = fixture.cue

    def test_normal_result_setting_is_awaited_and_reuses_the_verbs_own_frame(self):
        self.assertTrue(cue_result_form(self.raw, self.identity, self.number)[3])
        raw = set_cue_result_target(self.raw, self.identity, self.number, "ProbeRead")
        raw = set_cue_result_target(raw, self.pull_identity, self.pull_number, "ProbeInput")
        self.assertIn('"await_result":true', raw)
        doc = parse_document(raw)
        self.assertEqual(raw, canonical_json(doc))
        room = next(r for r in doc.rooms if r.name == immediate.ROOM)
        source = inject_interaction_sequences(scummc_room_source(room), room.name, doc.interaction_sequences,
                                               doc.actors, doc.costumes, room, doc.sound_assets,
                                               inventory_rooms=doc.rooms, room_cues=doc.room_cues)
        self.assertEqual(source.count("int ASAwaitLocal0;"), 1)
        self.assertRegex(source, r"case Open:\s+ASAwaitLocal0 = 7;\s+delaySeconds\(2\);\s+ASGameVar_ProbeRead = ASAwaitLocal0;")
        self.assertRegex(source, r"case Pull:\s+ASAwaitLocal0 = 31;\s+delaySeconds\(2\);\s+ASGameVar_ProbeRead = ASAwaitLocal0;\s+ASGameVar_ProbeInput = ASGameVar_ProbeRead;")
        self.assertNotIn("= VAR_RETURN;", source)
        cleared = set_cue_result_target(raw, self.identity, self.number, None)
        self.assertEqual(cleared, set_cue_result_target(self.raw, self.pull_identity, self.pull_number, "ProbeInput"))

    def test_model_does_not_silently_adopt_awaited_path_when_interaction_skips(self):
        raw = set_cue_result_target(self.raw, self.identity, self.number, "ProbeRead")
        document = json.loads(raw)
        row = next(item for item in document["interaction_sequences"]
                   if item["room"] == immediate.ROOM and item["hotspot_id"] == immediate.HOTSPOT
                   and item["verb"] == "Open")
        row["skippable"] = True
        with self.assertRaisesRegex(ValueError, "ohne Escape"):
            parse_document(json.dumps(document))

    def test_immediate_mode_remains_unserialized_for_instant_routine(self):
        fixture = immediate.RoomCueImmediateResultTest()
        raw = set_room_cue_result(fixture.original, immediate.ROOM, fixture.cue, "ProbeRead")
        self.assertFalse(cue_result_form(raw, self.identity, self.number)[3])
        raw = set_cue_result_target(raw, self.identity, self.number, "ProbeRead")
        self.assertNotIn('"await_result"', raw)
