"""Fresh ScummVM reload of a warning saved while observably running."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from PIL import ImageGrab

from adventure_studio.scumm_dialogue_probe import _click, _run
from adventure_studio.scumm_save_load_probe import (
    open_native_global_menu, verify_global_menu_ready, verify_no_original_menu_behind_gmm,
    verify_save_menu_open,
)
from adventure_studio.scumm_station_probe import (
    PANELS, close_rgb, in_room, observation, panel_active, run as play_station,
)

from replay_station_authored_room_cue import COMPLETION_RGB, signal_audio


def capture(directory, label):
    path = directory / f"scummvm-{label}.png"
    image = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
    image.save(path, compress_level=1)
    return path, observation(directory, label), image.getpixel((400, 192))


def save_running_cue(directory, process):
    pcm = directory / "station-alarm.raw"
    baseline, frame, roof = capture(directory, "before-running-cue")
    if panel_active(frame, "alarm") or close_rgb(roof, COMPLETION_RGB, 12):
        raise AssertionError("The save probe did not start in the unmodified Service room")
    _click(392, 524)
    _click(*PANELS["alarm"][2])
    for i in range(65):
        if process.poll() is not None:
            raise AssertionError("ScummVM exited while waiting for the active warning")
        active, frame, roof = capture(directory, f"before-save-{i:03d}")
        strength = signal_audio(pcm)
        if in_room(frame, "service") and panel_active(frame, "alarm") and strength >= 35:
            break
        time.sleep(.025)
    else:
        raise AssertionError("Neither the alarm light nor the tone proved active at save")
    if close_rgb(roof, COMPLETION_RGB, 12):
        raise AssertionError("The natural completion marker precedes the save")
    open_native_global_menu()
    time.sleep(2)
    menu, _, _ = capture(directory, "active-save-menu")
    verify_global_menu_ready(menu)
    verify_no_original_menu_behind_gmm(menu)
    verify_save_menu_open(active, menu)
    _click(512, 367)
    time.sleep(2)
    picker, _, _ = capture(directory, "active-save-picker")
    verify_save_menu_open(menu, picker)
    _click(298, 285)
    time.sleep(1)
    _run(["xdotool", "type", "--clearmodifiers", "--delay", "45", "Warnsignal aktiv"], timeout=10)
    _click(618, 414)
    for _ in range(55):
        slots = tuple(directory.glob("station-saves-*/tentacle.s01"))
        if len(slots) == 1 and slots[0].stat().st_size:
            return {"slot": str(slots[0]), "strength_before_save": strength,
                    "before_save": active.name, "baseline": baseline.name}
        time.sleep(.10)
    raise AssertionError("ScummVM did not write the actual native slot")


def verify_loaded_trace(trace, *, cancelled):
    if not trace or not trace[0]["lit"] or trace[0]["complete"] or trace[0]["status"]:
        raise ValueError("The first restored Service frame did not show an active, unacknowledged cue")
    if trace[-1]["relative"] < 3.5:
        raise ValueError("No restored observations beyond the original deadline")
    if any(row["lit"] or row["pcm"] >= 35 for row in trace if row["relative"] >= 3.5):
        raise ValueError("The reload left the alarm light or tone stuck")
    if cancelled:
        if not any(row["status"] for row in trace):
            raise ValueError("The status panel did not actually acknowledge after loading")
        if any(row["complete"] for row in trace):
            raise ValueError("The cancelled reloaded cue still executed its completion")
    elif not any(row["complete"] for row in trace):
        raise ValueError("Only the sprite was restored; the saved cue script did not finish")


def fresh_reload(game, mode_dir, slot, *, cancelled):
    mode_dir.mkdir(parents=True, exist_ok=True)
    sounds = sorted(Path("/usr/share/sounds").rglob("*.sf2"))
    if not sounds:
        raise RuntimeError("The stock runtime needs its General MIDI SoundFont")
    pcm = mode_dir / "reload.raw"
    args = ["scummvm", f"--path={game.resolve()}", f"--savepath={slot.parent.resolve()}",
            f"--config={slot.parent.resolve() / 'scummvm.ini'}", "--music-driver=fluidsynth",
            f"--soundfont={sounds[0]}", "--music-volume=255", "--save-slot=1", "tentacle"]
    trace = []
    with (mode_dir / "scummvm.log").open("w", encoding="utf-8") as log:
        proc = subprocess.Popen(args, stdout=log, stderr=subprocess.STDOUT,
                                env={**os.environ, "SDL_AUDIODRIVER": "disk", "SDL_DISKAUDIOFILE": str(pcm.resolve())})
        try:
            begin, restored_at, stopped, index = time.monotonic(), None, False, 0
            while time.monotonic() - begin < 18:
                if proc.poll() is not None:
                    raise RuntimeError("ScummVM exited during the fresh reload")
                _, frame, roof = capture(mode_dir, f"reload-{index:03d}")
                index += 1
                if not in_room(frame, "service"):
                    time.sleep(.04)
                    continue
                now = time.monotonic()
                if restored_at is None:
                    restored_at = now
                elapsed = now - restored_at
                trace.append({"relative": elapsed, "lit": panel_active(frame, "alarm"),
                              "complete": close_rgb(roof, COMPLETION_RGB, 12),
                              "status": panel_active(frame, "status"), "pcm": signal_audio(pcm)})
                if cancelled and not stopped and trace[-1]["lit"]:
                    _click(392, 524)
                    _click(*PANELS["status"][2])
                    stopped = True
                if elapsed >= 4.2:
                    break
                time.sleep(.06)
        finally:
            (mode_dir / "save-load-trace.json").write_text(json.dumps(trace, indent=2) + "\n")
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait(timeout=5)
    verify_loaded_trace(trace, cancelled=cancelled)
    return {"frames": len(trace), "max_reloaded_660_hz": max(row["pcm"] for row in trace),
            "completed": not cancelled, "cancel_verified": cancelled}


def run(game, output):
    initial = play_station(game, output / "save", game / "project.json", service_check_only=True,
                           service_observer=save_running_cue)
    if not initial["service_check_passed"]:
        raise AssertionError("Native save did not come from normal Service gameplay")
    saved = initial["service_observation"]
    slot = Path(saved.pop("slot"))
    digest = hashlib.sha256(slot.read_bytes()).hexdigest()
    results = {
        "save": saved, "slot_sha256": digest,
        "natural": fresh_reload(game, output / "natural", slot, cancelled=False),
        "cancelled": fresh_reload(game, output / "cancelled", slot, cancelled=True),
    }
    if hashlib.sha256(slot.read_bytes()).hexdigest() != digest:
        raise AssertionError("Either reload mutated the checkpoint")
    (output / "native-room-cue-save.json").write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
