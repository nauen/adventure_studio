"""Stock X11 and PCM proof using the regular export of a saved Studio cue fixture."""
from dataclasses import asdict, replace
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import tempfile
import time
from zipfile import ZipFile

from PIL import ImageChops, ImageGrab

from adventure_studio.scumm_dialogue_probe import _click, _walk_click
from adventure_studio.scumm_station_probe import (
    PANELS, close_rgb, in_room, observation, panel_active, run as play_station,
)
from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from check_station_midi_prepared_audio import read_stereo_s16le
from examples.build_station import EXAMPLE, author_project
from station_imuse_level_oracle import _tone
from station_parallel_signal_fixture import COMPLETION_RGB
from test_native_room_cue_persistence import NativeRoomCuePersistenceTests
from station_parallel_signal_oracle import Sample, verify_room_departure, verify_signal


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


def witness_state(output, process, mode):
    regions = {"running": (428, 236, 668, 269), "completed": (428, 287, 668, 320),
               "aborted": (428, 332, 668, 365)}
    expected = "completed" if mode == "natural" else "aborted"

    def capture():
        if process.poll() is not None:
            raise RuntimeError("The original interpreter exited during the puzzle-state check")
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    baseline = capture()
    _click(399, 552)  # Existing Pull verb executes the test's read-only status notice.
    time.sleep(.15)
    _click(*PANELS["status"][2])
    until = time.monotonic() + 6
    while time.monotonic() < until:
        current = capture()
        changed = {name: sum(ImageChops.difference(baseline.crop(box), current.crop(box))
                             .convert("L").histogram()[20:]) for name, box in regions.items()}
        if changed[expected] >= 100:
            assert max(n for name, n in changed.items() if name != expected) < 70, changed
            current.save(output / f"diagnosis-{expected}.png")
            return {"expected": expected, "pixels": changed}
        time.sleep(.06)
    current.save(output / f"diagnosis-{expected}-missing.png")
    raise AssertionError(f"Expected {expected} diagnosis after {mode}: {changed}")


def watch(output, process, *, mode, puzzle=False):
    audio = output / "station-alarm.raw"
    abort, depart = mode == "cancelled", mode == "departure"

    def snapshot(index):
        if process.poll() is not None:
            raise RuntimeError("The original interpreter exited during the signal")
        path = output / f"scummvm-signal-{index:03d}.png"
        image = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
        image.save(path, compress_level=1)
        roof_color = image.getpixel((400, 192))
        return roof_color, observation(output, f"signal-{index:03d}"), signal_audio(audio)

    # The moving actor sprites and the HUD share the default caption index;
    # use a separate visible ceiling color that only this completion changes.
    idle_roof, idle, idle_power = snapshot(0)
    if not close_rgb(idle_roof, (39, 49, 62), 10):
        raise ValueError(f"Expected the original Service ceiling, got {idle_roof}")
    threshold = max(idle_power * 3, 35)
    if panel_active(idle, "alarm") or panel_active(idle, "status"):
        raise ValueError("Alarm and status should both start inactive")
    samples = [Sample(-0.2, False, False, False)]
    powers = [round(idle_power, 3)]
    roofs = [idle_roof]
    room_trace = ["service"]
    exit_sent = returned_sent = False
    _click(392, 524)  # Existing Push verb.
    time.sleep(.15)
    began = time.monotonic()
    _click(*PANELS["alarm"][2])
    stop_requested_at = stopped_at = None
    active_at = None
    while True:
        roof, frame, power = snapshot(len(samples))
        now = time.monotonic() - began
        room = next((name for name in ("service", "control") if in_room(frame, name)), "unknown")
        room_trace.append(room)
        lit = room == "service" and panel_active(frame, "alarm")
        voiced = power >= threshold
        finished = close_rgb(roof, COMPLETION_RGB, 12)
        samples.append(Sample(now, lit, voiced, finished))
        powers.append(round(power, 3))
        roofs.append(roof)
        if stopped_at is None and room == "service" and panel_active(frame, "status"):
            stopped_at = now
        if active_at is None and lit and voiced:
            active_at = now
        if abort and active_at is not None and stop_requested_at is None and now - active_at >= .65:
            _click(392, 524)
            time.sleep(.15)
            stop_requested_at = time.monotonic() - began
            _click(*PANELS["status"][2])
        if depart and active_at is not None and not exit_sent and now - active_at >= .30:
            _walk_click(240, 400)  # Existing Service -> Control passage.
            exit_sent = True
        if depart and exit_sent and not returned_sent and room == "control":
            _walk_click(768, 400)  # Existing Control -> Service passage.
            returned_sent = True
        if active_at is None:
            deadline = 8
        else:
            deadline = active_at + (8 if depart else PLANNED_SECONDS + .85)
        if now >= deadline:
            break
        time.sleep(.06)

    # A Push can walk the character to the object before the script starts.
    # Measure the authored three seconds from actual observed activation.
    if active_at is not None:
        samples = [replace(sample, seconds=sample.seconds - active_at) for sample in samples]
        stopped_at = stopped_at - active_at if stopped_at is not None else None
        stop_requested_at = stop_requested_at - active_at if stop_requested_at is not None else None
    report = {"started_at_click_offset": active_at, "stopped_at": stopped_at, "threshold_660_hz": threshold,
              "stop_requested_at": stop_requested_at, "status_seen": stopped_at is not None, "ceiling_rgb": roofs, "room_trace": room_trace,
              "samples": [asdict(item) for item in samples], "power_660_hz": powers}
    (output / "signal-observations.json").write_text(json.dumps(report, indent=2) + "\n")

    if depart:
        verify_room_departure(zip(room_trace, samples), service="service", next_room="control",
                              planned_seconds=PLANNED_SECONDS)
    else:
        verify_signal(samples, planned_seconds=PLANNED_SECONDS, stopped_at=stopped_at if abort else None,
                      stop_requested_at=stop_requested_at)
    return {"stop_requested_at": stop_requested_at, "stopped_at": stopped_at,
            "status_seen": stopped_at is not None, "sample_count": len(samples),
            **({"diagnosis": witness_state(output, process, mode)} if puzzle else {})}


def run(output, scummc, browser_output=None):
    output.mkdir(parents=True, exist_ok=True)
    if browser_output is None:
        with tempfile.TemporaryDirectory() as work:
            story, native = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        fixture = NativeRoomCuePersistenceTests()
        fixture.original = json.loads(native)
        project = fixture.warning_project()
        red, green, blue = COMPLETION_RGB
        project["room_cues"][0]["steps"].append(
            dict(type="room_color", index=9, red=red, green=green, blue=blue))
        saved = output / "station-warning.studio.json"
        saved.write_text(canonical_studio_project(story, json.dumps(project)), encoding="utf-8")
        story, native = parse_studio_project(saved.read_text(encoding="utf-8"))
        archive = export_native_project(native, scummc, output / "station-warning.zip", story_raw=story)
    else:
        saved = browser_output / "station-warning.studio.json"
        archive = browser_output / "station-warning.zip"
        browser_report = json.loads((browser_output / "browser-room-cue.json").read_text())
        if (not browser_report["passed"] or sha256(saved.read_bytes()).hexdigest() != browser_report["saved_sha256"]
                or sha256(archive.read_bytes()).hexdigest() != browser_report["archive_sha256"]):
            raise ValueError("The playable game differs from the original browser export")
    game = output / "game"
    game.mkdir()
    with ZipFile(archive) as linked:
        names = ("tentacle.000", "tentacle.001", "game-goal.json", "project.json")
        hashes = {}
        for name in names:
            content = linked.read(name)
            (game / name).write_bytes(content)
            hashes[name] = sha256(content).hexdigest()
    if browser_output is not None and any(hashes[name] != digest
                                          for name, digest in browser_report["linked_sha256"].items()):
        raise ValueError("Linked files changed in transit from the browser")
    puzzle = browser_output is not None and browser_report.get("mode") == "puzzle-state"
    results = {}
    for mode in ("natural", "cancelled", "departure"):
        report = play_station(game, output / mode, game / "project.json", service_check_only=True,
                              service_observer=lambda folder, proc: watch(folder, proc,
                                                                           mode=mode, puzzle=puzzle))
        if not report["service_check_passed"] or report["passed"]:
            raise AssertionError("This is an isolated native service witness, not a full reference regression")
        results[mode] = report["service_observation"]
    if browser_output is not None:
        # Keep the new focused check separate from the entire original story.
        # Only the warning light expectation changes; both original endings,
        # their save/load retry and the other inventory/actor gates stay on.
        full = play_station(game, output / "both-endings", game / "project.json", alarm_stopped_by_ack=True)
        if not full["passed"] or not full.get("native_both_endings_same_visible_consequence"):
            raise AssertionError("The exact browser export did not preserve both Station endings")
        results["both_endings"] = {
            "passed": True, "same_visible_consequence": True,
            "checkpoint_unchanged": full["native_checkpoint_unchanged"],
        }
    (output / "native-parallel-signal.json").write_text(json.dumps({
        "passed": True, "editor_browser_verified": browser_output is not None, "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
        "zip_sha256": sha256(archive.read_bytes()).hexdigest(), "linked_sha256": hashes,
        "results": results,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]) if len(sys.argv) > 3 else None)
