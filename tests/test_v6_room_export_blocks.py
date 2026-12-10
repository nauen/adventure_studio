"""Preserve native SCUMM v6 room containers instead of reconstructing them."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from adventure_studio.scumm_binary import parse_chunks
from adventure_studio.scumm_export_inspection import inspect_export, read_export_archive
from adventure_studio.studio_export_inspection_controls import download_room_block
from test_scumm_export_inspection import encoded, make_archive


class ExportRoomBlockTest(unittest.TestCase):
    def test_exact_keyed_container_is_identifier_bound_not_position_guessed(self):
        with TemporaryDirectory() as work:
            package = Path(work) / "game.zip"
            make_archive(package)
            with ZipFile(package) as archive:
                bundle = archive.read("tentacle.001")
            [root] = parse_chunks(encoded(bundle))
            loff, room = root.children
            self.assertEqual(loff.tag, "LOFF")
            a = read_export_archive(package)
            [exported] = a.rooms
            self.assertEqual(exported.room, 5)
            self.assertIsNone(exported.room_name)
            self.assertEqual(exported.filename, "tentacle-005.lflf")
            self.assertEqual(exported.data, bundle[room.offset:room.end])
            self.assertEqual(parse_chunks(encoded(exported.data))[0].tag, "LFLF")
            self.assertEqual(a.resources, inspect_export(package))
            out = Path(download_room_block(package, "5"))
            self.assertEqual(out.name, exported.filename)
            self.assertEqual(out.read_bytes(), exported.data)
            with self.assertRaisesRegex(ValueError, "nicht zum geprüften Spielpaket"):
                download_room_block(package, "11")
            with self.assertRaisesRegex(ValueError, "einen Raum"):
                download_room_block(package, "")

