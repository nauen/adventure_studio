"""Original fixed-scale and slot choices only update the selected native box."""
from dataclasses import replace
from struct import pack
import unittest

from adventure_studio.scumm_assets import ScaleCurve, _native_box_file
from adventure_studio.scumm_boxedit_io import read_boxedit
from adventure_studio.scumm_project import canonical_json, parse_document

from test_studio_walkbox_exchange import source


def document_with_scale(*, imported=False):
    base = parse_document(source())
    room = base.rooms[0]
    if imported:
        scal = pack("<16H", 80, 80, 240, 145, *([0] * 12))
        room = replace(room, scale_slots=scal)
    else:
        room = replace(room, scale_curves=(ScaleCurve(1, 80, 80, 240, 145),))
    return canonical_json(replace(base, rooms=(room, *base.rooms[1:])))


class WalkboxScalingTests(unittest.TestCase):
    def edit(self, *args):
        try:
            from adventure_studio.studio_walkbox_scaling import author_walkbox_scaling
        except ImportError:
            self.fail("Studio cannot choose the scale mode for an individual Walkbox")
        return author_walkbox_scaling(*args)

    def test_fixed_value_changes_only_the_chosen_box_and_not_the_scale_table(self):
        raw = document_with_scale()
        slotted = self.edit(raw, "Harbor", 2, "slot", 1)
        fixed = self.edit(slotted, "Harbor", 2, "fixed", 132)
        before, after = parse_document(slotted), parse_document(fixed)
        a, b = before.rooms[0], after.rooms[0]
        self.assertEqual(after.rooms[1:], before.rooms[1:])
        self.assertEqual(b, replace(a, walkboxes=(a.walkboxes[0], replace(a.walkboxes[1],
                                                                        scale=132, scale_slot=None))))
        first, second = map(read_boxedit, (_native_box_file(a), _native_box_file(b)))
        self.assertEqual((first.boxes[1].scale_word, second.boxes[1].scale_word), (0x8000, 132))
        self.assertEqual((first.scale_bytes, first.matrix_bytes), (second.scale_bytes, second.matrix_bytes))

    def test_existing_imported_slot_is_referenced_without_rewriting_raw_scal(self):
        raw = document_with_scale(imported=True)
        old = parse_document(raw).rooms[0]
        updated = parse_document(self.edit(raw, "Harbor", 2, "slot", 1)).rooms[0]
        self.assertEqual(updated, replace(old, walkboxes=(old.walkboxes[0],
                                                        replace(old.walkboxes[1], scale=0x8000))))
        self.assertEqual(read_boxedit(_native_box_file(updated)).scale_bytes, old.scale_slots)
        self.assertEqual(read_boxedit(_native_box_file(updated)).boxes[1].scale_word, 0x8000)

    def test_undefined_slot_is_not_exported_as_a_native_runtime_error(self):
        raw = document_with_scale(imported=True)
        for args in ((2, "slot", 2), (2, "slot", 0), (0, "fixed", 50),
                     (2, "fixed", 0), (2, "fixed", 256), (2, "fixed", True),
                     (True, "fixed", 255), (2, "unknown", 1)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                self.edit(raw, "Harbor", *args)


    def test_ui_rejects_stale_box_selection_and_keeps_raw_other_room_data(self):
        from adventure_studio.studio_walkbox_scaling_controls import load_scale_selection, apply_scale_selection
        raw = document_with_scale()
        read = load_scale_selection(raw, "Harbor", 1.0)
        self.assertEqual((read.mode, read.value, read.slots), ("fixed", 255, (1,)))
        with self.assertRaisesRegex(ValueError, "erneut laden"):
            apply_scale_selection(raw, "Harbor", 2, "fixed", 150, None, read)
        updated = apply_scale_selection(raw, "Harbor", 1, "fixed", 150.0, None, read)
        with self.assertRaisesRegex(ValueError, "erneut laden"):
            apply_scale_selection(updated, "Harbor", 1, "slot", None, 1, read)
        self.assertEqual(load_scale_selection(updated, "Harbor", 1).value, 150)
