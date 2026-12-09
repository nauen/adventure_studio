"""Observe a calendar-dependent clue in unchanged ScummVM, before and after sampling."""
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from PIL import Image, ImageGrab

from adventure_studio.scumm_dialogue_probe import _click, run as lighthouse
from adventure_studio.scumm_launch import close_rgb, door_center
from zipfile import ZipFile
from gradio_browser_v6_calendar_game_value import RECT

COLOR = (211, 210, 198)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def observer(output, process, _note):
    x, y, x2, y2, _ = RECT
    left, top, right, bottom = 192 + 2*x, 184 + 2*y, 192 + 2*(x2 + 1), 184 + 2*(y2 + 1)
    box = (left, top, right, bottom)
    reference = Image.open(output / "scummvm-reward-repeated.png").convert("RGB")
    assert not close_rgb(reference.getpixel((left, top)), COLOR, tolerance=8)
    target = door_center(output, "reward-repeated")
    def action(x, y):
        _click(x, y)
        time.sleep(.25)
        subprocess.run(["xdotool", "mousemove", *map(str, target), "sleep", ".15",
                        "click", "1", "mousemove", "10", "10"], check=True, timeout=5)

    def pixels(img):
        return sum(close_rgb(pixel, COLOR, tolerance=8) for pixel in img.crop(box).getdata())

    expected = (right - left) * (bottom - top)
    def take():
        assert process.poll() is None, "ScummVM stopped"
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    action(331, 534)  # Look At: the clock variable is still zero.
    until = time.monotonic() + 1.5
    before = 0
    while time.monotonic() < until:
        img = take()
        before = max(pixels(img), before)
        assert before < expected, "The clue appeared before the calendar was read"
        time.sleep(.1)
    img.save(output / "scummvm-calendar-before.png")

    action(414, 534)  # Push reads the local month.
    time.sleep(.35)
    assert pixels(take()) < expected, "Sampling alone should not draw the clue"
    action(331, 534)  # The same Look At now satisfies the condition.
    until = time.monotonic() + 15
    while time.monotonic() < until:
        img = take()
        if pixels(img) == expected:
            img.save(output / "scummvm-calendar-after.png")
            return {"clue_pixels_before": before, "clue_pixels_after": expected}
        time.sleep(.1)
    img.save(output / "scummvm-calendar-missing.png")
    raise AssertionError(f"Native calendar clue covers {pixels(img)} of {expected} expected pixels")


def run(evidence):
    browser = json.loads((evidence / "browser-calendar-report.json").read_text())
    archive, saved = evidence / "adventure.zip", evidence / "calendar.studio.json"
    assert browser["passed"] and browser["reopen_width"] == 430
    assert digest(archive) == browser["archive_sha256"] and digest(saved) == browser["saved_sha256"]
    os.environ["TZ"] = "UTC"
    time.tzset()
    month = datetime.now(timezone.utc).month
    assert month == browser["month"], "Calendar month changed since authoring; rerun the witness"
    game, gameplay = evidence / "game", evidence / "gameplay"
    game.mkdir(exist_ok=True)
    names = ("tentacle.000", "tentacle.001")
    with ZipFile(archive) as linked:
        for name in (*names, "project.json", "story.json", "game-goal.json"):
            (game / name).write_bytes(linked.read(name))
    hashes = {name: digest(game / name) for name in names}
    assert hashes == browser["linked_sha256"]
    report = lighthouse(game, gameplay, reward_rgb=(255, 220, 75), bound_actor_rgb=(195, 40, 45),
                        bound_actor_region=(192, 184, 832, 472), lighthouse_before_note_observer=observer)
    endings = [report["uninterrupted_native_ending_exit_code"], report["loaded_native_ending_exit_code"]]
    assert report["passed"] and endings == [0, 0]
    assert hashes == {name: digest(game / name) for name in names}
    assert datetime.now(timezone.utc).month == month, "Month changed during replay; rerun the witness"
    (evidence / "native-calendar-report.json").write_text(json.dumps({
        "passed": True, "month": month, "linked_sha256": hashes, "ending_exit_codes": endings,
        **report["harbor_note_observation"],
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
