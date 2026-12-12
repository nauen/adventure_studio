"""Measure the foreign object in its own room from the exact authored export."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import time

from PIL import ImageGrab

from adventure_studio.scumm_dialogue_probe import _click, _run, _walk_click
from adventure_studio.scumm_station_probe import ITEMS, PANELS, ROOM_COLORS, _measure, close_rgb, run as play_station
from check_v6_named_native_inspection import extract
from gradio_browser_v6_set_cross_room_object_state import READY, STARTED
from replay_station_cue_capture import VERBS


def observe(output, process):
    log = output / "scummvm.log"
    color, bounds, _ = ITEMS["tool"]
    results = {}

    def capture():
        assert process.poll() is None, "ScummVM stopped"
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def until(label, predicate):
        deadline = time.monotonic() + 16
        while time.monotonic() < deadline:
            frame = capture()
            if predicate(frame):
                frame.save(output / f"{label}.png")
                return frame
            time.sleep(.08)
        frame.save(output / f"{label}-missing.png")
        raise AssertionError(f"Native event not observed: {label}")

    def marker(name):
        return log.read_text(errors="replace").count("DEBUG: " + name)

    def room(frame, name):
        return close_rgb(frame.getpixel((208, 224)), ROOM_COLORS[name], 8)

    def press(verb):
        _click(*VERBS[verb])
        time.sleep(.15)
        _click(*PANELS["status"][2])

    def travel(label, origin, destination, x):
        assert room(capture(), origin)
        _walk_click(x, 400)
        # SCUMM may still be turning/arriving on the preceding walk. Retry a
        # missed real input only if the expected origin is still on-screen.
        time.sleep(2.5)
        if room(capture(), origin):
            _walk_click(x, 400)
        frame = until(label, lambda f: room(f, destination))
        time.sleep(1.5)
        return frame

    def enter_control(label, visible):
        travel(label + "-arrived", "service", "control", 240)
        frame = until(label, lambda f: room(f, "control") and
                      (_measure(f, bounds, color)[0] >= 40 if visible else _measure(f, bounds, color)[0] < 10))
        results[label] = _measure(frame, bounds, color)[0]
        travel(label + "-back-in-service", "control", "service", 768)

    # Read the untouched original first. Neither tested verb is used by the
    # standard Station 7 route; allow both full endings on this same export.
    enter_control("original-tool", True)
    for count, skip in ((1, False), (2, True)):
        prefix = "escape" if skip else "normal"
        press("Close")
        until(prefix + "-started", lambda f: room(f, "service") and marker(STARTED) == count)
        if skip:
            _run(["xdotool", "key", "Escape"])
            time.sleep(.6)
        else:
            time.sleep(4.2)
        press("LookAt")
        until(prefix + "-interaction-complete-in-service", lambda f: room(f, "service") and marker(READY) == count)
        enter_control(prefix + "-tool-hidden", False)
        if not skip:
            press("Open")
            # The normal verb walks to its target before executing. Unlike
            # Close, Open has no marker in the already-exported project.
            time.sleep(6)
            assert room(capture(), "service"), "Restoring the tool must not change rooms"
            enter_control("normal-tool-restored", True)
    return results


def verify(output):
    archive = output / "430.zip"
    assert archive.read_bytes() == (output / "1440.zip").read_bytes()
    game = extract(archive, output / "game")
    witness = play_station(game, output / "remote", game / "project.json", service_check_only=True,
                           service_observer=observe, engine_debug=True)
    assert witness["service_check_passed"]
    ends = play_station(game, output / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "native-set-cross-room-object-state.json").write_text(json.dumps({
        "pixels": witness["service_observation"], "both_endings_passed": True, "checkpoint_unchanged": True,
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
        "linked_sha256": {p.name: sha256(p.read_bytes()).hexdigest() for p in game.glob("tentacle.*")},
    }, indent=2) + "\n")


if __name__ == "__main__":
    verify(Path(sys.argv[1]))
