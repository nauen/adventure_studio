"""ST06 preview/reopen/export contract, not the native playback test."""
import argparse
import json
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

from adventure_studio.studio_project import parse_studio_project
from st06_alternate_audio import SIGNAL


TARGET = ("Airlock", "EvacuationPanel", "Push")
# These are existing phase boundaries, not timeline timestamps. A wait for an
# Actor or the camera still blocks until the engine actually observes arrival.
EDITS = (
    ({"type": "walk_actor", "actor_id": "SpeakerPilot", "x": 504, "y": 132}, "x", 496),
    ({"type": "delay_seconds", "seconds": 3}, "seconds", 2),
    ({"type": "pan_camera", "x": 480}, "x", 472),
    ({"type": "delay_seconds", "seconds": 6}, "seconds", 4),
    ({"type": "sound_effect", "operation": "start", "sound_id": "EvacuationSignal"}, "sound_id", SIGNAL),
    ({"type": "sound_effect", "operation": "stop", "sound_id": "EvacuationSignal"}, "sound_id", SIGNAL),
)


def _evacuation(document):
    candidates = [s for s in document["interaction_sequences"]
                  if tuple(s.get(k) for k in ("room", "hotspot_id", "verb")) == TARGET]
    if len(candidates) != 1 or not candidates[0].get("skippable"):
        raise ValueError("Expected the existing, unique, skippable ST06 sequence")
    return candidates[0]


def check_station_timeline(before, reopened, exported=None):
    """Ensure the six timeline edits are the only persisted native changes."""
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


def check_browser_exports(baseline, reopened, desktop, mobile):
    """Check original Studio files and hand off hashes of the exact native export."""
    old_story, old_native = parse_studio_project(baseline.read_text(encoding="utf-8"))
    story, native = parse_studio_project(reopened.read_text(encoding="utf-8"))
    if story != old_story:
        raise AssertionError("Timeline edit changed the underlying Story")
    linked = desktop.read_bytes()
    if linked != mobile.read_bytes():
        raise AssertionError("The 1440 and 430 pixel browsers exported different ZIP bytes")
    with ZipFile(desktop) as game:
        ordered = tuple(game.namelist())
        if len(set(ordered)) != len(ordered):
            raise AssertionError("Studio archive contains duplicate resource paths")
        if json.loads(game.read("story.json")) != json.loads(story):
            raise AssertionError("Linked Story differs from the reopened edit")
        check_station_timeline(json.loads(old_native), json.loads(native),
                               json.loads(game.read("project.json")))
        names = ("tentacle.000", "tentacle.001")
        resources = {name: game.read(name) for name in names}
        if not all(resources.values()):
            raise AssertionError("Studio linked empty SCUMM resources")
    return {"archive_sha256": sha256(linked).hexdigest(),
            "linked_sha256": {name: sha256(data).hexdigest() for name, data in resources.items()}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("reopened", type=Path)
    parser.add_argument("exported", type=Path)
    parser.add_argument("--mobile-zip", type=Path,
                        help="Check Studio project files and both exported ZIPs, not raw manifests")
    args = parser.parse_args()
    if args.mobile_zip is not None:
        print(json.dumps(check_browser_exports(args.baseline, args.reopened, args.exported,
                                               args.mobile_zip), indent=2))
    else:
        check_station_timeline(*(json.loads(path.read_text(encoding="utf-8"))
                                 for path in (args.baseline, args.reopened, args.exported)))
