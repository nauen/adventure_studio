"""Held follow-up: cold-load the exact Station 7 export with cues still pending."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import ImageGrab

from adventure_studio.scumm_save_load_probe import (
    open_native_global_menu, verify_global_menu_ready, verify_save_menu_open,
)
from adventure_studio.scumm_station_probe import PANELS, ROOM_COLORS, _click, close_rgb, run
from gradio_browser_v6_music_queue_values import CLEARED, FIRST_BEAT, READINGS
from gradio_browser_v6_queued_music import CONFIRMED
from replay_station_v6_balanced_scene_pause import OPEN, CLOSE, PULL, ROOF, TIMER
from station_named_music_pcm import measure_window
from station_named_score_observer import LOOK, STATUS_OPEN, FINISHED


def frame():
    return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")


def wait_for_tint(output, process, label, tint, timeout=4, point=ROOF):
    limit = time.monotonic() + timeout
    rgb = bytes.fromhex(tint.removeprefix("#")) if isinstance(tint, str) else tint
    while process.poll() is None and time.monotonic() < limit:
        snap = frame()
        if close_rgb(snap.getpixel(point), rgb, 8):
            snap.save(output / (label + ".png"))
            return time.monotonic()
        time.sleep(.025)
    frame().save(output / (label + "-missing.png"))
    raise AssertionError(f"{label}: expected {tint} in the running save probe")


def interact(verb, panel="status"):
    _click(*verb)
    _click(*PANELS[panel][2])


def sample(output, proc, label, count):
    interact(PULL)
    wait_for_tint(output, proc, label + "-sample", FINISHED)
    interact(LOOK)
    source, marker, tint = READINGS[count]
    wait_for_tint(output, proc, label + "-value", tint)
    return count, source, marker


def replay(browser, output):
    output.mkdir(parents=True, exist_ok=True)
    artifact = json.loads((browser / "chrome-named-score.json").read_text())
    project, archive = browser / "saved.studio.json", browser / "adventure.zip"
    assert artifact["passed"] and artifact["fresh_reopen_width"] == 430
    assert sha256(project.read_bytes()).hexdigest() == artifact["saved_sha256"]
    assert sha256(archive.read_bytes()).hexdigest() == artifact["archive_sha256"]
    game, initial, loaded = (output / name for name in ("game", "before-save", "cold-reload"))
    for directory in (game, initial, loaded):
        directory.mkdir()
    with ZipFile(archive) as source:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(source.read(name))
    for name in ("tentacle.000", "tentacle.001"):
        assert sha256((game / name).read_bytes()).hexdigest() == artifact["linked_sha256"][name]

    def save_pending(directory, proc):
        interact(OPEN)
        started = wait_for_tint(directory, proc, "theme-playing", STATUS_OPEN)
        interact(CLOSE)
        wait_for_tint(directory, proc, "queue-authored", CONFIRMED)
        reading = sample(directory, proc, "before-save", 2)
        open_native_global_menu()
        assert time.monotonic() < started + (FIRST_BEAT - 1) * .5 - .20
        menu, picker = (directory / (name + ".png") for name in ("save-menu", "slot-picker"))
        frame().save(menu)
        verify_global_menu_ready(menu)
        _click(512, 367)
        time.sleep(2)
        frame().save(picker)
        verify_save_menu_open(menu, picker)
        _click(298, 285)
        time.sleep(2)
        subprocess.run(["xdotool", "type", "--clearmodifiers", "--delay", "60", "Station pending music"],
                       check=True, timeout=15)
        _click(618, 414)
        until = time.monotonic() + 5
        while proc.poll() is None and time.monotonic() < until:
            slots = list(directory.glob("station-saves-*/tentacle.s01"))
            if len(slots) == 1 and slots[0].stat().st_size:
                return {"reading": reading, "slot": str(slots[0]), "sha256": sha256(slots[0].read_bytes()).hexdigest()}
            time.sleep(.05)
        raise AssertionError("The live interpreter did not write slot 1")

    before = run(game, initial, game / "project.json", service_check_only=True, service_observer=save_pending)
    slot_data = before["service_observation"]
    slot = Path(slot_data["slot"])
    font = sorted(Path("/usr/share/sounds").rglob("*.sf2"))[0]
    pcm = (loaded / "game.raw").resolve()
    rate = 44100
    layer_freq = 440 * 2 ** ((79 - 69) / 12)

    def peak(proc):
        until = time.monotonic() + 3
        while proc.poll() is None and time.monotonic() < until:
            if pcm.exists() and pcm.stat().st_size >= rate * 4 // 5:
                data = pcm.read_bytes()
                end = len(data) / (rate * 4)
                value, = measure_window(data, end - .20, end, rate, (layer_freq,))
                return value
            time.sleep(.025)
        raise AssertionError("Cold-loaded audio did not fill its proof window")

    with (loaded / "scummvm.log").open("w") as log:
        proc = subprocess.Popen([
            "scummvm", f"--path={game.resolve()}", f"--savepath={slot.parent.resolve()}",
            f"--config={slot.parent.resolve() / 'scummvm.ini'}", "--music-driver=fluidsynth", "--music-volume=255",
            f"--soundfont={font}", "--save-slot=1", "tentacle",
        ], stdout=log, stderr=subprocess.STDOUT, env={**os.environ, "SDL_AUDIODRIVER": "disk",
                                                     "SDL_DISKAUDIOFILE": str(pcm)})
        try:
            wait_for_tint(loaded, proc, "saved-service-room", ROOM_COLORS["service"], timeout=15, point=TIMER)
            resume = sample(loaded, proc, "resumed", 2)
            silent_layer = peak(proc)
            result = None
            until = time.monotonic() + 8
            while time.monotonic() < until:
                interact(PULL)
                wait_for_tint(loaded, proc, "next-sample", FINISHED)
                interact(LOOK)
                time.sleep(.2)
                if close_rgb(frame().getpixel(ROOF), bytes.fromhex(READINGS[1][2][1:]), 8):
                    result = sample(loaded, proc, "first-cue-fired-after-load", 1)
                    break
            assert result is not None, "Saved pending cue did not fire after cold load"
            audible_layer = peak(proc)
            assert audible_layer > max(1000, silent_layer * 5), (silent_layer, audible_layer)
            interact(CLOSE, "alarm")
            wait_for_tint(loaded, proc, "clear-on-loaded-game", CLEARED)
            empty = sample(loaded, proc, "empty-after-clear", 0)
        finally:
            proc.terminate()
            proc.wait(timeout=10)
    assert sha256(slot.read_bytes()).hexdigest() == slot_data["sha256"]
    (output / "queue-save-load.json").write_text(json.dumps({
        "passed": True, "archive_sha256": artifact["archive_sha256"],
        "before_save": slot_data["reading"], "after_cold_load": resume,
        "first_fired": result, "after_clear": empty, "unchanged_slot_sha256": slot_data["sha256"],
        "pending_target_pcm": silent_layer, "started_target_pcm": audible_layer,
    }, indent=2) + "\n")


if __name__ == "__main__":
    replay(*map(Path, sys.argv[1:3]))
