"""RED contract for named figure entry, without hard-wired coordinates."""
import json
import unittest

from adventure_studio.scumm_assets import destination_fixture, scrolling_fixture
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_costume_probe import gesture_fixture
from adventure_studio.scumm_project import ActorAsset, GameDocument, canonical_json, parse_document
from adventure_studio.studio_sequences import append_sequence_step, sequence_step_fields, set_sequence_skippable


class PlaceActorAtObjectTest(unittest.TestCase):
    def test_move_from_another_room_to_current_object_without_fallback(self):
        rooms = (scrolling_fixture(), destination_fixture())
        costume = gesture_fixture()
        actors = (ActorAsset("Guide", costume.name, rooms[1].name, 12, 100),)
        raw = canonical_json(GameDocument("NamedEntry", rooms, (costume,), actors))
        action_kind = "An einem Raumobjekt platzieren"
        raw = append_sequence_step(raw, "Harbor", "Key", "Close", action_kind, "Guide", None,
                                   "Door", None)
        raw = set_sequence_skippable(raw, "Harbor|Key|Close", True)
        self.assertEqual(sequence_step_fields(raw, "Harbor|Key|Close", 0)[:4],
                         (action_kind, "Guide", None, "Door"))
        step, = json.loads(raw)["interaction_sequences"][0]["steps"]
        self.assertEqual(step, {"type": "place_actor_at_object", "actor_id": "Guide", "target_id": "Door"})
        sequence, = parse_document(raw).interaction_sequences
        source = ("room Harbor {\n    object Key {\n"
                  "        verb(int vrb, int objA, int objB) {\n"
                  "        }\n    }\n    object Door {\n"
                  "        verb(int vrb, int objA, int objB) {\n"
                  "        }\n    }\n    local script entry() {\n    }\n}\n")
        normal, skipped = inject_interaction_sequences(source, "Harbor", (sequence,), actors, (costume,)).split("} override {")
        for path in (normal, skipped):
            self.assertRegex(path, r"if \(VAR_ROOM == Harbor && getObjectOwner\(Door\) == 15\) \{\s+putActorAtObject\(Guide, Door, VAR_ROOM\);")
            self.assertNotIn("putActorAt(Guide", path)
        with self.assertRaises(ValueError):
            append_sequence_step(raw, "Harbor", "Key", "Close", action_kind, "Guide", None,
                                 "MissingDoor", None)
