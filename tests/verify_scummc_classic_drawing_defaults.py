"""Diagnostic source/runtime probe for scoped versus saved v6 drawing options."""

from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import ImageChops, ImageGrab

from adventure_studio.scumm_dialogue_probe import _click as click, _run
from adventure_studio.scumm_station_probe import PANELS, run as play_station
from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_sequences import append_sequence_step
from test_native_object_script_running import source_fixture


DRAWING = (340, 275, 710, 327)
CONFIG_NOTICE = (236, 206, 447, 239)
CONFIGURE = ('cursorPrintBegin();\n            cursorPrintAt(150,54);\n'
             '            cursorPrintLeft();\n            cursorPrint("CONFIGURE ONLY");')
NEXT_DRAW = 'cursorPrintBegin();\n            cursorPrint("CONTROL PANEL READY");'
CASES = {
    "left": "cursorPrintLeft();",
    "center": "cursorPrintCenter();",
    "clipped": "cursorPrintLeft();\n            cursorPrintClipped(172);",
}


def create(upstream, output, mode):
    story, raw = source_fixture()
    raw = append_sequence_step(raw, "Service", "StatusPanel", "Pull", "Bildtext zeichnen",
                               None, None, None, None, 150, 54, subtitle="CONFIGURE ONLY")
    raw = append_sequence_step(raw, "Service", "StatusPanel", "Close", "Bildtext zeichnen",
                               None, None, None, None, None, None, subtitle="CONTROL PANEL READY")
    patched = 0

    def runner(args, **kwargs):
        nonlocal patched
        source = Path(args[-1])
        if Path(args[0]).name == "scc" and source.name == "Service.scc":
            original = source.read_text()
            assert original.count(CONFIGURE) == 1 and original.count(NEXT_DRAW) == 1
            base = CONFIGURE.split("cursorPrintLeft();", 1)[0]
            marker = ("cursorPrintEnd();", "printBegin();", "printAt(24,16);", "printLeft();",
                      'print("CONFIG APPLIED");', "waitForMessage();", "printBegin();")
            modified = original.replace(CONFIGURE, base + CASES[mode] +
                                        "\n            " + "\n            ".join(marker))
            assert "CONFIGURE ONLY" not in modified and modified.count(NEXT_DRAW) == 1
            source.write_text(modified)
            (output / "Service.scc").write_text(modified)
            patched += 1
        return subprocess.run(args, **kwargs)

    archive = export_native_project(raw, upstream, output / "game.zip", runner=runner, story_raw=story)
    assert patched == 1
    game = output / "game"
    game.mkdir()
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    return game


def observation(output, process):
    def screenshot():
        assert process.poll() is None
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def press(x, y):
        click(x, y)
        click(*PANELS["status"][2])
        _run(["xdotool", "mousemove", "10", "10"])

    def differences(base, image, region=DRAWING):
        delta = ImageChops.difference(base.crop(region), image.crop(region)).convert("L")
        mask = delta.point(lambda value: 255 if value >= 20 else 0)
        box = mask.getbbox()
        return (list(box) if box is not None else [], mask.histogram()[255])

    _run(["xdotool", "mousemove", "10", "10"])
    time.sleep(.30)
    before = screenshot()
    before.save(output / "before.png")
    # Pull is left of the inventory arrows, centered over the entire verb word.
    press(420, 562)
    until = time.monotonic() + 10
    saw_marker = False
    while time.monotonic() < until:
        configured = screenshot()
        marker_pixels = differences(before, configured, CONFIG_NOTICE)[1]
        if marker_pixels >= 60 and not saw_marker:
            configured.save(output / "confirmed-configure.png")
            saw_marker = True
        if saw_marker and marker_pixels < 25:
            break
        time.sleep(.05)
    else:
        configured.save(output / "missing-configure.png")
        raise AssertionError(f"Configure verb/notice not observed or did not finish: {saw_marker}, {marker_pixels}")
    configured.save(output / "after-configure.png")
    assert differences(before, configured)[1] < 30, "Configuring defaults must not draw raster text"
    press(232, 565)
    until = time.monotonic() + 8
    while time.monotonic() < until:
        image = screenshot()
        box, count = differences(configured, image)
        if count >= 45:
            image.save(output / "following-raster.png")
            return {"box_in_crop": box, "changed_pixels": count}
        time.sleep(.05)
    image.save(output / "missing-raster.png")
    raise AssertionError(f"No following raster in configured region: {box}, {count}")


def run(upstream, output):
    output.mkdir()
    result = {}
    for mode in CASES:
        target = output / mode
        target.mkdir()
        game = create(upstream, target, mode)
        report = play_station(game, target / "runtime", game / "project.json", service_check_only=True,
                              service_observer=observation)
        assert report["service_check_passed"]
        result[mode] = {"observed": report["service_observation"], "game_sha256": {
            name: sha256((game / name).read_bytes()).hexdigest() for name in ("tentacle.000", "tentacle.001")}}
    left, center, clipped = [result[n]["observed"]["box_in_crop"] for n in CASES]
    assert abs(left[1] - center[1]) <= 2 and abs(left[1] - clipped[1]) <= 2, result
    assert center[0] + 30 < left[0] and abs(left[0] - clipped[0]) <= 2, result
    assert clipped[2] + 25 < left[2], result
    (output / "classic-drawing-defaults.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
