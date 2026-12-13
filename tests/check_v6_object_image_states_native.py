"""Replay the same Studio export and observe the fourth image in stock ScummVM."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from PIL import ImageGrab

from adventure_studio.scumm_station_probe import PANELS, close_rgb, run
from replay_station_cue_capture import VERBS
from check_v6_named_native_inspection import extract
from check_v6_object_image_states_browser import get_object


def native(browser, output):
    output.mkdir(parents=True, exist_ok=True)
    desktop = browser / "1440.zip"  # desktop-only stock replay
    mobile = desktop
    game = extract(mobile, output / "game")
    _, _, room, hotspot = get_object(browser / "saved.studio.json")
    state = hotspot.image_state(4)
    colors = {room.palette[index] for index in state.pixels}
    assert len(colors) == 1
    color = colors.pop()
    def observe(folder, process):
        def frame():
            assert process.poll() is None
            return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
        def ink(image):
            # Center of the room window; avoid GUI colors. Compare to the
            # same fixed rectangle before and after the object changes.
            pixels = image.crop(PANELS["status"][1]).getcolors(2048)
            return sum(n for n, rgb in pixels if close_rgb(rgb, color, 8))
        def act(verb):
            subprocess.run(["xdotool", "mousemove", *map(str, VERBS[verb]), "sleep", ".15", "click", "1",
                            "sleep", ".23", "mousemove", *map(str, PANELS["status"][2]), "sleep", ".15",
                            "click", "1", "mousemove", "10", "10"], check=True, timeout=5)
        def until(name, condition):
            for _ in range(130):
                image = frame()
                value = ink(image)
                if condition(value):
                    image.save(folder / f"scummvm-{name}.png")
                    return value
                time.sleep(.075)
            frame().save(folder / f"scummvm-{name}-missing.png")
            raise AssertionError(f"Object image not observed: {name}")
        initial = frame()
        initial.save(folder / "scummvm-original-image.png")
        baseline = ink(initial)
        act("Open")
        fourth = until("fourth-image", lambda value: value >= baseline + 200)
        act("Close")
        restored = until("restored-image", lambda value: abs(value - baseline) <= 24)
        return {"baseline_pixels": baseline, "fourth_state_pixels": fourth, "restored_pixels": restored,
                "matched_palette_color": color}
    result = run(game, output / "object", game / "project.json", service_observer=observe, service_check_only=True)
    assert result["service_check_passed"]
    reference = run(game, output / "reference", game / "project.json")
    assert reference["passed"] and reference["native_both_endings_same_visible_consequence"]
    assert reference["native_checkpoint_unchanged"]
    (output / "object-image-states.json").write_text(json.dumps({
        **result["service_observation"], "browser_evidence": "desktop-only", "both_endings_passed": True, "checkpoint_unchanged": True,
        "archive_sha256": sha256(mobile.read_bytes()).hexdigest(),
        "linked_sha256": {p.name: sha256(p.read_bytes()).hexdigest() for p in game.glob("tentacle.00?")},
    }, indent=2) + "\n")


if __name__ == "__main__":
    native(Path(sys.argv[1]), Path(sys.argv[2]))
