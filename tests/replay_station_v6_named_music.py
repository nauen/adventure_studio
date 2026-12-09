"""Measure independent music layers from the browser's exact Station 7 export."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import ImageGrab

from adventure_studio.scumm_station_probe import PANELS, _click, close_rgb, run
from gradio_browser_v6_named_music import COLORS, ESCAPE_LAST
from replay_station_v6_balanced_scene_pause import OPEN, CLOSE, PULL, ROOF
from station_named_music_pcm import measure_window, verify_named_mix


def observe(output, process):
    pcm = output / "station-alarm.raw"
    rate = 44100

    def position():
        return pcm.stat().st_size / (4 * rate)

    def verify(label, tint, timeout=5):
        want = bytes.fromhex(tint[1:])
        until = time.monotonic() + timeout
        while time.monotonic() < until and process.poll() is None:
            current = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
            if close_rgb(current.getpixel(ROOF), want, 8):
                current.save(output / (label + ".png"))
                return position()
            time.sleep(.025)
        current.save(output / (label + "-missing.png"))
        raise AssertionError((label, current.getpixel(ROOF), want))

    def action(verb, panel, color, label):
        _click(*verb)
        _click(*PANELS[panel][2])
        return verify(label, color)

    def until_audio(target):
        deadline = time.monotonic() + 10
        while position() < target and process.poll() is None:
            if time.monotonic() > deadline:
                raise AssertionError("Native PCM did not reach the next window")
            time.sleep(.02)

    def window(offset):
        return [offset+.24, offset+.62]

    start = action(OPEN, "status", "#57ad9e", "start-existing-theme")
    until_audio(start+.81)
    layers = action(CLOSE, "status", COLORS[0], "start-separate-layer")
    until_audio(layers+.81)
    quieter = action((337,534), "status", COLORS[1], "lower-only-layer")
    until_audio(quieter+.81)
    stopped = action(PULL, "status", COLORS[2], "stop-only-layer")
    later = start + 4.65
    until_audio(later+.63)
    windows = {key: window(offset) for key, offset in
               (("before", start), ("layers", layers), ("quieter", quieter), ("stopped", stopped), ("next_note", later))}
    samples = pcm.read_bytes()
    (output / "normal-mix-observations.json").write_text(json.dumps({
        "windows": windows, "sample_rate": rate,
        "amplitudes": {key: measure_window(samples, *span, rate) for key, span in windows.items()},
    }, indent=2) + "\n")
    mix = verify_named_mix(samples, windows, rate)

    # Reuse the same layer later with a separate skippable interaction.
    escape_running = action(CLOSE, "alarm", COLORS[3], "layer-before-escape")
    until_audio(escape_running+.72)
    during = measure_window(pcm.read_bytes(), *window(escape_running), rate)
    subprocess.run(["xdotool", "key", "Escape"], check=True, timeout=5)
    escape_done = verify("escape-cleanup", ESCAPE_LAST, timeout=2.2)
    assert escape_done - escape_running < 3.2
    until_audio(escape_done+.7)
    after = measure_window(pcm.read_bytes(), *window(escape_done), rate)
    assert during[1] > 100 and during[2] > 100 and after[1] > during[1] * .65 and after[2] < during[2] * .12, (during, after)
    return dict(windows=windows, level_observations=mix, before_escape=during,
                after_escape=after, escape_seconds=round(escape_done-escape_running, 3))


def run_report(browser, output):
    output.mkdir(parents=True, exist_ok=True)
    b = json.loads((browser / "chrome-named-music.json").read_text())
    project, archive = browser/"saved.studio.json", browser/"adventure.zip"
    assert b["passed"] and b["fresh_reopen_width"] == 430
    assert sha256(project.read_bytes()).hexdigest() == b["saved_sha256"]
    assert sha256(archive.read_bytes()).hexdigest() == b["archive_sha256"]
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    for name in ("tentacle.000", "tentacle.001"):
        assert sha256((game / name).read_bytes()).hexdigest() == b["linked_sha256"][name]
    scoped = run(game, output/"probe", game/"project.json", service_check_only=True, service_observer=observe)
    assert scoped["service_check_passed"]
    ends = run(game, output/"both-endings", game/"project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "native-named-music.json").write_text(json.dumps({
        **b, "proof": scoped["service_observation"], "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run_report(*map(Path, sys.argv[1:3]))
