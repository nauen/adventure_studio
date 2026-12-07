"""Isolate priority of one ordinary sound eviction hint with stock pressure."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import time
from zipfile import ZipFile

from adventure_studio.scumm_dialogue_probe import _run
from adventure_studio.scumm_station_probe import PANELS, run as play_station
from adventure_studio.scumm_voc_fixture import original_voc_effect
from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import SOUND_EFFECT_LABELS, append_sequence_step, import_room_sound
from replay_station_v6_sound_retention import PRESSURE_END, TRACE, TRIGGER
from test_v6_sound_retention_fixture import PRESSURE, ROOM, TARGET, retention_fixture

COMPETITOR = "OlderRetentionSignal"


def make_case(compiler, root, marked):
    with TemporaryDirectory() as work:
        folder = Path(work)
        saved, _ = retention_fixture(folder)
        story, native = parse_studio_project(saved)
        other = folder / "older.voc"
        other.write_bytes(original_voc_effect(frequency=730))
        native = import_room_sound(native, ROOM, COMPETITOR, str(other))
    timeline = [("load", COMPETITOR), ("wait", None), ("load", TARGET), ("wait", None)]
    if marked:
        timeline.append(("nuke", TARGET))
    timeline += [("wait", None), ("load", PRESSURE[0])]
    for op, sound in timeline:
        native = append_sequence_step(native, ROOM, "AlarmPanel", "Pull",
                                      "Warten" if op == "wait" else SOUND_EFFECT_LABELS[op],
                                      None, None, sound, 1 if op == "wait" else None)
    export_native_project(native, compiler, root / "case.zip", story_raw=story)
    game = root / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(root / "case.zip") as archive:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json"):
            (game / name).write_bytes(archive.read(name))
    return game


def observe(output, process):
    trace = output / "scummvm.log"
    offset = len(trace.read_text(errors="replace"))
    _run(["xdotool", "mousemove", "414", "562", "sleep", ".15", "click", "1",
          "sleep", ".20", "mousemove", *map(str, PANELS["alarm"][2]),
          "sleep", ".15", "click", "1", "sleep", ".15", "mousemove", "10", "10"], timeout=8)
    end = time.monotonic() + 10
    while time.monotonic() < end and process.poll() is None:
        log = trace.read_text(errors="replace")[offset:]
        heavy = next((match for match in TRACE.finditer(log) if match[1] == "_res->createResource"
                      and match[3] and int(match[3]) >= 600_000), None)
        if heavy is None or PRESSURE_END not in log[heavy.end():]:
            time.sleep(.075)
            continue
        before = log[:heavy.start()]
        older, target = [m[2] for m in TRACE.finditer(before) if m[1] == "loadResource" and m[2] != heavy[2]]
        assert older != target and not TRIGGER.findall(log)
        assert not any(m[1] == "nukeResource" and m[2] in (older, target) for m in TRACE.finditer(before))
        during = log[heavy.end():log.index(PRESSURE_END, heavy.end())]
        order = [m[2] for m in TRACE.finditer(during) if m[1] == "nukeResource" and m[2] in (older, target)]
        return {"older": older, "target": target, "eviction_order": order, "pressure_bytes": int(heavy[3])}
    raise AssertionError("The pressure wave did not finish")


def run(compiler, output):
    results = {}
    projects = {}
    for case in ("normal", "marked"):
        root = output / case
        root.mkdir(parents=True, exist_ok=True)
        game = make_case(compiler, root, marked=case == "marked")
        projects[case] = json.loads((game / "project.json").read_text())
        result = play_station(game, root / "trace", game / "project.json",
                              service_check_only=True, service_observer=observe)
        assert result["service_check_passed"]
        results[case] = result["service_observation"]
        (output / "native-hint-observations.json").write_text(json.dumps(results, indent=2) + "\n")

    seq, = (seq for seq in projects["marked"]["interaction_sequences"] if
            (seq["room"], seq["hotspot_id"], seq["verb"]) == (ROOM, "AlarmPanel", "Pull"))
    hint = {"type": "sound_effect", "operation": "nuke", "sound_id": TARGET}
    assert seq["steps"].count(hint) == 1
    seq["steps"].remove(hint)
    assert projects["marked"] == projects["normal"]
    normal, marked = results["normal"], results["marked"]
    assert normal["older"] == marked["older"] and normal["target"] == marked["target"]
    assert normal["eviction_order"] == [normal["older"], normal["target"]], normal
    assert marked["eviction_order"] == [marked["target"], marked["older"]], marked
    (output / "native-v6-sound-hint.json").write_text(json.dumps({"passed": True, "cases": results}, indent=2) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:3]))
