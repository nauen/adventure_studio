"""O07: inventory combinations follow object ownership, not the current room."""
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.scumm_assets import CombineRule, write_game_sources
from adventure_studio.scumm_project import parse_document, canonical_json
from adventure_studio.story_document import parse_story_document
from adventure_studio.story_to_scumm import compile_story_to_scumm
from adventure_studio.studio_service import change_inventory_recipe

EXAMPLE = Path(__file__).resolve().parents[1] / "examples/lighthouse_story.json"


class CrossRoomRecipeTests(unittest.TestCase):
    def test_edit_export_and_roundtrip_three_independent_origins(self):
        raw = EXAMPLE.read_text(encoding="utf-8")
        edit = change_inventory_recipe(raw, "RepairFuse", "Sicherung repariert.",
                                       "HarborNote", "BrokenFuse")
        story = parse_story_document(edit.story_json)
        story = replace(story, items=tuple(
            replace(item, scene_id="MachineRoom") if item.id == "RepairedFuse" else item
            for item in story.items))
        document = compile_story_to_scumm(story)
        rooms = {room.name: room for room in document.rooms}
        self.assertEqual(rooms["MachineRoom"].combine_rules, (
            CombineRule("Harbor::HarborNote", "Workshop::BrokenFuse",
                        "RepairedFuse", "Sicherung repariert."),))
        self.assertEqual(rooms["Harbor"].combine_rules, ())
        self.assertEqual(rooms["Workshop"].combine_rules, ())
        self.assertEqual(parse_document(canonical_json(document)), document)
        with TemporaryDirectory() as temporary:
            directory = Path(temporary)
            write_game_sources(document.rooms, directory)
            for owner, item, other in (
                    ("Harbor", "HarborNote", "Workshop::BrokenFuse"),
                    ("Workshop", "BrokenFuse", "Harbor::HarborNote")):
                source = (directory / f"{owner}.scc").read_text()
                self.assertIn(f"objB == {other}", source)
                self.assertIn(f"getObjectOwner({item}) == VAR_EGO", source)
                self.assertIn(f"getObjectOwner({other}) == VAR_EGO", source)
                self.assertIn("pickupObject(MachineRoom::RepairedFuse, MachineRoom);", source)
                self.assertIn("setObjectState(MachineRoom::RepairedFuse, 0);", source)
                self.assertIn(f"object {other};", source)
                self.assertIn("object MachineRoom::RepairedFuse;", source)
                self.assertEqual(source.count(f"    object {item} {{"), 1)
            result = (directory / "MachineRoom.scc").read_text()
            self.assertEqual(result.count("    object RepairedFuse {"), 1)
            self.assertNotIn("pickupObject(MachineRoom::RepairedFuse", result)


if __name__ == "__main__":
    unittest.main()
