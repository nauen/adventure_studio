import unittest

from adventure_studio.scumm_native_charset import NativeCharset, NativeGlyph
from adventure_studio.studio_native_charset_preview import render_charset_contact_sheet


class ContactSheetTests(unittest.TestCase):
    def make_font(self):
        shape = NativeGlyph(3, 2, -1, 0, bytes((0, 1, 0, 1, 2, 1)))
        return NativeCharset(2, 8, tuple(range(15)), (None, shape, None))

    def test_cells_match_and_ink_is_visible_only_for_assigned_slot(self):
        image = render_charset_contact_sheet(self.make_font(), [0, 1, 2], columns=3)
        w, h = image.size
        self.assertEqual(w % 3, 0)
        cells = [image.crop((i*(w//3), 24, (i+1)*(w//3), h)) for i in range(3)]
        self.assertTrue(all(bytes((221, 231, 234)) not in c.tobytes() for c in (cells[0], cells[2])))
        self.assertIn(bytes((221, 231, 234)), cells[1].tobytes())

    def test_invalid_selection_does_not_create_unbounded_preview(self):
        for slots in ([], [3], [True], [0,0]):
            with self.subTest(slots=slots), self.assertRaises(ValueError):
                render_charset_contact_sheet(self.make_font(), slots)
