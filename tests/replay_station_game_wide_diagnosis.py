"""Play the Studio's shared global diagnosis while crossing both linked rooms."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import time
from zipfile import ZipFile

from PIL import ImageChops, ImageGrab

from adventure_studio.scumm_dialogue_probe import _run, _walk_click
from adventure_studio.scumm_station_probe import PANELS, in_room, observation, run as play_station

REGIONS = {"running": (428, 236, 668, 269), "completed": (428, 287, 668, 320),
           "aborted": (428, 332, 668, 365)}
PUSH, PULL, CLOSE = (392, 524), (414, 562), (238, 562)
STATUS, CONTROL_DOOR, SERVICE_EXIT = PANELS["status"][2], (768, 400), (240, 400)


def observe(output, process, mode):
    def capture():
        if process.poll() is not None:
            raise RuntimeError("The original interpreter exited during the shared diagnosis")
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def verb(control, target):
        _run(["xdotool", "mousemove", *map(str, control), "sleep", "0.15",
              "click", "1", "sleep", "0.20", "mousemove", *map(str, target),
              "sleep", "0.15", "click", "1", "sleep", "0.25",
              "mousemove", "10", "10"], timeout=5)

    def enter(room, target):
        _walk_click(*target)
        until = time.monotonic() + 10
        while time.monotonic() < until:
            frame = capture()
            frame.save(output / "scummvm-cue-room.png")
            if in_room(observation(output, "cue-room"), room):
                frame.save(output / f"diagnosis-in-{room}.png")
                return
            time.sleep(.075)
        raise AssertionError(f"Door did not reach {room}")

    def read(label):
        baseline = capture()
        # Stock's right-click selects the highlighted default Look at
        # on StatusPanel. Its bootstrap binds but does not dispatch the
        # 'l' key as a native verb, so use the real object shortcut.
        _run(["xdotool", "mousemove", *map(str, STATUS), "sleep", "0.20",
              "click", "3", "sleep", "0.25", "mousemove", "10", "10"], timeout=5)
        needle = time.monotonic() + 6
        while time.monotonic() < needle:
            frame = capture()
            pixels = {name: sum(ImageChops.difference(baseline.crop(box), frame.crop(box))
                                .convert("L").histogram()[20:]) for name, box in REGIONS.items()}
            hits = [value for value, count in pixels.items() if count >= 100]
            if hits:
                assert len(hits) == 1, pixels
                frame.save(output / f"{label}-{hits[0]}.png")
                clear_at = time.monotonic() + 5
                while time.monotonic() < clear_at:
                    later = capture()
                    if sum(ImageChops.difference(baseline.crop(REGIONS[hits[0]]),
                                                later.crop(REGIONS[hits[0]])).convert("L").histogram()[20:]) < 40:
                        return hits[0]
                    time.sleep(.05)
                raise AssertionError(f"Diagnosis notice did not clear during {label}")
            time.sleep(.055)
        frame.save(output / f"{label}-missing.png")
        raise AssertionError(f"Diagnosis notice missing during {label}: {pixels}")

    def start(key, target):
        # The character can walk to the target before executing the chosen
        # sentence. Watch the log of the unmodified interpreter rather than
        # queueing Look at before that sentence has actually started.
        started = time.monotonic()
        verb(key, target)
        deadline = started + 8
        trace = output / "scummvm.log"
        while time.monotonic() < deadline:
            if "runScript(Global-25)" in trace.read_text(errors="replace"):
                return time.monotonic()
            capture()  # Check the process is still alive.
            time.sleep(.075)
        raise AssertionError("The original interpreter did not start the linked diagnosis script")

    if mode == "complete":
        started = start(PULL, STATUS)
        assert read("started-in-service") == "running"
        enter("control", SERVICE_EXIT)
        verb(PUSH, CONTROL_DOOR)  # Request the same running script, not a second local copy.
        enter("service", CONTROL_DOOR)
        assert read("returned") == "running"
        time.sleep(max(0, started + 9.5 - time.monotonic()))
        assert read("finished") == "completed"
        return {"started_in_service": True, "running_after_return": True, "completed_after_return": True}
    enter("control", SERVICE_EXIT)
    start(PUSH, CONTROL_DOOR)
    enter("service", CONTROL_DOOR)
    assert read("remote-start") == "running"
    verb(CLOSE, STATUS)
    # The preceding Look at used the same target, so Ego no longer needs
    # to walk there to dispatch Close.
    assert read("cancelled-in-new-room") == "aborted"
    return {"running_after_crossing": True, "cancelled_in_different_room": True}


def run(browser, output):
    output.mkdir(parents=True, exist_ok=True)
    evidence = json.loads((browser / "browser-room-cue.json").read_text())
    saved = browser / "station-shared-diagnosis.studio.json"
    archive = browser / "station-shared-diagnosis.zip"
    assert evidence["passed"] and evidence.get("mode") == "game-wide"
    assert sha256(saved.read_bytes()).hexdigest() == evidence["saved_sha256"]
    assert sha256(archive.read_bytes()).hexdigest() == evidence["archive_sha256"]
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json"):
            (game / name).write_bytes(linked.read(name))
    assert {name: sha256((game / name).read_bytes()).hexdigest()
            for name in ("tentacle.000", "tentacle.001")} == evidence["linked_sha256"]
    result = {}
    for mode in ("complete", "cancel"):
        attempt = play_station(game, output / mode, game / "project.json", service_check_only=True,
                               service_observer=lambda folder, player: observe(folder, player, mode))
        assert attempt["service_check_passed"]
        result[mode] = attempt["service_observation"]
    endings = play_station(game, output / "both-endings", game / "project.json")
    assert endings["passed"] and endings["native_both_endings_same_visible_consequence"]
    (output / "native-game-wide-diagnosis.json").write_text(json.dumps({
        **evidence, "lifecycle": result,
        "both_endings_passed": True, "checkpoint_unchanged": endings["native_checkpoint_unchanged"],
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
