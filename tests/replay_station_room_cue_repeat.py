"""Focused stock ScummVM check for no duplicate cue and a clean later start."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import time
from zipfile import ZipFile

from PIL import ImageGrab

from adventure_studio.scumm_dialogue_probe import _click
from adventure_studio.scumm_station_probe import (
    PANELS, close_rgb, in_room, observation, panel_active, run as play_station,
)
from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_project import parse_studio_project
from replay_station_authored_room_cue import signal_audio
from station_parallel_signal_fixture import COMPLETION_RGB
from test_station_room_cue_repeat_contract import verify_two_runs
from test_station_room_cue_repeat_fixture import repeatable_warning


def observe(output, process):
    audio = output / "station-alarm.raw"
    samples = []
    first = {"start": None, "repeat_input": None, "finish": None, "completions": 0, "tail_audible": False}
    second = {"start": None, "finish": None, "completions": 0, "tail_audible": False}
    report = {"first": first, "second": second, "samples": samples}
    began = time.monotonic()

    def sample():
        if process.poll() is not None:
            raise RuntimeError("ScummVM exited during the repeat test")
        label = f"repeat-{len(samples):03d}"
        image = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
        image.save(output / f"scummvm-{label}.png", compress_level=1)
        frame = observation(output, label)
        if not in_room(frame, "service"):
            raise ValueError("The repeat test left the Service room")
        return {"seconds": time.monotonic() - began, "lit": panel_active(frame, "alarm"),
                "ack": panel_active(frame, "status"), "power_660_hz": signal_audio(audio),
                "complete": close_rgb(image.getpixel((400, 192)), COMPLETION_RGB, 12)}

    def pull(panel):
        _click(399, 552)
        time.sleep(.15)
        _click(*PANELS[panel][2])

    baseline = sample()
    samples.append(baseline)
    if baseline["lit"] or baseline["ack"] or baseline["complete"]:
        raise ValueError("Expected idle Station 7 panels before testing")
    threshold = max(35, baseline["power_660_hz"] * 3)
    repeat_sent = second_sent = False
    current = first
    pull("alarm")
    try:
        while time.monotonic() - began < 18:
            frame = sample()
            previous = samples[-1]
            samples.append(frame)
            now = frame["seconds"]
            audible = frame["power_660_hz"] >= threshold
            if current["start"] is None and frame["lit"] and audible and not frame["complete"]:
                current["start"] = now
            if current is first and repeat_sent and frame["ack"] and first["repeat_input"] is None:
                first["repeat_input"] = now
            if current["start"] is not None and frame["complete"] and not previous["complete"]:
                current["completions"] += 1
                if current["finish"] is None:
                    current["finish"] = now
            if current["finish"] is not None and now - current["finish"] >= .45:
                current["tail_audible"] |= audible or frame["lit"]
            if current is first and not repeat_sent and first["start"] is not None and now - first["start"] >= .7:
                repeat_sent = True
                pull("status")
            if current is first and first["finish"] is not None and now - first["finish"] >= .85:
                current = second
                second_sent = True
                pull("alarm")
            if second_sent and second["finish"] is not None and now - second["finish"] >= .85:
                break
            time.sleep(.055)
        if any(value is None for value in (first["start"], first["repeat_input"], first["finish"],
                                           second["start"], second["finish"])):
            raise ValueError("Missing visible starts, acknowledgment or completion")
        verify_two_runs(first, second)
        return report
    finally:
        (output / "repeat-observations.json").write_text(json.dumps(report, indent=2) + "\n")


def run(output, compiler, existing_project):
    output.mkdir(parents=True, exist_ok=True)
    story, raw = parse_studio_project(existing_project.read_text())
    archive = export_native_project(repeatable_warning(raw), compiler, output / "station-repeat.zip", story_raw=story)
    game = output / "game"
    game.mkdir()
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json"):
            (game / name).write_bytes(linked.read(name))
    result = play_station(game, output / "run", game / "project.json",
                          service_check_only=True, service_observer=observe)
    if not result["service_check_passed"]:
        raise ValueError("The independent Service observer was not completed")
    (output / "native-room-cue-repeat.json").write_text(json.dumps(
        {"passed": True, "zip_sha256": sha256(archive.read_bytes()).hexdigest(),
         "input_sha256": sha256(existing_project.read_bytes()).hexdigest()}, indent=2) + "\n")


if __name__ == "__main__":
    run(*(Path(arg) for arg in sys.argv[1:]))
