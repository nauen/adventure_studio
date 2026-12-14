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

    def test_short_scummc_default_is_editable_for_fixed_scale_only(self):
        from adventure_studio.studio_export_inspection_controls import linked_room_walkboxes

        short = chunk("SCAL", bytes(20))
        data = rows(2, short)
        self.assertEqual(linked_room_walkboxes(data, "2"), BOX + MATRIX + SCALE)
        self.assertEqual(data[2].data, short)

        # A referenced curve cannot be reconstructed from a default marker.
        geometry, matrix, marker = data
        slotted = ExportResource(2, "BOXD", 0, True, BOX[:-2] + b"\x00\x80")
        with self.assertRaisesRegex(ValueError, "Perspektivkurve"):
            linked_room_walkboxes((slotted, matrix, marker), "2")

    def test_mismatch_and_duplicate_never_produce_a_bundle(self):
        from adventure_studio.studio_export_inspection_controls import linked_room_walkboxes

        a, b, c = rows()
        for data, message in (([a, b, *rows(4)], "SCAL"), ([a, b, c, c], "doppelt"),
                              (rows(3, chunk("SCAL", bytes(19) + bytes([1]))), "32 Nutzdatenbytes")):
            with self.subTest(message=message):
                with self.assertRaisesRegex(ValueError, message):
                    linked_room_walkboxes(data, 3)
