"""Measure grouped music from the exact game exported by the Studio browser."""
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
import time
from zipfile import ZipFile

from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_station_probe import PANELS, run as station
from check_v6_named_native_inspection import extract
from replay_station_cue_capture import VERBS
from station_music_bus_stop_scenario import FREQUENCIES
from station_named_music_pcm import measure_window

RATE = 44100
ASSIGN = re.compile(r"set_volchan \((\d+), (\d+)\)")


def observer(groups):
    group = groups["Grundthema"]
    other = groups["Alarmmusik"]

    def measure(output, process):
        pcm = output / "station-alarm.raw"
        log = output / "scummvm.log"
        readings = {}

        def action(verb, command):
            start = len(log.read_bytes())
            x, y = PANELS["status"][2]
            point = {"LookAt": (310, 534), "Push": (410, 534)}.get(verb) or VERBS[verb]
            subprocess.run(["xdotool", "mousemove", *map(str, point), "sleep", ".15",
                            "click", "1", "sleep", ".22", "mousemove", str(x), str(y), "sleep", ".15",
                            "click", "1", "mousemove", "813", "232"], check=True, timeout=5)
            until = time.monotonic() + 14
            while time.monotonic() < until:
                assert process.poll() is None, (verb, process.returncode)
                trace = log.read_bytes()[start:].decode(errors="replace")
                if command(trace):
                    return trace
                time.sleep(.06)
            raise AssertionError(f"Native {verb} action not confirmed: {trace[-1600:]}")

        def capture(label):
            size = lambda: (pcm.stat().st_size if pcm.exists() else 0) // 4 * 4
            start = size()
            time.sleep(.6)
            assert process.poll() is None, (label, process.returncode)
            samples = pcm.read_bytes()[start:size()]
            readings[label] = measure_window(samples, 0, len(samples) / (RATE * 4),
                                            frequencies=FREQUENCIES[:2])
            (output / "group-readings.json").write_text(json.dumps(readings, indent=2) + "\n")
            return readings[label]

        noise = capture("before")
        started = action("Open", lambda trace: {group, other}.issubset(
            {int(slot) for _, slot in ASSIGN.findall(trace)}))
        second, = [int(sound) for sound, slot in ASSIGN.findall(started) if int(slot) == other]
        time.sleep(.35)
        both = capture("separate")
        action("Close", lambda trace: f"set_channel_volume ({group}, 0)" in trace)
        time.sleep(.35)
        muted = capture("one_group_muted")
        action("LookAt", lambda trace: f"set_channel_volume ({group}, 127)" in trace)
        time.sleep(.35)
        restored = capture("restored")
        action("Push", lambda trace: (str(second), str(group)) in ASSIGN.findall(trace))
        time.sleep(.35)
        displaced = capture("reassigned_to_capped_group")
        assert all(value > max(130, 4*floor) for value, floor in zip(both, noise)), both
        assert muted[0] < .20 * both[0] and muted[1] > .50 * both[1], muted
        assert all(value > .45 * full for value, full in zip(restored, both)), restored
        assert displaced[0] < .20 * both[0] and displaced[1] > .40 * both[1], displaced
        return readings

    return measure


def run(downloads, output):
    archive = downloads / "mobile.zip"
    assert archive.read_bytes() == (downloads / "desktop.zip").read_bytes()
    output.mkdir(parents=True, exist_ok=True)
    game = extract(archive, output / "linked")
    native = game / "project.json"
    document = parse_document(native.read_text())
    groups = {item.label: item.slot for item in document.music_groups}
    assert set(groups) == {"Grundthema", "Alarmmusik"}
    with ZipFile(archive) as source:
        hashes = {name: sha256(source.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
    def unchanged():
        return {name: sha256((game / name).read_bytes()).hexdigest() for name in hashes} == hashes

    assert unchanged()
    heard = station(game, output / "groups", native, service_check_only=True,
                    engine_debug=True, raw_pcm=True, service_observer=observer(groups))
    assert heard["service_check_passed"] and unchanged()
    ending = station(game, output / "endings", native)
    assert ending["passed"] and ending["native_both_endings_same_visible_consequence"]
    assert ending["native_checkpoint_unchanged"] and unchanged()
    (output / "native-music-groups.json").write_text(json.dumps({
        "passed": True, "readings": heard["service_observation"], "native_sha256": hashes,
        "both_endings_passed": True, "checkpoint_unchanged": True,
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
