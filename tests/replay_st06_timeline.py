"""Play only the exact edited Studio export and compare to an observed baseline."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from check_station_timeline_trace import compare_takes
from st06_alternate_audio import observe_edited_sound

REQUIRED = ("tentacle.000", "tentacle.001", "project.json", "story.json", "game-goal.json")


def exact_browser_input(archive, evidence):
    if sha256(archive.read_bytes()).hexdigest() != evidence["archive_sha256"]:
        raise ValueError("The uploaded archive differs from the browser-verified project export.")
    with ZipFile(archive) as bundle:
        names = bundle.namelist()
        if any(names.count(name) != 1 for name in REQUIRED):
            raise ValueError("The Studio archive is missing a unique native input.")
        files = {name: bundle.read(name) for name in REQUIRED}
        if "tentacle.sou" in names:
            files["tentacle.sou"] = bundle.read("tentacle.sou")
    linked = {name: sha256(files[name]).hexdigest() for name in REQUIRED[:2]}
    if linked != evidence["linked_sha256"]:
        raise ValueError("The native bytes differ from the browser handoff.")
    return files


def run(browser, baseline_trace, output):
    from adventure_studio.scumm_station_probe import run as station

    evidence = json.loads((browser / "browser-timeline.json").read_text())
    files = exact_browser_input(browser / "430.zip", evidence)
    game = output / "game"
    observed = output / "station"
    game.mkdir(parents=True)
    for name, payload in files.items():
        (game / name).write_bytes(payload)
    report = station(game, observed, game / "project.json", expected_evacuation_goal=(472, 496))
    verify_replay(evidence, baseline_trace, observed, report, output)


def verify_replay(evidence, baseline_trace, observed, report, output):
    if not (report["passed"] and report["native_evacuation_normal_and_escape_same_state"]
            and report["native_both_endings_same_visible_consequence"] and report["native_checkpoint_unchanged"]):
        raise AssertionError("The edited scene did not preserve the game's acceptance conditions.")
    edited_trace = json.loads((observed / "station-evacuation-traces.json").read_text())
    sound = {}
    for take, filename in (("normal", "station-alarm.raw"),
                           ("skipped", "station-evacuation-skipped.raw")):
        observed_take = report[f"evacuation_{take}"]
        gesture = observed_take["completion_seconds"] - observed_take["completion_after_gesture_seconds"]
        sound[f"evacuation-{take}"] = observe_edited_sound(
            (observed / filename).read_bytes(), edited_trace[f"evacuation-{take}"], gesture)
    comparison = compare_takes(json.loads(baseline_trace.read_text()), edited_trace)
    (output / "timeline-native.json").write_text(json.dumps({
        **evidence, **comparison, "sound_edit": sound, "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(*(Path(path) for path in sys.argv[1:]))
