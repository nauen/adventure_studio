from dataclasses import replace
from pathlib import Path
import tempfile
import unittest

from adventure_studio.scumm_assets import scummc_room_source, destination_fixture, scrolling_fixture
from adventure_studio.scumm_project import GameDocument, canonical_json, parse_document
from adventure_studio.story import Item, Placement
from adventure_studio.story_document import canonical_story_json, parse_story_document
from adventure_studio.studio_sequences import compose_story_project
from adventure_studio.studio_project import parse_studio_project, canonical_studio_project



class NativeObjectParentTest(unittest.TestCase):
    def test_parent_roundtrips_with_story_and_exports_native_object_properties(self):
        from adventure_studio.studio_sequences import author_object_parent
        from examples.build_station import EXAMPLE, author_project

        story = parse_story_document(EXAMPLE.read_text())
        story = replace(story, items=(*story.items,
                        Item("Cover", "Abdeckung", "Eine Abdeckung.", "Service", role="decoration"),
                        Item("Switch", "Schalter", "Ein Schalter.", "Service", role="decoration")),
                        placements=(*story.placements, Placement("Cover", 208, 72), Placement("Switch", 240, 72)))
        with tempfile.TemporaryDirectory() as work:
            story_raw, raw = parse_studio_project(author_project(canonical_story_json(story), Path(work)))
        updated = author_object_parent(raw, "Service", "Switch", "Cover", 2)
        story_raw, updated = parse_studio_project(canonical_studio_project(story_raw, updated))
        updated = compose_story_project(story_raw, updated)
        before = next(r for r in parse_document(raw).rooms if r.name == "Service")
        after = next(r for r in parse_document(updated).rooms if r.name == "Service")
        self.assertEqual(after, replace(before, hotspots=tuple(
            replace(h, parent_id="Cover", parent_state=2) if h.id == "Switch" else h for h in before.hotspots)))
        source = scummc_room_source(after)
        self.assertIn("        parent = Cover;\n        parent_state = 2;", source)
        self.assertLess(source.index("    object Cover;"), source.index("    object Switch {"))
        for obj in ("Cover", "Switch"):
            without = replace(story, items=tuple(i for i in story.items if i.id != obj),
                              placements=tuple(p for p in story.placements if p.item_id != obj))
            with self.assertRaisesRegex(ValueError, "visibility dependency"):
                compose_story_project(canonical_story_json(without), updated)
        cleared = author_object_parent(updated, "Service", "Switch", None, None)
        self.assertEqual(parse_document(cleared), parse_document(raw))

    def test_state_write_redraws_children_without_changing_their_state(self):
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.studio_sequences import author_object_parent, append_sequence_step

        room = scrolling_fixture()
        raw = canonical_json(GameDocument("parent_redraw", (room, destination_fixture())))
        raw = author_object_parent(raw, "Harbor", "Key", "Door", 2)
        raw = append_sequence_step(raw, "Harbor", "Door", "Open", "Objektzustand setzen",
                                   None, None, "Door", 1)
        document = parse_document(raw)
        room = document.rooms[0]
        source = inject_interaction_sequences(scummc_room_source(room), room.name,
                                              document.interaction_sequences, (), (), room)
        self.assertIn("            setObjectState(Door,1);\n"
                      "            setObjectState(Key,getObjectState(Key));\n", source)

    def test_rejects_nonlocal_parent_cycle_and_non_native_state(self):
        from adventure_studio.studio_sequences import author_object_parent

        room = scrolling_fixture()
        raw = canonical_json(GameDocument("parent_native", (room, destination_fixture())))
        for parent, state, pattern in (
            ("Missing", 2, "Raum"), ("Key", 2, "Kreis"),
            ("Door", 16, "0 bis 15"), ("Door", True, "0 bis 15"), (None, 2, "gemeinsam"),
        ):
            with self.subTest(parent=parent, state=state), self.assertRaisesRegex(ValueError, pattern):
                author_object_parent(raw, "Harbor", "Key", parent, state)
        updated = author_object_parent(raw, "Harbor", "Key", "Door", 15)
        with self.assertRaisesRegex(ValueError, "Kreis"):
            author_object_parent(updated, "Harbor", "Door", "Key", 0)
