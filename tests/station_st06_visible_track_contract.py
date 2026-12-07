"""Contract for what the Station timeline must actually show, not a second model.

A future Chrome driver can pass the visible cues and their ordered immutable
source indices. This validates only the existing Station reference sequence.
The studio/project oracle and real game replay verify save and runtime.
"""
from pathlib import Path
import sys

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project


# Room, Actor and camera waits don't have known absolute wall-clock durations.
# Their positions in the ordered source sequence are deterministic.
EXPECTED = (
    (0, "audio", "MusicCueStep"),
    (1, "audio", "SoundEffectStep"),
    (2, "camera", "FollowActorCameraStep"),
    (3, "actor", "WalkActorStep"),
    (4, "sync", "DelayStep"),
    (5, "audio", "SoundEffectStep"),
    (6, "sync", "WaitActorStep"),
    (7, "camera", "PanCameraStep"),
    (8, "sync", "WaitCameraStep"),
    (9, "actor", "AnimateActorStep"),
    (10, "audio", "MusicCueStep"),
    (11, "sync", "DelayStep"),
    (12, "actor", "WalkActorStep"),
    (13, "sync", "WaitActorStep"),
    (14, "actor", "FaceActorStep"),
    (15, "actor", "AnimateActorStep"),
    (16, "camera", "PanCameraStep"),
    (17, "sync", "WaitCameraStep"),
    (18, "audio", "MusicCueStep"),
    (19, "result", "SetGameVariableStep"),
    (20, "result", "ObjectStateStep"),
)


def verify_visible(cues):
    assert tuple(cues) == EXPECTED, "Missing, duplicated, mislabelled or reordered visible Studio cues"


def verify_original_station_project(path):
    _, raw = parse_studio_project(path.read_text())
    target = next(q for q in parse_document(raw).interaction_sequences
                  if (q.room,q.hotspot_id,q.verb) == ("Airlock","EvacuationPanel","Push"))
    actual = tuple(type(step).__name__ for step in target.steps)
    assert actual == tuple(name for _,_,name in EXPECTED)
    assert target.steps[7].x == 480 and target.steps[11].seconds == 6
    assert target.skippable and target.steps[19].name == "EvacuationReady"


if __name__ == "__main__":
    verify_original_station_project(Path(sys.argv[1]))
    verify_visible(EXPECTED)
    for incomplete in (EXPECTED[1:], EXPECTED[:-1], (*EXPECTED[:6], *EXPECTED[7:])):
        try:
            verify_visible(incomplete)
        except AssertionError:
            continue
        raise AssertionError("The track oracle accepted a missing cue")
