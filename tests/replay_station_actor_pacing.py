"""Measure move rate and independent foot cadence in the exact Station export."""

from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import ImageGrab

from adventure_studio.scumm_station_probe import (
    EVACUATION_CLICK, _click, evacuation_observation, run as play_station,
)
from station_actor_pacing_scenario import START, END
from station_actor_stride_evidence import measure_pilot_pose


def observe(output, process):
    def screenshot():
        if process.poll() is not None:
            raise RuntimeError("ScummVM stopped during the Pilot pacing cue.")
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def snapshot():
        image = screenshot()
        return image, evacuation_observation(image)

    def park():
        subprocess.run(["xdotool", "mousemove", "813", "232"], check=True, timeout=5)

    def trigger():
        _click(399, 552)
        time.sleep(0.25)
        _click(*EVACUATION_CLICK)
        park()

    def valid(item):
        return item["camera"] == 160 and item["panel_closed"] >= 40 and item["panel_ready"] < 10

    def at(item, target):
        return item["pilot_x"] is not None and abs(item["pilot_x"] - target) <= 6

    park()
    baseline, item = snapshot()
    if not valid(item) or not at(item, START):
        baseline.save(output / "station-pacing-baseline-mismatch.png")
        raise AssertionError(f"Original unopened-evacuation image required: {item}")
    baseline.save(output / "station-pacing-original.png")

    def measure(direction, evidence_name):
        # Exclude turnover delays and final standing frames by bounding
        # the same world-coordinate middle section of each leg.
        begin = None
        trace = []
        poses = []
        until = time.monotonic() + 16
        while time.monotonic() < until:
            image, item = snapshot()
            if not valid(item):
                raise AssertionError(f"Independent cues changed a panel or the camera: {item}")
            pos = item["pilot_x"]
            now = time.monotonic()
            if pos is None:
                time.sleep(0.02)
                continue
            inside = 122 <= pos <= 203
            entered = (pos >= 122 if direction > 0 else pos <= 203) and inside
            if begin is None and entered:
                begin = now
            if begin is not None and inside:
                pose = measure_pilot_pose(image)
                trace.append((round(now-begin,3), round(pos,2), pose))
                if pose is not None and (not poses or pose != poses[-1]):
                    poses.append(pose)
                    image.save(output / f"{evidence_name}-{len(poses):02d}.png")
            if begin is not None and (pos > 203 if direction > 0 else pos < 122):
                if len(trace) < 3 or direction*(trace[-1][1]-trace[0][1]) < 45:
                    raise AssertionError(f"Only a teleport or insufficient samples for {evidence_name}: {trace}")
                return {"seconds":round(now-begin,3), "pose_transitions":max(0, len(poses)-1),
                        "poses":poses, "samples":trace}
            time.sleep(0.024)
        screenshot().save(output / f"{evidence_name}-timeout.png")
        raise AssertionError(f"Pilot did not complete {evidence_name}: {trace[-20:]}")

    trigger()
    first = measure(1, "station-pacing-slow-walk-slow-frames")
    fast = measure(-1, "station-pacing-fast-walk")
    animation = measure(1, "station-pacing-slow-walk-fast-frames")
    returned = measure(-1, "station-pacing-original-return")
    for label, leg in (("slow",first),("fast",fast),("frames",animation),("return",returned)):
        (output / f"station-pacing-{label}.json").write_text(json.dumps(leg,indent=2))
    if first["seconds"] < fast["seconds"]*1.35:
        raise AssertionError("Faster walking did not shorten the same world-space segment.")
    if not 0.65 <= animation["seconds"]/first["seconds"] <= 1.35:
        raise AssertionError("Animation cadence improperly changed the walking rate.")
    if (not first["poses"] or set(animation["poses"]) != {"Pose0", "Stride"}
            or animation["pose_transitions"] < first["pose_transitions"]+2):
        raise AssertionError("Faster costume cadence did not show more actual frame changes.")

    def settle(ending):
        until = time.monotonic()+9
        stable = 0
        while time.monotonic()<until:
            frame,item = snapshot()
            stable = stable+1 if valid(item) and at(item,START) else 0
            if stable >= 3:
                frame.save(output/f"station-pacing-{ending}-final.png")
                return item
            time.sleep(0.075)
        raise AssertionError(f"{ending} did not reach the original Anchor and camera: {item}")

    normal_final = settle("normal")
    time.sleep(0.4)
    trigger()
    until = time.monotonic()+12
    while time.monotonic()<until:
        frame, item = snapshot()
        if valid(item) and item["pilot_x"] is not None and 131 <= item["pilot_x"] <= 198:
            frame.save(output/"station-pacing-escape-movement.png")
            sent = time.monotonic()
            subprocess.run(["xdotool", "key", "Escape"], check=True, timeout=5)
            break
        time.sleep(0.035)
    else:
        raise AssertionError("No visible Pilot movement before Escape.")
    escape_final = settle("escape")
    latency = round(time.monotonic()-sent,3)
    if latency > 1.8 or abs(normal_final["pilot_x"]-escape_final["pilot_x"]) > 2:
        raise AssertionError(f"Escape did not establish the same final Anchor promptly ({latency} seconds).")
    return {"slow_walk_slow_frames":first, "fast_walk":fast, "slow_walk_fast_frames":animation,
            "original_return":returned, "normal_final":normal_final, "escape_final":escape_final,
            "escape_seconds":latency}


def run(evidence):
    browser = json.loads((evidence / "browser-actor-pacing.json").read_text())
    game = evidence / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(evidence / "adventure.zip") as bundle:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(bundle.read(name))
    hashes = {name: sha256((game / name).read_bytes()).hexdigest() for name in ("tentacle.000", "tentacle.001")}
    if not browser["passed"] or hashes != browser["linked_sha256"]:
        raise ValueError("The exact browser-linked Station game is required.")
    outcome = play_station(game, evidence / "gameplay", game / "project.json", airlock_pacing_observer=observe)
    endings = [outcome.get("normal_native_ending_exit_code"), outcome.get("loaded_native_ending_exit_code")]
    if not outcome["passed"] or endings != [0, 0]:
        raise AssertionError(f"Station endings changed: {endings}")
    (evidence / "native-actor-pacing.json").write_text(json.dumps({
        "passed": True, "linked_sha256": hashes, "ending_exit_codes": endings, **outcome["airlock_pacing_observation"],
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
