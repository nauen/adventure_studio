"""Contract for remembering and restoring selected classic menu actions."""
import json
from unittest import TestCase

from adventure_studio.scumm_assets import destination_fixture, scummc_room_source, scrolling_fixture
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import GameDocument, canonical_json, parse_document
from adventure_studio.studio_sequences import append_sequence_step


class NativeVerbSnapshot(TestCase):
    def test_selected_nonadjacent_actions_do_not_capture_neighbours(self):
        raw = canonical_json(GameDocument("MenuSnapshot", (scrolling_fixture(), destination_fixture())))
        doc = json.loads(append_sequence_step(raw, "Harbor", "Door", "Push",
                                              "Warten", None, None, None, 1))
        doc["interaction_sequences"][0]["steps"] = [
            {"type": "verb_snapshot", "operation": op, "verbs": ["Open", "Pull"], "bank": 255}
            for op in ("save", "restore", "delete")
        ]
        model = parse_document(json.dumps(doc))
        self.assertEqual(model, parse_document(canonical_json(model)))
        room = model.rooms[0]
        source = inject_interaction_sequences(scummc_room_source(room), room.name,
                                             model.interaction_sequences, model.actors, model.costumes,
                                             room, inventory_rooms=model.rooms)
        for opcode in ("saveVerbs", "restoreVerbs", "deleteVerbs"):
            for name in ("Open", "Pull"):
                self.assertEqual(source.count(f"{opcode}({name},{name},255);"), 1)
            self.assertNotIn(f"{opcode}(Open,Pull,255);", source)
