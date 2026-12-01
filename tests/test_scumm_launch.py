"""Validation tests for the experimental ScummVM launch probe."""

import tempfile
import unittest
from unittest.mock import patch
from subprocess import CompletedProcess
from pathlib import Path

from adventure_studio.scumm_launch import authored_item_center, close_rgb, colored_item_center, compare_frames, count_color_pixels, count_cyan_pixels, count_gold_pixels, count_green_pixels, door_center, door_pixels, open_door_center, visible_key_pixels, screenshot_frame, key_center, launch_smoke, parse_changed_pixels, parse_key_bounds, parse_srgb_pixel, should_retry_open_door_exit


class ScummLaunchTests(unittest.TestCase):
    def test_open_story_door_exit_retries_once_after_real_open_state(self):
        # The stock-ScummVM --puzzle-only story previously lacked the
        # retry already available to recipe games. Do not retry while
        # the door is closed, nor after the one permitted retry.
        self.assertTrue(should_retry_open_door_exit(40, already_retried=False))
        self.assertTrue(should_retry_open_door_exit(120, already_retried=False))
        self.assertFalse(should_retry_open_door_exit(39, already_retried=False))
        self.assertFalse(should_retry_open_door_exit(120, already_retried=True))
        self.assertFalse(should_retry_open_door_exit(-1, already_retried=False))
        self.assertFalse(should_retry_open_door_exit(True, already_retried=False))

    def test_door_helpers_accept_new_frame_names_without_allowlist_edits(self):
        folder = Path("/tmp/native-game")
        with patch("adventure_studio.scumm_launch.subprocess.run",
                   return_value=CompletedProcess([], 0, stdout="16x8+240+200", stderr="")) as run:
            for locate in (door_center, open_door_center):
                self.assertEqual(locate(folder, "stairs-after-load"), (440, 388))
                self.assertIn(str(folder / "scummvm-stairs-after-load.png"),
                              run.call_args.args[0])
        with patch("adventure_studio.scumm_launch.subprocess.run",
                   return_value=CompletedProcess(
                       [], 0, stdout=" 44: (60,220,90) #3CDC5A\n", stderr="")):
            self.assertEqual(door_pixels(folder, "new-room-return"), 44)
            self.assertEqual(visible_key_pixels(folder, "new-room-return"), 0)

    def test_screenshot_helper_rejects_unsafe_names_without_scenario_allowlist(self):
        self.assertEqual(screenshot_frame(Path("/tmp"), "room-2_after-save"),
                         Path("/tmp/scummvm-room-2_after-save.png"))
        for invalid in ("", "../outside", "/tmp/outside", "room/exit", "room.png", " with space", None):
            with self.subTest(frame=invalid), self.assertRaisesRegex(ValueError, "frame name"):
                screenshot_frame(Path("/tmp"), invalid)

    def test_authored_item_locator_keeps_tight_match_when_present(self):
        for inventory, bounds, center in (
                (False, "28x8+338+204", (544, 392)),
                (True, "32x32+104+44", (648, 560))):
            with self.subTest(inventory=inventory), patch(
                    "adventure_studio.scumm_launch.subprocess.run",
                    return_value=CompletedProcess([], 0, stdout=bounds, stderr="")) as run:
                self.assertEqual(authored_item_center(Path("/tmp"), "item", (225, 80, 180),
                                                      inventory=inventory), center)
                self.assertEqual(run.call_count, 1)
                self.assertEqual(run.call_args.args[0][6], "4%")

    def test_authored_item_locator_retries_empty_trim_in_both_viewports(self):
        for inventory, bounds, center in (
                (False, "28x8+338+204", (544, 392)),
                (True, "32x32+104+44", (648, 560))):
            with self.subTest(inventory=inventory), patch(
                    "adventure_studio.scumm_launch.subprocess.run",
                    side_effect=[CompletedProcess([], 0, stdout="1x1-1-1", stderr=""),
                                 CompletedProcess([], 0, stdout=bounds, stderr="")]) as run:
                self.assertEqual(authored_item_center(Path("/tmp"), "item", (225, 80, 180),
                                                      inventory=inventory), center)
                self.assertEqual([call.args[0][6] for call in run.call_args_list], ["4%", "8%"])

    def test_authored_item_locator_does_not_retry_malformed_or_outside_bounds(self):
        for inventory, invalid in ((False, "garbage"), (True, "garbage"),
                                   (False, "20x20+630+0"), (True, "32x32+104+60")):
            with self.subTest(inventory=inventory, bounds=invalid), patch(
                    "adventure_studio.scumm_launch.subprocess.run",
                    return_value=CompletedProcess([], 0, stdout=invalid, stderr="")) as run:
                with self.assertRaises(ValueError):
                    authored_item_center(Path("/tmp"), "item", (225, 80, 180), inventory=inventory)
                self.assertEqual(run.call_count, 1)

    def test_authored_item_locator_rejects_empty_both_searches(self):
        for inventory in (False, True):
            with self.subTest(inventory=inventory), patch(
                    "adventure_studio.scumm_launch.subprocess.run",
                    return_value=CompletedProcess([], 0, stdout="1x1-1-1", stderr="")) as run:
                with self.assertRaises(ValueError):
                    authored_item_center(Path("/tmp"), "item", (225, 80, 180), inventory=inventory)
                self.assertEqual(run.call_count, 2)

    def test_scrolling_probe_uses_manifest_color_instead_of_gold_for_auto_recipe(self):
        with tempfile.TemporaryDirectory() as tmp:
            with (patch("adventure_studio.scumm_launch.subprocess.run",
                        return_value=CompletedProcess([], 1, stderr="1200")),
                  patch("adventure_studio.scumm_launch.scene_pixel",
                        side_effect=[(70, 130, 190), (240, 175, 95)]),
                  patch("adventure_studio.scumm_launch.colored_item_pixels", return_value=240) as colors,
                  patch("adventure_studio.scumm_launch.visible_key_pixels",
                        side_effect=AssertionError("Should not require golden key"))):
                self.assertEqual(compare_frames(Path(tmp), initial_pickup_rgb=(225, 80, 180)), 1200)
                colors.assert_called_once_with(Path(tmp), "end", (225, 80, 180))

    def test_inventory_icon_locator_excludes_verbs_and_sentence_text(self):
        with patch("adventure_studio.scumm_launch.subprocess.run",
                   return_value=CompletedProcess([], 0, stdout="32x32+104+4", stderr="")) as run:
            self.assertEqual(colored_item_center(Path("/tmp"), "recipe-second", (225, 80, 180),
                                                 inventory=True), (648, 520))
            self.assertEqual(run.call_args.args[0][3], "304x80+528+500")

    def test_inventory_measurement_and_click_cover_both_rows(self):
        from adventure_studio.scumm_launch import colored_item_pixels
        # The lower row is at native Y180 (screen Y544), below the old crop.
        with patch("adventure_studio.scumm_launch.subprocess.run",
                   return_value=CompletedProcess([], 0, stdout="32x32+104+44", stderr="")) as run:
            self.assertEqual(colored_item_center(Path("/tmp"), "second-row", (225, 80, 180),
                                                 inventory=True), (648, 560))
            self.assertEqual(run.call_args.args[0][3], "304x80+528+500")
        with patch("adventure_studio.scumm_launch.subprocess.run",
                   return_value=CompletedProcess([], 0, stdout="120: (225,80,180) #E150B4", stderr="")) as run:
            self.assertEqual(colored_item_pixels(Path("/tmp"), "second-row", (225, 80, 180),
                                                 inventory=True), 120)
            self.assertEqual(run.call_args.args[0][3], "304x80+528+500")
        with patch("adventure_studio.scumm_launch.subprocess.run",
                   return_value=CompletedProcess([], 0, stdout="32x32+104+60", stderr="")):
            with self.assertRaisesRegex(ValueError, "outside fixed strip"):
                colored_item_center(Path("/tmp"), "outside", (225, 80, 180), inventory=True)

    def test_batched_inventory_markers_share_crop_and_color_tolerance(self):
        from PIL import Image, ImageDraw
        from adventure_studio.scumm_launch import inventory_marker_pixels

        markers = ((225, 80, 180), (255, 220, 75), (50, 180, 90))
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            frame = folder / "scummvm-icons.png"
            image = Image.new("RGB", (1024, 768), (0, 0, 0))
            draw = ImageDraw.Draw(image)
            draw.rectangle((528, 500, 535, 507), fill=(240, 65, 195))
            draw.rectangle((824, 572, 831, 579), fill=(240, 235, 60))
            # Just outside the tolerance and just outside the crop.
            draw.rectangle((600, 510, 607, 517), fill=(241, 80, 180))
            for point in ((527, 500), (528, 499), (832, 579), (831, 580), (536, 350)):
                draw.point(point, fill=markers[2])
            for mode in ("RGB", "P"):
                with self.subTest(mode=mode):
                    image.convert(mode, palette=Image.Palette.ADAPTIVE).save(frame)
                    self.assertEqual(inventory_marker_pixels(folder, "icons", markers), [64, 64, 0])
                    self.assertEqual(inventory_marker_pixels(folder, "icons", markers[::-1]), [0, 64, 64])
                    self.assertEqual(inventory_marker_pixels(folder, "icons", (markers[0], markers[0])), [64, 64])
            Image.new("RGB", (831, 580)).save(frame)
            with self.assertRaisesRegex(ValueError, "inventory viewport"):
                inventory_marker_pixels(folder, "icons", markers)
            Image.new("RGB", (832, 579)).save(frame)
            with self.assertRaisesRegex(ValueError, "inventory viewport"):
                inventory_marker_pixels(folder, "icons", markers)

    def test_batched_scene_markers_exclude_inventory_and_outside_scene(self):
        from PIL import Image, ImageDraw
        from adventure_studio.scumm_launch import scene_marker_pixels

        markers = ((225, 80, 180), (255, 220, 75), (50, 180, 90))
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            frame = folder / "scummvm-scene.png"
            image = Image.new("RGB", (1024, 768), (0, 0, 0))
            draw = ImageDraw.Draw(image)
            draw.rectangle((192, 184, 199, 191), fill=(240, 65, 195))
            draw.rectangle((824, 464, 831, 471), fill=(240, 235, 60))
            draw.rectangle((400, 300, 407, 307), fill=(241, 80, 180))
            for point in ((191, 184), (192, 183), (832, 471), (831, 472), (536, 504)):
                draw.point(point, fill=markers[2])
            for mode in ("RGB", "P"):
                with self.subTest(mode=mode):
                    image.convert(mode, palette=Image.Palette.ADAPTIVE).save(frame)
                    self.assertEqual(scene_marker_pixels(folder, "scene", markers), [64, 64, 0])
                    self.assertEqual(scene_marker_pixels(folder, "scene", markers[::-1]), [0, 64, 64])
            for size in ((831, 472), (832, 471)):
                Image.new("RGB", size).save(frame)
                with self.assertRaisesRegex(ValueError, "scene viewport"):
                    scene_marker_pixels(folder, "scene", markers)

    def test_batched_marker_counts_agree_with_legacy_rgb_histogram_parser(self):
        from PIL import Image, ImageDraw
        from adventure_studio.scumm_launch import inventory_marker_pixels, scene_marker_pixels

        markers = ((225, 80, 180), (255, 220, 75), (50, 180, 90))
        colors = ((225, 80, 180), (240, 65, 195), (241, 80, 180),
                  (240, 235, 60), (50, 180, 90))
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            frame = folder / "scummvm-parity.png"
            image = Image.new("RGB", (1024, 768))
            draw = ImageDraw.Draw(image)
            for region, measure in (((192, 184, 832, 472), scene_marker_pixels),
                                    ((528, 500, 832, 580), inventory_marker_pixels)):
                left, top, right, bottom = region
                for index, rgb in enumerate(colors):
                    draw.rectangle((left + index * 8, top, left + index * 8 + 7, top + 7),
                                   fill=rgb)
                image.save(frame)
                # Same RGB/count representation as the legacy histogram parser,
                # without requiring ImageMagick in the deterministic core job.
                histogram = "\n".join(f"{count}: ({r},{g},{b})"
                                      for count, (r, g, b) in image.crop(region).getcolors())
                expected = [count_color_pixels(histogram, marker) for marker in markers]
                self.assertEqual(expected, [128, 64, 64])
                self.assertEqual(measure(folder, "parity", markers), expected)

    def test_door_state_pixels_measure_both_states_in_one_scene(self):
        from PIL import Image, ImageDraw
        from adventure_studio.scumm_launch import door_state_pixels

        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            frame = folder / "scummvm-door.png"
            image = Image.new("RGB", (1024, 768))
            draw = ImageDraw.Draw(image)
            draw.rectangle((240, 384, 247, 391), fill=(75, 205, 105))
            draw.rectangle((256, 384, 263, 391), fill=(35, 235, 205))
            draw.rectangle((264, 384, 271, 391), fill=(76, 220, 90))
            draw.rectangle((536, 504, 567, 535), fill=(60, 220, 90))
            image.save(frame)
            with patch("adventure_studio.scumm_launch.subprocess.run",
                       side_effect=AssertionError("unexpected external process")):
                self.assertEqual(door_state_pixels(folder, "door"), [64, 64])
                draw.rectangle((240, 384, 247, 391), fill=(0, 0, 0))
                image.save(frame)
                self.assertEqual(door_state_pixels(folder, "door"), [0, 64])

    def test_inventory_marker_counts_distinguish_all_eight_slots(self):
        from PIL import Image, ImageDraw
        from adventure_studio.scumm_launch import inventory_slot_marker_pixels

        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            frame = folder / "scummvm-icons.png"
            rgb = (225, 80, 180)
            image = Image.new("RGB", (1024, 768), (0, 0, 0))
            draw = ImageDraw.Draw(image)
            # Same marker in verbs and scene must not count.
            draw.rectangle((330, 510, 350, 530), fill=rgb)
            draw.rectangle((536, 350, 568, 380), fill=rgb)
            image.save(frame)
            self.assertEqual(inventory_slot_marker_pixels(folder, "icons", rgb), [0] * 8)
            for index in range(8):
                x = 536 + (index % 4) * 80
                y = 504 + (index // 4) * 40
                draw.rectangle((x, y, x + 7, y + 7), fill=(240, 65, 195))
                image.save(frame)
                self.assertEqual(inventory_slot_marker_pixels(folder, "icons", rgb),
                                 [64] * (index + 1) + [0] * (7 - index))

    def test_key_click_geometry(self):
        self.assertEqual(parse_key_bounds("28x8+338+204"), (544, 392))
        for invalid in ("", "1x1-1+2", "20x20+630+0", "0x1+1+1"):
            with self.subTest(bounds=invalid), self.assertRaises(ValueError):
                parse_key_bounds(invalid)
    def test_retry_capture_frame_can_locate_key(self):
        with patch("adventure_studio.scumm_launch.subprocess.run",
                   return_value=CompletedProcess([], 0, stdout="28x8+338+204", stderr="")):
            self.assertEqual(key_center(Path("/tmp"), "pre-pickup-retry"), (544, 392))
    def test_key_pixel_histogram(self):
        histogram = "   250: (246,173,90) #F6AD5A srgb(246,173,90)\n   112: (255,222,74) #FFDE4A srgb(255,222,74)\n"
        self.assertEqual(count_gold_pixels(histogram), 112)
        self.assertEqual(count_gold_pixels(" 250: (246,173,90) #F6AD5A\n"), 0)
        self.assertEqual(count_color_pixels(" 90: (225,80,180) #E150B4\n", (225, 80, 180)), 90)
        self.assertEqual(count_color_pixels(" 90: (225,80,180) #E150B4\n", (255, 220, 75)), 0)

    def test_door_pixel_histogram(self):
        histogram = "  80: (60,220,90) #3CDC5A srgb(60,220,90)\n  90: (255,220,75) #FFDC4B srgb(255,220,75)\n"
        self.assertEqual(count_green_pixels(histogram), 80)
        self.assertEqual(count_green_pixels(" 80: (95,60,35) #5F3C23\n"), 0)
        self.assertEqual(count_cyan_pixels(" 80: (50,220,220) #32DCDC srgb(50,220,220)\n"), 80)
        self.assertEqual(count_cyan_pixels(histogram), 0)
    def test_color_marker_parser_and_tolerance(self):
        self.assertEqual(parse_srgb_pixel("srgb(65,129,189)"), (65, 129, 189))
        self.assertEqual(parse_srgb_pixel("gray(0)"), (0, 0, 0))
        self.assertTrue(close_rgb((65, 129, 189), (70, 130, 190)))
        self.assertTrue(close_rgb((246, 173, 90), (240, 175, 95)))
        self.assertFalse(close_rgb((65, 129, 189), (240, 175, 95)))
        for invalid in ("", "srgb(256,0,0)", "gray(256)", "srgb(1.5,2,3)", "rgb(1,2,3)"):
            with self.subTest(pixel=invalid), self.assertRaises(ValueError):
                parse_srgb_pixel(invalid)
    def test_absolute_error_metric_parser(self):
        self.assertEqual(parse_changed_pixels(" 12004 \n"), 12004)
        self.assertEqual(parse_changed_pixels("0"), 0)
        for invalid in ("", "120 (120)", "NaN", "-1", "12.3"):
            with self.subTest(metric=invalid), self.assertRaises(ValueError):
                parse_changed_pixels(invalid)
    def test_missing_fixture_rejected_before_launch(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            with self.assertRaisesRegex(ValueError, "Missing isolated"):
                launch_smoke(path, path / "out")

    def test_unbounded_duration_rejected_before_launch(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            (path / "tentacle.000").write_bytes(b"0")
            (path / "tentacle.001").write_bytes(b"1")
            with self.assertRaisesRegex(ValueError, "duration"):
                launch_smoke(path, path / "out", seconds=91)

    def test_goal_manifest_required_for_runtime_probe(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            (path / "tentacle.000").write_bytes(b"0")
            (path / "tentacle.001").write_bytes(b"1")
            with self.assertRaisesRegex(ValueError, "goal manifest"):
                launch_smoke(path, path / "out")

    def test_recipe_mode_requires_real_game_before_launch(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            with self.assertRaisesRegex(ValueError, "Missing isolated"):
                launch_smoke(path, path / "out", verify_recipe=True)

    def test_reverse_recipe_mode_requires_recipe_and_maps_cli_flag(self):
        from adventure_studio.scumm_launch import main
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with self.assertRaisesRegex(ValueError, "requires recipe mode"):
                launch_smoke(root, root / "out", reverse_recipe=True)
            with patch("sys.argv", ["scumm_launch", str(root), str(root / "out"),
                                    "--recipe-reverse-only"]):
                with patch("adventure_studio.scumm_launch.launch_smoke") as launch:
                    self.assertEqual(main(), 0)
                    self.assertTrue(launch.call_args.kwargs["verify_recipe"])
                    self.assertTrue(launch.call_args.kwargs["reverse_recipe"])
                    self.assertFalse(launch.call_args.kwargs["verify_return"])

    def test_four_recipe_mode_runs_full_gameplay_without_return(self):
        from adventure_studio.scumm_launch import main
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with patch("sys.argv", ["scumm_launch", str(root), str(root / "out"),
                                    "--recipe-four-only"]):
                with patch("adventure_studio.scumm_launch.launch_smoke") as launch:
                    self.assertEqual(main(), 0)
                    self.assertTrue(launch.call_args.kwargs["verify_recipe"])
                    self.assertFalse(launch.call_args.kwargs["verify_return"])
                    self.assertFalse(launch.call_args.kwargs["reverse_recipe"])

    def test_automatic_recipe_mode_uses_planned_gameplay(self):
        from adventure_studio.scumm_launch import main
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with self.assertRaisesRegex(ValueError, "requires recipe mode"):
                launch_smoke(root, root / "out", auto_recipe=True)
            with patch("sys.argv", ["scumm_launch", str(root), str(root / "out"),
                                    "--recipe-auto-only"]):
                with patch("adventure_studio.scumm_launch.launch_smoke") as launch:
                    self.assertEqual(main(), 0)
                    self.assertTrue(launch.call_args.kwargs["verify_recipe"])
                    self.assertTrue(launch.call_args.kwargs["auto_recipe"])
                    self.assertFalse(launch.call_args.kwargs["verify_return"])

    def test_custom_scene_readiness_requires_isolated_static_scene(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            for options in ({}, {"scene_only": True}, {"verify_chain": True, "allow_static_scene": True}):
                with self.subTest(options=options), self.assertRaisesRegex(ValueError, "isolated static scene"):
                    launch_smoke(path, path / "out", scene_ready_rgb=(175, 37, 210), **options)
            with self.assertRaisesRegex(ValueError, "Missing isolated"):
                launch_smoke(path, path / "out", scene_only=True, allow_static_scene=True,
                             scene_ready_rgb=(175, 37, 210))

    def test_static_scene_exception_requires_full_chain_verification(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
        with self.assertRaisesRegex(ValueError, "requires a chain or isolated scene fixture"):
                launch_smoke(path, path / "out", allow_static_scene=True)


if __name__ == "__main__":
    unittest.main()

