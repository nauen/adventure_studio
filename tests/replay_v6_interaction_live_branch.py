"""Measure four paths through an actual Studio export, including Escape."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys
import time

from adventure_studio.scumm_dialogue_probe import _click, _run
from PIL import ImageGrab

from adventure_studio.scumm_station_probe import PANELS, close_rgb, run as play_station
from check_v6_named_native_inspection import extract
from gradio_browser_v6_interaction_live_branch import BRANCH, EARLY, LAMP, LATE, NO, ROOM, START, SWITCH, TRANSFER, YES
from replay_station_cue_capture import ROOF, VERBS


def observe(output, process, *, lamp=None, native_decision=False, timed=False):
    log = output / "scummvm.log"
    expected = []
    lamp_results = []

    def press(verb):
        _click(*VERBS[verb])
        time.sleep(.15)
        _click(*PANELS["status"][2])

    def markers():
        assert process.poll() is None, "ScummVM stopped"
        if not log.exists():
            return []
        return re.findall(r"DEBUG: (AS_INTERACT_[A-Z]+)", log.read_text(errors="replace"))

    def wait(marker):
        expected.append(marker)
        until = time.monotonic() + (14 if timed else 8)
        while time.monotonic() < until:
            seen = markers()
            if seen == expected:
                return
            assert seen == expected[:len(seen)], (expected, seen)
            time.sleep(.08)
        raise AssertionError((expected, markers()))

    def pressure_signal(mode, color):
        until = time.monotonic() + 5
        while time.monotonic() < until:
            seen = markers()
            assert seen == expected, (expected, seen)
            frame = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
            if close_rgb(frame.getpixel(ROOF), tuple(bytes.fromhex(color[1:])), 10):
                frame.save(output / f"{mode}-pressure-signal.png")
                return
            time.sleep(.045)
        raise AssertionError(f"Native pressure signal missing for {mode}")

    paths = (("normal-no", NO), ("normal-yes", YES),
             ("escape-before", YES), ("escape-after", NO))
    if timed:
        paths = (("normal-no", NO), ("normal-yes", YES), ("escape-before", YES),
                 ("escape-during", YES), ("escape-after", YES))
    timing = {}
    ready_modes = {"normal-yes", "escape-before"}
    if timed:
        ready_modes.update(("escape-during", "escape-after"))
    for mode, answer in paths:
        if mode in ready_modes:
            press("Close")
        elif mode == "escape-after":
            press("Open")
        press("Pull")
        wait(START)
        started = time.monotonic()
        if mode in ready_modes:
            pressure_signal(mode, EARLY)
        if timed and mode in ("normal-yes", "escape-during", "escape-after"):
            pressure_signal(mode + "-during-arm", LATE)
        if mode not in ("escape-before", "escape-during"):
            wait(BRANCH)
            if timed:
                timing[mode] = round(time.monotonic() - started, 3)
                assert (timing[mode] > 7.0 if answer == YES else timing[mode] < 6.5), timing
        if mode == "escape-after" and not timed:
            pressure_signal(mode, LATE)
        if mode.startswith("escape"):
            _run(["xdotool", "key", "Escape"])
            time.sleep(.5)
        else:
            time.sleep(3.2)
        press("LookAt")
        wait(answer)  # With the lamp, this also reads its native object state.
        if timed and mode.startswith("escape"):
            timing[mode + "-finish"] = round(time.monotonic() - started, 3)
        if timed and mode == "escape-before":
            # Let this case's independent cue finish before the next trigger.
            time.sleep(max(0, 6.4 - (time.monotonic() - started)))
        if lamp is not None:
            marker, bounds = lamp
            frame = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
            frame.save(output / f"{mode}-lamp.png")
            count = sum(n for n, rgb in frame.crop(bounds).getcolors(maxcolors=1024)
                        if close_rgb(rgb, marker, 10))
            assert (count >= 40 if answer == NO else count < 10), (mode, count, marker, bounds)
            lamp_results.append({"path": mode, "visible": answer == NO, "matching_pixels": count})
    result = {"paths": [mode for mode, _ in paths], "observed": expected, "lamp": lamp_results}
    if timed:
        assert timing["escape-before-finish"] < 4.0, timing
        assert timing["escape-during-finish"] < timing["normal-yes"] - .5, timing
        result.update(native_timing=timing, condition_changed_in_arm=True)
    if native_decision:
        _click(*VERBS["Close"])
        time.sleep(.15)
        _click(*PANELS["alarm"][2])
        deadline = time.monotonic() + 10
        while TRANSFER not in log.read_text(errors="replace") and time.monotonic() < deadline:
            time.sleep(.08)
        assert TRANSFER in log.read_text(errors="replace")
        time.sleep(.35)
        press("Close")
        gray = (39, 49, 62)
        # With an empty robot inventory the same cue has already reached
        # green twice. The taken relay must now stop it after the gray mark.
        until = time.monotonic() + 6
        started = None
        while time.monotonic() < until:
            seen = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
            if close_rgb(seen.getpixel(ROOF), gray, 10):
                if started is None:
                    started = time.monotonic()
                if time.monotonic() - started > 2.5:
                    seen.save(output / "robot-inventory-stopped-cue.png")
                    break
            else:
                assert started is None, "The cue continued despite the non-empty inventory"
            time.sleep(.07)
        else:
            raise AssertionError("The inventory-guarded cue did not stay at its initial color")
        result["native_inventory_guard"] = {"empty_continues": True, "holding_relay_stops": True}
    return result


def verify(output):
    archive = output / "430.zip"
    assert archive.read_bytes() == (output / "1440.zip").read_bytes()
    game = extract(archive, output / "game")
    from adventure_studio.scumm_project import parse_document
    room = next(item for item in parse_document((game / "project.json").read_text()).rooms if item.name == ROOM)
    target = next((item for item in room.hotspots if item.id == LAMP), None)
    lamp = None
    if target is not None:
        color = target.sprite_pixels[0]
        x, y = 192 + 2 * target.x, 184 + 2 * target.y
        lamp = (room.palette[color], (x, y, x + 2 * target.width, y + 2 * target.height))
    witness = play_station(game, output / "branch", game / "project.json",
                           service_check_only=True, service_observer=lambda folder, proc: observe(
                               folder, proc, lamp=lamp, native_decision=any(h.id == SWITCH for h in room.hotspots),
                               timed=os.environ.get("BRANCH_TIMED_PROOF") == "1"), engine_debug=True)
    assert witness["service_check_passed"]
    ends = play_station(game, output / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "native-interaction-live-branch.json").write_text(json.dumps({
        **witness["service_observation"], "both_endings_passed": True, "checkpoint_unchanged": True,
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
        "linked_sha256": {p.name: sha256(p.read_bytes()).hexdigest() for p in game.glob("tentacle.*")},
    }, indent=2) + "\n")


if __name__ == "__main__":
    verify(Path(sys.argv[1]))
