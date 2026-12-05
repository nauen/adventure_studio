"""Measure live music and radio in the exact browser-linked game in stock ScummVM."""
from hashlib import sha256
import json
from math import sqrt
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import ImageGrab

from adventure_studio.scumm_dialogue_probe import _click
from adventure_studio.scumm_station_probe import close_rgb, run as play_station
from check_station_midi_prepared_audio import read_stereo_s16le
from station_imuse_level_oracle import (LevelWindows, _band, _tone,
                                        prove_continuous_marker, prove_level_change)

RATE = 44100
LOW, MARKER, RADIO = 261.625565, 523.251131, 880


def capture(path):
    raw = path.read_bytes()
    return RATE, read_stereo_s16le(raw[:len(raw) // 4 * 4], RATE)


def first_tone(recording, pitch, start=0.0, end=None):
    rate, channels = recording
    width = rate // 10
    last = len(channels[0]) if end is None else min(len(channels[0]), round(end * rate))
    for sample in range(round(start * rate), last - width + 1, width // 2):
        for channel in channels:
            block = channel[sample:sample + width]
            power = sqrt(sum(v * v for v in block) / width)
            magnitude = _tone(block, rate, pitch)
            if magnitude > 40 and magnitude >= power * .38:
                return sample / rate
    return None


def record(game, output, mode, font):
    folder = output / mode
    folder.mkdir(exist_ok=True)
    raw = folder / "runtime.raw"
    command = ["scummvm", f"--path={game.resolve()}", f"--savepath={folder.resolve()}",
               f"--config={folder.resolve() / 'native.ini'}", "--music-driver=fluidsynth", f"--soundfont={font}",
               "--music-volume=255", f"--output-rate={RATE}", "tentacle"]
    with (folder / "scummvm.log").open("w") as log:
        proc = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT, env={
            **os.environ, "SDL_AUDIODRIVER": "disk", "SDL_DISKAUDIOFILE": str(raw.resolve())})
        deadline = time.monotonic() + 45

        def wait(predicate, label):
            while time.monotonic() < deadline and proc.poll() is None:
                value = predicate()
                if value is not None and value is not False:
                    return value
                time.sleep(.05)
            raise RuntimeError(f"{mode}: no {label} while the original game was running")

        def recorded_through(seconds):
            return raw.exists() and raw.stat().st_size >= seconds * RATE * 4

        def screenshot(name):
            frame = ImageGrab.grab(xdisplay=os.environ["DISPLAY"])
            frame.save(folder / (name + ".png"))
            return frame

        try:
            def control_room():
                frame = ImageGrab.grab(xdisplay=os.environ["DISPLAY"])
                return close_rgb(frame.getpixel((208, 224))[:3], (65, 88, 120), 8)

            wait(control_room, "original Control room")
            first_music = wait(lambda: first_tone(capture(raw), LOW) if recorded_through(.2) else None,
                               "audible opening note")
            radio = None
            if mode != "control":
                wait(lambda: recorded_through(first_music + 4), "four seconds of original score")
                _click(399, 552)  # Pull, regular Station 7 verb UI.
                time.sleep(.25)
                _click(304, 400)  # Existing Tool at (56,108), without picking it up.
                radio = wait(lambda: first_tone(capture(raw), RADIO, first_music + 3.8),
                             "radio effect after the explicit Pull")
                screenshot("radio")
                if mode == "escape":
                    wait(lambda: recorded_through(radio + .6), "active ducking cue")
                    subprocess.run(["xdotool", "key", "Escape"], check=True, timeout=5)
                    screenshot("escape")
            wait(lambda: recorded_through(first_music + 18.5), "original late score marker")
            return first_music, radio
        finally:
            if proc.poll() is None:
                proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=5)


def run(output):
    browser = json.loads((output / "browser-music-level.json").read_text())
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
    control_at, _ = record(game, output, "control", font)
    normal_at, normal_radio = record(game, output, "normal", font)
    escape_at, escape_radio = record(game, output, "escape", font)
    control, normal, escape = (capture(output / mode / "runtime.raw") for mode in ("control", "normal", "escape"))
    cue = normal_radio - normal_at
    windows = LevelWindows((1, 2), (cue + 3, cue + 3.85), (cue + 5.25, cue + 7.25))
    result = prove_level_change(control, normal, control_start=control_at, candidate_start=normal_at,
                                windows=windows, native_level=38)
    plain = _band(normal, normal_radio + 1, normal_radio + 2, RADIO)
    early = _band(escape, escape_radio, escape_radio + .55, RADIO)
    stopped = _band(escape, escape_radio + 1.1, escape_radio + 2.0, RADIO)
    assert plain > 60 and early > 60 and stopped < min(early, plain) * .2, (plain, early, stopped)
    recovered = {}
    for key, a, b, frequency in (("after_escape", 7.25, 9.25, LOW), ("stable", 11.5, 13.5, LOW),
                                  ("late_marker", 16.25, 17.75, MARKER)):
        score = _band(control, control_at + a, control_at + b, frequency)
        actual = _band(escape, escape_at + a, escape_at + b, frequency)
        assert score > 10 and .75 <= actual / score <= 1.25, (key, actual, score)
        recovered[key] = actual / score
    prove_continuous_marker(control, escape, control_start=control_at,
                            candidate_start=escape_at, windows=windows)

    # The long diagnostic score is independent of the original alarm-effect
    # thresholds. Let it finish before measuring the Service room sound.
    def allow_opening_score_to_finish(*_):
        time.sleep(24)
        return "Opening score completed before alarm-effect checks"

    gameplay = play_station(game, output / "gameplay", game / "project.json",
                            service_observer=allow_opening_score_to_finish)
    exits = [gameplay["normal_native_ending_exit_code"], gameplay["loaded_native_ending_exit_code"]]
    assert gameplay["passed"] and exits == [0, 0] and hashes() == browser["linked_sha256"]
    (output / "native-music-level.json").write_text(json.dumps({
        "passed": True, "linked_sha256": hashes(), "normal_ratios": result, "escape_ratios": recovered,
        "radio": {"normal": plain, "escape_early": early, "escape_stopped": stopped},
        "ending_exit_codes": exits,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
