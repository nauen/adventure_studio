"""Offsets are relative to the OFFS payload and lead to exact RGB bytes."""

import unittest
from struct import pack, unpack_from

from adventure_studio.scumm_room_palette_sets import RoomPaletteSet, append_room_palette_sets, preview_room_palette_set, room_palette_set_index


def chunk(tag, data):
    return tag + pack(">I", 8 + len(data)) + data


def original_pals(base):
    return chunk(b"PALS", chunk(b"WRAP", chunk(b"OFFS", pack("<I", 12)) + chunk(b"APAL", base)))


class RoomPaletteSetsTest(unittest.TestCase):
    def setUp(self):
        self.base = bytes(range(256)) * 3
        self.original = original_pals(self.base)

    def test_no_variants_does_not_change_compiler_output(self):
        self.assertIs(append_room_palette_sets(self.original, ()), self.original)

    def test_two_named_alternates_keep_untouched_slots_and_base_bytes(self):
        dusk = RoomPaletteSet("Abend", ((6, (123, 10, 23)), (255, (11, 12, 13))))
        dawn = RoomPaletteSet("Morgen", ((6, (88, 132, 35)),))
        result = append_room_palette_sets(self.original, (dusk, dawn))
        self.assertEqual(len(result), len(self.original) + 2 * (776 + 4))
        self.assertEqual(unpack_from(">I", result, 4)[0], len(result))
        self.assertEqual(unpack_from(">I", result, 12)[0], len(result) - 8)
        self.assertEqual(unpack_from(">I", result, 20)[0], 20)
        payloads = [24 + value for value in unpack_from("<3I", result, 24)]
        self.assertEqual(payloads, [44, 820, 1596])
        palettes = [result[start:start+768] for start in payloads]
        self.assertEqual(palettes[0], self.base)
        self.assertEqual(palettes[1][18:21], bytes((123, 10, 23)))
        self.assertEqual(palettes[1][-3:], bytes((11, 12, 13)))
        self.assertEqual(palettes[2][18:21], bytes((88, 132, 35)))
        self.assertEqual(palettes[2][-3:], self.base[-3:])
        self.assertEqual(palettes[1][21:765], self.base[21:765])

    def test_preview_keeps_native_near_white_high_slots_and_uses_original_colors_for_others(self):
        base = ((40, 50, 60),) * 17
        current = ((18, 19, 20),) * 17
        dusk = RoomPaletteSet("Abend", ((15, (255, 255, 255)), (16, (255, 255, 252))))
        result = preview_room_palette_set(base, current, dusk)
        self.assertEqual(result[0], base[0])
        self.assertEqual(result[15], (255, 255, 255))
        self.assertEqual(result[16], current[16])
        self.assertEqual(room_palette_set_index(None, (dusk,)), 0)
        self.assertEqual(room_palette_set_index("Abend", (dusk,)), 1)
        with self.assertRaisesRegex(ValueError, "Morgen"):
            room_palette_set_index("Morgen", (dusk,))

    def test_invalid_chunks_and_duplicate_names_or_indices_fail_closed(self):
        valid = RoomPaletteSet("Abend", ((1, (0, 0, 0)),))
        with self.assertRaisesRegex(ValueError, "PALS"):
            append_room_palette_sets(self.original[:-3], (valid,))
        with self.assertRaisesRegex(ValueError, "Name"):
            append_room_palette_sets(self.original, (valid, valid))
        for bad in (
            ((1, (1, 2, 3)), (1, (4, 5, 6))),
            ((1, (1, 2, 256)),),
            ((256, (1, 2, 3)),),
        ):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                RoomPaletteSet("Abend", bad)


class PaletteSetsIntegrationTest(unittest.TestCase):
    def test_persistence_reference_and_normal_escape_share_order(self):
        from dataclasses import replace
        from adventure_studio.scumm_assets import scummc_room_source
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.scumm_project import DelayStep, InteractionSequence, RoomColor, canonical_json, parse_document
        from adventure_studio.scumm_room_palette_sets import RoomPaletteSwitch
        from test_palette_demo import PaletteDemoTests

        game = PaletteDemoTests.game()
        harbor = replace(game.rooms[0], palette_sets=(RoomPaletteSet("Abend", ((6, (10, 20, 30)),)),))
        steps = (RoomPaletteSwitch("Abend"), DelayStep(1), RoomColor(6, 20, 30, 40),
                 RoomPaletteSwitch(None))
        seq = InteractionSequence(harbor.name, "Door", "Pull", steps, skippable=True)
        project = replace(game, rooms=(harbor, *game.rooms[1:]), interaction_sequences=(seq,))
        self.assertEqual(parse_document(canonical_json(project)), project)
        script = inject_interaction_sequences(scummc_room_source(harbor), harbor.name, (seq,), (), (),
                                              room_asset=harbor)
        normal, _, escaped = script.partition("} override {")
        commands = ("setRoomPalette(1);", "setRoomColor(20,30,40,6);", "setRoomPalette(0);")
        for path in (normal, escaped):
            offsets = [path.index(command) for command in commands]
            self.assertEqual(offsets, sorted(offsets))
        self.assertNotIn("delaySeconds", escaped)
        with self.assertRaisesRegex(ValueError, "Abend"):
            canonical_json(replace(project, rooms=game.rooms))

    def test_replaces_only_the_pals_chunk_in_a_canonical_room_object(self):
        from adventure_studio.scumm_room_palette_sets import install_room_palette_sets

        original = original_pals(bytes(range(256)) * 3)
        others = chunk(b"CYCL", b"\0") + chunk(b"TRNS", b"\0\0")
        room = chunk(b"room", b"\6" + original + others)
        variants = (RoomPaletteSet("Abend", ((6, (1, 2, 3)),)),)
        self.assertEqual(install_room_palette_sets(room, variants),
                         chunk(b"room", b"\6" + append_room_palette_sets(original, variants) + others))
        with self.assertRaisesRegex(ValueError, "PALS"):
            install_room_palette_sets(chunk(b"room", b"\6" + others), variants)

    def test_used_set_slots_are_not_reallocated_to_shared_costume_colors(self):
        from dataclasses import replace
        from adventure_studio.scumm_costume_probe import gesture_fixture
        from adventure_studio.scumm_project import ActorAsset, _align_costume_room_palettes
        from test_palette_demo import PaletteDemoTests

        game = PaletteDemoTests.game()
        room = game.rooms[0]
        base = (*room.palette, *((9, 8, 7),) * (18 - len(room.palette)))
        room = replace(room, palette=base, palette_sets=(RoomPaletteSet("Abend", ((17, (20, 30, 40)),)),))
        costume = gesture_fixture()
        actor = ActorAsset("Guard", costume.name, room.name, 50, 80, "E")
        project = replace(game, rooms=(room, *game.rooms[1:]), costumes=(costume,), actors=(actor,))
        rooms, costumes = _align_costume_room_palettes(project)
        self.assertEqual(rooms[0].palette[17], base[17])
        self.assertTrue(all(1 not in frame.pixels for frame in costumes[0].frames))
