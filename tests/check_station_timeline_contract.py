"""ST06 preview/reopen/export contract, not the native playback test."""
import argparse
import json
from copy import deepcopy
from pathlib import Path


TARGET = ("Airlock", "EvacuationPanel", "Push")
# These are existing phase boundaries, not timeline timestamps. A wait for an
# Actor or the camera still blocks until the engine actually observes arrival.
EDITS = (
    ({"type": "walk_actor", "actor_id": "SpeakerPilot", "x": 504, "y": 132}, "x", 496),
    ({"type": "delay_seconds", "seconds": 3}, "seconds", 2),
    ({"type": "pan_camera", "x": 480}, "x", 472),
    ({"type": "delay_seconds", "seconds": 6}, "seconds", 4),
)


def _evacuation(document):
    candidates = [s for s in document["interaction_sequences"]
                  if tuple(s.get(k) for k in ("room", "hotspot_id", "verb")) == TARGET]
    if len(candidates) != 1 or not candidates[0].get("skippable"):
        raise ValueError("Expected the existing, unique, skippable ST06 sequence")
    return candidates[0]


def check_station_timeline(before, reopened, exported=None):
    """Ensure the four timeline edits are the only persisted native changes."""
    expected = deepcopy(before)
    steps = _evacuation(expected)["steps"]
    for original, field, value in EDITS:
        matches = [step for step in steps if step == original]
        if len(matches) != 1:
            raise ValueError(f"Existing Station timeline changed: {original}")
        matches[0][field] = value
    if reopened != expected:
        raise AssertionError("Reopened project lost a timeline edit or changed another native field")
    if exported is not None and exported != reopened:
        raise AssertionError("Linked project manifest differs from the reopened edit")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("reopened", type=Path)
    parser.add_argument("exported", type=Path)
    args = parser.parse_args()
    check_station_timeline(*(json.loads(path.read_text(encoding="utf-8"))
                             for path in (args.baseline, args.reopened, args.exported)))
