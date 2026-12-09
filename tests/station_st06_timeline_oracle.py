"""ST06 save/reopen and stock report assertions, independent of the future timeline UI."""

from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from adventure_studio.scumm_project import DelayStep, PanCameraStep, parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import compose_story_project


TARGET = ("Airlock", "EvacuationPanel", "Push")


def compare_projects(before_path, after_path, reopened_path):
    base_story, base_raw = parse_studio_project(before_path.read_text())
    edited_story, edited_raw = parse_studio_project(after_path.read_text())
    reopened_story, reopened_raw = parse_studio_project(reopened_path.read_text())
    assert base_story == edited_story == reopened_story, "Original Station story changed"
    base, edited, reopened = map(parse_document, (base_raw, edited_raw, reopened_raw))
    assert edited == reopened, "Reloaded project does not match the Studio download"
    indices = [
        i for i, sequence in enumerate(base.interaction_sequences)
        if (sequence.room, sequence.hotspot_id, sequence.verb) == TARGET
    ]
    assert len(indices) == 1, "The existing evacuation sequence must be edited in place"
    i = indices[0]
    current = base.interaction_sequences[i]
    assert current.skippable
    steps = list(current.steps)
    for old, new in ((PanCameraStep(480), PanCameraStep(472)), (DelayStep(6), DelayStep(9))):
        assert steps.count(old) == 1, f"Expected exactly one existing cue for {old}"
        steps[steps.index(old)] = new
    expected = (*base.interaction_sequences[:i], replace(current, steps=tuple(steps)),
                *base.interaction_sequences[i + 1:])
    assert edited == replace(base, interaction_sequences=expected), (
        "Expected the existing evacuation camera cue at X=472 and a 9-second music span; "
        "other cues, guards, skip contract and project data must remain unchanged"
    )


def compare_linked_export(reopened_path, linked_path, browser_report, native_report):
    """Tie both reports to the same reopened project and exact compiled game."""
    reopened = reopened_path.read_bytes()
    story, raw = parse_studio_project(reopened.decode())
    browser, native = [json.loads(p.read_text()) for p in (browser_report, native_report)]
    assert browser["passed"] and native["passed"]
    assert sha256(reopened).hexdigest() == browser["reopened_sha256"], "Wrong reopened file"
    with ZipFile(linked_path) as bundle:
        assert bundle.read("story.json").decode() == story, "Exported story changed"
        assert parse_document(bundle.read("project.json").decode()) == parse_document(compose_story_project(story, raw)), (
            "The linked game was not exported from the reopened edit"
        )
        hashes = {name: sha256(bundle.read(name)).hexdigest()
                  for name in ("tentacle.000", "tentacle.001")}
    assert hashes == browser["linked_sha256"] == native["linked_sha256"], (
        "Browser download and native playback are not the same exported game"
    )


def compare_reports(control_path, candidate_path):
    control, candidate = [json.loads(p.read_text()) for p in (control_path, candidate_path)]
    for report in (control, candidate):
        assert report["passed"] and report["native_evacuation_normal_and_escape_same_state"]
        assert report["normal_native_ending_exit_code"] == report["loaded_native_ending_exit_code"] == 0
        assert not report["evacuation_normal"]["escape_sent"] and report["evacuation_skipped"]["escape_sent"]
    old, normal, skip = control["evacuation_normal"], candidate["evacuation_normal"], candidate["evacuation_skipped"]
    assert old["state"] == normal["state"] == skip["state"], "Final requirements changed"
    for r in (normal, skip):
        assert r["gesture_observed"] and r["moving_camera_frames"] >= 2
        assert r["signal_peak"] > r["baseline_peak"] + 0.02 and r["music_peak"] > r["baseline_peak"] + 0.02
    # Actor-follow can briefly go farther than the held shot, so camera_max is not a shot-position oracle.
    assert normal["completion_after_gesture_seconds"] > old["completion_after_gesture_seconds"] + 1.5
    assert skip["completion_after_gesture_seconds"] < normal["completion_after_gesture_seconds"] - 2


def held_shot_seconds(trace_path, camera, label="evacuation-normal"):
    trace = json.loads(trace_path.read_text())[label]
    longest, start = 0.0, None
    for frame in trace:
        observation = frame["evacuation"]
        if (observation["camera"] == camera and observation["pilot_x"] is not None
                and abs(observation["pilot_x"] - 504) <= 6 and observation["signal_pixels"] >= 120):
            start = frame["seconds"] if start is None else start
            longest = max(longest, frame["seconds"] - start)
        else:
            start = None
    return longest


def compare_traces(control_trace, candidate_trace):
    assert held_shot_seconds(control_trace, 480) >= 1.5
    assert held_shot_seconds(candidate_trace, 472) >= 1.5, "No held 472 shot in the native frames"
    assert held_shot_seconds(candidate_trace, 472, "evacuation-skipped") >= 1.0


if __name__ == "__main__":
    compare_projects(*map(Path, sys.argv[1:4]))
    if len(sys.argv) == 8:
        compare_reports(*map(Path, sys.argv[4:6]))
        compare_traces(*map(Path, sys.argv[6:8]))
    else:
        assert len(sys.argv) == 4, "Supply both control/candidate reports and traces, or neither"
