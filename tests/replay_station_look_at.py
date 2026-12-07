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
SECOND_HINT = (428, 324, 722, 350)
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



def glyph_pixels(frame, area):
    # The Station notice font uses this blue foreground; the same color is
    # the outline of its original object description. Broad frame differences
    # also count Ego walking back to the panel, even if no text has appeared.
    return sum(pixel == (65, 129, 189) for pixel in frame.crop(area).getdata())


def measure_panel(output, process, label, required, prohibited, *, right_click=False):
    panel = PANELS["status"][2]

    def shot():
        assert process.poll() is None
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    before = shot()
    before.save(output / f"{label}-baseline.png")
    baseline = {area: glyph_pixels(before, area) for area in (required, *prohibited)}

    def ink(frame, area):
        return glyph_pixels(frame, area) - baseline[area]

    if right_click:
        # After returning from the Reactor, do not queue a competing WalkTo.
        # The classic right-click shortcut invokes the actual LookAt verb.
        subprocess.run(["xdotool", "mousemove", *map(str, panel)], check=True, timeout=5)
        time.sleep(.24)
        subprocess.run(["xdotool", "click", "3"], check=True, timeout=5)
        park()
    else:
        panel_verb((335, 534), panel)
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        candidate = shot()
        observed = ink(candidate, required)
        if observed >= 200 and all(ink(candidate, area) < 70 for area in prohibited):
            candidate.save(output / f"{label}.png")
            break
        time.sleep(.045)
    else:
        candidate.save(output / f"{label}-missing.png")
        raise AssertionError(f"Native LookAt did not select {label}")
    clear_deadline = time.monotonic() + 10
    while time.monotonic() < clear_deadline:
        candidate = shot()
        if ink(candidate, required) < 40:
            candidate.save(output / f"{label}-cleared.png")
            return observed
        time.sleep(.045)
    candidate.save(output / f"{label}-not-cleared.png")
    raise AssertionError(f"{label} did not clear")


def park():
    subprocess.run(["xdotool", "mousemove", "10", "10"], check=True, timeout=5)


def panel_verb(verb, obj):
    click(verb)
    click(obj)
    park()


def observe_compound(output, process):
    """Distinguish two guarded hints and the original description on the same panel."""
    panel = PANELS["status"][2]
    alarm = PANELS["alarm"][2]

    def measure(label, required, prohibited):
        return measure_panel(output, process, label, required, prohibited)

    click(panel)
    park()
    time.sleep(2)
    original = measure("before-alarm-original", ORIGINAL_TEXT, (CLUE, SECOND_HINT))
    panel_verb((410, 534), alarm)
    # This first action alone sets Alarm and starts moving the NPCs. Wait
    # until they have cleared the sampled regions before reading the panel.
    time.sleep(5)
    pending = measure("alarm-unacknowledged", CLUE, (SECOND_HINT,))
    panel_verb((410, 534), panel)
    time.sleep(1)
    acknowledged = measure("alarm-acknowledged", SECOND_HINT, (CLUE,))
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
    if report.get("condition_rows"):
        def observe_state(label, required, prohibited, *, arrived_from_reactor=False):
            def check(out, process):
                if not arrived_from_reactor:
                    click(PANELS["status"][2])
                    park()
                    time.sleep(2)
                return measure_panel(out, process, label, required, prohibited,
                                     right_click=arrived_from_reactor)
            return check

        ends = play_station(
            game, output / "both-endings", game / "project.json",
            service_observer=observe_state("before-alarm", ORIGINAL_TEXT, (CLUE, SECOND_HINT)),
            post_alarm_observer=observe_state("acknowledged-hatch-closed", CLUE, (SECOND_HINT, ORIGINAL_TEXT)),
            opened_hatch_observer=observe_state("acknowledged-hatch-opened", SECOND_HINT, (CLUE, ORIGINAL_TEXT),
                                                arrived_from_reactor=True))
        marks = {name: ends[key] for name, key in (
            ("before_alarm", "service_observation"),
            ("acknowledged_hatch_closed", "post_alarm_observation"),
            ("acknowledged_hatch_opened", "opened_hatch_observation"))}
    else:
        service = play_station(game, output / "look-at", game / "project.json",
                               service_check_only=True,
                               service_observer=observe_compound if report.get("compound") else observe)
        assert service["service_check_passed"]
        marks = service["service_observation"]
        ends = play_station(game, output / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "native-look-at.json").write_text(json.dumps({
        **report, "marks": marks, "both_endings_passed": True,
        "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    play(*map(Path, sys.argv[1:]))
