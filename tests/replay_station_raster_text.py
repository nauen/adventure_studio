"""Measure both text channels on the unchanged, real Chrome download."""
from functools import partial
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import ImageChops, ImageGrab

from adventure_studio.scumm_station_probe import PANELS, run as play_station
from replay_station_authored_animation_marker import click


RASTER, NOTICE = (428, 287, 668, 320), (428, 236, 668, 269)
NPC = ((236, 296, 270, 344), (748, 391, 788, 444))


def observe(output, process, *, styled=False):
    def screenshot():
        assert process.poll() is None, "ScummVM stopped during the ordinary text actions"
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def changed(first, second, region):
        return sum(ImageChops.difference(first.crop(region), second.crop(region)).convert("L").histogram()[20:])

    def press(verb):
        click(verb)
        click(PANELS["status"][2])
        subprocess.run(["xdotool", "mousemove", "10", "10"], check=True, timeout=5)

    def await_frame(label, predicate):
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            seen = screenshot()
            if predicate(seen):
                seen.save(output / f"{label}.png")
                return seen
            time.sleep(.045)
        seen.save(output / f"{label}-missing.png")
        raise AssertionError(f"Native text frame not observed: {label}")

    # The entry click leaves the cursor on the robot. Measure authoring
    # effects, not the mouse moving out of the comparison region.
    subprocess.run(["xdotool", "mousemove", "10", "10"], check=True, timeout=5)
    time.sleep(.30)
    baseline = screenshot()
    baseline.save(output / "text-baseline.png")
    raster_region = (340, 275, 710, 327) if styled else RASTER
    press((420, 562) if styled else (399, 552))
    drawn = await_frame("raster-label", lambda f: changed(baseline, f, raster_region) >= 70)
    landmark = {}
    if styled:
        delta = ImageChops.difference(baseline.crop(raster_region), drawn.crop(raster_region)).convert("L")
        x0, _, x1, _ = delta.point(lambda value: 255 if value >= 20 else 0).getbbox()
        x0 += raster_region[0]
        x1 += raster_region[0]
        # At x=150 the left baseline is x=492 in the 2x viewport; x=172
        # gives an exclusive right edge no farther than x=536.
        assert x0 < 470 and 495 < x1 <= 538, (x0, x1)
        landmark = {"raster_bounds_x": [x0, x1]}
    assert changed(baseline, drawn, NOTICE) < 20
    time.sleep(.35)
    before_notice = screenshot()
    assert changed(baseline, before_notice, raster_region) >= 70, "Drawn text was not visible beyond its first frame"
    press((232, 565))
    caption = await_frame("ordinary-notice", lambda f: changed(before_notice, f, NOTICE) >= 70)
    assert all(ImageChops.difference(baseline.crop(zone), seen.crop(zone)).getbbox() is None
               for zone in NPC for seen in (drawn, caption))
    return {**landmark, "raster_pixels": changed(baseline, drawn, raster_region),
            "notice_pixels": changed(before_notice, caption, NOTICE),
            "raster_region_pixels_during_notice": changed(baseline, caption, raster_region),
            "npc_sprites_unchanged": True}


def run(browser, output):
    report = json.loads((browser / "browser-raster-text.json").read_text())
    saved = browser / "station-raster-text.studio.json"
    archive = browser / "adventure.zip"
    assert report["passed"] and sha256(saved.read_bytes()).hexdigest() == report["saved_sha256"]
    assert sha256(archive.read_bytes()).hexdigest() == report["archive_sha256"]
    game = output / "game"
    game.mkdir(parents=True)
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    assert {name: sha256((game / name).read_bytes()).hexdigest()
            for name in ("tentacle.000", "tentacle.001")} == report["linked_sha256"]
    evidence = play_station(game, output / "text-channels", game / "project.json",
                            service_check_only=True, service_observer=partial(
                                observe, styled=bool(report.get("centered_and_clipped_after_mobile_reopen"))))
    assert evidence["service_check_passed"]
    ends = play_station(game, output / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"]
    assert ends["native_checkpoint_unchanged"]
    (output / "native-raster-text.json").write_text(json.dumps({
        **report, **evidence["service_observation"], "both_endings_passed": True,
        "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
