"""Prove the finite music phrase and Escape release in the exact browser export."""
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
from station_imuse_level_oracle import _band, _tone

RATE = 44100
PITCHES = (220.0, 293.664768, 369.994423, 523.251131)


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
            first_music = wait(lambda: first_tone(capture(raw), PITCHES[0])
                               if recorded_through(.2) else None, "audible opening phrase")
            if mode != "control":
                wait(lambda: recorded_through(first_music + .9), "opening phrase before the cue")
                _click(399, 552)
                time.sleep(.25)
                _click(304, 400)
                screenshot("pulled")
                if mode == "escape":
                    # The second pass through B has started at 7s; release
                    # it in the middle rather than racing the loop boundary.
                    wait(lambda: recorded_through(first_music + 9), "second pass through phrase B")
                    subprocess.run(["xdotool", "key", "Escape"], check=True, timeout=5)
                    screenshot("escape")
            wait(lambda: recorded_through(first_music + (17 if mode == "control" else 23.5)),
                 "late musical marker")
            return first_music
        finally:
            if proc.poll() is None:
                proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=5)


def score_shape(data, start, end):
    levels = tuple(_band(data, start, end, pitch) for pitch in PITCHES)
    if max(levels) < 70:
        raise AssertionError(f"Music is absent at {start:.2f}–{end:.2f}s: {levels}")
    total = sum(levels)
    return tuple(value / total for value in levels)


def match_phrases(control, candidate, *, control_start, candidate_start, observations):
    profiles = {name: score_shape(control, control_start + a, control_start + b)
                for name, a, b in (("A", 1, 2), ("B", 4, 6), ("C", 8, 10), ("D", 13, 15))}
    witnessed = []
    for expected, a, b in observations:
        current = score_shape(candidate, candidate_start + a, candidate_start + b)
        distances = sorted((sum(abs(i - j) for i, j in zip(current, shape)), name)
                           for name, shape in profiles.items())
        # Require a recognizable phrase rather than simply a tone at the
        # requested spot. The other three real control profiles are negatives.
        if distances[0][1] != expected or distances[1][0] - distances[0][0] < .10:
            raise AssertionError(f"Expected phrase {expected} at {a}–{b}s, got {distances}")
        witnessed.append((expected, a, b, distances[0][0]))
    return witnessed


def run(output):
    browser = json.loads((output / "browser-music-loop.json").read_text())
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
    for mode in ("control", "normal", "escape"):
        start = record(game, output, mode, font)
        takes[mode] = start, capture(output / mode / "runtime.raw")
    control_start, control = takes["control"]
    observations = {
        "normal": (("A", 1, 2), ("B", 4, 6), ("B", 8, 10), ("B", 12, 14),
                   ("C", 16, 18), ("D", 20, 22)),
        "escape": (("A", 1, 2), ("B", 4, 6), ("B", 8, 9),
                   ("C", 12, 14), ("D", 16, 18)),
    }
    evidence = {mode: match_phrases(control, takes[mode][1], control_start=control_start,
                                     candidate_start=takes[mode][0], observations=checks)
                for mode, checks in observations.items()}

    def allow_opening_score_to_finish(*_):
        time.sleep(17)
        return "Opening score completed before alarm-effect checks"

    gameplay = play_station(game, output / "gameplay", game / "project.json",
                            service_observer=allow_opening_score_to_finish)
    exits = [gameplay["normal_native_ending_exit_code"], gameplay["loaded_native_ending_exit_code"]]
    assert gameplay["passed"] and exits == [0, 0] and hashes() == browser["linked_sha256"]
    (output / "native-music-loop.json").write_text(json.dumps({
        "passed": True, "linked_sha256": hashes(), "phrases": evidence,
        "ending_exit_codes": exits,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
