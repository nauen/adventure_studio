"""R06 moving-actor native evidence must reject stationary camera-only footage."""
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from adventure_studio.scumm_project import parse_document

from adventure_studio.scumm_four_mask_camera_probe import (
    verify_moving_actor_crosses_four_masks,
    _author_project,
    verify_moving_actor_native_occlusion,
    measure_native_costume_at_control_positions,
)


def frame(seconds, world_x, camera_x):
    return {"seconds": seconds, "world_x": world_x, "camera_x": camera_x}


class MovingActorEvidenceTests(unittest.TestCase):
    def test_four_plane_native_controls_are_independent(self):
        positions = [170, 245, 345, 435, 530]
        control = [
            dict(frame=i, seconds=i, camera_x=160, world_x=x,
                 actor_dark_pixels=300)
            for i, x in enumerate(positions)
        ]
        masked = [dict(row, actor_dark_pixels=0) for row in control]
        wrong = {plane: [dict(row, actor_dark_pixels=300)
                         for row in control] for plane in range(1, 5)}
        result = verify_moving_actor_native_occlusion(control, masked, wrong)
        self.assertEqual(set(result["per_plane"]),
                         {"ZP01", "ZP02", "ZP03", "ZP04"})
        wrong[3][3]["actor_dark_pixels"] = 0
        with self.assertRaisesRegex(RuntimeError, "ZP03"):
            verify_moving_actor_native_occlusion(control, masked, wrong)

    def test_native_samples_align_after_independent_startup_delay(self):
        from PIL import Image, ImageDraw

        control = [
            dict(frame="control-a", seconds=7.3, camera_x=160, world_x=184,
                 actor_dark_pixels=300),
            dict(frame="control-b", seconds=7.5, camera_x=160, world_x=196,
                 actor_dark_pixels=300),
        ]
        with TemporaryDirectory() as temporary:
            directory = Path(temporary)
            entries = []
            for name, seconds, visible, world_x in (
                    ("loading", 0.2, False, 184),
                    ("a", 1.1, True, 184),
                    ("b", 1.3, True, 196)):
                image = Image.new("RGB", (1024, 768),
                                  (70, 130, 190) if visible else (0, 0, 0))
                if visible:
                    center = 192 + 2 * world_x
                    ImageDraw.Draw(image).rectangle(
                        (center - 5, 310, center + 5, 340), fill=(0, 0, 0))
                image.save(directory / f"scummvm-{name}.png")
                entries.append({"frame": name, "elapsed_seconds": seconds})
            (directory / "camera-frame-times.json").write_text(
                json.dumps(entries), encoding="utf-8")
            rows = measure_native_costume_at_control_positions(
                directory, control, control_scene_start=7.3)
            self.assertEqual([row["frame"] for row in rows], ["a", "b"])
            self.assertAlmostEqual(rows[1]["seconds"], 7.5)
            self.assertEqual(rows[0]["capture_seconds"], 1.1)
            self.assertEqual([row["world_x"] for row in rows], [184, 196])
            self.assertTrue(all(row["actor_dark_pixels"] >= 100 for row in rows))

    def test_product_authoring_preserves_native_walk_and_four_masks(self):
        with TemporaryDirectory() as temporary:
            project, masks, _ = _author_project(
                Path(temporary), 1, "masked", 170, moving_actor=True)
            room = next(room for room in parse_document(project).rooms
                        if room.name == "Harbor")
            self.assertEqual(room.demo_walk_to_x, 535)
            self.assertEqual(room.ego_start_x, 170)
            self.assertEqual(masks, [0, 1, 2, 3, 4])
            self.assertEqual(len(room.zplanes), 4)
            self.assertEqual(len(room.walkboxes), 5)
            self.assertEqual(
                [cue.operation for cue in room.camera_cues],
                ["set", "follow_ego", "hold", "pan", "wait",
                 "hold", "pan", "wait"])
            from adventure_studio.scumm_assets import scummc_room_source
            source = scummc_room_source(room)
            self.assertLess(
                source.index("walkActorTo(VAR_EGO, 535, 100);"),
                source.index("panCameraTo(480);"))

    def test_native_walk_is_emitted_once_with_camera_cues(self):
        with TemporaryDirectory() as temporary:
            project, _, _ = _author_project(
                Path(temporary), 2, "transparent", 170, moving_actor=True)
            room = next(room for room in parse_document(project).rooms
                        if room.name == "Harbor")
            from adventure_studio.scumm_assets import scummc_room_source
            source = scummc_room_source(room)
            self.assertEqual(source.count("walkActorTo(VAR_EGO, 535, 100);"), 1)
            self.assertLess(
                source.index("walkActorTo(VAR_EGO, 535, 100);"),
                source.index("delay(600);"))
            self.assertLess(
                source.index("walkActorTo(VAR_EGO, 535, 100);"),
                source.index("waitForCamera();"))

    def test_observed_four_zones_and_camera_return(self):
        rows = [frame(0, 170, 160), frame(1, 245, 210),
                frame(2, 345, 320), frame(3, 435, 430),
                frame(4, 530, 480), frame(5, 535, 380),
                frame(6, 535, 160)]
        result = verify_moving_actor_crosses_four_masks(rows)
        self.assertTrue(result["native_moving_actor_four_mask_path_observed"])
        self.assertEqual([x["zplane"] for x in result["visited_zplanes"]],
                         [1, 2, 3, 4])

    def test_camera_return_is_observable_after_actor_leaves_viewport(self):
        actor = [frame(0, 170, 160), frame(1, 245, 210),
                 frame(2, 345, 320), frame(3, 435, 430),
                 frame(4, 530, 480)]
        camera = [frame(0, 170, 160), frame(4, 530, 480),
                  frame(5, 535, 380), frame(6, 535, 160)]
        result = verify_moving_actor_crosses_four_masks(actor, camera)
        self.assertTrue(result["native_moving_actor_four_mask_path_observed"])

    def test_stationary_actor_is_not_walking(self):
        rows = [frame(0, 240, 160), frame(1, 240, 480),
                frame(2, 240, 160)]
        with self.assertRaisesRegex(RuntimeError, "never entered"):
            verify_moving_actor_crosses_four_masks(rows)

    def test_no_camera_return_is_not_native_completion(self):
        rows = [frame(0, 170, 160), frame(1, 245, 210),
                frame(2, 345, 320), frame(3, 435, 430),
                frame(4, 530, 480)]
        with self.assertRaisesRegex(RuntimeError, "did not complete"):
            verify_moving_actor_crosses_four_masks(rows)


if __name__ == "__main__":
    unittest.main()
