"""Replay the exact ordinary Studio export in unmodified ScummVM."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from PIL import ImageGrab

from adventure_studio.scumm_dialogue_probe import _click, _run, _walk_click
from adventure_studio.scumm_save_load_probe import (
    open_native_global_menu, verify_global_menu_ready, verify_no_original_menu_behind_gmm,
)
from adventure_studio.scumm_station_probe import ITEMS, close_rgb, in_room, observation, run
from check_v6_named_native_inspection import extract

RGB = (250, 48, 96)
CLOSE, PUSH = (232, 565), (420, 534)
PLAYFIELD = (204, 196, 820, 490)


def frame_at(output, label, process):
    assert process.poll() is None, "Original interpreter stopped"
    frame = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
    frame.save(output / f"scummvm-{label}.png")
    return frame


def wait(output, process, label, predicate, timeout=14):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        frame = frame_at(output, label, process)
        if result := predicate(frame):
            return result
        time.sleep(.15)
    raise AssertionError(f"Native scenario did not reach {label}")


def ink(frame):
    colors = frame.crop(PLAYFIELD).getcolors(640 * 400)
    # Stock ScummVM may quantize the palette in a 16-bit window (RGB565).
    return sum(count for count, rgb in colors if close_rgb(rgb, RGB, 8))


def act(verb):
    _click(*verb)
    time.sleep(.25)
    _click(*ITEMS["relay"][2])
    _run(["xdotool", "mousemove", "10", "10"])


def service_observer(output, process):
    ready = frame_at(output, "before-class-check", process)
    assert ink(ready) == 0
    open_native_global_menu()
    time.sleep(2)
    frame_at(output, "class-save-menu", process)
    verify_global_menu_ready(output / "scummvm-class-save-menu.png")
    verify_no_original_menu_behind_gmm(output / "scummvm-class-save-menu.png")
    _click(512, 367)
    time.sleep(2)
    _click(298, 285)
    time.sleep(2)
    _run(["xdotool", "type", "--clearmodifiers", "Station Objekteigenschaften"], timeout=12)
    _click(618, 414)
    save_dir, = output.glob("station-saves-*")
    slot = save_dir / "tentacle.s01"
    wait(output, process, "saved-in-service", lambda _: slot.is_file()
         and slot.stat().st_size and in_room(observation(output, "saved-in-service"), "service"))

    act(CLOSE)
    start_count = wait(output, process, "initial-class-is-set", lambda f: ink(f) if ink(f) >= 500 else None)
    act(PUSH)
    time.sleep(3)
    _walk_click(240, 400)
    wait(output, process, "room-crossing-to-control",
         lambda _: in_room(observation(output, "room-crossing-to-control"), "control"))
    _walk_click(768, 400)
    wait(output, process, "room-crossing-back-to-service",
         lambda _: in_room(observation(output, "room-crossing-back-to-service"), "service"))
    time.sleep(1)
    assert ink(frame_at(output, "before-class-recheck", process)) == 0
    act(CLOSE)
    numbers = []
    deadline = time.monotonic() + 6
    while time.monotonic() < deadline:
        numbers.append(ink(frame_at(output, "class-remains-cleared", process)))
        time.sleep(.16)
    assert len(numbers) >= 4 and max(numbers) == 0, numbers
    return {"guard_before_mutation_pixels": start_count, "guard_after_room_return_pixels": max(numbers),
            "slot_sha256": sha256(slot.read_bytes()).hexdigest()}


def native(browser, output):
    output.mkdir(parents=True, exist_ok=True)
    archive = browser / "430.zip"
    assert archive.read_bytes() == (browser / "1440.zip").read_bytes()
    game = extract(archive, output / "linked")
    observed = run(game, output / "objects", game / "project.json",
                   service_check_only=True, service_observer=service_observer)
    assert observed["service_check_passed"]
    results = observed["service_observation"]
    save_dir, = (output / "objects").glob("station-saves-*")
    slot = save_dir / "tentacle.s01"
    assert sha256(slot.read_bytes()).hexdigest() == results["slot_sha256"]
    restored = output / "restored"
    restored.mkdir()
    with (restored / "scummvm.log").open("w") as stream:
        process = subprocess.Popen(
            ["scummvm", f"--path={game.resolve()}", f"--savepath={save_dir.resolve()}",
             f"--config={save_dir.resolve() / 'scummvm.ini'}", "--save-slot=1", "tentacle"],
            stdout=stream, stderr=subprocess.STDOUT,
            env={**os.environ, "SDL_AUDIODRIVER": "dummy"})
        try:
            wait(restored, process, "loaded-service",
                 lambda _: in_room(observation(restored, "loaded-service"), "service"))
            time.sleep(2)
            assert ink(frame_at(restored, "loaded-before-check", process)) == 0
            act(CLOSE)
            results["guard_after_loading_earlier_save_pixels"] = wait(
                restored, process, "loaded-membership-restored", lambda f: ink(f) if ink(f) >= 500 else None)
            assert sha256(slot.read_bytes()).hexdigest() == results["slot_sha256"]
        finally:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)
    reference = run(game, output / "reference", game / "project.json")
    assert reference["passed"] and reference["native_both_endings_same_visible_consequence"]
    assert reference["native_checkpoint_unchanged"]
    (output / "named-object-classes.json").write_text(json.dumps({
        **results, "both_endings_passed": True, "checkpoint_unchanged": True,
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
        "linked_sha256": {p.name: sha256(p.read_bytes()).hexdigest() for p in game.glob("tentacle.00?")},
    }, indent=2) + "\n")


if __name__ == "__main__":
    native(Path(sys.argv[1]), Path(sys.argv[2]))
