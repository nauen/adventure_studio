"""Source-only ScummVM probe of tempo and pitch in one active MIDI player."""
from dataclasses import replace
import json
import os
from pathlib import Path
from struct import pack
from statistics import median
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
from replay_station_v6_balanced_scene_pause import OPEN, CLOSE, PULL, ROOF
from station_music_bus_stop_scenario import ROOM, PANEL
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.scumm_music_groups import group_target
from examples.build_station import EXAMPLE, author_project
from check_station_midi_prepared_audio import _energy, read_stereo_s16le

TRACK = "PulseTheme"
RATE = 44100
FREQ = (440.0, 440.0 * 2 ** (5 / 12))
STATES = (
    ("Open", OPEN, "normal", "42afea", None),
    ("Close", CLOSE, "faster", "2ec99e", ("imPlayerSetSpeed", 192)),
    ("LookAt", (310, 534), "higher", "f0d23d", ("imPlayerSetTranspose", 0, 5)),
    ("Push", (410, 534), "held", "9d64ba", ("imPlayerSetSpeed", 0)),
    ("Pull", PULL, "continued", "50697d", ("imPlayerSetSpeed", 128)),
)


def score():
    data = bytearray(b"\x00\xff\x51\x03\x07\xa1\x20")
    data.extend((0, 0xC0, 80))
    for unused in range(120):
        data.extend(_write_vlq(0 if unused == 0 else 240))
        data.extend((0x90, 69, 100))
        data.extend(_write_vlq(240))
        data.extend((0x80, 69, 0))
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
    command, *args = STATES[step.percent][4]
    target = music_symbol(TRACK)
    return f"{command}({target},{','.join(map(str, args))});"


def analyze(raw, frequency):
    signal = read_stereo_s16le(raw, RATE)[0]
    width, hop = int(.055 * RATE), int(.02 * RATE)
    blocks = [signal[pos:pos + width] for pos in range(0, len(signal)-width, hop)]
    levels = [2 * max(_energy(block, RATE, frequency + df) for df in (-4, 0, 4)) ** .5 / width
              for block in blocks]
    pulse_width = int(.02 * RATE)
    rms = [(sum(sample * sample for sample in signal[pos:pos+pulse_width])/pulse_width)**.5
           for pos in range(0, len(signal)-pulse_width, pulse_width)]
    threshold = max(120, max(rms) * .23)
    edges = [i*.02 for i, current in enumerate(rms[1:], 1)
             if current >= threshold and current > 2.4 * max(100, rms[i-1])]
    intervals = [b-a for a,b in zip(edges, edges[1:]) if b-a > .16]
    return {"peak": max(levels), "onsets": len(edges),
            "period": median(intervals) if intervals else None}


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
        time.sleep(.3)
        start = pcm.stat().st_size // 4 * 4
        time.sleep(3.35)
        end = pcm.stat().st_size // 4 * 4
        samples = pcm.read_bytes()[start:end]
        (output / (label + ".pcm")).write_bytes(samples)
        readings[label] = [analyze(samples, frequency) for frequency in FREQ]
        (output / "midi-tempo-key-readings.json").write_text(json.dumps(readings, indent=2) + "\n")

    normal, faster, higher, held, continued = (readings[row[2]] for row in STATES)
    for seen, previous, period in ((normal[0], normal[1], .5), (faster[0], faster[1], 1/3),
                                   (higher[1], higher[0], 1/3), (continued[1], continued[0], .5)):
        assert seen["peak"] > max(160, previous["peak"] * 2.5), readings
        assert seen["onsets"] >= 4 and abs(seen["period"]-period) < .085, readings
    # Native speed zero freezes the event clock; an active note may be held.
    assert max(value["onsets"] for value in held) <= 1, readings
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
