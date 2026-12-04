import unittest
from dataclasses import replace

from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.scumm_room_palette_sets import RoomPaletteSwitch
from adventure_studio.studio_room_palette_sets import edit_room_palette_set, preview_room_palette
from adventure_studio.studio_sequences import append_sequence_step, sequence_step_fields
from test_palette_demo import PaletteDemoTests


class StudioRoomPaletteSetTest(unittest.TestCase):
    def setUp(self):
        self.raw = canonical_json(PaletteDemoTests.game())

    def test_preview_edit_rename_and_remove(self):
        preview, original, changed = preview_room_palette(self.raw, "Harbor", "", "Nacht", "1=#0C2238")
        self.assertIn("1 Farbplatz", preview)
        self.assertEqual(original.size, changed.size)
        room = parse_document(self.raw).rooms[0]
        offset = room.pixels.index(1)
        p = offset % original.width, offset // original.width
        self.assertEqual(changed.getpixel(p), (12, 34, 56))
        self.assertEqual(parse_document(self.raw).rooms[0].palette_sets, ())
        raw = edit_room_palette_set(self.raw, "Harbor", "", "Nacht", "1=#0C2238")
        raw = append_sequence_step(raw, "Harbor", "Door", "Pull", "Raumpalette wechseln",
                                   None, None, "palette:Nacht", None)
        with self.assertRaisesRegex(ValueError, "Interaktion"):
            edit_room_palette_set(raw, "Harbor", "Nacht", None, "")
        raw = edit_room_palette_set(raw, "Harbor", "Nacht", "Abend", "1=#0C2238")
        seq = parse_document(raw).interaction_sequences[0]
        self.assertEqual(seq.steps, (RoomPaletteSwitch("Abend"),))
        self.assertEqual(sequence_step_fields(raw, "Harbor|Door|Pull", 0)[3], "palette:Abend")

    def test_bad_input_and_missing_resource_do_not_change_documents(self):
        for changes in ("-1=#ffffff", "1=blue", "1=#334455\n1=#abcdef", "255=#abcdef"):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                edit_room_palette_set(self.raw, "Harbor", "", "Abend", changes)
        with self.assertRaisesRegex(ValueError, "Vermisst"):
            append_sequence_step(self.raw, "Harbor", "Door", "Pull", "Raumpalette wechseln",
                                 None, None, "palette:Vermisst", None)


    def test_combined_story_file_roundtrips_palettes_and_variant_bindings(self):
        from pathlib import Path

        from adventure_studio.studio_project import canonical_studio_project, parse_studio_project

        story = (Path(__file__).resolve().parents[1] / "examples" / "mini_story.json").read_text()
        raw = edit_room_palette_set(self.raw, "Harbor", "", "Nacht", "1=#0C2238")
        raw = append_sequence_step(raw, "Harbor", "Door", "Pull", "Raumpalette wechseln",
                                   None, None, "palette:Nacht", None)
        saved = canonical_studio_project(story, raw)
        story_loaded, native_loaded = parse_studio_project(saved)
        self.assertEqual(canonical_studio_project(story_loaded, native_loaded), saved)
        loaded = parse_document(native_loaded)
        self.assertEqual(loaded.rooms[0].palette_sets[0].name, "Nacht")
        self.assertIn(RoomPaletteSwitch("Nacht"),
                      next(item for item in loaded.interaction_sequences if item.verb == "Pull").steps)
