"""Measure named group assignment and gain in stock v6 iMUSE."""
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import time

from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.scumm_room_notice import DEBUG_CHECKPOINT_KIND
from adventure_studio.scumm_station_probe import PANELS, run as station
from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_sequences import append_sequence_step, compose_story_project
from check_v6_named_native_inspection import extract
from replay_station_cue_capture import VERBS
from station_music_bus_stop_scenario import FREQUENCIES, PANEL, PLAYER_A, PLAYER_B, ROOM, seed
from station_named_music_pcm import measure_window, midi_track

A, B = (f"ResRoom::ASMusic_{asset}" for asset in (PLAYER_A, PLAYER_B))
OPS = {
    "Open": (f"imSetVolchan({A},0);", f"imSetVolchan({B},1);"),
    "Close": ("imSetChannelVolume(0,0);",),
    "LookAt": ("imSetChannelVolume(0,127);",),
    "Push": (f"imSetVolchan({B},0);",),
}
RATE = 44100


def probe(upstream, output):
    output.mkdir(parents=True, exist_ok=True)
    story, raw = seed()
    document = parse_document(raw)
    notes = {PLAYER_A: (65, 0), PLAYER_B: (79, 1)}
    tracks = tuple(replace(track, midi=midi_track(((notes[track.id][0], 57600),), notes[track.id][1]))
                   if track.id in notes else track for track in document.music_assets)
    raw = canonical_json(replace(document, music_assets=tracks, interaction_sequences=tuple(
        scene for scene in document.interaction_sequences
        if (scene.room, scene.hotspot_id, scene.verb) != (ROOM, PANEL, "Push"))))
    for verb in OPS:
        raw = append_sequence_step(raw, ROOM, PANEL, verb, DEBUG_CHECKPOINT_KIND,
                                   None, None, None, None, subtitle=f"MIX {verb.upper()}")
    archive = output / "group-mix.zip"
    instrumented = False

    def compiler(args, **kw):
        nonlocal instrumented
        if Path(args[0]).name == "scc" and Path(args[-1]).name == f"{ROOM}.scc":
            source = Path(args[-1])
            text = source.read_text()
            for verb, commands in OPS.items():
                target = f'dbgPrintBegin();\n            dbgPrint("MIX {verb.upper()}");'
                assert text.count(target) == 1, verb
                text = text.replace(target, "\n            ".join((*commands, target)), 1)
            (output / "Service-instrumented.scc").write_text(text)
            source.write_text(text)
            instrumented = True
        return subprocess.run(args, **kw)

    export_native_project(compose_story_project(story, raw), upstream, archive, runner=compiler, story_raw=story)
    assert instrumented
    game = extract(archive, output / "linked")
    played = station(game, output / "stock", game / "project.json", service_check_only=True,
                     service_observer=measure, raw_pcm=True, engine_debug=True)
    assert played["service_check_passed"]
    (output / "music-group-mixer.json").write_text(json.dumps({
        "passed": True, "diagnostic_only": True, "measurements": played["service_observation"],
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


def measure(output, process):
    pcm = output / "station-alarm.raw"
    log = output / "scummvm.log"

    def click(verb):
        marker = "DEBUG: MIX " + verb.upper()
        count = log.read_text(errors="replace").count(marker)
        x, y = PANELS["status"][2]
        point = {"LookAt": (310, 534), "Push": (410, 534)}.get(verb) or VERBS[verb]
        subprocess.run(["xdotool", "mousemove", *map(str, point), "sleep", ".15",
                        "click", "1", "sleep", ".22", "mousemove", str(x), str(y), "sleep", ".15",
                        "click", "1", "mousemove", "813", "232"], check=True, timeout=5)

        until = time.monotonic() + 14
        while time.monotonic() < until:
            assert process.poll() is None, (verb, process.returncode)
            if log.read_text(errors="replace").count(marker) > count:
                return
            time.sleep(.08)
        raise AssertionError(f"Native {verb} action not confirmed: {log.read_text(errors='replace')[-1800:]}")

    metrics = {}

    def capture(label):
        size = lambda: (pcm.stat().st_size if pcm.exists() else 0) // 4 * 4
        start = size()
        time.sleep(.65)
        assert process.poll() is None, (label, process.returncode, metrics)
        raw = pcm.read_bytes()[start:size()]
        metrics[label] = measure_window(raw, 0, len(raw) / (RATE * 4), frequencies=FREQUENCIES[:2])
        (output / "sampled-group-volumes.json").write_text(json.dumps(metrics, indent=2) + "\n")
        return metrics[label]

    baseline = capture("baseline")
    click("Open")
    time.sleep(.45)
    both = capture("both")
    click("Close")
    time.sleep(.35)
    muted = capture("muted")
    click("LookAt")
    time.sleep(.35)
    restored = capture("restored")
    click("Push")
    time.sleep(.35)
    reassigned = capture("reassigned")
    assert all(value > max(130, 4 * floor) for value, floor in zip(both, baseline)), (both, baseline)
    assert muted[0] < max(baseline[0] + 25, .20 * both[0]) and muted[1] > .50 * both[1], (both, muted)
    assert restored[0] > .45 * both[0] and restored[1] > .50 * both[1], (both, restored)
    assert all(value > .40 * previous for value, previous in zip(reassigned, both)), reassigned
    click("Close")
    time.sleep(.35)
    both_muted = capture("both_muted")
    assert all(value < max(floor + 25, .20 * previous)
               for value, floor, previous in zip(both_muted, baseline, both)), both_muted
    return metrics


if __name__ == "__main__":
    probe(Path(sys.argv[1]), Path(sys.argv[2]))
