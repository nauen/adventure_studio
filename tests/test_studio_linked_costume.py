from dataclasses import replace
from unittest import TestCase

from adventure_studio.scumm_export_inspection import ExportResource
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_linked_costume import add_linked_costume, linked_costume_choices, preview_linked_costume
from test_scumm_costume_tracks import PILOT
from test_scumm_costume_view import PALS
from test_studio_costume_resource import project


class LinkedCostumeTest(TestCase):
    def setUp(self):
        _, self.raw = project()
        self.costume = ExportResource(2, "COST", 7, False, PILOT)
        self.palette = ExportResource(5, "PALS", 3, True, PALS, "Luftschleuse")
        self.rows = (self.costume, replace(self.palette, room=2), self.palette)
        self.selection = self.rows, self.costume.key, self.palette.key

    def test_preview_and_copy_leaves_source_and_existing_actors_unchanged(self):
        choices, palettes = linked_costume_choices(self.rows)
        self.assertEqual(len(choices), 1)
        self.assertIn(("Raum 5 (Luftschleuse)", self.palette.key), palettes)
        image, summary, ticket = preview_linked_costume(self.raw, "PilotCopy", *self.selection)
        self.assertGreater(image.width, 0)
        self.assertIn("PilotCopy", summary)
        updated = add_linked_costume(self.raw, "PilotCopy", *self.selection, ticket)
        before, after = parse_document(self.raw), parse_document(updated)
        copy = after.costumes[-1]
        self.assertEqual(after.costumes[:-1], before.costumes)
        self.assertEqual(after.actors, before.actors)
        self.assertEqual(next(clip.index for clip in copy.animations if clip.name == "walk"), 8)
        self.assertEqual(parse_document(updated).costumes[-1], copy)

    def test_switching_palette_or_project_requires_new_preview(self):
        _, _, ticket = preview_linked_costume(self.raw, "PilotCopy", *self.selection)
        with self.assertRaisesRegex(ValueError, "Vorschau"):
            add_linked_costume(self.raw, "PilotCopy", self.rows, self.costume.key, self.rows[1].key, ticket)
        with self.assertRaisesRegex(ValueError, "Vorschau"):
            add_linked_costume(self.raw + "\n", "PilotCopy", *self.selection, ticket)

    def test_rejects_duplicate_name_and_bad_palette_selection(self):
        with self.assertRaisesRegex(ValueError, "bereits"):
            preview_linked_costume(self.raw, "pilot", *self.selection)
        with self.assertRaisesRegex(ValueError, "Palette"):
            preview_linked_costume(self.raw, "PilotCopy", self.rows, self.costume.key, "no-such-room")

    def test_existing_station_export_requires_palette_for_the_actual_stage_not_storage_room(self):
        import os
        from adventure_studio.scumm_export_inspection import inspect_export
        package = os.environ.get("STATION_COSTUME_EXPORT")
        if not package:
            self.skipTest("original Station 7 Studio export not supplied")
        rows = inspect_export(package)
        selected = next(row for row in rows if row.tag == "COST" and row.number == 2)
        storage = next(row for row in rows if row.room == selected.room and row.tag == "PALS")
        stage = next(row for row in rows if row.room == 5 and row.tag == "PALS")
        dim, _, old_ticket = preview_linked_costume(self.raw, "PilotCopy", rows, selected.key, storage.key)
        bright, _, new_ticket = preview_linked_costume(self.raw, "PilotCopy", rows, selected.key, stage.key)
        self.assertNotEqual(dim.tobytes(), bright.tobytes())
        with self.assertRaisesRegex(ValueError, "Vorschau"):
            add_linked_costume(self.raw, "PilotCopy", rows, selected.key, stage.key, old_ticket)
        updated = add_linked_costume(self.raw, "PilotCopy", rows, selected.key, stage.key, new_ticket)
        result = parse_document(updated).costumes[-1]
        visible_indices = {index for frame in result.frames for index in frame.pixels if index}
        self.assertEqual(len(visible_indices), 5)
        self.assertTrue(all(result.palette[16 + index] != (0, 0, 0) for index in visible_indices))
