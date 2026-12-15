"""Measure classic v6 iMUSE player competition without changing ScummVM."""
from dataclasses import replace
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import time
from unittest.mock import patch

from PIL import ImageGrab
from adventure_studio.scumm_project import MusicAsset, canonical_json, parse_document
from adventure_studio.scumm_station_probe import PANELS, _click, close_rgb, run
from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step
from zipfile import ZipFile
from examples.build_station import EXAMPLE, author_project
from replay_station_v6_balanced_scene_pause import OPEN, CLOSE, ROOF
from station_music_bus_stop_scenario import ROOM, PANEL
from station_named_music_pcm import measure_window, midi_track

NOTES = (69, 78, 40, 42, 44, 46, 48, 50, 86)
TRACKS = tuple(f"PriorityTrack{i}" for i in range(len(NOTES)))
FREQUENCIES = tuple(440 * 2 ** ((NOTES[i]-69)/12) for i in (0, 1, 8))
# In the diagnostic compiler path only, pitch values identify test priorities.
PRIORITIES = {1: 200, -1: 16}


def fixture(folder):
    _, raw = parse_studio_project(author_project(EXAMPLE.read_text(), folder))
    doc = parse_document(raw)
    assets = tuple(MusicAsset(name, midi_track(((note, 40000),), i))
                   for i, (name, note) in enumerate(zip(TRACKS, NOTES, strict=True)))
    raw = canonical_json(replace(doc, music_assets=(*doc.music_assets, *assets)))

    def step(verb, kind, target=None, value=None, color=None):
        nonlocal raw
        raw = append_sequence_step(raw, ROOM, PANEL, verb, kind, None, None, target, value,
                                   subtitle=color)
    step("Open", "Alle Musikstücke stoppen")
    for track in TRACKS[:8]:
        step("Open", "Musik starten", track)
    step("Open", "Tonhöhe eines Musikstücks ändern", TRACKS[0], 1)
    step("Open", "Tonhöhe eines Musikstücks ändern", TRACKS[1], -1)
    step("Open", "Raumfarbe setzen", value=9, color="#42afea")
    step("Close", "Musik starten", TRACKS[8])
    step("Close", "Raumfarbe setzen", value=9, color="#2ec99e")
    return raw


def observe(output, process):
    pcm = output / "station-alarm.raw"
    result = {}
    for point, label, color in ((OPEN, "full", "42afea"), (CLOSE, "competing", "2ec99e")):
        _click(*point)
        _click(*PANELS["status"][2])
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            assert process.poll() is None
            screenshot = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
            if close_rgb(screenshot.getpixel(ROOF), bytes.fromhex(color), 8):
                screenshot.save(output / (label + ".png"))
                break
            time.sleep(.045)
        else:
            raise AssertionError(f"Native room did not reach {label}")
        time.sleep(.4)
        start = pcm.stat().st_size // 4
        time.sleep(.85)
        end = pcm.stat().st_size // 4
        result[label] = measure_window(pcm.read_bytes(), start/44100, end/44100,
                                       frequencies=FREQUENCIES)
    full, competing = result["full"], result["competing"]
    result["protects_running_track"] = (
        min(full[:2]) > 120 and full[2] < competing[2] * .18
        and competing[0] > full[0] * .65 and competing[1] < full[1] * .18
        and competing[2] > 120
    )
    return result


if __name__ == "__main__":
    output = Path(sys.argv[1])
    output.mkdir(parents=True, exist_ok=True)
    raw = fixture(output / "fixture")
    with patch("adventure_studio.scumm_music_playback.music_playback_command",
               side_effect=lambda step, resolve: (
                   f"imPlayerSetPriority({resolve(step.music_id)}, {PRIORITIES[step.value]});"
               )):
        archive = export_native_project(raw, Path(os.environ["ADVENTURE_STUDIO_SCUMMC"]),
                                        output / "game.zip")
    game = output / "linked"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json"):
            (game / name).write_bytes(linked.read(name))
    report = run(game, output/"proof", game/"project.json", service_check_only=True,
                 engine_debug=True, raw_pcm=True, service_observer=observe)
    assert report["service_check_passed"]
    (output / "music-priority.json").write_text(json.dumps({
        **report["service_observation"], "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
    }, indent=2) + "\n")
