"""Measure the moved corridor in the exact Lighthouse browser export."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import time

from adventure_studio.scumm_assets import _native_box_file
from adventure_studio.scumm_dialogue_probe import _capture, _fixed_room_ego_position, _run, _walk_click, run
from adventure_studio.scumm_lighthouse_walkbox_exchange_probe import verify_linked_room
from adventure_studio.scumm_project import parse_document
from check_v6_named_native_inspection import extract


def observe(output, process):
    readings = {}
    for label, x, y, expected_y in (("translated-side", 44, 128, 128),
                                    ("former-upper-edge", 110, 82, 90),
                                    ("translated-main", 124, 120, 120)):
        _walk_click(192 + 2 * x, 184 + 2 * y)
        _run(["xdotool", "mousemove", "10", "10"])
        stable = 0
        until = time.monotonic() + 14
        while time.monotonic() < until:
            assert process.poll() is None, "ScummVM stopped before observing the moved corridor"
            _capture(output, label)
            actual_x, actual_y = _fixed_room_ego_position(output / f"scummvm-{label}.png")
            landed = (actual_x is not None and actual_y is not None
                      and abs(actual_x - x) <= 6 and abs(actual_y - expected_y) <= 5)
            stable = stable + 1 if landed else 0
            if stable >= 5:
                readings[label] = [actual_x, actual_y]
                break
            time.sleep(.15)
        else:
            raise AssertionError(f"{label} never settled at ({x}, {expected_y}): ({actual_x}, {actual_y})")
    return readings


def verify(output):
    archive = output / "430.zip"
    assert archive.read_bytes() == (output / "1440.zip").read_bytes()
    game = extract(archive, output / "game")
    project = parse_document((game / "project.json").read_text())
    room = next(room for room in project.rooms if room.name == "Workshop")
    assert tuple(box.corners[0] for box in room.walkboxes) == ((68, 90), (20, 90))
    native_resources = verify_linked_room((game / "tentacle.001").read_bytes(), _native_box_file(room))
    playback = run(game, output / "gameplay", reward_rgb=(255, 220, 75),
                   bound_actor_rgb=(195, 40, 45), bound_actor_region=(192, 184, 832, 472),
                   workshop_boundary_x=20, workshop_observer=observe)
    assert playback["passed"] and playback["uninterrupted_native_ending_exit_code"] == 0
    assert playback["loaded_native_ending_exit_code"] == 0
    (output / "native-walkbox-group-move.json").write_text(json.dumps({
        "passed": True, "resources": native_resources,
        "workshop_boundary": playback["native_workshop_boundary_x"],
        "positions": playback["workshop_action_observation"],
        "both_endings_passed": True, "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
        "linked_sha256": {file.name: sha256(file.read_bytes()).hexdigest() for file in game.glob("tentacle.*")},
    }, indent=2) + "\n")


if __name__ == "__main__":
    verify(Path(sys.argv[1]))
