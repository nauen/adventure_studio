"""Contract for the classic room object's native direction, not actor facing."""
from dataclasses import replace
from unittest import TestCase

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_project import parse_document
from station_live_state_notice_scenario import ROOM, seed


class ObjectApproachDirection(TestCase):
    def test_authored_cardinal_directions_reach_the_native_object_resource(self):
        _, raw = seed()
        room = next(room for room in parse_document(raw).rooms if room.name == ROOM)
        original = room.hotspots[0]
        self.assertNotIn("        dir = ", scummc_room_source(room))
        for direction, native in (("W", 0), ("E", 1), ("S", 2), ("N", 3)):
            with self.subTest(direction=direction):
                field = replace(original, approach_direction=direction)
                authored = replace(room, hotspots=(field, *room.hotspots[1:]))
                section = scummc_room_source(authored).split(f"object {original.id} {{", 1)[1]
                self.assertIn(f"        dir = {native};", section.split("    }", 1)[0])
