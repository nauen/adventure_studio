"""One exact editable bundle, only from the selected linked room."""
from pathlib import Path
import shutil
import unittest

from adventure_studio.scumm_export_inspection import ExportResource
from test_scumm_export_inspection import chunk

BOX = bytes.fromhex("424f5844000000320200008300830083008300830083008300830000ff0008004b0037014b0037019000080090000100ff00")
MATRIX = chunk("BOXM", bytes.fromhex("000000ff010101ff"))
SCALE = chunk("SCAL", bytes(32))


def rows(room=3, scale=SCALE):
    return tuple(ExportResource(room, tag, i, True, data)
                 for i, (tag, data) in enumerate((("BOXD", BOX), ("BOXM", MATRIX), ("SCAL", scale))))


class LinkedWalkboxDownloadTest(unittest.TestCase):
    def test_selected_room_download_keeps_original_blocks(self):
        from adventure_studio.studio_export_inspection_controls import download_room_walkboxes

        data = (*rows(), *rows(1, chunk("SCAL", bytes(20))))
        target = Path(download_room_walkboxes(data, "3"))
        self.addCleanup(shutil.rmtree, target.parent)
        self.assertEqual(target.name, "raum-003-laufbereiche.box")
        self.assertEqual(target.read_bytes(), BOX + MATRIX + SCALE)

    def test_exact_compiler_dummy_is_not_editable_and_raw_bytes_stay_available(self):
        from adventure_studio.studio_export_inspection_controls import linked_room_walkboxes

        dummy = bytes.fromhex(
            "424f5844000000320200008300830083008300830083008300830000ff00"
            "020002000400020004000400020004000000ff00"
        )
        geometry, matrix, marker = rows(2, chunk("SCAL", bytes(20)))
        placeholder = ExportResource(2, "BOXD", 0, True, dummy)
        with self.assertRaisesRegex(ValueError, "keine angelegten Laufbereiche"):
            linked_room_walkboxes((placeholder, matrix, marker), "2")
        self.assertEqual(placeholder.data, dummy)
        # A writer can legitimately supply a box with the same geometry.
        table = ExportResource(2, "SCAL", 2, True, SCALE)
        self.assertEqual(linked_room_walkboxes((placeholder, matrix, table), "2"), dummy + MATRIX + SCALE)
        with self.assertRaisesRegex(ValueError, "32 Nutzdatenbytes"):
            linked_room_walkboxes((geometry, matrix, marker), "2")

    def test_mismatch_and_duplicate_never_produce_a_bundle(self):
        from adventure_studio.studio_export_inspection_controls import linked_room_walkboxes

        a, b, c = rows()
        for data, message in (([a, b, *rows(4)], "SCAL"), ([a, b, c, c], "doppelt"),
                              (rows(3, chunk("SCAL", bytes(19) + bytes([1]))), "32 Nutzdatenbytes")):
            with self.subTest(message=message):
                with self.assertRaisesRegex(ValueError, message):
                    linked_room_walkboxes(data, 3)
