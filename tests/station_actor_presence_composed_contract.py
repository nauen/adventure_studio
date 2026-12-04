"""Plan the actor-room slice on the exact browser-authored sound project."""

from dataclasses import replace
from hashlib import sha256
from pathlib import Path
import sys

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, set_sequence_condition


SOURCE = "9027f71f2f32239682fb578edb055480c64fc5b35c4d6efd50560350f1250132"
ROBOT = "native:actor-in-current-room:SpeakerRobot"
CASES = (
    ("Service", "StatusPanel", "StatusPanel", 0, ROBOT, 1),
    ("Service", "AlarmPanel", "StatusPanel", 1, None, None),
    ("Airlock", "LaunchPanel", "WindowPanel", 2, None, None),
    ("Airlock", "EvacuationPanel", "WindowPanel", 1, ROBOT, 0),
)


def author(raw):
    original = parse_document(raw)
    active = {(q.room, q.hotspot_id, q.verb) for q in original.interaction_sequences}
    # Keep both the original Push mechanics and the existing sound-dependent Pulls.
    assert {("Airlock", "WindowPanel", "Pull"), ("Airlock", "HatchPanel", "Pull")} <= active
    for room, target, manipulated, state, predicate, result in CASES:
        assert (room, target, "Pull") not in active
        assert (room, target, "Push") in active
        raw = append_sequence_step(raw, room, target, "Pull", "Objektzustand setzen",
                                   None, None, manipulated, state)
        if predicate is not None:
            raw = set_sequence_condition(raw, f"{room}|{target}|Pull", predicate, result)
    changed = parse_document(raw)
    new = tuple(step for step in changed.interaction_sequences if step not in original.interaction_sequences)
    assert len(new) == len(CASES)
    assert replace(changed, interaction_sequences=tuple(step for step in changed.interaction_sequences
                                                       if step not in new)) == original
    return raw


def check(path):
    payload = path.read_bytes()
    assert sha256(payload).hexdigest() == SOURCE
    story, raw = parse_studio_project(payload.decode())
    edited = author(raw)
    new_story, reopened = parse_studio_project(canonical_studio_project(story, edited))
    assert story == new_story and parse_document(reopened) == parse_document(edited)
    return story, reopened


if __name__ == "__main__":
    check(Path(sys.argv[1]))
