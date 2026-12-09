"""Existing doors should reach a chosen entry object through ordinary Walk To."""
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest import TestCase

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import author_exit_position
from examples.build_lighthouse import EXAMPLE, author_project


class NormalDoorObjectArrival(TestCase):
    def test_locked_door_keeps_its_gate_and_uses_the_chosen_workshop_entry(self):
        with TemporaryDirectory() as work:
            _, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        doc = parse_document(raw)
        harbor = next(r for r in doc.rooms if r.name == "Harbor")
        original = next(o for o in harbor.hotspots if o.id == "Door")
        self.assertEqual(original.exit_destination, "Workshop")
        self.assertEqual(original.arrival_position, (60, 100))
        self.assertIn("ASArrivalX = 61;", scummc_room_source(harbor))
        edited = author_exit_position(raw, "Harbor", "Door", original.x, original.y,
                                      arrival_object="Back2")
        self.assertEqual(canonical_json(parse_document(edited)), edited)
        updated = next(r for r in parse_document(edited).rooms if r.name == "Harbor")
        script = scummc_room_source(updated).split("object Door {", 1)[1]
        walk = script.split("case WalkTo:", 1)[1].split("case ", 1)[0]
        self.assertIn("if(getObjectState(objA) == 2)", walk)
        transition = "startRoomWithEgo(Workshop::Back2, Workshop, -1, -1);"
        self.assertEqual(walk.count(transition), 1)
        self.assertLess(walk.index("if(getObjectState(objA) == 2)"), walk.index(transition))
        self.assertLess(walk.index(transition), walk.index("} else {"))
        self.assertIn("The door is locked.", walk)
        self.assertNotIn("ASArrivalX", walk)
