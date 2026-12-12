"""Contract: a running interaction can branch once on the current puzzle state."""
import json
import re
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step
from examples.build_station import EXAMPLE, author_project


class InteractionLiveBranchTest(TestCase):
    def test_reads_after_wait_and_continues_after_either_branch(self):
        with TemporaryDirectory() as work:
            _, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        room, object_id, verb = "Service", "StatusPanel", "Pull"
        for kind, field, amount in (
            ("Spielvariable setzen", "var:ConsoleReady", 0),
            ("Warten", None, 2),
            ("Spielvariable setzen", "var:ConsoleResult", 0),
            ("Spielvariable setzen", "var:ConsoleFinished", 1),
        ):
            raw = append_sequence_step(raw, room, object_id, verb, kind, None, None, field, amount)
        candidate = json.loads(raw)
        [interaction] = [entry for entry in candidate["interaction_sequences"]
                         if (entry["room"], entry["hotspot_id"], entry["verb"]) == (room, object_id, verb)]
        interaction["steps"][-2:-1] = [{
            "type": "branch_cue", "name": "ConsoleReady", "operator": "==", "value": 1,
            "when_true": [{"type": "set_game_variable", "name": "ConsoleResult", "value": 10}],
            "when_false": [{"type": "set_game_variable", "name": "ConsoleResult", "value": 20}],
        }]
        doc = parse_document(json.dumps(candidate))
        self.assertEqual(parse_document(canonical_json(doc)), doc)
        area = next(entry for entry in doc.rooms if entry.name == room)
        emitted = inject_interaction_sequences(
            scummc_room_source(area), room, doc.interaction_sequences, doc.actors,
            doc.costumes, area, doc.sound_assets, inventory_rooms=doc.rooms,
            room_cues=doc.room_cues)
        expected = (r"delaySeconds\(2\);\s+if\s*\(ASGameVar_ConsoleReady == 1\)\s*\{\s*"
                    r"ASGameVar_ConsoleResult = 10;\s*\}\s*else\s*\{\s*"
                    r"ASGameVar_ConsoleResult = 20;\s*\}\s*ASGameVar_ConsoleFinished = 1;")
        self.assertRegex(emitted, re.compile(expected))
