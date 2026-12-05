"""Measure the visible cue against a score marker, not against mouse timing."""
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
from replay_station_music_position import HELD, OPENING

CONTROL, ARMED, CUE = (65, 88, 120), (170, 85, 34), (43, 155, 160)
NAMES = ("tentacle.000", "tentacle.001")


def record(game, folder, font, tempo, mode):
    folder.mkdir(exist_ok=True)
    raw = folder / "runtime.raw"
    command = ["scummvm", f"--path={game.resolve()}", f"--savepath={folder.resolve()}",
               f"--config={folder.resolve() / 'native.ini'}", "--music-driver=fluidsynth",
               f"--soundfont={font}", "--music-volume=255", f"--output-rate={RATE}", "tentacle"]
    with (folder / "scummvm.log").open("w") as log:
        proc = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT, env={
            **os.environ, "SDL_AUDIODRIVER": "disk", "SDL_DISKAUDIOFILE": str(raw.resolve())})
        deadline = time.monotonic() + 38
        samples = {}

        def wait(predicate, label):
            while time.monotonic() < deadline and proc.poll() is None:
                result = predicate()
                if result is not None and result is not False:
                    return result
                time.sleep(.035)
            raise RuntimeError(f"{folder.name}: no {label}; observed {samples}")

        def recorded():
            return raw.stat().st_size / (RATE * 4) if raw.exists() else 0

        def picture(label, rgb):
            def match():
                shot = ImageGrab.grab(xdisplay=os.environ["DISPLAY"])
                if close_rgb(shot.getpixel((208, 224))[:3], rgb, 5):
                    shot.save(folder / (label + ".png"))
                    return recorded()
                return None
            samples[label] = wait(match, label)

        try:
            picture("control", CONTROL)
            start = wait(lambda: first_tone(capture(raw), OPENING) if recorded() >= .4 else None,
                         "opening pitch")
            samples["opening"] = start
            beat_seconds = tempo / 1e6
            marker = start + 14 * beat_seconds
            trigger = {"normal": start + 1, "escape": start + 1, "past": marker + 1.1,
                       "ended": start + 34 * beat_seconds}[mode]
            wait(lambda: recorded() >= trigger, "planned trigger time")
            _click(399, 552)
            time.sleep(.25)
            _click(304, 400)
            if mode in ("normal", "escape"):
                picture("armed", ARMED)
            else:
                samples["input"] = recorded()
            if mode == "escape":
                wait(lambda: recorded() >= samples["armed"] + .65, "planned Escape time")
                subprocess.run(["xdotool", "key", "Escape"], check=True, timeout=5)
                samples["escape"] = recorded()
            picture("cue", CUE)
            wait(lambda: recorded() >= max(samples["cue"] + .6, marker + 1), "audio beyond expected cue")
            wanted = first_tone(capture(raw), HELD, marker - .35, marker + .75)
            assert wanted is not None, (mode, "no score marker", samples)
            samples["marker"] = wanted
            print(mode, tempo, samples, flush=True)
            if mode == "normal":
                assert samples["cue"] - samples["armed"] > 2, samples
                assert abs(samples["cue"] - wanted) < .42, samples
                # A three-second wall-clock delay would end before the actual cue.
                assert abs(samples["cue"] - (samples["armed"] + 3)) > .7, samples
            elif mode == "escape":
                assert samples["cue"] - samples["escape"] < .75 and wanted - samples["cue"] > 1, samples
            else:
                assert samples["cue"] - samples["input"] < 1.8 and .85 < samples["cue"] - wanted, samples
            return samples
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=5)


def run(output):
    font = next(iter(sorted(Path("/usr/share/sounds").rglob("*.sf2"))))
    summary = {}
    for label in ("fast", "slow"):
        folder = output / label
        proof = json.loads((folder / "browser-sync.json").read_text())
        game = folder / "game"
        game.mkdir(exist_ok=True)
        with ZipFile(folder / "adventure.zip") as bundle:
            for name in ("project.json", "story.json", "game-goal.json", *NAMES):
                (game / name).write_bytes(bundle.read(name))
        linked = {name: sha256((game / name).read_bytes()).hexdigest() for name in NAMES}
        assert proof["passed"] and proof["linked_sha256"] == linked
        modes = ("normal", "escape", "past", "ended") if label == "fast" else ("normal",)
        results = {mode: record(game, folder / mode, font, proof["tempo"], mode) for mode in modes}
        summary[label] = {"linked_sha256": linked, "measurements": results}
        if label == "fast":
            def quiet_after_score(*_):
                time.sleep(17)
                return "Opening music finished before separate alarm-effect checks"
            report = play_station(game, folder / "gameplay", game / "project.json", service_observer=quiet_after_score)
            exits = [report["normal_native_ending_exit_code"], report["loaded_native_ending_exit_code"]]
            assert report["passed"] and exits == [0, 0]
            summary[label]["endings"] = exits
    deltas = [v["measurements"]["normal"]["marker"] - v["measurements"]["normal"]["opening"]
              for v in summary.values()]
    assert 2.3 < deltas[1] - deltas[0] < 3.3, deltas
    (output / "native-music-sync.json").write_text(json.dumps({"passed": True, **summary}, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
