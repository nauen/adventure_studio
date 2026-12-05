"""Measure both native music-position actions and Escape from the same Studio export."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import ImageGrab

from adventure_studio.scumm_dialogue_probe import _click
from adventure_studio.scumm_station_probe import close_rgb, run as play_station
from replay_station_music_loop import RATE, capture, first_tone
from station_imuse_level_oracle import _band

OPENING, HELD, LATER = 220.0, 293.664768, 369.994423


def record(game, output, mode, soundfont):
    folder = output / mode
    folder.mkdir(exist_ok=True)
    raw = folder / "runtime.raw"
    command = ["scummvm", f"--path={game.resolve()}", f"--savepath={folder.resolve()}",
               f"--config={folder.resolve() / 'native.ini'}", "--music-driver=fluidsynth",
               f"--soundfont={soundfont}", "--music-volume=255", f"--output-rate={RATE}", "tentacle"]
    with (folder / "scummvm.log").open("w") as log:
        proc = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT, env={
            **os.environ, "SDL_AUDIODRIVER": "disk", "SDL_DISKAUDIOFILE": str(raw.resolve())})
        deadline = time.monotonic() + 40

        def wait(predicate, label):
            while time.monotonic() < deadline and proc.poll() is None:
                result = predicate()
                if result is not None and result is not False:
                    return result
                time.sleep(.035)
            raise RuntimeError(f"{mode}: no {label} while the original game was running")

        def recorded():
            return raw.stat().st_size / (RATE * 4) if raw.exists() else 0

        def frame():
            return ImageGrab.grab(xdisplay=os.environ["DISPLAY"])

        try:
            wait(lambda: close_rgb(frame().getpixel((208, 224))[:3], (65, 88, 120), 8),
                 "Control room")
            start = wait(lambda: first_tone(capture(raw), OPENING) if recorded() >= .4 else None,
                         "opening pitch")
            timing = {"opening": start}

            def cue(label, rgb):
                def seen():
                    shot = frame()
                    if close_rgb(shot.getpixel((208, 224))[:3], rgb, 5):
                        shot.save(folder / (label + ".png"))
                        return recorded()
                    return None
                timing[label] = wait(seen, label)

            if mode != "control":
                wait(lambda: recorded() >= start + .9, "score before the held note")
                _click(*((399, 552) if mode == "direct" else (392, 524)))
                time.sleep(.25)
                _click(304, 400)  # Existing Tool hotspot.
                timing["click"] = recorded()
                if mode != "direct":
                    cue("armed", (170, 85, 34))
                if mode != "escape-before":
                    cue("landed", (43, 155, 160))
                    timing["seek"] = timing["landed"]

                if mode in ("escape-before", "escape-after"):
                    reference = timing["armed"] if mode == "escape-before" else timing["landed"]
                    wait(lambda: recorded() >= reference + .65, "intended Escape time")
                    subprocess.run(["xdotool", "key", "Escape"], check=True, timeout=5)
                    timing["escape"] = recorded()
                    cue("closed", (65, 88, 120))
                    # An ordinary cutscene cannot reach its final color this early.
                    assert timing["closed"] - timing["escape"] < .75, (mode, timing)
                    if mode == "escape-before":
                        timing["seek"] = timing["closed"]
                        assert timing["seek"] - timing["armed"] < 2, timing
            wait(lambda: recorded() >= start + 14, "continuous late audio")
            return timing

        finally:
            if proc.poll() is None:
                proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=5)


def verify_position(control, takes):
    control_timing, original = control
    control_start = control_timing["opening"]
    original_a = _band(original, control_start + 1, control_start + 2, OPENING)
    original_b = _band(original, control_start + 9, control_start + 10, HELD)
    original_c = _band(original, control_start + 13, control_start + 13.75, LATER)
    assert min(original_a, original_b, original_c) > 40
    results = {}
    for mode, (timing, sound) in takes.items():
        # Use the actual script color cue, not the mouse dispatch timestamp.
        # If Escape happened late, the later tone must arrive on the original
        # schedule, not .65s later after a second scan.
        seek = timing["seek"]
        held = _band(sound, seek + .7, seek + 1.65, HELD) / original_b
        opening = _band(sound, seek + .7, seek + 1.65, OPENING) / original_a
        marker_early = _band(sound, seek + 2.15, seek + 2.7, LATER) / original_c
        marker_on_time = _band(sound, seek + 3.15, seek + 3.70, LATER) / original_c
        first_marker = first_tone(sound, LATER, seek + 2, seek + 4.5)
        results[mode] = {**timing, "held": held, "opening_replayed": opening,
                         "marker_early": marker_early, "marker_on_time": marker_on_time,
                         "first_marker": first_marker}
        print(mode, results[mode], flush=True)
        assert opening < .30, (mode, "opening replayed", opening)
        if mode == "direct":
            assert held < .25, (mode, "direct jump unexpectedly reconstructed a note", held)
        else:
            assert .40 <= held <= 1.6, (mode, "held note missing at restored position", held)
        assert marker_early < .35 and .5 <= marker_on_time <= 1.65 and first_marker is not None, (
            mode, "later note arrived at the wrong time", marker_early, marker_on_time)
        assert 2.80 < first_marker - seek < 3.40, (mode, first_marker, timing)
    return results


def run(output):
    browser = json.loads((output / "browser-music-position.json").read_text())
    game = output / "game"
    game.mkdir(exist_ok=True)
    names = ("tentacle.000", "tentacle.001")
    with ZipFile(output / "adventure.zip") as bundle:
        for name in ("project.json", "story.json", "game-goal.json", *names):
            (game / name).write_bytes(bundle.read(name))

    def hashes():
        return {name: sha256((game / name).read_bytes()).hexdigest() for name in names}

    assert browser["passed"] and hashes() == browser["linked_sha256"]
    font = next(iter(sorted(Path("/usr/share/sounds").rglob("*.sf2"))))
    takes = {}
    for mode in ("control", "direct", "resume", "escape-before", "escape-after"):
        timing = record(game, output, mode, font)
        (output / mode / "timing.json").write_text(json.dumps(timing) + "\n")
        takes[mode] = (timing, capture(output / mode / "runtime.raw"))
    results = verify_position(takes.pop("control"), takes)

    def allow_opening_score_to_finish(*_):
        time.sleep(17)
        return "Opening score completed before alarm-effect checks"

    gameplay = play_station(game, output / "gameplay", game / "project.json",
                            service_observer=allow_opening_score_to_finish)
    exits = [gameplay["normal_native_ending_exit_code"], gameplay["loaded_native_ending_exit_code"]]
    assert gameplay["passed"] and exits == [0, 0] and hashes() == browser["linked_sha256"]
    (output / "native-music-position.json").write_text(json.dumps({
        "passed": True, "linked_sha256": hashes(), "endings": exits, "evidence": results,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
