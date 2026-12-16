"""Small stock-ScummVM check for explicit stop and default start of one track."""
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
from zipfile import ZipFile

from PIL import ImageGrab

from adventure_studio.scumm_station_probe import PANELS, _click, close_rgb, run
from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, import_room_music, set_sequence_skippable
from examples.build_station import EXAMPLE, author_project
from replay_station_v6_balanced_scene_pause import OPEN, ROOF
from station_named_music_pcm import THEME, measure_window, midi_track

KEY = ("Service", "StatusPanel", "Open")
TRACK = "SharedTheme"
PENDING, DONE = "#71a86a", "#9d64ba"


def fixture(folder):
    folder.mkdir()
    _, raw = parse_studio_project(author_project(EXAMPLE.read_text(), folder))
    midi = folder / "theme.mid"
    midi.write_bytes(midi_track(THEME, 0))
    raw = import_room_music(raw, KEY[0], TRACK, midi)
    for kind, asset, value, text in (
        ("Musik stoppen", TRACK, None, None),
        ("Raumfarbe setzen", None, 9, PENDING),
        ("Warten", None, 5, None),
        ("Musik starten", None, None, None),
        ("Raumfarbe setzen", None, 9, DONE),
    ):
        raw = append_sequence_step(raw, *KEY, kind, None, None, asset, value, subtitle=text)
    return set_sequence_skippable(raw, "|".join(KEY), True)


def observe(output, process):
    wave = output/"station-alarm.raw"
    rate = 44100
    period = lambda: wave.stat().st_size / (4 * rate)

    def await_offset(target):
        until = time.monotonic() + 6
        while period() < target and process.poll() is None:
            if time.monotonic() > until:
                raise AssertionError("Native audio did not fill measurement window")
            time.sleep(.025)

    def measure(start):
        await_offset(start+.70)
        return max(measure_window(wave.read_bytes(), start+.22, start+.65, rate)[:2])

    def visible(label, color):
        until = time.monotonic() + 3
        while time.monotonic() < until and process.poll() is None:
            image = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
            if close_rgb(image.getpixel(ROOF), bytes.fromhex(color[1:]), 8):
                image.save(output/(label+".png"))
                return period()
            time.sleep(.03)
        raise AssertionError(f"Native room did not show {label}")

    before = measure(period())
    _click(*OPEN)
    _click(*PANELS["status"][2])
    pause = visible("explicit-stop", PENDING)
    silent = measure(pause)
    subprocess.run(["xdotool", "key", "Escape"], check=True, timeout=5)
    resumed = visible("default-start-after-escape", DONE)
    audible = measure(resumed)
    assert resumed-pause < 3.2 and before > 100 and audible > 100 and silent < before*.20, (before,silent,audible)
    return dict(before=before, silent=silent, audible_after_escape=audible, escape_seconds=resumed-pause)


def verify(output):
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as work:
        raw = fixture(Path(work)/"fixture")
        (output/"linked-native-project.json").write_text(raw)
        archive = export_native_project(raw, Path(os.environ["ADVENTURE_STUDIO_SCUMMC"]), output/"adventure.zip")
    game = output/"game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json"):
            (game / name).write_bytes(linked.read(name))
    report = run(game, output/"probe", game/"project.json", service_check_only=True, service_observer=observe)
    assert report["service_check_passed"]
    (output/"shared-midi.json").write_text(json.dumps({"passed": True, **report["service_observation"]}, indent=2)+"\n")


if __name__ == "__main__":
    verify(Path(sys.argv[1]))
