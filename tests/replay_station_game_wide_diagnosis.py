"""Play the Studio's shared global diagnosis while crossing both linked rooms."""
from hashlib import sha256
import json
import os
import subprocess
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
    trace = output / "scummvm.log"
    shared_start = "runScript(Global-25)"
    sentence_ended = "runScript(Global-16) from 18-"

    def capture():
        if process.poll() is not None:
            raise RuntimeError("The original interpreter exited during the shared diagnosis")
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def verb(control, target):
        _run(["xdotool", "mousemove", *map(str, control), "sleep", "0.15",
              "click", "1", "sleep", "0.20", "mousemove", *map(str, target),
              "sleep", "0.15", "click", "1", "sleep", "0.25",
              "mousemove", "10", "10"], timeout=5)

    def wait_trace(offset, event):
        until = time.monotonic() + 8
        while time.monotonic() < until:
            with trace.open("rb") as stream:
                stream.seek(offset)
                suffix = stream.read().decode(errors="replace")
            if event in suffix:
                return
            capture()
            time.sleep(.075)
        raise AssertionError(f"Native sentence did not reach {event}: {suffix[-700:]}")

    def sentence(control, target):
        offset = trace.stat().st_size
        verb(control, target)
        wait_trace(offset, sentence_ended)

    def enter(room, target):
        offset = trace.stat().st_size
        _walk_click(*target)
        until = time.monotonic() + 10
        while time.monotonic() < until:
            frame = capture()
            frame.save(output / "scummvm-cue-room.png")
            if in_room(observation(output, "cue-room"), room):
                frame.save(output / f"diagnosis-in-{room}.png")
                wait_trace(offset, sentence_ended)
                return
            time.sleep(.075)
        raise AssertionError(f"Door did not reach {room}")

    def read(label):
        offset = trace.stat().st_size
        baseline = capture()
        # Stock's right-click selects the highlighted default Look at
        # on StatusPanel. Its bootstrap binds but does not dispatch the
        # 'l' key as a native verb, so use the real object shortcut.
        _run(["xdotool", "mousemove", *map(str, STATUS), "sleep", "0.20",
              "click", "3", "sleep", "0.25", "mousemove", "10", "10"], timeout=5)
        def changed(before, after, box):
            first, last = before.crop(box), after.crop(box)
            if mode != "room-exit":
                return sum(ImageChops.difference(first, last).convert("L").histogram()[20:])
            # The normal notice uses the observed stock charset blue in
            # this fixture. A returning ego can still cross the notice boxes.
            glyph = (65, 129, 189)
            return sum((a != glyph and b == glyph)
                       for a, b in zip(first.getdata(), last.getdata()))

        needle = time.monotonic() + 6
        while time.monotonic() < needle:
            frame = capture()
            pixels = {name: changed(baseline, frame, box) for name, box in REGIONS.items()}
            hits = [value for value, count in pixels.items() if count >= 100]
            if hits:
                assert len(hits) == 1, pixels
                frame.save(output / f"{label}-{hits[0]}.png")
                clear_at = time.monotonic() + 5
                while time.monotonic() < clear_at:
                    later = capture()
                    if changed(baseline, later, REGIONS[hits[0]]) < 40:
                        wait_trace(offset, sentence_ended)
                        return hits[0]
                    time.sleep(.05)
                raise AssertionError(f"Diagnosis notice did not clear during {label}")
            time.sleep(.055)
        frame.save(output / f"{label}-missing.png")
        raise AssertionError(f"Diagnosis notice missing during {label}: {pixels}")

    def start(key, target):
        offset = trace.stat().st_size
        verb(key, target)
        wait_trace(offset, shared_start)
        started = time.monotonic()
        wait_trace(offset, sentence_ended)
        return started

    if mode == "room-exit":
        def count():
            return trace.read_text(errors="replace").count(shared_start)

        assert count() == 0, "Entering Service started a departure event"
        for number, (room, door, back, expected) in enumerate((
            ("control", SERVICE_EXIT, CONTROL_DOOR, "running"),
            ("reactor", (800, 400), (448, 400), "completed"),
        ), 1):
            offset = trace.stat().st_size
            enter(room, door)
            wait_trace(offset, shared_start)
            assert count() == number, f"{room} did not receive exactly one departure event"
            # Reactor → Service leaves an unrelated source room. Do not
            # attempt the later airlock exit before the reference repairs.
            time.sleep(3.2)
            enter("service", back)
            assert read(f"after-departure-{number}") == expected
            assert count() == number, f"Leaving {room} re-fired the Service event"

        from adventure_studio.scumm_save_load_probe import (
            open_native_global_menu, verify_global_menu_ready, verify_no_original_menu_behind_gmm,
        )
        from adventure_studio.scumm_dialogue_probe import _click
        arg, = (value for value in process.args if value.startswith("--savepath="))
        slot = Path(arg.split("=", 1)[1]) / "tentacle.s01"
        assert not slot.exists()
        open_native_global_menu()
        time.sleep(2)
        menu = output / "exit-event-save-menu.png"
        capture().save(menu)
        verify_global_menu_ready(menu)
        verify_no_original_menu_behind_gmm(menu)
        _click(512, 367)
        time.sleep(2)
        _click(298, 285)
        time.sleep(2)
        _run(["xdotool", "type", "--clearmodifiers", "Station nach zwei Raumwechseln"], timeout=8)
        _click(618, 414)
        until = time.monotonic() + 10
        while not slot.is_file() and time.monotonic() < until:
            time.sleep(.15)
        assert slot.is_file() and slot.stat().st_size
        slot_before = sha256(slot.read_bytes()).hexdigest()
        enter("control", SERVICE_EXIT)
        assert count() == 3, "The reference state was not changed after saving"
        time.sleep(3.2)
        args = [*process.args[:-1], "--save-slot=1", process.args[-1]]
        process.terminate()
        process.wait(timeout=10)
        trace = output / "exit-event-reload.log"
        with trace.open("wb") as stream, subprocess.Popen(
            args, stdout=stream, stderr=subprocess.STDOUT, env={**os.environ, "SDL_AUDIODRIVER": "dummy"},
        ) as process:
            try:
                # DEBUG: Area is a mouse/key trace, not a load-ready event.
                until = time.monotonic() + 10
                while time.monotonic() < until:
                    capture().save(output / "scummvm-exit-event-loaded.png")
                    if in_room(observation(output, "exit-event-loaded"), "service"):
                        break
                    time.sleep(.15)
                else:
                    raise AssertionError("The native slot did not restore Service")
                time.sleep(2)
                assert read("exit-count-after-load") == "completed"
                assert count() == 0 and sha256(slot.read_bytes()).hexdigest() == slot_before
            finally:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
        return {"starts_on_two_different_exits": True, "completion_survives_room_change": True,
                "entry_and_unrelated_rooms_do_not_start_the_event": True,
                "native_checkpoint_restores_two_without_refiring": True,
                "native_exit_checkpoint_sha256": slot_before}

    if mode == "game-start":
        boot_trace = trace.read_text(errors="replace").split("DEBUG: Area=", 1)[0]
        assert boot_trace.count(shared_start) == 1, "The new-game routine did not start before player input"
        assert read("new-game-status") == "running"  # This fixture uses the same slot for “SYSTEM BEREIT”.
        enter("control", SERVICE_EXIT)
        enter("service", CONTROL_DOOR)
        assert read("after-room-return") == "running"
        assert trace.read_text(errors="replace").count(shared_start) == 1
        return {"new_game_before_input": True, "still_once_after_room_return": True}
    if mode == "game-load":
        # The previous fresh run and the native reload share the same trace.
        assert trace.read_text(errors="replace").count(shared_start) == 1
        assert read("after-native-load") == "running"
        return {"preserved_single_start_after_native_load": True}

    if mode == "complete":
        started = start(PULL, STATUS)
        assert read("started-in-service") == "running"
        enter("control", SERVICE_EXIT)
        # Wait for the duplicate request to execute before issuing Walk to.
        sentence(PUSH, CONTROL_DOOR)
        assert trace.read_text(errors="replace").count(shared_start) == 1
        enter("service", CONTROL_DOOR)
        assert read("returned") == "running"
        time.sleep(max(0, started + 9.5 - time.monotonic()))
        assert read("finished") == "completed"
        return {"started_in_service": True, "duplicate_start_ignored": True,
                "running_after_return": True, "completed_after_return": True}
    enter("control", SERVICE_EXIT)
    start(PUSH, CONTROL_DOOR)
    enter("service", CONTROL_DOOR)
    assert read("remote-start") == "running"
    sentence(CLOSE, STATUS)
    assert read("cancelled-in-new-room") == "aborted"
    return {"running_after_crossing": True, "cancelled_in_different_room": True}


def run(browser, output, *, game_start=False, room_exit=False):
    output.mkdir(parents=True, exist_ok=True)
    evidence = json.loads((browser / "browser-room-cue.json").read_text())
    file, mode = (("station-start-event", "game-start") if game_start else
                  ("station-exit-event", "room-exit") if room_exit else
                  ("station-shared-diagnosis", "game-wide"))
    saved = browser / f"{file}.studio.json"
    archive = browser / f"{file}.zip"
    assert evidence["passed"] and evidence.get("mode") == mode
    assert sha256(saved.read_bytes()).hexdigest() == evidence["saved_sha256"]
    assert sha256(archive.read_bytes()).hexdigest() == evidence["archive_sha256"]
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json"):
            (game / name).write_bytes(linked.read(name))
    assert {name: sha256((game / name).read_bytes()).hexdigest()
            for name in ("tentacle.000", "tentacle.001")} == evidence["linked_sha256"]
    if game_start:
        endings = play_station(
            game, output / "both-endings", game / "project.json",
            service_observer=lambda folder, player: observe(folder, player, "game-start"),
            loaded_service_observer=lambda folder, player: observe(folder, player, "game-load"),
        )
        result = {**endings["service_observation"], **endings["loaded_service_observation"]}
    elif room_exit:
        attempt = play_station(game, output / "room-exit", game / "project.json", service_check_only=True,
                               service_observer=lambda folder, player: observe(folder, player, "room-exit"))
        assert attempt["service_check_passed"]
        result = attempt["service_observation"]
        endings = play_station(game, output / "both-endings", game / "project.json")
    else:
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
    run(*map(Path, sys.argv[1:3]), game_start="--game-start" in sys.argv[3:],
        room_exit="--room-exit" in sys.argv[3:])
