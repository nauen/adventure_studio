"""Preview and apply the exact selected files, including optional companions."""
import unittest

from adventure_studio.studio_walkbox_companion_controls import apply_walkbox_upload, preview_walkbox_upload
from adventure_studio.studio_walkbox_exchange import export_room_walkbox_exchange

from test_scumm_boxedit_io import block, ROUTES, SCALES
from test_studio_walkbox_exchange import source
from test_studio_walkbox_native_exchange import extracted


class WalkboxCompanionControlsTests(unittest.TestCase):
    def setUp(self):
        self.raw = source()
        self.geometry = extracted().split(b"SCAL")[0]
        self.routes = block(b"BOXM", ROUTES)
        self.scale = block(b"SCAL", SCALES)

    def test_explicit_and_unmodified_companions_finish_the_preview(self):
        preview = preview_walkbox_upload(self.raw, "Harbor", self.geometry, self.routes, self.scale)
        edited = apply_walkbox_upload(self.raw, "Harbor", self.geometry, self.routes, self.scale, preview)
        self.assertEqual(export_room_walkbox_exchange(edited, "Harbor"), self.geometry + self.routes + self.scale)

    def test_changing_only_a_companion_requires_a_fresh_preview(self):
        first = preview_walkbox_upload(self.raw, "Harbor", self.geometry, self.routes, self.scale)
        with self.assertRaisesRegex(ValueError, "Vorschau"):
            apply_walkbox_upload(self.raw, "Harbor", self.geometry, self.routes,
                                 block(b"SCAL", bytes(32)), first)

    def test_existing_standalone_scal_flow_does_not_require_a_geometry(self):
        preview = preview_walkbox_upload(self.raw, "Harbor", self.scale, None, None)
        updated = apply_walkbox_upload(self.raw, "Harbor", self.scale, None, None, preview)
        self.assertEqual(export_room_walkbox_exchange(updated, "Harbor", scale_only=True), self.scale)
