from unittest import TestCase

from adventure_studio.scumm_palette_transition import RoomPaletteTransition, palette_transition_frames
from adventure_studio.scumm_room_palette_sets import RoomPaletteSet


class NativePaletteTransition(TestCase):
    def test_selects_existing_palette_and_uses_exclusive_end(self):
        target = RoomPaletteSet("Abend", ((2, (45, 210, 115)),))
        step = RoomPaletteTransition("Abend", 2, 2, palette_transition_frames(2))
        self.assertEqual(step.scummc((target,)), "roomPalManipulate(1,2,3,60);")
        self.assertEqual(step.scummc((target,), settle=True), "roomPalManipulate(1,2,3,1);")
        self.assertEqual(step.seconds, 2)

    def test_spans_full_native_counter_without_a_signed_immediate_overflow(self):
        frames = palette_transition_frames(2184.5)
        self.assertEqual(frames, 65535)
        self.assertEqual(RoomPaletteTransition(None, 0, 254, frames).scummc(()),
                         "roomPalManipulate(0,0,255,32767 * 2 + 1);")
        self.assertEqual(palette_transition_frames(0.03), 1)
        with self.assertRaises(ValueError):
            palette_transition_frames(2184.52)
        with self.assertRaises(ValueError):
            RoomPaletteTransition(None, 0, 255, 60)

    def test_escape_settles_a_range_before_the_following_palette_write(self):
        target = RoomPaletteSet("Abend", ((8, (88, 99, 111)),))
        step = RoomPaletteTransition("Abend", 8, 10, 600)
        self.assertEqual(step.settle_commands((target,)),
                         ("roomPalManipulate(1,8,11,1);", "breakScript();"))

    def test_authored_action_round_trips_and_escape_settles_both_ranges_in_order(self):
        from adventure_studio.scumm_assets import scummc_room_source
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.scumm_palette_transition import ROOM_PALETTE_TRANSITION_KIND
        from adventure_studio.scumm_project import canonical_json, parse_document
        from adventure_studio.studio_sequences import replace_sequence_step
        from lighthouse_palette_transition_scenario import DURATION, KEY, ROOM, TARGET_NAME, fixture

        _, raw, expected = fixture()
        for index, name in ((0, TARGET_NAME), (2, "")):
            raw = replace_sequence_step(raw, KEY, index, ROOM_PALETTE_TRANSITION_KIND,
                                        None, None, "palette:" + name, DURATION, 6, 6)
        doc = parse_document(raw)
        self.assertEqual(parse_document(canonical_json(doc)), doc)
        room = next(r for r in doc.rooms if r.name == ROOM)
        sequence, = (s for s in doc.interaction_sequences if s.steps == expected)
        source = inject_interaction_sequences(scummc_room_source(room), ROOM, (sequence,),
                                             doc.actors, doc.costumes, room_asset=room,
                                             inventory_rooms=doc.rooms)
        normal, _, escape = source.partition("} override {")
        self.assertIn("roomPalManipulate(1,6,7,60);", normal)
        self.assertIn("roomPalManipulate(0,6,7,60);", normal)
        self.assertRegex(escape, r"roomPalManipulate\(1,6,7,1\);\s+breakScript\(\);\s+roomPalManipulate\(0,6,7,1\);\s+breakScript\(\);")
        self.assertNotIn("setRoomPalette(", escape)
