import tempfile
import unittest
from pathlib import Path

from adventure_studio.scumm_dialogue_probe import (detect_answer_transition,
                                                   detect_gesture_return, initial_dialogue_ready,
                                                   _speech_ink)
from adventure_studio.scumm_four_facing_probe import observe_facing_order
from adventure_studio.scumm_speaking_sequence_probe import (observed_speaking_change,
                                                           observed_independent_line_pairs)


class DialogueProbeTests(unittest.TestCase):
    def test_lighthouse_return_dialogue_requires_visible_actor_before_click(self):
        from PIL import Image, ImageDraw
        from adventure_studio.scumm_dialogue_probe import _lighthouse_dialogue_actor_center

        rgb = (195, 40, 45)
        region = (192, 184, 832, 472)
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            frame = output / "scummvm-return.png"
            image = Image.new("RGB", (1024, 768), (65, 129, 189))
            draw = ImageDraw.Draw(image)
            # The loaded ending in 46961361875 captured a partial room
            # transition: 872 body pixels, versus 1924 after arrival.
            draw.rectangle((492, 396, 535, 415), fill=rgb)
            image.save(frame)
            self.assertIsNone(_lighthouse_dialogue_actor_center(output, "return", rgb, region))
            draw.rectangle((492, 396, 535, 415), fill=(65, 129, 189))
            draw.rectangle((502, 390, 553, 426), fill=rgb)
            image.save(frame)
            self.assertEqual(_lighthouse_dialogue_actor_center(output, "return", rgb, region),
                             (527, 408))
            # A second equally sized disconnected component is ambiguous.
            draw.rectangle((600, 390, 651, 426), fill=rgb)
            image.save(frame)
            self.assertIsNone(_lighthouse_dialogue_actor_center(output, "return", rgb, region))

    def test_lighthouse_legacy_marker_uses_door_anchored_world_position(self):
        from PIL import Image, ImageDraw
        from types import SimpleNamespace
        from adventure_studio.scumm_dialogue_probe import lighthouse_legacy_marker_pixels

        harbor = SimpleNamespace(hotspots=(
            SimpleNamespace(id="Door", x=240, y=100, width=16, height=16),
            SimpleNamespace(id="HarborMaster", x=185, y=110, width=16, height=16),
        ))
        with tempfile.TemporaryDirectory() as directory:
            frame = Path(directory) / "return.png"
            image = Image.new("RGB", (1024, 768), (65, 129, 189))
            draw = ImageDraw.Draw(image)
            # Original return frame: 128 purple pixels below room content.
            draw.rectangle((386, 456, 389, 471), fill=(123, 68, 180))
            draw.rectangle((394, 456, 397, 471), fill=(123, 68, 180))
            for shift, rgb in ((0, (50, 220, 220)), (64, (60, 220, 90))):
                draw.rectangle((672-shift, 384, 703-shift, 415), fill=rgb)
                image.save(frame)
                self.assertEqual(lighthouse_legacy_marker_pixels(frame, harbor), 0)
                draw.rectangle((562-shift, 404, 593-shift, 435), fill=(123, 68, 180))
                image.save(frame)
                self.assertEqual(lighthouse_legacy_marker_pixels(frame, harbor), 1024)
                draw.rectangle((562-shift, 404, 593-shift, 435), fill=(65, 129, 189))
                draw.rectangle((672-shift, 384, 703-shift, 415), fill=(65, 129, 189))
            image.save(frame)
            with self.assertRaisesRegex(ValueError, "door marker"):
                lighthouse_legacy_marker_pixels(frame, harbor)

    def test_terminal_visible_with_real_consequence_caption_occlusion(self):
        from adventure_studio.scumm_dialogue_probe import professor_terminal_visible
        self.assertTrue(professor_terminal_visible(True, 536, 0))
        self.assertFalse(professor_terminal_visible(True, 511, 0))
        self.assertFalse(professor_terminal_visible(True, 536, 10))
        self.assertTrue(professor_terminal_visible(False, 0, 784))
        self.assertFalse(professor_terminal_visible(False, 536, 0))

    def test_laboratory_backdrop_survives_ego_over_old_room_sample(self):
        from PIL import Image, ImageDraw
        from adventure_studio.scumm_dialogue_probe import professor_laboratory_visible
        with tempfile.TemporaryDirectory() as directory:
            frame = Path(directory) / "lab.png"
            image = Image.new("RGB", (1024, 768), (106, 145, 98))
            ImageDraw.Draw(image).rectangle((695, 254, 744, 324), fill=(0, 0, 0))
            image.save(frame)
            self.assertTrue(professor_laboratory_visible(frame))
            image.paste((123, 68, 180), (192, 184, 832, 472))
            image.save(frame)
            self.assertFalse(professor_laboratory_visible(frame))

    def test_archive_caption_excludes_observed_ego_motion_below_caption_zone(self):
        from adventure_studio.scumm_dialogue_probe import archive_caption_ink
        # Both erroneous archive caption frames in 46664193178 counted
        # black Ego silhouette pixels at screen X238..253, Y330..343.
        ego_motion = {(x, y) for x in range(238, 254) for y in range(330, 344)}
        speech = {(x, y) for x in range(490, 570) for y in range(286, 302)}
        self.assertEqual(archive_caption_ink(ego_motion), set())
        self.assertEqual(archive_caption_ink(ego_motion | speech), speech)

    def test_terminal_push_clears_cursor_without_another_game_click(self):
        from unittest.mock import patch, call
        from adventure_studio.scumm_dialogue_probe import _push_terminal
        with patch("adventure_studio.scumm_dialogue_probe._click") as click, \
                patch("adventure_studio.scumm_dialogue_probe._run") as command, \
                patch("adventure_studio.scumm_dialogue_probe.time.sleep") as sleep:
            _push_terminal(768, 328)
        self.assertEqual(click.call_args_list, [call(392, 524), call(768, 328)])
        # Move off the terminal inside the game viewport. At the outer
        # black border stock ScummVM can leave the software cursor visible.
        self.assertEqual(command.call_args_list, [call(["xdotool", "mousemove", "--sync", "210", "200"])])
        self.assertEqual(sleep.call_count, 2)

    def test_professor_consequence_requires_glyphs_outside_terminal_markers(self):
        from adventure_studio.scumm_dialogue_probe import terminal_caption_delta
        terminal_regions = ((560, 312, 592, 344), (752, 312, 784, 344))
        baseline = {(300, 240)}
        background_reveal = {(x, y) for x in range(752, 784) for y in range(312, 344)}
        speech = {(x, 280) for x in range(500, 550)}
        self.assertEqual(terminal_caption_delta(baseline | background_reveal,
                                                 baseline, terminal_regions), set())
        self.assertEqual(terminal_caption_delta(baseline | background_reveal | speech,
                                                 baseline, terminal_regions), speech)

    def test_native_walk_click_moves_pointer_before_sending_actual_click(self):
        from unittest.mock import patch, call
        from adventure_studio.scumm_dialogue_probe import _walk_click
        with patch("adventure_studio.scumm_dialogue_probe._run") as command:
            _walk_click(768, 400)
        self.assertEqual(command.call_args_list, [
            call(["xdotool", "key", "w"]),
            call(["xdotool", "mousemove", "768", "400", "sleep", "0.15", "click", "1"], timeout=5),
        ])

    def test_lighthouse_caption_includes_four_wrapped_rows_above_actor_feet(self):
        from PIL import Image, ImageDraw
        from types import SimpleNamespace
        from adventure_studio.scumm_dialogue_probe import lighthouse_caption_ink

        harbor = SimpleNamespace(name="Harbor", palette=((0, 0, 0),) * 15 + ((211, 210, 198),))
        with tempfile.TemporaryDirectory() as directory:
            frame = Path(directory) / "caption.png"
            image = Image.new("RGB", (1024, 768), (65, 129, 189))
            draw = ImageDraw.Draw(image)
            draw.rectangle((262, 262, 311, 395), fill=(213, 210, 197))
            image.save(frame)
            baseline = lighthouse_caption_ink(frame, harbor)
            # Native evidence: greeting spans Y286..397, success only
            # Y286..333. Preserve the two lower greeting rows without
            # counting the costume/verb GUI below the speech area.
            rows = ((286, 302), (318, 334), (350, 366), (382, 398))
            greeting = {(x, y) for top, bottom in rows
                        for x in range(530, 580) for y in range(top, bottom)}
            for top, bottom in rows:
                draw.rectangle((530, top, 579, bottom - 1), fill=(213, 210, 197))
            draw.rectangle((500, 400, 519, 409), fill=(213, 210, 197))
            image.save(frame)
            self.assertEqual(lighthouse_caption_ink(frame, harbor) - baseline, greeting)

    def test_lighthouse_npc_caption_uses_authored_palette_index_15(self):
        from PIL import Image, ImageDraw
        from types import SimpleNamespace
        from adventure_studio.scumm_dialogue_probe import lighthouse_caption_ink

        # Actual Harbor palette from the browser-exported native project
        # in 46656619598 (not the legacy fixture's black text).
        room = SimpleNamespace(name="Harbor", palette=((0, 0, 0),) * 15 + ((211, 210, 198),))
        with tempfile.TemporaryDirectory() as directory:
            baseline = Path(directory) / "baseline.png"
            caption = Path(directory) / "caption.png"
            image = Image.new("RGB", (1024, 768), (65, 129, 189))
            draw = ImageDraw.Draw(image)
            draw.rectangle((262, 270, 293, 320), fill=(211, 210, 198))
            image.save(baseline)
            draw.rectangle((460, 290, 479, 299), fill=(213, 211, 197))
            draw.rectangle((500, 400, 519, 409), fill=(211, 210, 198))
            image.save(caption)
            actual = lighthouse_caption_ink(caption, room) - lighthouse_caption_ink(baseline, room)
            self.assertEqual(actual, {(x, y) for x in range(460, 480) for y in range(290, 300)})
            self.assertFalse(_speech_ink(caption) - _speech_ink(baseline))

    def test_professor_palette_matches_authored_background_pixel_not_shared_index_zero(self):
        from types import SimpleNamespace
        from adventure_studio.scumm_dialogue_probe import professor_caption_color

        geometry = SimpleNamespace(room_width=320, room_height=200)
        rooms = (
            SimpleNamespace(name="Office", geometry=geometry,
                            pixels=bytes(320 * 200),
                            palette=((70, 130, 190),) + ((0, 0, 0),) * 14 + ((100, 72, 54),)),
            SimpleNamespace(name="Archive", geometry=geometry,
                            pixels=bytes([1]) * (320 * 200),
                            palette=((70, 130, 190), (120, 70, 180))),
        )
        self.assertEqual(professor_caption_color(rooms, (65, 129, 189)), (100, 72, 54))
        self.assertEqual(professor_caption_color(rooms, (120, 70, 180)), (0, 0, 0))
        with self.assertRaisesRegex(ValueError, "room marker"):
            professor_caption_color(rooms, (255, 255, 255))

    def test_professor_cli_passes_explicit_exported_project_source(self):
        from unittest.mock import patch
        from adventure_studio.scumm_dialogue_probe import main
        with patch("sys.argv", ["probe", "--professor", "/tmp/reference-game",
                                "/tmp/reference-evidence", "/tmp/reference-story/project.json"]), \
                patch("adventure_studio.scumm_dialogue_probe.run", return_value={"passed": True}) as replay:
            self.assertEqual(main(), 0)
            self.assertEqual(replay.call_args.kwargs["professor_project_path"],
                             Path("/tmp/reference-story/project.json"))

    def test_actor_measure_excludes_disconnected_ego_palette_pixels(self):
        from PIL import Image, ImageDraw
        from adventure_studio.scumm_dialogue_probe import actor_color_component
        from adventure_studio.scumm_station_probe import _measure_actor

        frame = Image.new("RGB", (1024, 768), (82, 105, 123))
        draw = ImageDraw.Draw(frame)
        # Reproduce the Station evidence: tiny same-colored Ego pixels
        # at x=304/312 and the genuine Robot body at x=748..787.
        draw.rectangle((304, 414, 305, 415), fill=(82, 194, 222))
        draw.rectangle((312, 418, 313, 419), fill=(82, 194, 222))
        draw.rectangle((748, 412, 787, 443), fill=(82, 194, 222))
        count, x = _measure_actor(frame, (192, 400, 832, 454), (85, 195, 220))
        self.assertEqual(count, 1280)
        self.assertAlmostEqual(x, 287.75)
        # Occlusion removes the entire robot, leaving only tiny noise.
        draw.rectangle((748, 412, 787, 443), fill=(82, 105, 123))
        self.assertLess(_measure_actor(frame, (192, 400, 832, 454), (85, 195, 220))[0], 10)
        # Assistant body must not share a bounding box with Ego's red pixels.
        draw.rectangle((406, 334, 409, 335), fill=(195, 40, 45))
        draw.rectangle((484, 388, 539, 427), fill=(195, 40, 45))
        self.assertEqual(actor_color_component(frame, (192, 184, 832, 472),
                                              (195, 40, 45), 20), (2240, (511.5, 407.5)))

    def test_lighthouse_preflight_failure_invalidates_previous_native_success(self):
        from adventure_studio.scumm_dialogue_probe import run

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            output = root / "gameplay"
            output.mkdir()
            report = output / "dialogue-report.json"
            report.write_text('{"passed": true}', encoding="utf-8")
            # Missing exported project fails before display or subprocess startup.
            with self.assertRaises(FileNotFoundError):
                run(root / "missing-game", output, reward_rgb=(255, 220, 75))
            self.assertFalse(report.exists())

    def test_new_native_manual_save_excludes_existing_and_automatic_slots(self):
        from adventure_studio.scumm_dialogue_probe import _new_manual_save

        with tempfile.TemporaryDirectory() as directory:
            saves = Path(directory)
            old = saves / "tentacle.s01"
            old.write_bytes(b"old")
            (saves / "tentacle.s00").write_bytes(b"autosave")
            (saves / "tentacle.c02").write_bytes(b"temporary")
            before = {old}
            self.assertIsNone(_new_manual_save(saves, before))
            new = saves / "tentacle.s07"
            new.touch()
            self.assertIsNone(_new_manual_save(saves, before))
            new.write_bytes(b"new")
            self.assertEqual(_new_manual_save(saves, before), new)
            (saves / "tentacle.s09").write_bytes(b"ambiguous")
            with self.assertRaisesRegex(RuntimeError, "multiple"):
                _new_manual_save(saves, before)

    def test_answer_menu_requires_both_sprite_markers_not_speech_or_npc(self):
        from PIL import Image, ImageDraw
        from adventure_studio.scumm_dialogue_probe import _answer_row_counts, _answer_row_visible

        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            image = Image.new("RGB", (1024, 768), (65, 129, 189))
            draw = ImageDraw.Draw(image)
            # Actual nested failure showed magenta speech, not menu sprites.
            draw.rectangle((444, 285, 667, 302), fill=(230, 80, 180))
            # NPC sprite also overlaps the Y=100 band, but is not an option.
            draw.rectangle((560, 404, 591, 435), fill=(230, 80, 180))
            draw.rectangle((562, 406, 589, 433), fill=(255, 222, 74))
            frame = output / "scummvm-frame.png"
            image.save(frame)
            self.assertEqual(_answer_row_counts(output, "frame", 120), ((0, 0), (0, 0)))
            self.assertFalse(_answer_row_visible(_answer_row_counts(output, "frame", 100)))
            for index, x in enumerate((672, 720)):
                draw.rectangle((x, 424, x + 31, 455), fill=(230, 80, 180))
                draw.rectangle((x + 2, 426, x + 29, 453), fill=(255, 222, 74))
                image.save(frame)
                self.assertEqual(_answer_row_visible(_answer_row_counts(output, "frame", 120)),
                                 index == 1)
            self.assertEqual(_answer_row_counts(output, "frame", 100), ((0, 0), (0, 0)))
            # Magenta-only pixels inside the other row are not a second menu.
            draw.rectangle((672, 384, 703, 415), fill=(230, 80, 180))
            draw.rectangle((720, 384, 751, 415), fill=(230, 80, 180))
            image.save(frame)
            self.assertFalse(_answer_row_visible(_answer_row_counts(output, "frame", 100)))

    def test_professor_caption_uses_native_magenta_not_black_or_answer_sprites(self):
        from PIL import Image, ImageDraw
        from adventure_studio.scumm_dialogue_probe import _professor_speech_ink
        with tempfile.TemporaryDirectory() as directory:
            frame = Path(directory) / "caption.png"
            image = Image.new("RGB", (1024, 768), (65, 129, 189))
            draw = ImageDraw.Draw(image)
            draw.rectangle((672, 424, 703, 455), fill=(230, 80, 180))
            draw.rectangle((300, 240, 329, 259), fill=(0, 0, 0))
            image.save(frame)
            self.assertEqual(_professor_speech_ink(frame), set())
            draw.rectangle((480, 250, 499, 259), fill=(230, 80, 180))
            image.save(frame)
            self.assertEqual(len(_professor_speech_ink(frame)), 200)
            # NPC initActor defaults to palette index 15, not the Ego color.
            draw.rectangle((380, 250, 399, 259), fill=(98, 72, 57))
            image.save(frame)
            self.assertEqual(len(_professor_speech_ink(frame, (100, 72, 54))), 400)
            self.assertEqual(len(_professor_speech_ink(frame)), 200)

    def test_speech_ink_includes_positioned_wrapped_caption_not_ego_or_verbs(self):
        from PIL import Image, ImageDraw

        with tempfile.TemporaryDirectory() as directory:
            frame = Path(directory) / "frame.png"
            image = Image.new("RGB", (1024, 768), (70, 130, 190))
            draw = ImageDraw.Draw(image)
            draw.rectangle((528, 346, 583, 410), fill=(0, 0, 0))
            draw.rectangle((215, 500, 300, 560), fill=(0, 0, 0))
            image.save(frame)
            self.assertEqual(_speech_ink(frame), set())
            # The old Y184..215 strip misses both lines of the new caption.
            draw.rectangle((674, 226, 683, 241), fill=(0, 0, 0))
            draw.rectangle((674, 322, 683, 337), fill=(0, 0, 0))
            image.save(frame)
            ink = _speech_ink(frame)
            self.assertEqual(len(ink), 320)
            self.assertIn((674, 337), ink)
            self.assertNotIn((528, 346), ink)

    def test_speech_ink_rejects_truncated_viewport_instead_of_counting_black_padding(self):
        from PIL import Image, ImageDraw

        with tempfile.TemporaryDirectory() as directory:
            frame = Path(directory) / "frame.png"
            # A full caption region needs x=192..831 and y=184..343.
            # Pillow pads outside-image crop pixels with black.
            for size in ((831, 768), (1024, 343), (700, 300)):
                with self.subTest(size=size):
                    Image.new("RGB", size, (70, 130, 190)).save(frame)
                    with self.assertRaisesRegex(ValueError, "speech viewport"):
                        _speech_ink(frame)
            exact = Image.new("RGB", (832, 344), (70, 130, 190))
            draw = ImageDraw.Draw(exact)
            draw.point((831, 343), fill=(0, 0, 0))
            exact.save(frame)
            self.assertEqual(_speech_ink(frame), {(831, 343)})

    def test_workshop_arrival_measures_ego_in_world_coordinates(self):
        from PIL import Image, ImageDraw
        from adventure_studio.scumm_dialogue_probe import _fixed_room_ego_x, _fixed_room_ego_position

        with tempfile.TemporaryDirectory() as directory:
            frame = Path(directory) / "arrival.png"
            image = Image.new("RGB", (1024, 768), (120, 70, 180))
            draw = ImageDraw.Draw(image)
            draw.rectangle((0, 0, 200, 200), fill=(0, 0, 0))
            draw.rectangle((300, 500, 400, 560), fill=(0, 0, 0))
            image.save(frame)
            self.assertIsNone(_fixed_room_ego_x(frame))
            self.assertEqual(_fixed_room_ego_position(frame), (None, None))
            draw.rectangle((389, 346, 409, 410), fill=(0, 0, 0))
            image.save(frame)
            self.assertEqual(_fixed_room_ego_x(frame), 103.5)
            self.assertEqual(_fixed_room_ego_position(frame), (103.5, 113.0))

    def test_lantern_switch_approach_requires_the_actual_target_position(self):
        from PIL import Image, ImageDraw
        from adventure_studio.scumm_dialogue_probe import lighthouse_switch_arrived
        with tempfile.TemporaryDirectory() as directory:
            frame = Path(directory) / "switch.png"
            # Original 46942577552 lamp-blocked frame still had Ego at
            # X172.5/Y100.5, far from the switch at X224/Y100.
            image = Image.new("RGB", (1024, 768), (40, 45, 75))
            ImageDraw.Draw(image).rectangle((527, 346, 547, 385), fill=(0, 0, 0))
            image.save(frame)
            self.assertFalse(lighthouse_switch_arrived(frame, (224, 100)))
            image = Image.new("RGB", (1024, 768), (40, 45, 75))
            ImageDraw.Draw(image).rectangle((630, 346, 650, 385), fill=(0, 0, 0))
            image.save(frame)
            self.assertTrue(lighthouse_switch_arrived(frame, (224, 100)))
            self.assertFalse(lighthouse_switch_arrived(frame, (224, 130)))

    def test_lantern_perspective_measures_position_and_unclipped_silhouette(self):
        from PIL import Image, ImageDraw
        from adventure_studio.scumm_dialogue_probe import _lantern_ego_measure

        with tempfile.TemporaryDirectory() as directory:
            frame = Path(directory) / "lantern.png"
            image = Image.new("RGB", (1024, 768), (40, 45, 75))
            draw = ImageDraw.Draw(image)
            draw.rectangle((0, 0, 200, 200), fill=(0, 0, 0))
            draw.rectangle((300, 500, 400, 560), fill=(0, 0, 0))
            image.save(frame)
            self.assertEqual(_lantern_ego_measure(frame), (0, None, None))
            draw.rectangle((342, 340, 362, 383), fill=(0, 0, 0))
            image.save(frame)
            self.assertEqual(_lantern_ego_measure(frame), (924, 80, 99.5))
            # The real 46936379718 scaled costume has 284 black pixels
            # plus 108 other body-color pixels. Do not lose the latter.
            image = Image.new("RGB", (1024, 768), (41, 44, 74))
            draw = ImageDraw.Draw(image)
            draw.rectangle((192, 456, 831, 471), fill=(65, 60, 65))
            draw.rectangle((344, 340, 363, 353), fill=(0, 0, 0))
            draw.rectangle((344, 354, 363, 358), fill=(49, 48, 65))
            draw.rectangle((344, 359, 355, 359), fill=(213, 165, 123))
            image.save(frame)
            self.assertEqual(_lantern_ego_measure(frame), (392, 80.5, 87.5))

    def test_speaking_sequence_detects_both_frames_without_assuming_cycle_phase(self):
        baseline = (0, 0, 0, 0)
        self.assertTrue(observed_speaking_change(
            baseline, [(0, 0, 0, 0), (64, 0, 0, 0), (0, 64, 0, 0)]))
        self.assertTrue(observed_speaking_change(
            baseline, [(0, 64, 0, 0), (64, 0, 0, 0)]))
        self.assertFalse(observed_speaking_change(baseline, [(64, 0, 0, 0)]))
        self.assertEqual(observed_independent_line_pairs(
            baseline, [(0, 64, 0, 0), (64, 0, 0, 0),
                       (0, 0, 0, 64), (0, 0, 64, 0)]),
            ("red", "green", "blue", "yellow"))
        self.assertEqual(observed_independent_line_pairs(
            baseline, [(0, 64, 0, 0), (0, 0, 64, 0), (64, 0, 0, 0)]),
            ("green",))

    def test_four_native_direction_colors_must_appear_in_order(self):
        baseline = (0, 0, 0, 0)
        observations = [(0, 0, 0, 0), (80, 0, 0, 0), (0, 80, 0, 0),
                        (0, 0, 80, 0), (0, 0, 0, 80)]
        self.assertEqual(observe_facing_order(baseline, observations), ("N", "E", "S", "W"))
        self.assertEqual(observe_facing_order(baseline, observations[:3]), ("N", "E"))
        with self.assertRaisesRegex(ValueError, "skipped N"):
            observe_facing_order(baseline, [(0, 80, 0, 0)])

    def test_waits_for_actor_after_background_renders(self):
        self.assertFalse(initial_dialogue_ready(False, 0, 0))
        self.assertFalse(initial_dialogue_ready(True, 0, 0))
        self.assertFalse(initial_dialogue_ready(True, 39, 0))
        self.assertFalse(initial_dialogue_ready(True, 50, 10))
        self.assertTrue(initial_dialogue_ready(True, 40, 0))

    def test_requires_absent_then_visible_then_absent(self):
        self.assertTrue(detect_answer_transition(0, 250, 0))
        for counts in ((30, 250, 0), (0, 20, 0), (0, 250, 100)):
            with self.subTest(counts=counts):
                self.assertFalse(detect_answer_transition(*counts))

    def test_rejects_invalid_counts(self):
        for counts in ((True, 200, 0), (-1, 200, 0), (0, 200, 0.1)):
            with self.subTest(counts=counts), self.assertRaises(ValueError):
                detect_answer_transition(*counts)

    def test_gesture_return_uses_stationary_color_baseline(self):
        self.assertTrue(detect_gesture_return(28, [12] * 6))
        self.assertFalse(detect_gesture_return(12, [12] * 6))
        self.assertFalse(detect_gesture_return(13, [12] * 6))
        self.assertFalse(detect_gesture_return(26, [12] * 6))
        self.assertFalse(detect_gesture_return(28, [12, 12, 13, 12, 12, 12]))
        with self.assertRaises(ValueError):
            detect_gesture_return(28, [12] * 5)


if __name__ == "__main__":
    unittest.main()

