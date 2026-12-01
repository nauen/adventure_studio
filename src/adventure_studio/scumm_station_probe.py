"""Native ST01–ST02 gameplay: one actual combined station project, not a fixture."""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import time

from PIL import Image

from .scumm_dialogue_probe import _capture, _click, _run
from .scumm_launch import authored_item_center, close_rgb

# Fixed 320x200 authored viewport (2x scale on the CI Xvfb screen).
ACTORS = {
    "technician": ((230, 120, 45), (192, 300, 832, 354), 32, 264),
    "robot": ((85, 195, 220), (192, 400, 832, 454), 288, 56),
}
PANELS = {
    "alarm": ((220, 35, 65), (272, 264, 304, 296), (288, 280)),
    "status": ((35, 185, 240), (352, 264, 384, 296), (368, 280)),
}
ITEMS = {
    "tool": ((255, 220, 75), (288, 384, 320, 416), (304, 400)),
    "relay": ((225, 80, 180), (384, 384, 416, 416), (400, 400)),
    "coolant": ((160, 230, 55), (608, 384, 640, 416), (624, 400)),
}
SOCKET_REGION = (240, 384, 272, 416)
COOLING_REGION = (672, 312, 704, 344)


def _measure(image, region, color):
    crop = image.crop(region)
    points = [i % crop.width + region[0] for i, pixel in enumerate(crop.getdata())
              if close_rgb(pixel, color, 18)]
    return len(points), ((min(points) + max(points)) / 2 - 192) / 2 if points else None


def observation(output: Path, label: str) -> dict:
    with Image.open(output / f"scummvm-{label}.png") as source:
        image = source.convert("RGB")
        return {
            "frame": label,
            "room_pixel": image.getpixel((208, 224)),
            "inventory": {name: _measure(image, (528, 500, 832, 540), rgb)[0]
                          for name, (rgb, _, _) in ITEMS.items()},
            "pickups": {name: _measure(image, region, rgb)[0]
                        for name, (rgb, region, _) in ITEMS.items()},
            "repair": {"closed": _measure(image, SOCKET_REGION, (60, 220, 90))[0],
                       "open": _measure(image, SOCKET_REGION, (50, 220, 220))[0],
                       "cooling_cover": _measure(image, COOLING_REGION, (60, 220, 90))[0],
                       "cooling_on": _measure(image, COOLING_REGION, (45, 205, 180))[0]},
            "actors": {name: _measure(image, region, rgb) for name, (rgb, region, _, _) in ACTORS.items()},
            "panels": {name: _measure(image, region, rgb)[0] for name, (rgb, region, _) in PANELS.items()},
            # Foreground stripe pixels remain present in both actor lanes.
            "bulkhead": [_measure(image, (456, y, 568, y + 8), (112, 121, 132))[0]
                         for y in (316, 412)],
            "masked_ink": {name: _measure(image, (448, region[1], 576, region[3]), rgb)[0]
                           for name, (rgb, region, _, _) in ACTORS.items()},
        }


def verify_motion(trace: list[dict], ack_index: int) -> dict:
    """Require observed opposite-direction movement, hidden frames and input
    completion before both independent native walks finish."""
    if not 0 <= ack_index < len(trace) or trace[ack_index]["panels"]["status"] < 900:
        raise ValueError("Missing actual acknowledgement frame")
    result = {}
    moving_after_ack = []
    motion_intervals = []
    for name, (_, _, start, end) in ACTORS.items():
        direction = 1 if end > start else -1
        samples = [(i, f["actors"][name]) for i, f in enumerate(trace)]
        before = [i for i, (count, x) in samples if count >= 200 and
                  x is not None and 12 <= direction * (x - start) <= 95]
        after = [i for i, (count, x) in samples if count >= 200 and
                 x is not None and 12 <= direction * (end - x) <= 95]
        destinations = [i for i, (count, x) in samples if count >= 800 and
                        x is not None and abs(x - end) <= 5]
        if not before or not after or not destinations:
            raise ValueError(f"{name}: independent native path was not observed on both sides")
        hidden = [i for i, (count, _) in samples if count < 10 and
                  trace[i]["bulkhead"][0] >= 100 and trace[i]["bulkhead"][1] >= 100
                  and before[0] < i < after[-1]]
        if any(f["masked_ink"][name] >= 10 for f in trace):
            raise ValueError(f"{name}: Actor ink leaked into the opaque Z-plane")
        if not hidden or destinations[-1] <= hidden[0]:
            raise ValueError(f"{name}: no real disappear/reappear behind foreground")
        motion_intervals.append((before[0], destinations[0]))
        if destinations[0] > ack_index:
            moving_after_ack.append(name)
        result[name] = {"start_side_frames": len(before), "occluded_frames": len(hidden),
                        "far_side_frames": len(after), "destination_frames": len(destinations)}
    if max(start for start, _ in motion_intervals) >= min(end for _, end in motion_intervals):
        raise ValueError("Both native walks did not overlap in time")
    if not moving_after_ack:
        raise ValueError("Player acknowledgement did not complete during the independent walks")
    return {"native_independent_walks_and_occlusion": result,
            "native_walks_overlapped": True,
            "native_player_input_during_actor_motion": moving_after_ack}


def activity(pcm: bytes) -> float:
    return sum(value not in (0, 128) for value in pcm) / len(pcm) if pcm else 0.0


def run(game: Path, output: Path) -> dict:
    if not os.environ.get("DISPLAY"):
        raise RuntimeError("ST01 requires Xvfb DISPLAY")
    if any(not (game / f"tentacle.{part}").is_file() for part in ("000", "001")):
        raise ValueError("Missing linked Station 7 resources")
    output.mkdir(parents=True, exist_ok=True)
    pcm_path = output / "station-alarm.raw"
    report = {"game": "Station7", "passed": False}
    trace = []
    with (output / "scummvm.log").open("w", encoding="utf-8") as log:
        process = subprocess.Popen(["scummvm", f"--path={game.resolve()}", "tentacle"],
                                   stdout=log, stderr=subprocess.STDOUT,
                                   env={**os.environ, "SDL_AUDIODRIVER": "disk",
                                        "SDL_DISKAUDIOFILE": str(pcm_path.resolve())})
        try:
            def capture(label):
                if process.poll() is not None:
                    raise RuntimeError("Station interpreter exited unexpectedly")
                _capture(output, label)
                item = observation(output, label)
                item["pcm_offset"] = pcm_path.stat().st_size if pcm_path.exists() else 0
                return item

            def wait_for(label, predicate):
                deadline = time.monotonic() + 30
                while time.monotonic() < deadline:
                    item = capture(label)
                    if predicate(item):
                        return item
                    time.sleep(0.25)
                raise RuntimeError(f"Station did not reach {label}")

            wait_for("control", lambda f: close_rgb(f["room_pixel"], (65, 88, 120)))
            time.sleep(2)
            _run(["xdotool", "key", "w"])
            _click(768, 400)
            def service_ready(f):
                return (close_rgb(f["room_pixel"], (80, 105, 125))
                        and all(count >= 800 and x is not None and abs(x - ACTORS[name][2]) <= 5
                                for name, (count, x) in f["actors"].items())
                        and all(pixels < 10 for pixels in f["panels"].values()))
            wait_for("service-ready", service_ready)
            time.sleep(2)
            baseline_start = capture("before-alarm")["pcm_offset"]
            # Before the alarm the acknowledgement must be rejected.
            _click(392, 524)
            _click(*PANELS["status"][2])
            time.sleep(2)
            initial = capture("acknowledgement-blocked")
            if not service_ready(initial):
                raise RuntimeError("Acknowledgement changed the room before the alarm")
            baseline_end = initial["pcm_offset"]
            report["native_acknowledgement_blocked_before_alarm"] = True
            _click(392, 524)
            _click(*PANELS["alarm"][2])
            started = time.monotonic()
            ack_sent = False
            ack_index = None
            for index in range(120):
                item = capture(f"alarm-{index:03d}")
                item["seconds"] = round(time.monotonic() - started, 3)
                trace.append(item)
                if item["panels"]["alarm"] >= 900 and not ack_sent:
                    # No host waits for Actor completion; issue another real
                    # verb input as soon as the alarm is visibly active.
                    _click(392, 524)
                    _click(*PANELS["status"][2])
                    ack_sent = True
                if item["panels"]["status"] >= 900 and ack_index is None:
                    if not ack_sent:
                        raise RuntimeError("Acknowledgement changed without player input")
                    ack_index = index
                if not close_rgb(item["room_pixel"], (80, 105, 125)):
                    raise RuntimeError("Alarm unexpectedly changed rooms")
                time.sleep(0.035)
                if (time.monotonic() - started >= 8 and ack_index is not None
                        and all(count >= 800 and x is not None and abs(x - ACTORS[name][3]) <= 5
                                for name, (count, x) in item["actors"].items())):
                    break
            if ack_index is None or not ack_sent:
                raise RuntimeError("Alarm or interactive acknowledgement never became visible")
            if any(f["panels"]["alarm"] < 900 or f["panels"]["status"] < 900
                   for f in trace[ack_index:]):
                raise RuntimeError("Alarm or acknowledgement did not persist")
            report.update(verify_motion(trace, ack_index))
            # Compare actual disk-driver PCM windows, not the exported VOC.
            pcm = pcm_path.read_bytes()
            baseline = pcm[baseline_start:baseline_end]
            active = pcm[baseline_end:trace[-1]["pcm_offset"]]
            if min(len(baseline), len(active)) < 8192:
                raise RuntimeError("Native audio capture too short")
            before = activity(baseline)
            peak = max(activity(active[i:i + 8192]) for i in range(0, len(active) - 8191, 8192))
            if peak <= before + 0.1:
                raise RuntimeError("Native alarm never became audible")
            report.update(native_alarm_audible=True, native_alarm_visible=True,
                          pcm_bytes=len(pcm), baseline_activity=before, alarm_peak_activity=peak,
                          acknowledgement_frame=trace[ack_index]["frame"])
            # ST02 deliberately leave the tool in Control on the first pass:
            # the correct relay alone cannot repair the socket.
            owned = {"tool": 0, "relay": 0, "coolant": 0}
            room_colors = {"control": (65, 88, 120), "service": (80, 105, 125),
                           "reactor": (55, 85, 75)}
            def in_room(frame, room):
                return close_rgb(frame["room_pixel"], room_colors[room])

            def inventory_matches(frame):
                return all(frame["inventory"][name] == count if count
                           else frame["inventory"][name] < 10 for name, count in owned.items())

            def passage(click, room, label):
                _run(["xdotool", "key", "w"])
                _click(*click)
                wait_for(label, lambda f: in_room(f, room) and inventory_matches(f))
                time.sleep(2)

            def pickup(name, room, label):
                before = capture(label + "-before")
                if not in_room(before, room) or before["pickups"][name] < 40 or not inventory_matches(before):
                    raise RuntimeError(f"Original {name} not available in {room}")
                _click(328, 506)
                _click(*ITEMS[name][2])
                after = wait_for(label, lambda f: in_room(f, room)
                                 and f["inventory"][name] >= 40 and f["pickups"][name] < 10
                                 and all(f["inventory"][other] == count if count else f["inventory"][other] < 10
                                         for other, count in owned.items() if other != name))
                owned[name] = after["inventory"][name]
                time.sleep(2)

            def repair_state(frame, powered=False, cooled=False):
                state = frame["repair"]
                return (in_room(frame, "reactor")
                        and (state["open"] >= 40 and state["closed"] < 10 if powered
                             else state["closed"] >= 40 and state["open"] < 10)
                        and (state["cooling_on"] >= 900 and state["cooling_cover"] < 10 if cooled
                             else state["cooling_cover"] >= 40 and state["cooling_on"] < 10))

            def use(name, click, label):
                before = capture(label + "-before")
                if not inventory_matches(before) or not owned[name]:
                    raise RuntimeError(f"Cannot use unowned {name}")
                _click(408, 506)
                time.sleep(0.3)
                _click(*authored_item_center(output, label + "-before", ITEMS[name][0], inventory=True))
                time.sleep(0.3)
                _click(*click)

            def denied(name, click, label):
                use(name, click, label)
                deadline = time.monotonic() + 5
                while time.monotonic() < deadline:
                    current = capture(label)
                    if not repair_state(current) or not inventory_matches(current):
                        raise RuntimeError(f"{label}: denied action changed power, cooling or inventory")
                    time.sleep(0.25)

            pickup("relay", "service", "relay-owned")
            passage((800, 400), "reactor", "reactor")
            report["native_reactor_passage_after_alarm"] = True
            pickup("coolant", "reactor", "coolant-owned")
            denied("relay", (256, 400), "relay-without-tool")
            report["native_relay_without_tool_rejected"] = True
            denied("coolant", (688, 328), "coolant-before-power")
            report["native_coolant_before_power_preserved"] = True
            passage((448, 400), "service", "service-return")
            service_return = capture("relay-origin-empty")
            if service_return["pickups"]["relay"] >= 10 or any(p < 900 for p in service_return["panels"].values()):
                raise RuntimeError("Relay duplicated or alarm acknowledgement lost on return")
            passage((240, 400), "control", "control-return")
            pickup("tool", "control", "tool-owned")
            passage((768, 400), "service", "service-with-tool")
            passage((800, 400), "reactor", "reactor-with-tool")
            denied("coolant", (256, 400), "wrong-item-at-socket")
            report["native_wrong_socket_item_rejected"] = True
            use("relay", (256, 400), "repair-power")
            owned["relay"] = 0
            wait_for("power-restored", lambda f: repair_state(f, powered=True) and inventory_matches(f))
            time.sleep(4)
            report["native_relay_consumed_and_tool_preserved"] = True
            use("coolant", (688, 328), "activate-cooling")
            owned["coolant"] = 0
            wait_for("cooling-active", lambda f: repair_state(f, powered=True, cooled=True)
                     and inventory_matches(f))
            time.sleep(4)
            report["native_coolant_consumed_after_power"] = True
            passage((448, 400), "service", "repaired-service-return")
            returned = capture("repaired-relay-origin")
            if returned["pickups"]["relay"] >= 10:
                raise RuntimeError("Consumed relay reappeared in origin")
            passage((800, 400), "reactor", "repaired-reactor-return")
            returned = capture("repair-persisted")
            if (not repair_state(returned, powered=True, cooled=True)
                    or not inventory_matches(returned) or returned["pickups"]["coolant"] >= 10):
                raise RuntimeError("Repaired power/cooling or selective inventory consumption did not persist")
            report["native_repair_cooling_and_consumption_persisted"] = True
            report["passed"] = True
            return report
        finally:
            (output / "station-report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
            (output / "station-trace.json").write_text(json.dumps(trace, indent=2) + "\n", encoding="utf-8")
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=5)


def main():
    if len(sys.argv) != 3:
        raise SystemExit("Usage: python -m adventure_studio.scumm_station_probe GAME OUTPUT")
    run(Path(sys.argv[1]), Path(sys.argv[2]))


if __name__ == "__main__":
    main()
