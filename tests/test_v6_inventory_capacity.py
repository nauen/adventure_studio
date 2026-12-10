"""Do not confuse an inventory page with the native object's total capacity."""
from types import SimpleNamespace
import unittest

from adventure_studio.scumm_inventory_capacity import inventory_link_options


def room(name, pickable, scenery=0):
    return SimpleNamespace(name=name, hotspots=tuple(
        SimpleNamespace(id=f"Item{i}", pickup=i < pickable) for i in range(pickable + scenery)))


class NativeInventoryCapacityTest(unittest.TestCase):
    def test_existing_small_projects_do_not_change_linker_flags(self):
        self.assertEqual(inventory_link_options((room("A", 12, 100), room("B", 8))), [])

    def test_held_objects_from_all_rooms_count_once_per_resource(self):
        rack = room("A", 11)
        self.assertEqual(inventory_link_options((rack, rack, room("B", 10))), ["-max-inventory", "21"])

    def test_capacity_is_not_a_display_or_arbitrary_author_limit(self):
        self.assertEqual(inventory_link_options((room("A", 1024),)), ["-max-inventory", "1024"])
        with self.assertRaisesRegex(ValueError, "65535"):
            inventory_link_options((room("A", 65536),))
