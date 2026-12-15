"""Replay the same Studio export and observe the authored initial image in stock ScummVM."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from PIL import ImageGrab

from adventure_studio.scumm_station_probe import PANELS, close_rgb, run, _walk_click
from adventure_studio.scumm_binary import parse_chunks, _descendants
from replay_station_cue_capture import VERBS
from check_v6_named_native_inspection import extract
from check_v6_object_start_browser import get_object


def initial_state(game, label):
    room_bytes = bytes(value ^ 0x69 for value in (game / "tentacle.001").read_bytes())
    index_bytes = bytes(value ^ 0x69 for value in (game / "tentacle.000").read_bytes())
    control, = (chunk for chunk in _descendants(parse_chunks(room_bytes))
                if chunk.tag == "OBCD" and any(
                    room_bytes[name.offset+8:name.end].split(b"\0", 1)[0] == label
                    for name in chunk.find("OBNA")))
    head, = control.find("CDHD")
    obj = int.from_bytes(room_bytes[head.offset+8:head.offset+10], "little")
    obj_dir, = (c for c in parse_chunks(index_bytes) if c.tag == "DOBJ")
    count = int.from_bytes(index_bytes[obj_dir.offset+8:obj_dir.offset+10], "little")
    assert obj < count
    return obj, index_bytes[obj_dir.offset + 10 + obj] >> 4


def native(browser, output):
    output.mkdir(parents=True, exist_ok=True)
    desktop, mobile = browser / "1440.zip", browser / "430.zip"
    assert desktop.read_bytes() == mobile.read_bytes()
    game = extract(mobile, output / "game")
    _, _, room, hotspot = get_object(browser / "mobile.studio.json")
    assert hotspot.initial_image_state == 4
    obj_id, state_number = initial_state(game, hotspot.label.encode("ascii"))
    assert state_number == 4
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
        initial = until("initial-image-four", lambda value: value >= 200)
        act("Close")
        changed = until("changed-image-one", lambda value: value < 60)

        def room(label, rgb):
            for _ in range(140):
                image = frame()
                if close_rgb(image.getpixel((208, 224)), rgb, 8):
                    image.save(folder / (label + ".png"))
                    return
                time.sleep(.075)
            raise AssertionError(f"Room not reached: {label}")

        _walk_click(240, 400)
        room("control", (65, 88, 120))
        _walk_click(768, 400)
        room("service-return", (80, 105, 125))
        time.sleep(1)
        returned = until("returned-image-one", lambda value: value < 60)
        subprocess.run(["xdotool", "key", "alt+2"], check=True, timeout=5)
        deadline = time.monotonic() + 8
        while not (slots := list(folder.glob("station-saves-*/tentacle.s02"))):
            if time.monotonic() > deadline:
                raise AssertionError("Native quicksave did not write slot 2")
            time.sleep(.15)
        assert slots[0].stat().st_size > 0
        act("Open")
        reopened = until("changed-back-to-four", lambda value: value >= 200)
        subprocess.run(["xdotool", "key", "ctrl+2"], check=True, timeout=5)
        restored = until("loaded-image-one", lambda value: value < 60)
        return {"initial_image_four_pixels": initial, "changed_image_one_pixels": changed,
                "after_return_image_one_pixels": returned, "changed_back_four_pixels": reopened,
                "loaded_image_one_pixels": restored, "matched_palette_color": color}
    result = run(game, output / "object", game / "project.json", service_observer=observe, service_check_only=True)
    assert result["service_check_passed"]
    reference = run(game, output / "reference", game / "project.json")
    assert reference["passed"] and reference["native_both_endings_same_visible_consequence"]
    assert reference["native_checkpoint_unchanged"]
    (output / "object-start-image.json").write_text(json.dumps({
        **result["service_observation"], "native_object_id": obj_id, "dobj_start_state": state_number, "both_endings_passed": True, "checkpoint_unchanged": True,
        "archive_sha256": sha256(mobile.read_bytes()).hexdigest(),
        "linked_sha256": {p.name: sha256(p.read_bytes()).hexdigest() for p in game.glob("tentacle.00?")},
    }, indent=2) + "\n")


if __name__ == "__main__":
    native(Path(sys.argv[1]), Path(sys.argv[2]))
