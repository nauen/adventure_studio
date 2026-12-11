"""Measure the authored ST06 target and hold from real ScummVM frame observations."""
import argparse
import json
from pathlib import Path


def measure_take(frames, camera, pilot_x, hold=None):
    if not frames:
        raise AssertionError("Missing frames from the native replay")
    indexes = [i for i, frame in enumerate(frames)
               if frame["evacuation"]["camera"] == camera
               and frame["evacuation"]["pilot_x"] is not None
               and abs(frame["evacuation"]["pilot_x"] - pilot_x) <= 2
               and frame["evacuation"]["signal_pixels"] >= 120]
    if len(indexes) < 3 or indexes != list(range(indexes[0], indexes[-1] + 1)):
        raise AssertionError(f"No continuous native gesture at camera {camera} and Pilot X {pilot_x}")
    entered, settled = frames[0]["evacuation"], frames[-1]["evacuation"]
    if settled["camera"] != entered["camera"] or settled["signal_pixels"] >= 120:
        raise AssertionError("Camera and gesture did not return after the take")
    if len(frames) - 1 <= indexes[-1] or settled["pilot_x"] is None or settled["pilot_x"] >= pilot_x - 8:
        raise AssertionError("Pilot did not return from the right-hand goal")
    first, last = (frames[i] for i in (indexes[0], indexes[-1]))
    elapsed = round(last["seconds"] - first["seconds"], 3)
    if hold is not None and abs(elapsed - hold) > .6:
        raise AssertionError(f"Native gesture held {elapsed}s instead of about {hold}s")
    return {"camera": camera, "pilot_x_observed": first["evacuation"]["pilot_x"],
            "gesture_seconds": elapsed, "camera_returned": settled["camera"]}


def compare_takes(control, edited):
    baseline = measure_take(control["evacuation-normal"], 480, 504, hold=6)
    normal = measure_take(edited["evacuation-normal"], 472, 496, hold=4)
    escaped = measure_take(edited["evacuation-skipped"], 472, 496)
    if not 0 < escaped["gesture_seconds"] < normal["gesture_seconds"] - .6:
        raise AssertionError("Escape did not cut short the observed native gesture")
    return {"unchanged": baseline, "edited_normal": normal, "edited_escape": escaped}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("control", type=Path)
    parser.add_argument("edited", type=Path)
    args = parser.parse_args()
    print(json.dumps(compare_takes(json.loads(args.control.read_text()), json.loads(args.edited.read_text())),
                     indent=2))
