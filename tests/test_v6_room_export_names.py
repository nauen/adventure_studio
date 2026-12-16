"""Use native v6 RNAM by numeric room ID, never by guessed project order."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from adventure_studio.scumm_export_inspection import inspect_export
from adventure_studio.studio_export_inspection_controls import room_title
from test_scumm_export_inspection import chunk, encoded, make_archive


def rnam(number, name):
    return bytes([number]) + bytes(value ^ 0xFF for value in name[:9].ljust(9, b"\0"))


class NativeRoomLabelsTest(unittest.TestCase):
    def open(self, archive, rnam_chunk):
        with ZipFile(archive) as source:
            names = {name: source.read(name) for name in source.namelist()}
        with ZipFile(archive, "w") as output:
            for name, data in names.items():
                output.writestr(name, data if name.endswith(".001") else encoded(rnam_chunk) + data)
        return inspect_export(archive)

    def test_existing_resource_bytes_and_numeric_keys_do_not_change(self):
        with TemporaryDirectory() as work:
            archive = Path(work) / "game.zip"
            make_archive(archive)
            nameless = inspect_export(archive)
            payload = rnam(3, b"Other") + rnam(5, b"LongService") + b"\0"
            named = self.open(archive, chunk("RNAM", payload))
            self.assertEqual({row.room_name for row in named}, {"LongServi"})
            self.assertEqual({room_title(row) for row in named}, {"Raum 5 (LongServi)"})
            self.assertEqual({room_title(row) for row in nameless}, {"Raum 5"})
            self.assertEqual({row.key: row.data for row in nameless}, {row.key: row.data for row in named})

    def test_empty_directory_and_ambiguous_names(self):
        with TemporaryDirectory() as work:
            archive = Path(work) / "game.zip"
            make_archive(archive)
            self.assertTrue(all(row.room_name is None for row in self.open(archive, chunk("RNAM", b"\0"))))
            for invalid in (b"", rnam(5, b"MissingEnd"), rnam(5, b"A") + rnam(5, b"B") + b"\0"):
                make_archive(archive)
                with self.subTest(data=invalid), self.assertRaisesRegex(ValueError, "RNAM"):
                    self.open(archive, chunk("RNAM", invalid))
