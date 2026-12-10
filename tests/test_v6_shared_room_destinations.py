"""Normal doors keep a shared destination without changing unrelated routes."""
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from adventure_studio.scumm_project import SharedRoomRoute, canonical_json, parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import assign_shared_room_route, compose_story_project, save_shared_room_route
from examples.build_lighthouse import EXAMPLE, author_project


class SharedRoomDestinationTest(TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as work:
            cls.story, cls.original = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))

    def test_two_normal_doors_share_one_route_and_fixed_return_stays_unchanged(self):
        raw, route = save_shared_room_route(self.original, None, "Werkstattweg", "Workshop")
        for room, hotspot in (("Harbor", "Door"), ("MachineRoom", "Back3")):
            raw = assign_shared_room_route(raw, room, hotspot, route)
        project = parse_document(raw)
        self.assertEqual(project.shared_room_routes, (SharedRoomRoute(route, "Werkstattweg", "Workshop"),))
        self.assertEqual(parse_document(canonical_json(project)), project)
        composed = parse_document(compose_story_project(self.story, raw))
        self.assertEqual(composed.shared_room_routes, project.shared_room_routes)
        self.assertEqual(next(h for room in composed.rooms if room.name == "Harbor"
                              for h in room.hotspots if h.id == "Door").shared_room_route, route)
        rooms = {r.name: {h.id: h for h in r.hotspots} for r in project.rooms}
        self.assertEqual(rooms["Harbor"]["Door"].shared_room_route, route)
        self.assertEqual(rooms["MachineRoom"]["Back3"].shared_room_route, route)
        self.assertIsNone(rooms["Workshop"]["Back2"].shared_room_route)
        self.assertEqual(rooms["Workshop"]["Back2"].exit_destination, "Harbor")

    def test_invalid_existing_room_and_non_door_are_not_silently_accepted(self):
        with self.assertRaises(ValueError):
            save_shared_room_route(self.original, None, "Werkstattweg", "UnknownRoom")
        raw, route = save_shared_room_route(self.original, None, "Werkstattweg", "Workshop")
        with self.assertRaises(ValueError):
            assign_shared_room_route(raw, "Harbor", "HarborMaster", route)
        with self.assertRaises(ValueError):
            assign_shared_room_route(raw, "Harbor", "Door", "MissingRoute")
        project = parse_document(raw)
        with self.assertRaises(ValueError):
            canonical_json(replace(project, shared_room_routes=project.shared_room_routes * 2))
