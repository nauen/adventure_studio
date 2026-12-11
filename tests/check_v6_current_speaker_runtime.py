"""Look for two overhead captions on the live Pilot in the exact Studio export."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from PIL import ImageChops, ImageGrab

from adventure_studio.scumm_dialogue_probe import _click, _walk_click, color_mask
from adventure_studio.scumm_launch import close_rgb
from adventure_studio.scumm_station_probe import (
    PANELS, PILOT_RGB, ROOM_COLORS, WINDOW_CLICK, run as station,
)
from check_v6_current_speaker import NAMES, signature
from check_v6_named_native_inspection import extract
from probe_station_actor_presence_two_rooms import await_measure
from replay_station_cue_capture import VERBS

PICTURE = (192, 184, 832, 472)


def witness(output, process):
    def pilot(image):
        mask = color_mask(image, PICTURE, PILOT_RGB, 18)
        count = mask.histogram()[255]
        bounds = mask.getbbox()
        is_airlock = close_rgb(image.getpixel((208, 224)), ROOM_COLORS["airlock"], 8)
        return is_airlock and count >= 250 and bounds is not None, {"count": count, "bounds": bounds}

    def screenshot():
        assert process.poll() is None, "ScummVM stopped during speaker observation"
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    _click(*VERBS["Close"])
    _click(*PANELS["status"][2])
    await_measure(output, process, "controlled-pilot", pilot)
    subprocess.run(["xdotool", "mousemove", "813", "232"], check=True, timeout=5)
    # Pull walks the active Pilot to the window near the top of the playfield.
    # Take the clean background there, not at the player-switch arrival point.
    _walk_click(*WINDOW_CLICK)
    subprocess.run(["xdotool", "mousemove", "813", "232"], check=True, timeout=5)

    def at_window(img):
        ok, metrics = pilot(img)
        box = metrics["bounds"]
        return ok and box is not None and 50 < (box[0] + box[2]) / 2 < 125 and box[1] < 115, metrics

    await_measure(output, process, "pilot-near-window", at_window)
    time.sleep(.4)
    before = screenshot()
    before.save(output / "current-speaker-before.png")

    def get_caption(label, seen=None):
        deadline = time.monotonic() + 14
        stable = None
        while time.monotonic() < deadline:
            img = screenshot()
            ok, metrics = pilot(img)
            bbox = None
            if ok:
                actor = metrics["bounds"]
                actor_screen_x = PICTURE[0] + (actor[0] + actor[2]) / 2
                top_of_costume = PICTURE[1] + actor[1]
                crop = (max(PICTURE[0], int(actor_screen_x) - 155), PICTURE[1],
                        min(PICTURE[2], int(actor_screen_x) + 155), max(PICTURE[1] + 1, top_of_costume - 13))
                change = ImageChops.difference(before.crop(crop), img.crop(crop))
                mask = change.convert("L").point(lambda x: 255 if x > 45 else 0)
                bbox = mask.getbbox()
                if bbox:
                    left, top, right, bottom = bbox
                    center = crop[0] + (left + right) / 2
                    pixels = mask.histogram()[255]
                    key = (bbox, pixels)
                    close_to_pilot = abs(center - actor_screen_x) < 70
                    if 35 < right-left and 6 < bottom-top < 48 and close_to_pilot and key != seen:
                        if stable == key and (seen is None or abs(pixels - seen[1]) >= 15):
                            img.save(output / f"current-speaker-{label}.png")
                            return key, {"caption_bounds": [crop[0]+left, crop[1]+top,
                                                            crop[0]+right, crop[1]+bottom],
                                         "ink": pixels, "actor_screen_x": actor_screen_x}
                        stable = key
                    else:
                        stable = None
            time.sleep(.055)
        img.save(output / f"current-speaker-{label}-last.png")
        raise AssertionError(f"Native caption not observed: {label}, actor={metrics}, bounds={bbox}")

    _click(*VERBS["Pull"])
    time.sleep(.25)
    _click(*WINDOW_CLICK)
    subprocess.run(["xdotool", "mousemove", "813", "232"], check=True, timeout=5)
    thought, observed_thought = get_caption("thought")
    _, observed_speech = get_caption("speech", thought)
    return {"thought_over_pilot": observed_thought, "speech_over_pilot": observed_speech}


def run(output):
    archive = output / "game-430.zip"
    chrome = json.loads((output / "browser-current-speaker.json").read_text())
    assert chrome["reopen_width"] == 430
    assert signature(archive) == signature(output / "game-1440.zip") == chrome["archive_sha256"]
    assert signature(output / "speaker.studio.json") == chrome["saved_sha256"]
    game = extract(archive, output / "linked")
    hashes = {name: sha256((game / name).read_bytes()).hexdigest() for name in NAMES}
    assert hashes == chrome["linked_sha256"]
    observed = station(game, output / "observation", game / "project.json",
                       service_observer=witness, service_check_only=True)
    assert observed["service_check_passed"]
    ends = station(game, output / "reference", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    assert hashes == {name: sha256((game / name).read_bytes()).hexdigest() for name in NAMES}
    (output / "native-current-speaker.json").write_text(json.dumps({
        **chrome, **observed["service_observation"], "both_endings_passed": True,
        "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
