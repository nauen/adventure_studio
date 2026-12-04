from pathlib import Path
import tempfile
import unittest

from examples.build_station import EXAMPLE, author_project
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import author_room_walkbox, author_room_box_connections
from adventure_studio.studio_walkbox_lifecycle import remove_room_walkbox
from adventure_studio.studio_walkbox_predicate_choices import walkbox_condition_choices, walkbox_condition_target
from station_assigned_walkbox_fixture_contract import prepare


class WalkboxSelectionFreshness(unittest.TestCase):
    def test_old_ordinal_cannot_bind_to_a_different_polygon(self):
        with tempfile.TemporaryDirectory() as work:
            _, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        raw = prepare(raw)
        raw = author_room_walkbox(raw, "Service", 2, "160,75;250,75;250,144;160,144")
        raw = author_room_walkbox(raw, "Service", 3, "250,75;311,75;311,144;250,144")
        raw = author_room_box_connections(raw, "Service", "1-2;2-3")
        old = parse_document(raw)
        target = "native:actor-on-walkbox:SpeakerRobot"
        _, selected = walkbox_condition_choices(old, "Service")[1]
        self.assertEqual(walkbox_condition_target(old, target, selected, "Service"), target+":2")
        changed = parse_document(remove_room_walkbox(raw, "Service", 1))
        # Two boxes still exist. The old ordinal 2 would now target the old third box.
        _, valid = walkbox_condition_choices(changed, "Service")[1]
        self.assertIsNotNone(valid)
        self.assertNotEqual(selected, valid)
        with self.assertRaisesRegex(ValueError, "nicht mehr aktuell"):
            walkbox_condition_target(changed, target, selected, "Service")
        self.assertEqual(walkbox_condition_target(changed,target,valid,"Service"),target+":2")
        with self.assertRaises(ValueError):
            walkbox_condition_target(changed,target,valid,"Airlock")
