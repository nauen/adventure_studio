"""Plan-only oracle for a native Stop Sound action in the existing Station."""
from dataclasses import replace
from pathlib import Path
import sys

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import SoundEffectStep, parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step

SOUND = "EvacuationSignal"
ROOM = "Airlock"
PANEL = "WindowPanel"


def expected_native_edit(raw):
    before = parse_document(raw)
    starts = [s for q in before.interaction_sequences
              if (q.room, q.hotspot_id, q.verb) == (ROOM, PANEL, "Pull")
              for s in q.steps]
    assert starts == [SoundEffectStep(SOUND, "start")]
    edited = append_sequence_step(raw, ROOM, PANEL, "Close", "Sound stoppen",
                                  None, None, SOUND, None)
    after = parse_document(edited)
    added = [q for q in after.interaction_sequences if q not in before.interaction_sequences]
    (step,) = added
    assert (step.room, step.hotspot_id, step.verb) == (ROOM, PANEL, "Close")
    assert step.steps == (SoundEffectStep(SOUND, "stop"),)
    assert replace(after, interaction_sequences=tuple(
        q for q in after.interaction_sequences if q != step)) == before
    room = next(r for r in after.rooms if r.name == ROOM)
    source = inject_interaction_sequences(scummc_room_source(room), room.name,
                                          after.interaction_sequences, after.actors,
                                          after.costumes, room, after.sound_assets)
    assert f"stopSound({SOUND});" in source and f"startSound({SOUND});" in source
    return edited


def compare_runtime(natural_seconds, stop_requested_seconds, stopped_seconds,
                    sound_confirmed_running, sound_confirmed_quiet, cue_restarted):
    """Compare the same audio without and with stop, measured from its onset."""
    assert sound_confirmed_running and sound_confirmed_quiet and cue_restarted
    assert 0 < stop_requested_seconds < stopped_seconds < natural_seconds - 1
    assert stopped_seconds - stop_requested_seconds < 1
    return {"natural_seconds": natural_seconds, "stop_requested_seconds": stop_requested_seconds,
            "stopped_seconds": stopped_seconds}


if __name__ == "__main__":
    _, original = parse_studio_project(Path(sys.argv[1]).read_text())
    expected_native_edit(original)
    compare_runtime(5.1, 0.9, 1.15, True, True, True)
    try:
        compare_runtime(5.1, 0.9, 5.1, True, True, True)
    except AssertionError:
        pass
    else:
        raise AssertionError("Natural expiry incorrectly classified as an explicit native stop.")
    print("Station contains a reusable start-and-status path; Close has a distinct native stop.")
