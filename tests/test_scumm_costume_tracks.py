"""Read animation tracks from a real compiled Station 7 costume."""

from base64 import b64decode
import unittest

# Standalone COST, StationPilotCostume, from linked Station 7 export.
PILOT = b64decode(
    "Q09TVAAAA7y0AwAAQ09j2RAREhMUFRYXGBkaGxwdHh8gISIjJCUmJygpKissLS4vIgIAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
    "AAAAAAAAAAA+AgAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAMgE3ATwBQQEAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
    "AABeAWMBaAFtAQAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAIoBjwGUAZkBAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAtgG7AcAB"
    "xQEAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAADiAecB7AHxAQAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA4CEwIYAh0CAAAAAAAA"
    "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAABAAAAAAEAAQAAAQACAAABAAMAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAEA"
    "BAABAQAGAAEBAAgAAQEACgABAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAQAMAAABAA0AAAEADgAAAQAPAAAAAAAAAAAAAAAA"
    "AAAAAAAAAAAAAAAAAAABABAAAAEAEQAAAQASAAABABMAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAEAFAAAAQAVAAABABYA"
    "AAEAFwAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAQAYAIABABkAgAEAGgCAAQAbAIAAAAAAAAEAAQABAAEAAAAAAAAAAAAA"
    "AAACAgICRAK7Aj0DGAAgAPT/4f8AAAAAAKJbZYAQVgJbZYAQVgJbZYAQVgJbZYAQVgJbZYAQVgJbZYAQVgJbZYAQAAhbZYAQ"
    "AAhbZYAQVgJbZYAQVgJbZYAQVgJbZYAQVgJbZYAQVgJbZYAQVgAMgAwAFIAMABSADAAUgAwAFIAMAAgYACAA9P/h/wAAAAAA"
    "WlYAGlYAGlYCW2WAEFYCW2WAEFYCW2WAEFYCW2WAEAAIW2WAEAAIW2WAEAAIW2WAEAAIW2WAEAAIW2WAEAAIW2WAEAAIW2WA"
    "EAAIW2WADlYEW2WADlYEW2WADlYADoAMVgAOgAxWAA6ADFYADoAMABSADAAIGAAgAPT/4f8AAAAAAKJbZYAQVgJbZYAQVgJb"
    "ZYAQVgJbZYAQVgJbZYAQVgJbZYAQVgJbZYAQAAhbZYAQAAhbZYAQVgJbZYAQVgJbZYAQVgJbZYAQVgJbZYAQVgJbZYAQVgOI"
    "DgASiA4AEogOABKIDgASiA4ADwA="
)
WALK = 32
GESTURE = 96


class ScummCostumeTracksTest(unittest.TestCase):
    def test_reads_real_loop_and_one_shot(self):
        from adventure_studio.scumm_costume_tracks import costume_animation_slots, read_costume_tracks
        slots = costume_animation_slots(PILOT)
        self.assertIn(WALK, slots)
        self.assertIn(GESTURE, slots)
        self.assertNotIn(31, slots)
        a, = read_costume_tracks(PILOT, WALK)
        self.assertEqual((a.limb, a.commands, a.loop), (0, (0, 1), True))
        b, = read_costume_tracks(PILOT, GESTURE)
        self.assertEqual((b.limb, b.commands, b.loop), (0, (2,), False))

    def test_real_walk_poses_match_the_original_rgba_in_order(self):
        from hashlib import sha256
        from adventure_studio.scumm_costume_tracks import read_costume_tracks
        from adventure_studio.scumm_costume_view import read_costume_palette, read_costume_picture
        from test_scumm_costume_view import PALS

        palette = read_costume_palette(PALS)
        walk, = read_costume_tracks(PILOT, WALK)
        gesture, = read_costume_tracks(PILOT, GESTURE)
        hashes = tuple(sha256(read_costume_picture(PILOT, track.limb, command)
                             .preview(palette).tobytes()).hexdigest()
                       for track in (walk, gesture) for command in track.commands)
        self.assertEqual(hashes, (
            "d7029c2308e169d29bda8233430a3fc3403c89e1f28ecc0072b2be6a91f8f943",
            "ef0ba8ef877e5d408451c761261ddc95c8d0553aa65a6d0ca64c9cfae1695662",
            "6c4c17760a2f1c731c43301920577d09a5c785f089f96bac4097403174ca92c6",
        ))

    def test_step_preview_keeps_native_loop_order_and_anchor(self):
        from hashlib import sha256
        from adventure_studio.scumm_costume_tracks import preview_costume_step
        from adventure_studio.scumm_costume_view import read_costume_palette
        from test_scumm_costume_view import PALS

        palette = read_costume_palette(PALS)
        results = [preview_costume_step(PILOT, palette, slot, tick)
                   for slot, tick in ((WALK, 0), (WALK, 1), (WALK, 2), (GESTURE, 4))]
        self.assertTrue(all(anchor == (-12, -31) for _, anchor in results))
        self.assertEqual(tuple(sha256(image.tobytes()).hexdigest() for image, _ in results), (
            "d7029c2308e169d29bda8233430a3fc3403c89e1f28ecc0072b2be6a91f8f943",
            "ef0ba8ef877e5d408451c761261ddc95c8d0553aa65a6d0ca64c9cfae1695662",
            "d7029c2308e169d29bda8233430a3fc3403c89e1f28ecc0072b2be6a91f8f943",
            "6c4c17760a2f1c731c43301920577d09a5c785f089f96bac4097403174ca92c6",
        ))
        with self.assertRaisesRegex(ValueError, "Schrittnummer"):
            preview_costume_step(PILOT, palette, WALK, -1)

    def test_preview_length_uses_visible_steps_and_preserves_infinite_loop(self):
        from adventure_studio.scumm_costume_pose_session import costume_pose_length, select_costume_pose
        self.assertIsNone(costume_pose_length(select_costume_pose((), PILOT, WALK)))
        self.assertEqual(costume_pose_length(select_costume_pose((), PILOT, GESTURE)), 1)
        with self.assertRaisesRegex(ValueError, "nicht vorhanden"):
            select_costume_pose((), PILOT, 31)

    def test_native_commands_have_readable_labels_not_fake_picture_numbers(self):
        from adventure_studio.scumm_costume_tracks import costume_step_label
        self.assertEqual(tuple(map(costume_step_label, (0, 0x71, 0x78, 0x79, 0x7A, 0x7B, 0x7C))), (
            "Bild 0", "Figurenton 1", "Figurenton 8", "Ebene ausblenden", "Ebene einblenden",
            "Leeres Bild", "Animationszähler erhöhen",
        ))
        self.assertEqual(costume_step_label(0x7F), "Nicht unterstützter Animationsschritt")

    def test_rejects_missing_animation_and_offset_outside_command_table(self):
        from adventure_studio.scumm_costume_tracks import read_costume_tracks
        with self.assertRaisesRegex(ValueError, "nicht vorhanden"):
            read_costume_tracks(PILOT, 31)
        corrupted = bytearray(PILOT)
        position = 8 + int.from_bytes(PILOT[8 + 74 + 2 * WALK:8 + 76 + 2 * WALK], "little")
        corrupted[position+2:position+4] = b"\xff\x7f"
        with self.assertRaisesRegex(ValueError, "Kommando"):
            read_costume_tracks(bytes(corrupted), WALK)
