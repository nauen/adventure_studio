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

    def test_mismatch_and_duplicate_never_produce_a_bundle(self):
        from adventure_studio.studio_export_inspection_controls import linked_room_walkboxes

        a, b, c = rows()
        for data, message in (([a, b, *rows(4)], "SCAL"), ([a, b, c, c], "doppelt"),
                              (rows(3, chunk("SCAL", bytes(20))), "32 Nutzdatenbytes")):
            with self.subTest(message=message):
                with self.assertRaisesRegex(ValueError, message):
                    linked_room_walkboxes(data, 3)
