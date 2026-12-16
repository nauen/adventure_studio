"""Measure nonmodal background text from the exact normal editor export."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import ImageChops, ImageGrab

from adventure_studio.scumm_station_probe import PANELS, _walk_click, close_rgb, run
from check_v6_named_native_inspection import extract
from gradio_browser_v6_room_cue_notice import WARNING
from replay_station_cue_capture import VERBS
from replay_station_room_notice import DEFAULT_TEXT


def observe(output, process):
    def frame():
        assert process.poll() is None, "ScummVM stopped during the background notice"
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def ink(old, current):
        difference = ImageChops.difference(old.crop(DEFAULT_TEXT), current.crop(DEFAULT_TEXT))
        return sum(difference.convert("L").histogram()[25:])

    def act(verb):
        x, y = PANELS["status"][2]
        vx, vy = VERBS[verb]
        subprocess.run(["xdotool", "mousemove", str(vx), str(vy), "sleep", ".15", "click", "1",
                        "sleep", ".24", "mousemove", str(x), str(y), "sleep", ".15", "click", "1",
                        "mousemove", "10", "10"], check=True, timeout=5)

    def silent(label, baseline, seconds):
        most = 0
        until = time.monotonic() + seconds
        while time.monotonic() < until:
            current = frame()
            most = max(most, ink(baseline, current))
            if most >= 45:
                current.save(output / f"{label}-unexpected.png")
                raise AssertionError(f"{label}: {most} changed text pixels")
            time.sleep(.075)
        frame().save(output / f"{label}.png")
        return most

    subprocess.run(["xdotool", "mousemove", "10", "10"], check=True, timeout=5)
    time.sleep(.35)
    baseline = frame()
    baseline.save(output / "idle.png")
    act("Open")
    time.sleep(.5)
    act("Close")
    cancel = silent("stopped-before-deadline", baseline, 4)
    start = time.monotonic()
    act("Open")
    while time.monotonic() - start < 9:
        current = frame()
        pixels = ink(baseline, current)
        if pixels >= 75:
            shown_at = time.monotonic() - start
            assert shown_at >= 2.4, "The warning ignored the authored delay"
            current.save(output / "background-text.png")
            break
        time.sleep(.065)
    else:
        frame().save(output / "background-text-missing.png")
        raise AssertionError("The timed cue never displayed its text")

    # A legitimate room exit while the notice is visible also checks that
    # nonmodal text does not take control away from the player.
    _walk_click(240, 400)
    until = time.monotonic() + 10
    while time.monotonic() < until:
        current = frame()
        if (close_rgb(current.getpixel((208, 224)), (65, 88, 123), 8)
                and close_rgb(current.getpixel((400, 420)), (98, 101, 115), 8)):
            break
        time.sleep(.075)
    else:
        current.save(output / "control-exit-missing.png")
        raise AssertionError("The room exit did not work during the notice")
    time.sleep(.4)
    after = frame()
    after.save(output / "control-after-notice.png")
    follow_room = silent("no-text-in-next-room", after, 3.5)
    return {"cancel_maximum_ink": cancel, "warning_ink": pixels, "warning_after_seconds": round(shown_at, 3),
            "next_room_maximum_ink": follow_room}


def verify(browser, output):
    output.mkdir(parents=True, exist_ok=True)
    desktop, archive = browser / "1440.zip", browser / "430.zip"
    assert desktop.read_bytes() == archive.read_bytes()
    game = extract(archive, output / "game")
    names = ("tentacle.000", "tentacle.001")
    with ZipFile(archive) as linked:
        binaries = {name: sha256(linked.read(name)).hexdigest() for name in names}
    assert binaries == {name: sha256((game / name).read_bytes()).hexdigest() for name in names}
    assert WARNING.encode() in (game / "tentacle.001").read_bytes().translate(bytes(i ^ 0x69 for i in range(256)))
    scoped = run(game, output / "notice", game / "project.json", service_observer=observe, service_check_only=True)
    assert scoped["service_check_passed"]
    ends = run(game, output / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "native-room-cue-notice.json").write_text(json.dumps({
        **scoped["service_observation"], "both_endings_passed": True, "checkpoint_unchanged": True,
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(), "linked_sha256": binaries,
    }, indent=2) + "\n")


if __name__ == "__main__":
    verify(Path(sys.argv[1]), Path(sys.argv[2]))
