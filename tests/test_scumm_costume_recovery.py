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
        mirrored = bytearray(PILOT)
        mirrored[15] &= 0x7f
        with self.assertRaisesRegex(ValueError, "spiegelt"):
            recover_costume(bytes(mirrored), palette, "PilotCopy")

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
