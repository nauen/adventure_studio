"""The editable representation retains a genuine classic COST animation."""
from unittest import TestCase

from adventure_studio.scumm_costume import costume_source
from adventure_studio.scumm_costume_recovery import recover_costume
from adventure_studio.scumm_costume_view import read_costume_palette, read_costume_picture
from test_scumm_costume_tracks import PILOT
from test_scumm_costume_view import PALS


class CostumeRecoveryTest(TestCase):
    def test_exact_native_frames_and_tracks_are_independently_editable(self):
        palette = read_costume_palette(PALS)
        art = recover_costume(PILOT, palette, "PilotCopy")
        self.assertEqual(len(art.frames), 3)
        for index, frame in enumerate(art.frames):
            native = read_costume_picture(PILOT, 0, index)
            self.assertEqual((frame.width, frame.height, frame.offset_x, frame.offset_y, frame.pixels),
                             (native.width, native.height, native.x, native.y, native.pixels))
            self.assertEqual(art.palette[16:48], tuple(palette[i] for i in native.palette_slots))
        walk, gesture = (next(a for a in art.animations if a.name == name) for name in ("walk", "gesture"))
        self.assertEqual((walk.index, gesture.index), (8, 24))
        self.assertEqual(tuple(d.direction for d in walk.directions), ("W", "E", "S", "N"))
        self.assertTrue(all(d.loop and d.commands == ("Bild0_0", "Bild0_1") for d in walk.directions))
        self.assertTrue(all(not d.loop and d.commands == ("Bild0_2",) for d in gesture.directions))
        self.assertIn("W = { body(Bild0_2) !LOOP };", costume_source(art))

    def test_source_data_is_not_silently_discarded(self):
        palette = read_costume_palette(PALS)
        with self.assertRaisesRegex(ValueError, "Raumpalette"):
            recover_costume(PILOT, palette[:16], "PilotCopy")

    def test_mirror_and_signed_layer_advance_remain_in_compiler_inputs(self):
        from struct import pack_into
        from adventure_studio.scumm_costume_view import _picture_offsets

        palette = read_costume_palette(PALS)
        original = recover_costume(PILOT, palette, "PilotCopy")
        modified = bytearray(PILOT)
        modified[15] &= 0x7f
        _, _, offsets = _picture_offsets(PILOT)
        pack_into("<hh", modified, 8 + offsets[0, 0] + 8, 6, -3)
        changed = recover_costume(bytes(modified), palette, "PilotCopy")
        self.assertTrue(changed.mirror_west)
        self.assertFalse(original.mirror_west)
        self.assertEqual((changed.frames[0].advance_x, changed.frames[0].advance_y), (6, -3))
        self.assertEqual(changed.frames[0].pixels, original.frames[0].pixels)
        self.assertEqual(changed.frames[1:], original.frames[1:])
        self.assertEqual(changed.animations, original.animations)
        self.assertNotIn("flags = FLIP", costume_source(original))
        self.assertNotIn("move =", costume_source(original))
        source = costume_source(changed)
        self.assertIn("flags = FLIP;", source)
        self.assertIn("move = { 6, -3 }", source)

    def test_live_archive_can_keep_the_selected_rooms_colors(self):
        import os
        from adventure_studio.scumm_export_inspection import inspect_export
        package = os.environ.get("STATION_COSTUME_EXPORT")
        if not package:
            self.skipTest("exact original Station export not supplied")
        rows = {r.key: r.data for r in inspect_export(package)}
        costume = rows["room-2/COST-2"]
        local = recover_costume(costume, read_costume_palette(rows["room-2/room/PALS-3"]), "PilotCopy")
        airlock = recover_costume(costume, read_costume_palette(rows["room-5/room/PALS-3"]), "PilotCopy")
        slots = set(airlock.frames[2].pixels) - {0}
        self.assertEqual(len(slots), 5)
        self.assertTrue(all(local.palette[16 + slot] == (0, 0, 0) for slot in slots))
        self.assertTrue(all(airlock.palette[16 + slot] != (0, 0, 0) for slot in slots))

    def test_project_adds_a_copy_and_refuses_to_replace_it(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from check_v6_player_switch import seed
        from adventure_studio.scumm_project import parse_document
        from adventure_studio.studio_actors import add_recovered_costume

        _, raw = seed()
        original = parse_document(raw)
        with TemporaryDirectory() as work:
            resource, palette = Path(work) / "pilot.cost", Path(work) / "room.pals"
            resource.write_bytes(PILOT)
            palette.write_bytes(PALS)
            updated = add_recovered_costume(raw, "PilotCopy", str(resource), str(palette))
            with self.assertRaisesRegex(ValueError, "bereits"):
                add_recovered_costume(updated, "pilotcopy", str(resource), str(palette))
        result = parse_document(updated)
        self.assertEqual(result.costumes[:-1], original.costumes)
        self.assertEqual(result.costumes[-1].name, "PilotCopy")
        self.assertEqual(result.actors, original.actors)
