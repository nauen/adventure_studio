"""Source-only ScummVM probe: one MIDI player, two independently mixed parts."""
from dataclasses import replace
import json
import os
from pathlib import Path
from struct import pack
import sys
import time
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile

from PIL import ImageGrab

from adventure_studio.scumm_project import MusicAsset, canonical_json, parse_document
from adventure_studio.scumm_station_probe import PANELS, _click, close_rgb, run
from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_midi_tracks import _write_vlq
from adventure_studio.studio_sequences import append_sequence_step, create_music_group, compose_story_project
from replay_station_v6_balanced_scene_pause import OPEN, CLOSE, ROOF
from station_music_bus_stop_scenario import ROOM, PANEL
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.scumm_music_groups import group_target
from examples.build_station import EXAMPLE, author_project
from station_named_music_pcm import measure_window

TRACK = "TwoPartTheme"
RATE = 44100
FREQ = tuple(440 * 2 ** ((note - 69) / 12) for note in (65, 79))
STATES = (
    ("Open", OPEN, "both", "42afea", None),
    ("Close", CLOSE, "part_zero_quiet", "2ec99e", ("imPlayerSetPartVolume", 50)),
    ("LookAt", (310, 534), "part_zero_off", "f0d23d", ("imPlayerSetOnOff", 0)),
    ("Push", (410, 534), "part_zero_restored", "9d64ba", ("imPlayerSetOnOff", 1)),
)


def score():
    data = bytearray(b"\x00\xff\x51\x03\x07\xa1\x20")
    data.extend((0, 0xC0, 80, 0, 0xC1, 80))
    for unused in range(90):
        data.extend((0, 0x90, 65, 100, 0, 0x91, 79, 100))
        data.extend(_write_vlq(360))
        data.extend((0x80, 65, 0, 0, 0x81, 79, 0))
    data.extend(b"\x00\xff\x2f\x00")
    return b"MThd" + pack(">IHHH", 6, 0, 1, 480) + b"MTrk" + pack(">I", len(data)) + data


def fixture():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    document = parse_document(raw)
    raw = canonical_json(replace(document, music_assets=(*document.music_assets, MusicAsset(TRACK, score()))))
    raw = create_music_group(raw, "Diagnose")
    raw = append_sequence_step(raw, ROOM, PANEL, "Open", "Musik starten", None, None, TRACK, None)
    for index, (verb, _, _, rgb, command) in enumerate(STATES):
        if command:
            raw = append_sequence_step(raw, ROOM, PANEL, verb, "Lautstärke einer Musikgruppe ändern",
                                       None, None, group_target(0), index)
        raw = append_sequence_step(raw, ROOM, PANEL, verb, "Raumfarbe setzen", None, None, None, 9, subtitle="#" + rgb)
    return compose_story_project(story, raw)


def native_command(step, groups, music_symbol):
    # This substitution is diagnostic only. The product still exports its normal groups.
    command, value = STATES[step.percent][4]
    target = music_symbol(TRACK)
    if value == 1 and command == "imPlayerSetOnOff":
        return f"{command}({target},0,1); imPlayerSetPartVolume({target},0,127);"
    return f"{command}({target},0,{value});"


def observe(output, process):
    pcm = output / "station-alarm.raw"
    readings = {}
    for _, point, label, rgb, _ in STATES:
        _click(*point)
        _click(*PANELS["status"][2])
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            assert process.poll() is None
            screenshot = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
            if close_rgb(screenshot.getpixel(ROOF), bytes.fromhex(rgb), 8):
                screenshot.save(output / (label + ".png"))
                break
            time.sleep(.045)
        else:
            raise AssertionError(f"Native action did not reach {label}")
        time.sleep(.25)
        start = pcm.stat().st_size // 4 * 4
        time.sleep(1.05)
        end = pcm.stat().st_size // 4 * 4
        samples = pcm.read_bytes()[start:end]
        readings[label] = measure_window(samples, 0, len(samples)/(RATE*4), frequencies=FREQ)
        (output / "midi-part-readings.json").write_text(json.dumps(readings, indent=2) + "\n")

    baseline, quiet, off, restored = (readings[row[2]] for row in STATES)
    assert min(baseline) > 200, baseline
    assert .025 < quiet[0]/baseline[0] < .65, readings
    assert off[0] < .04 * baseline[0] and restored[0] > .50 * baseline[0], readings
    assert all(.45 < stage[1]/baseline[1] < 1.65 for stage in (quiet, off, restored)), readings
    return readings


if __name__ == "__main__":
    output = Path(sys.argv[1])
    output.mkdir(parents=True, exist_ok=True)
    if len(sys.argv) > 2:
        archive = Path(sys.argv[2])
    else:
        raw = fixture()
        (output / "input-project.json").write_text(raw)
        with patch("adventure_studio.scumm_music_groups.music_group_command", native_command):
            archive = export_native_project(raw, Path(os.environ["ADVENTURE_STUDIO_SCUMMC"]), output/"game.zip")
    game = output / "linked"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json"):
            (game / name).write_bytes(linked.read(name))
    report = run(game, output/"probe", game/"project.json", service_check_only=True,
                 engine_debug=True, raw_pcm=True, service_observer=observe)
    assert report["service_check_passed"]
