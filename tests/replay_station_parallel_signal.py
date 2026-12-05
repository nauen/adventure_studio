"""Research-only X11/PCM witness for a named native alarm routine in Station 7."""
from dataclasses import asdict
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from zipfile import ZipFile

from PIL import ImageGrab

from adventure_studio.scumm_dialogue_probe import _click
from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_station_probe import (
    PANELS, observation, panel_active, run as play_station, station_speech_ink,
)
from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_project import parse_studio_project
from check_station_midi_prepared_audio import read_stereo_s16le
from examples.build_station import EXAMPLE, author_project
from station_imuse_level_oracle import _tone
from station_parallel_signal_fixture import research_service_source
from station_parallel_signal_oracle import Sample, verify_signal


RATE = 44100
PLANNED_SECONDS = 3


def signal_audio(path):
    if not path.exists():
        return 0.0
    size = path.stat().st_size
    width = RATE // 16 * 4
    if size < width:
        return 0.0
    with path.open("rb") as stream:
        stream.seek(size // 4 * 4 - width)
        channels = read_stereo_s16le(stream.read(width), RATE)
    return max(_tone(channel, RATE, 660) for channel in channels)


def watch(output, process, service, *, abort):
    audio = output / "station-alarm.raw"

    def snapshot(index):
        if process.poll() is not None:
            raise RuntimeError("The original interpreter exited during the signal")
        path = output / f"scummvm-signal-{index:03d}.png"
        ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).save(path, compress_level=1)
        return path, observation(output, f"signal-{index:03d}"), signal_audio(audio)

    # Measure idle PCM and existing speech-colored artwork before input.
    idle_path, idle, idle_power = snapshot(0)
    idle_ink = station_speech_ink(idle_path, service)
    threshold = max(idle_power * 3, 35)
    if panel_active(idle, "alarm") or panel_active(idle, "status"):
        raise ValueError("Alarm and status should both start inactive")
    samples = [Sample(-0.2, False, False, False)]
    powers = [round(idle_power, 3)]
    _click(392, 524)  # Existing Push verb.
    time.sleep(.15)
    began = time.monotonic()
    _click(*PANELS["alarm"][2])
    stopped_at = None
    status_seen = False
    activated = False
    while time.monotonic() - began <= PLANNED_SECONDS + .85:
        path, frame, power = snapshot(len(samples))
        now = time.monotonic() - began
        lit = panel_active(frame, "alarm")
        voiced = power >= threshold
        finished = len(station_speech_ink(path, service) - idle_ink) >= 55
        samples.append(Sample(now, lit, voiced, finished))
        powers.append(round(power, 3))
        status_seen |= panel_active(frame, "status")
        activated |= lit and voiced
        if abort and activated and stopped_at is None and now >= .65:
            _click(392, 524)
            time.sleep(.15)
            stopped_at = time.monotonic() - began
            _click(*PANELS["status"][2])
        time.sleep(.06)

    report = {"stopped_at": stopped_at, "threshold_660_hz": threshold, "status_seen": status_seen,
              "samples": [asdict(item) for item in samples], "power_660_hz": powers}
    (output / "signal-observations.json").write_text(json.dumps(report, indent=2) + "\n")
    if abort and (not status_seen or stopped_at is None):
        raise AssertionError("The native status panel did not independently acknowledge the active alarm")
    verify_signal(samples, planned_seconds=PLANNED_SECONDS, stopped_at=stopped_at)
    return {"stopped_at": stopped_at, "status_seen": status_seen, "sample_count": len(samples)}


def run(output, scummc):
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as work:
        story, native = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    service = next(room for room in parse_document(native).rooms if room.name == "Service")
    transformed = []

    def fixture_runner(command, **kwargs):
        input_file = Path(command[-1])
        if Path(command[0]).name == "scc" and input_file.name == "Service.scc":
            source = research_service_source(input_file.read_text(encoding="utf-8"))
            transformed.append(sha256(source.encode()).hexdigest())
            input_file.write_text(source, encoding="utf-8")
            (output / "Service.research.scc").write_text(source, encoding="utf-8")
        return subprocess.run(command, **kwargs)

    archive = export_native_project(native, scummc, output / "research-project.zip",
                                    runner=fixture_runner, story_raw=story)
    if len(transformed) != 1:
        raise AssertionError("The isolated research source must be used exactly once")
    game = output / "game"
    game.mkdir()
    with ZipFile(archive) as linked:
        names = ("tentacle.000", "tentacle.001", "game-goal.json", "project.json")
        hashes = {}
        for name in names:
            content = linked.read(name)
            (game / name).write_bytes(content)
            hashes[name] = sha256(content).hexdigest()
    results = {}
    for mode in ("natural", "cancelled"):
        report = play_station(game, output / mode, game / "project.json", service_check_only=True,
                              service_observer=lambda folder, proc: watch(folder, proc, service,
                                                                           abort=mode == "cancelled"))
        if not report["service_check_passed"] or report["passed"]:
            raise AssertionError("This is an isolated native service witness, not a full reference regression")
        results[mode] = report["service_observation"]
    (output / "native-parallel-signal.json").write_text(json.dumps({
        "passed": True, "research_only": True, "source_sha256": transformed[0], "linked_sha256": hashes,
        "results": results,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
