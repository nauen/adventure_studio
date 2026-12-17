"""Measure a sub-semitone shift and its reversal without restarting the music."""
from hashlib import sha256
import json
from math import log2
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
from station_imuse_level_oracle import _tone


TARGET, CONTROL = 440., 261.625565


def record(game, folder, font):
    folder.mkdir()
    raw = folder / "runtime.raw"
    command = ["scummvm", f"--path={game.resolve()}", f"--savepath={folder.resolve()}",
               f"--config={folder.resolve() / 'native.ini'}", "--music-driver=fluidsynth",
               f"--soundfont={font}", "--music-volume=255", f"--output-rate={RATE}", "tentacle"]
    with (folder / "scummvm.log").open("w") as log:
        proc = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT, env={
            **os.environ, "SDL_AUDIODRIVER": "disk", "SDL_DISKAUDIOFILE": str(raw.resolve())})
        deadline = time.monotonic() + 40

        def wait(predicate, label):
            while time.monotonic() < deadline and proc.poll() is None:
                result = predicate()
                if result is not None and result is not False:
                    return result
                time.sleep(.045)
            raise RuntimeError(f"No {label}, exit={proc.poll()}")

        def recorded():
            return raw.stat().st_size / (RATE * 4) if raw.exists() else 0

        def frame():
            return ImageGrab.grab(xdisplay=os.environ["DISPLAY"])

        def act(verb):
            _click(*verb)
            time.sleep(.2)
            _click(304, 400)
            return recorded()

        try:
            wait(lambda: close_rgb(frame().getpixel((208, 224))[:3], (65, 88, 120), 8), "Control room")
            time.sleep(.5)
            before = recorded()
            subprocess.run(["xdotool", "key", "o"], check=True, timeout=5)
            time.sleep(.2)
            _click(304, 400)
            start = wait(lambda: first_tone(capture(raw), TARGET, before - .15) if recorded() >= before + .35 else None,
                         "first audible target")
            wait(lambda: recorded() >= start + 2.45, "unshifted note")
            shift = act((399, 552))
            wait(lambda: recorded() >= shift + 2.2, "shifted note")
            reset = act((232, 565))
            wait(lambda: recorded() >= start + 11.15, "restored note and intended late accent")
        finally:
            if proc.poll() is None:
                proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=5)
    return (start, shift, reset), capture(raw)


def frequency(audio, begin, end, center):
    rate, channels = audio
    stride = 6
    left, right = (round(begin * rate), round(end * rate))
    samples = channels[0][left:right:stride]
    rate //= stride
    best, magnitude = 0., 0.
    for index in range(-72, 73):
        hz = center + index * .36
        value = _tone(samples, rate, hz)
        if value > magnitude:
            best, magnitude = hz, value
    assert magnitude > 40, (center, best, magnitude)
    return best


def play(archive, output, report=None):
    if report:
        assert report["passed"] and report["reopen_width"] == 430
        assert report["archive_sha256"] == sha256(archive.read_bytes()).hexdigest()
        assert archive.read_bytes() == (archive.parent / "mobile.zip").read_bytes()
        assert report["saved_sha256"] == sha256((archive.parent / "station-detune.studio.json").read_bytes()).hexdigest()
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    if report:
        assert {k: sha256((game / k).read_bytes()).hexdigest() for k in report["linked_sha256"]} == report["linked_sha256"]
    font = next(iter(sorted(Path("/usr/share/sounds").rglob("*.sf2"))))
    times, audio = record(game, output / "detune", font)
    hz = {str(note): [frequency(audio, clip + .65, clip + 1.75, note) for clip in times] for note in (TARGET, CONTROL)}
    first, shifted, restored = hz[str(TARGET)]
    cents = 1200 * log2(shifted / first)
    accent = first_tone(audio, 659.255114, times[0] + 8.5, times[0] + 11)
    info = {"hz": hz, "shift_cents": cents, "playback_times": times,
            "late_accent": None if accent is None else accent - times[0]}
    print(json.dumps(info), flush=True)
    assert 4 < cents < 99 and abs(restored - first) < 1., info
    assert max(hz[str(CONTROL)]) - min(hz[str(CONTROL)]) < .85, info
    assert accent is not None and 9.1 < accent - times[0] < 9.9, info
    if report:
        ends = play_station(game, output / "both-endings", game / "project.json")
        assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "native-music-detune.json").write_text(json.dumps({
        "passed": True, "browser_exact": bool(report), "measurements": info,
        "both_endings_passed": bool(report), "checkpoint_unchanged": bool(report)
    }, indent=2) + "\n")


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    play(folder / "adventure.zip", folder, json.loads((folder / "browser-music-detune.json").read_text()))
