"""Cross-check an archived regular Studio export before reusing its evidence."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile

from adventure_studio.scumm_project import (
    AnimateActorStep, EndGameStep, MusicCueStep, SoundEffectStep, parse_document,
)
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import compose_story_project


def verified_cues(root):
    browser = json.loads((root/"browser-assigned-walkbox.json").read_text())
    native = json.loads((root/"native-assigned-walkbox.json").read_text())
    game = json.loads((root/"gameplay/station-report.json").read_text())
    saved = (root/"station-assigned-walkbox.studio.json").read_bytes()
    assert browser["passed"] and native["passed"] and game["passed"]
    assert sha256(saved).hexdigest() == browser["saved_sha256"]
    story, raw = parse_studio_project(saved.decode())
    with ZipFile(root/"adventure.zip") as z:
        linked = {name: sha256(z.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
        assert linked == browser["linked_sha256"] == native["linked_sha256"]
        project = parse_document(z.read("project.json").decode())
        assert project == parse_document(compose_story_project(story, raw))
    def steps(hotspot):
        return next(q.steps for q in project.interaction_sequences
                    if (q.room, q.hotspot_id, q.verb) == ("Airlock", hotspot, "Push"))
    cues = steps("EvacuationPanel")
    assert tuple(s for s in cues if isinstance(s, AnimateActorStep)) == (
        AnimateActorStep("SpeakerPilot", "gesture"), AnimateActorStep("SpeakerPilot", "stand"))
    assert [s.operation for s in cues if isinstance(s, MusicCueStep)] == ["stop", "start", "stop"]
    assert tuple(s for s in cues if isinstance(s, SoundEffectStep)) == (
        SoundEffectStep("EvacuationSignal", "start"), SoundEffectStep("EvacuationSignal", "stop"))
    assert isinstance(steps("LaunchPanel")[-1], EndGameStep)
    for suffix in ("normal", "skipped"):
        result = game["evacuation_" + suffix]
        assert result["gesture_observed"] and result["music_peak"] > result["baseline_peak"] + 0.02
        assert result["signal_peak"] > result["baseline_peak"] + 0.02
        assert result["state"]["pilot_standing_without_signal"]
        assert abs(result["final_peak"] - result["baseline_peak"]) < 0.02
    assert game["native_evacuation_normal_and_escape_same_state"]
    assert game["normal_native_ending_exit_code"] == game["loaded_native_ending_exit_code"] == 0
    return game


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("artifact", type=Path)
    args = parser.parse_args()
    report = verified_cues(args.artifact)
    for mode in ("normal", "skipped"):
        seq = report["evacuation_" + mode]
        print(mode, "gesture", seq["gesture_observed"], "MIDI", seq["music_peak"],
              "baseline", seq["baseline_peak"], "end", seq["final_peak"])
