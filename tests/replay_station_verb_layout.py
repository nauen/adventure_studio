"""Observe the old and new native keys in the exact Studio download."""
from hashlib import sha256
import json
from functools import partial
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import ImageChops, ImageGrab

from adventure_studio.scumm_station_probe import PANELS, run as play_station
from replay_station_authored_animation_marker import click


VERB_STRIP = (210, 524, 280, 548)
WITNESS = (428, 287, 692, 320)


def observe(output, process):
    def screenshot():
        assert process.poll() is None, "Stock player terminated before a verb could be tested"
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def changed(first, second, region):
        return sum(ImageChops.difference(first.crop(region), second.crop(region)).convert("L").histogram()[20:])

    def park():
        subprocess.run(["xdotool", "mousemove", "10", "10"], check=True, timeout=5)

    def act(verb):
        click(verb)
        click(PANELS["status"][2])
        park()

    def press(key):
        subprocess.run(["xdotool", "key", key], check=True, timeout=5)
        time.sleep(.16)

    def key_at_panel(key):
        press(key)
        click(PANELS["status"][2])
        park()

    def await_frame(label, predicate):
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            seen = screenshot()
            if predicate(seen):
                seen.save(output / f"{label}.png")
                return seen
            time.sleep(.05)
        seen.save(output / f"{label}-missing.png")
        raise AssertionError(f"Native verb state not observed: {label}")

    def command(label, key, *, available):
        baseline = screenshot()
        press("w")
        key_at_panel(key)
        if available:
            seen = await_frame(label, lambda frame: changed(baseline, frame, WITNESS) >= 100)
            await_frame(label + "-clear", lambda frame: changed(baseline, frame, WITNESS) < 20)
            return changed(baseline, seen, WITNESS)
        deadline = time.monotonic() + 2.2
        peak = 0
        while time.monotonic() < deadline:
            peak = max(peak, changed(baseline, screenshot(), WITNESS))
            time.sleep(.045)
        assert peak < 40, f"Old keyboard binding still executes the Open action: {peak}"
        screenshot().save(output / f"{label}.png")
        return peak

    park()
    time.sleep(.4)
    baseline = screenshot()
    original = command("original-o", "o", available=True)
    act((399, 552))
    rename = await_frame("scan-verblabel", lambda frame: changed(baseline, frame, VERB_STRIP) >= 100)
    stale_o = command("old-key-disconnected", "o", available=False)
    new_x = command("new-key-active", "x", available=True)
    act((232, 565))
    # The current verb's highlight may differ; check the underlying label
    # after pressing a neutral Walk key and parking the cursor.
    press("w")
    restored_o = command("original-o-restored", "o", available=True)
    stale_x = command("temporary-key-disconnected", "x", available=False)
    return {"renamed_label_pixels": changed(baseline, rename, VERB_STRIP),
            "old_key_before": original, "old_key_during": stale_o,
            "new_key_during": new_x, "old_key_after": restored_o, "new_key_after": stale_x}


def observe_availability(output, process, *, custom=False):
    look_strip = (212, 572, 278, 584) if custom else (294, 525, 378, 545)
    target_button, target_key = ((236, 577), "z") if custom else ((337, 534), "l")
    sentence = (388, 473, 641, 497)
    panel = PANELS["status"][2]

    def xdo(*args):
        subprocess.run(["xdotool", *map(str, args)], check=True, timeout=5)

    def shot():
        assert process.poll() is None, "Stock player terminated before the verb check"
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def parked():
        xdo("mousemove", 10, 10)
        time.sleep(.15)

    def diff(a, b, region):
        return sum(ImageChops.difference(a.crop(region), b.crop(region)).convert("L").histogram()[20:])

    def sample(label, predicate):
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            seen = shot()
            if predicate(seen):
                seen.save(output / f"{label}.png")
                return seen
            time.sleep(.05)
        seen.save(output / f"{label}-missing.png")
        raise AssertionError(f"Native verb visibility not observed: {label}")

    def command(label, how, active, button=target_button, key=target_key):
        xdo("key", "w")
        parked()
        before = shot()
        if how in ("keyboard", "verb-bar"):
            if how == "keyboard":
                xdo("key", key)
            else:
                click(button)
                parked()
            if active:
                # The game's input script and sentence redraw run on native
                # frames. Wait for Look at to be selected before the object
                # click, so a dropped key cannot masquerade as a failed verb.
                sample(label + "-selected", lambda frame: diff(before, frame, sentence) >= 30)
            else:
                # Also give a wrongly accepted input the chance to select
                # the verb, so negative cases use the same event spacing.
                time.sleep(.2)
            click(panel)
        else:
            xdo("mousemove", *panel)
            time.sleep(.2)
            xdo("click", 3)
        parked()
        if active:
            reached = sample(label, lambda frame: diff(before, frame, WITNESS) >= 100)
            sample(label + "-clear", lambda frame: diff(before, frame, WITNESS) < 20)
            return diff(before, reached, WITNESS)
        deadline = time.monotonic() + 1.8
        peak = 0
        while time.monotonic() < deadline:
            peak = max(peak, diff(before, shot(), WITNESS))
            time.sleep(.05)
        shot().save(output / f"{label}.png")
        assert peak < 40, f"{label} still dispatched the unavailable verb: {peak}"
        return peak

    def switch(point):
        click(point)
        click(panel)
        parked()

    def ink(image):
        bg = image.getpixel((290, 578) if custom else (288, 544))
        return sum(max(abs(a-b) for a,b in zip(pixel, bg)) >= 30
                   for pixel in image.crop(look_strip).getdata())

    # Reach the panel first, as in the accepted LookAt test. The pilot's
    # walk across a witness region must not count as a displayed message.
    click(panel)
    parked()
    time.sleep(2)
    normal = shot()
    assert ink(normal) >= 70, "Initially the chosen verb must be visible"
    modes = ("verb-bar", "keyboard") if custom else ("verb-bar", "keyboard", "right-click")
    results = {"before": {m: command("enabled-before-"+m, m, True) for m in modes}}
    switch((399, 552))  # Pull at the StatusPanel hides Look at.
    hidden = sample("look-hidden", lambda frame: ink(frame) < 30)
    results["hidden"] = {m: command("hidden-"+m, m, False) for m in modes}
    switch((410, 534))  # Push switches to visible, disabled.
    disabled = sample("look-disabled", lambda frame: ink(frame) >= 70 and diff(normal, frame, look_strip) >= 40)
    results["disabled"] = {m: command("disabled-"+m, m, False) for m in modes}
    switch((232, 565))  # Close enables Look at again.
    active = sample("look-enabled-again", lambda frame: ink(frame) >= 70 and diff(normal, frame, look_strip) < 40)
    results["restored"] = {m: command("enabled-again-"+m, m, True) for m in modes}
    if custom:
        results["classic"] = {"keyboard": command("classic-still-active", "keyboard", True, key="l")}
    return {"commands": results, "visible_ink": [ink(normal), ink(hidden), ink(disabled), ink(active)]}


def play(browser, output):
    archive = browser / "adventure.zip"
    saved = browser / "station-verb-layout.studio.json"
    report = json.loads((browser / "browser-verb-layout.json").read_text())
    assert report["passed"] and sha256(saved.read_bytes()).hexdigest() == report["saved_sha256"]
    assert sha256(archive.read_bytes()).hexdigest() == report["archive_sha256"]
    custom = report.get("custom", False)
    if custom:
        assert report["reopen_width"] == 430
        assert archive.read_bytes() == (browser / "mobile.zip").read_bytes()
    output.mkdir(parents=True, exist_ok=True)
    game = output / "game"
    game.mkdir()
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    assert {name: sha256((game / name).read_bytes()).hexdigest()
            for name in report["linked_sha256"]} == report["linked_sha256"]
    observer = partial(observe_availability, custom=custom) if report.get("availability") else observe
    service = play_station(game, output / "verb", game / "project.json",
                           service_check_only=True, service_observer=observer)
    assert service["service_check_passed"]
    ends = play_station(game, output / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "native-verb-layout.json").write_text(json.dumps({
        **report, "source_only": False, "marks": service["service_observation"],
        "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")



if __name__ == "__main__":
    play(*map(Path, sys.argv[1:]))
