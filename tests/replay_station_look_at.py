"""See the original description and the authored clue in the exact Studio game."""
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


CLUE = (428, 287, 692, 320)
ORIGINAL_TEXT = (346, 214, 740, 271)


def observe(output, process):
    def screenshot():
        assert process.poll() is None
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def changed(first, second, area):
        return sum(ImageChops.difference(first.crop(area), second.crop(area))
                   .convert("L").histogram()[20:])

    def park():
        subprocess.run(["xdotool", "mousemove", "10", "10"], check=True, timeout=5)

    def use(verb):
        click(verb)
        click(PANELS["status"][2])
        park()

    def await_frame(name, predicate):
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            image = screenshot()
            if predicate(image):
                image.save(output / f"{name}.png")
                return image
            time.sleep(.06)
        image.save(output / f"{name}-missing.png")
        raise AssertionError(f"Native LookAt did not show {name}")

    click(PANELS["status"][2])
    park()
    time.sleep(2)
    baseline = screenshot()
    baseline.save(output / "station-look-baseline.png")
    use((335, 534))
    before = await_frame("look-standard-description", lambda frame:
                         changed(baseline, frame, ORIGINAL_TEXT) >= 300 and changed(baseline, frame, CLUE) < 40)
    await_frame("look-standard-cleared", lambda frame: changed(baseline, frame, ORIGINAL_TEXT) < 40)
    use((399, 552))  # Pull at the same object authorizes the clue.
    time.sleep(.7)
    use((335, 534))
    after = await_frame("look-authored-clue", lambda frame: changed(baseline, frame, CLUE) >= 100)
    return {"standard_description_pixels": changed(baseline, before, ORIGINAL_TEXT),
            "authored_clue_pixels": changed(baseline, after, CLUE)}



def observe_compound(output, process):
    """Distinguish two guarded hints and the original description on the same panel."""
    panel = PANELS["status"][2]
    alarm = PANELS["alarm"][2]
    second_hint = (428, 324, 722, 350)

    def shot():
        assert process.poll() is None
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def changed(first, second, area):
        return sum(ImageChops.difference(first.crop(area), second.crop(area))
                   .convert("L").histogram()[20:])

    def park():
        subprocess.run(["xdotool", "mousemove", "10", "10"], check=True, timeout=5)

    def input_at(verb, obj):
        click(verb)
        click(obj)
        park()

    def measure(label, required, prohibited):
        before = shot()
        input_at((335, 534), panel)
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            candidate = shot()
            observed = changed(before, candidate, required)
            if observed >= 100 and max(changed(before, candidate, area) for area in prohibited) < 70:
                candidate.save(output / f"{label}.png")
                break
            time.sleep(.045)
        else:
            candidate.save(output / f"{label}-missing.png")
            raise AssertionError(f"Native LookAt did not select {label}")
        clear_deadline = time.monotonic() + 10
        while time.monotonic() < clear_deadline:
            if changed(before, shot(), required) < 40:
                return observed
            time.sleep(.045)
        raise AssertionError(f"{label} did not clear")

    click(panel)
    park()
    time.sleep(2)
    original = measure("before-alarm-original", ORIGINAL_TEXT, (CLUE, second_hint))
    input_at((410, 534), alarm)
    # This first action alone sets Alarm and starts moving the NPCs. Wait
    # until they have cleared the sampled regions before reading the panel.
    time.sleep(5)
    pending = measure("alarm-unacknowledged", CLUE, (second_hint,))
    input_at((410, 534), panel)
    time.sleep(1)
    acknowledged = measure("alarm-acknowledged", second_hint, (CLUE,))
    return {"original": original, "alarm_unacknowledged": pending, "alarm_acknowledged": acknowledged}


def play(browser, output):
    archive = browser / "adventure.zip"
    saved = browser / "station-look-at.studio.json"
    report = json.loads((browser / "browser-look-at.json").read_text())
    assert report["passed"] and sha256(saved.read_bytes()).hexdigest() == report["saved_sha256"]
    assert sha256(archive.read_bytes()).hexdigest() == report["archive_sha256"]
    game = output / "game"
    game.mkdir(parents=True)
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    assert {name: sha256((game / name).read_bytes()).hexdigest()
            for name in ("tentacle.000", "tentacle.001")} == report["linked_sha256"]
    service = play_station(game, output / "look-at", game / "project.json",
                           service_check_only=True,
                           service_observer=observe_compound if report.get("compound") else observe)
    assert service["service_check_passed"]
    ends = play_station(game, output / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "native-look-at.json").write_text(json.dumps({
        **report, "marks": service["service_observation"], "both_endings_passed": True,
        "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    play(*map(Path, sys.argv[1:]))
