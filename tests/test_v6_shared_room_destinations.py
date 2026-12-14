"""Normal doors keep a shared destination without changing unrelated routes."""
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from adventure_studio.scumm_project import SharedRoomRoute, canonical_json, parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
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
        _, reopened = parse_studio_project(canonical_studio_project(self.story, raw))
        self.assertEqual(parse_document(reopened), project)
        composed = parse_document(compose_story_project(self.story, raw))
        self.assertEqual(composed.shared_room_routes, project.shared_room_routes)
        self.assertEqual(next(h for room in composed.rooms if room.name == "Harbor"
                              for h in room.hotspots if h.id == "Door").shared_room_route, route)
        rooms = {r.name: {h.id: h for h in r.hotspots} for r in project.rooms}
        self.assertEqual(rooms["Harbor"]["Door"].shared_room_route, route)
        self.assertEqual(rooms["MachineRoom"]["Back3"].shared_room_route, route)
        self.assertIsNone(rooms["Workshop"]["Back2"].shared_room_route)
        self.assertEqual(rooms["Workshop"]["Back2"].exit_destination, "Harbor")

    def test_aliases_stop_before_native_keep_room_sentinel(self):
        from adventure_studio.scumm_room_routes import room_route_aliases

        routes = tuple(SharedRoomRoute(f"Route{i}", f"Ziel {i}", "Harbor") for i in range(128))
        self.assertEqual(list(room_route_aliases(routes[:-1]).values()), list(range(128, 255)))
        with self.assertRaisesRegex(ValueError, "127"):
            room_route_aliases(routes)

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

    def test_pinned_writer_selects_one_alias_for_both_real_walkto_doors(self):
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.scumm_project import export_document
        from adventure_studio.scumm_room_routes import install_room_routes, room_route_aliases
        from adventure_studio.studio_sequences import (
            REMAP_SHARED_ROOM_ROUTE_KIND, append_sequence_step, sequence_steps,
        )
        raw, route = save_shared_room_route(self.original, None, "Werkstattweg", "Workshop")
        for room, hotspot in (("Harbor", "Door"), ("MachineRoom", "Back3")):
            raw = assign_shared_room_route(raw, room, hotspot, route)
        raw = append_sequence_step(raw, "Workshop", "Back2", "Pull", REMAP_SHARED_ROOM_ROUTE_KIND,
                                   route, None, "LanternRoom", None)
        doc = parse_document(raw)
        self.assertIn("Raumziel Werkstattweg → LanternRoom", sequence_steps(raw, "Workshop|Back2|Pull"))
        aliases = room_route_aliases(doc.shared_room_routes)
        self.assertEqual(aliases, {route: 128})
        source, header = install_room_routes("startRoom(Harbor);", "", "Harbor", doc.shared_room_routes, aliases)
        self.assertIn("setPseudoRooms(Workshop,[128]);", source)
        self.assertIn("room Workshop;", header)
        with TemporaryDirectory() as work:
            folder = Path(work)
            export_document(doc, folder)
            for name in ("Harbor", "MachineRoom"):
                self.assertIn("startRoom(128);", (folder / f"{name}.scc").read_text())
            workshop_source = (folder / "Workshop.scc").read_text()
            self.assertIn("ASArrivalY, VAR_ROOM);", workshop_source)
            self.assertIn("pickupObject(objA,VAR_ROOM_RESOURCE);", workshop_source)
            self.assertNotIn("pickupObject(objA,VAR_ROOM);", workshop_source)
            workshop = next(r for r in doc.rooms if r.name == "Workshop")
            emitted = inject_interaction_sequences(
                (folder / "Workshop.scc").read_text(), workshop.name, doc.interaction_sequences,
                doc.actors, doc.costumes, workshop, inventory_rooms=doc.rooms, shared_route_aliases=aliases,
            )
            self.assertIn("setPseudoRooms(LanternRoom,[128]);", emitted)
