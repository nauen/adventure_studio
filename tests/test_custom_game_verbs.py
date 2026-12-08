"""Adding a new player action does not repurpose a classic verb."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, compose_story_project, sequence_choices
from examples.build_station import EXAMPLE, author_project

A, B = "ASCustomVerb0", "ASCustomVerb1"


class CustomGameVerbsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as work:
            cls.story, cls.original = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))

    def test_two_added_verbs_survive_normal_save_compose_and_native_dispatch(self):
        data = json.loads(self.original)
        data["custom_verbs"] = [
            {"id": A, "label": "Scannen", "x": 10, "y": 192, "key": ord("z")},
            {"id": B, "label": "Pruefen", "x": 55, "y": 192},
        ]
        authored = json.dumps(data)
        for verb, text in (("Close", "OLD CLOSE"), (A, "SCANNED"), (B, "CHECKED")):
            authored = append_sequence_step(authored, "Service", "StatusPanel", verb,
                                            "Raummeldung anzeigen", None, None, None, None,
                                            120, 28, subtitle=text)
        story, reopened = parse_studio_project(canonical_studio_project(self.story, authored))
        document = parse_document(compose_story_project(story, reopened))
        self.assertEqual([(v.id, v.label, v.key) for v in document.custom_verbs],
                         [(A, "Scannen", ord("z")), (B, "Pruefen", None)])
        labels = {key: label for label, key in sequence_choices(reopened)}
        self.assertIn("Service / StatusPanel / Scannen", labels[f"Service|StatusPanel|{A}"])
        self.assertIn("Service / StatusPanel / Close", labels["Service|StatusPanel|Close"])
        room = next(x for x in document.rooms if x.name == "Service")
        source = inject_interaction_sequences(scummc_room_source(room), room.name,
                                              document.interaction_sequences, document.actors,
                                              document.costumes, room, document.sound_assets,
                                              inventory_rooms=document.rooms)
        for verb, text in (("Close", "OLD CLOSE"), (A, "SCANNED"), (B, "CHECKED")):
            body = source.split(f"case {verb}:")[1].split("case ")[0]
            self.assertIn(text, body)
