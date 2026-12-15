"""Diagnostic only: distinguish native text-mask clearing from stopping text."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from unittest.mock import patch
from zipfile import ZipFile

from PIL import ImageGrab

from adventure_studio.scumm_frame_wait import DIALOGUE_STOP_KIND, StopActiveMessage
from adventure_studio.scumm_station_probe import PANELS, close_rgb, run
from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_sequences import edit_room_cue_action
from check_v6_background_dialogue_stop import ROOM, seed
from replay_station_cue_capture import VERBS
from adventure_studio.scumm_project import parse_document

GLYPH = (65,129,189)
MARKER = (250,48,96)


def fixture():
    _, raw = seed()
    cue, = parse_document(raw).room_cues
    raw = edit_room_cue_action(raw, ROOM, cue.id, "steps", "append", kind=DIALOGUE_STOP_KIND)
    return edit_room_cue_action(raw, ROOM, cue.id, "steps", "append", kind="Raumfarbe setzen",
                                amount=12, subtitle="#fa3060")


def observe(folder, process):
    def frame():
        assert process.poll() is None
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
    def act(verb):
        subprocess.run(["xdotool", "mousemove", *map(str, VERBS[verb]), "sleep", ".15", "click", "1",
                        "sleep", ".23", "mousemove", *map(str, PANELS["status"][2]), "sleep", ".15",
                        "click", "1", "mousemove", "10", "10"], check=True, timeout=5)
    def until(label, predicate):
        end = time.monotonic() + 10
        while time.monotonic() < end:
            image = frame()
            if payload := predicate(image):
                image.save(folder / (label + ".png"))
                return payload
            time.sleep(.045)
        frame().save(folder / (label + "-missing.png"))
        raise AssertionError(f"Native test did not reach {label}")
    crop = (295, 230, 806, 280)
    before = list(frame().crop(crop).getdata())
    def ink(image):
        return frozenset(i for i, (old, new) in enumerate(zip(before, image.crop(crop).getdata(), strict=True))
                         if old != GLYPH and new == GLYPH)
    def marker(image):
        colors = image.crop((204, 300, 820, 490)).getcolors(640 * 400)
        return sum(count for count, rgb in colors if close_rgb(rgb, MARKER, 8))
    def live(image):
        pixels = ink(image)
        return pixels if len(pixels) > 85 and marker(image) == 0 else None

    act("Pull")
    control = until("control-active", live)
    epoch = time.monotonic()
    until("control-ends", lambda image: len(ink(image)) < 30 and marker(image) == 0)
    duration = time.monotonic() - epoch

    act("Close")
    first = until("before-mask-clear", live)
    epoch = time.monotonic()
    after_marker = until("first-frame-after-mask-clear", lambda image:
                         (ink(image), marker(image)) if marker(image) > 500 else None)
    middle, changed = after_marker
    latency = time.monotonic() - epoch
    until("message-ends-after-mask-clear", lambda image: len(ink(image)) < 30 and marker(image) > 500)
    after = time.monotonic() - epoch
    overlap = len(first & middle) / len(first)
    return {
        "control_ink": len(control), "before_mask_clear_ink": len(first),
        "after_mask_clear_ink": len(middle), "ink_overlap_fraction": overlap,
        "palette_repaint_pixels": changed, "control_lifetime_s": duration,
        "mask_cleared_after_s": latency, "mask_case_lifetime_s": after,
        "distinct_from_stopTalking": overlap > .9 and after > latency + .5 and abs(duration-after) < 1,
    }


def main(output):
    output.mkdir(parents=True, exist_ok=True)
    raw = fixture()
    with patch.object(StopActiveMessage, "scummc", lambda self: "clearCharsetMask();"):
        archive = export_native_project(raw, Path(os.environ["ADVENTURE_STUDIO_SCUMMC"]), output/"game.zip")
    game = output / "linked"
    game.mkdir()
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json"):
            (game / name).write_bytes(linked.read(name))
    report = run(game, output/"proof", game/"project.json", service_check_only=True,
                 engine_debug=True, service_observer=observe)
    assert report["service_check_passed"]
    (output / "charset-mask.json").write_text(json.dumps({
        **report["service_observation"], "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
    }, indent=2)+"\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
