"""Isolate the three classic v6 actor reset commands; no Studio authoring claim."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import time
from unittest.mock import patch
from zipfile import ZipFile

from adventure_studio.scumm_live_caption import CAPTION_SET_KIND, SetCaptionValueStep
from adventure_studio.scumm_station_probe import PANELS, run as play_station
from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_sequences import append_sequence_step
from replay_station_authored_animation_marker import click
from replay_station_cue_capture import VERBS
from station_live_caption_scenario import CAPTION, PANEL, ROOM, seed

ACTOR = "SpeakerTechnician"
SNAPSHOTS = {"X": "getObjectX", "Y": "getObjectY", "Costume": "getActorCostume", "Room": "getActorRoom"}
OPERATIONS = {
    "Open": ("initActor", "KEEP_HEADING", 90),
    "Close": ("initActorQuick", "FACE_SOUTH", 180),
    "Pull": ("setActorDefaultFrames", "ROLES_ONLY", 90),
}


def var(name):
    return "ASGameVar_Reset" + name


def snapshot(name, getter):
    return f"{var(name)} = {getter}({ACTOR});"


def matches(name, getter):
    return f"{getter}({ACTOR}) == {var(name)}"


def marker(label):
    return ["dbgPrintBegin();", f'dbgPrint("AS_ACTOR_RESET:{label}");']


def commands(verb):
    command, label, heading = OPERATIONS[verb]
    lines = [f"setCurrentActor({ACTOR});", "setActorWidth(48);", "setActorLayer(2);",
             "setActorElevation(7);", "setActorDirection(90);", "setActorWalkSpeed(2,2);"]
    checks = [f"getObjectNewDir({ACTOR}) == {heading}"]
    if verb == "Pull":
        # A known alternative standing role, then the native stand redirect.
        lines += ["setActorStandFrame(2);", f"animateActor({ACTOR},58);",
                  f"if (getActorFrame({ACTOR}) != 2) {{", *marker(label + "-BEFORE"), "return;", "}"]
        after = [f"animateActor({ACTOR},58);"]
        checks += [f"getActorFrame({ACTOR}) == 3", f"getActorWidth({ACTOR}) == 48",
                   f"getActorLayer({ACTOR}) == 2", f"getActorElevation({ACTOR}) == 7"]
    else:
        lines += [f"walkActorTo({ACTOR},254,82);", "delay(12);",
                  f"if (!isActorMoving({ACTOR}) || getObjectNewDir({ACTOR}) != 90 || getActorWidth({ACTOR}) != 48) {{",
                  *marker(label + "-BEFORE"), "return;", "}"]
        after = []
        checks += [f"isActorMoving({ACTOR}) == 0", f"getActorWidth({ACTOR}) == 24",
                   f"getActorLayer({ACTOR}) == 0", f"getActorElevation({ACTOR}) == 0"]
    lines += [snapshot(k, g) for k, g in SNAPSHOTS.items()]
    checks += [matches(k, g) for k, g in SNAPSHOTS.items()]
    lines += [f"setCurrentActor({ACTOR});", f"{command}();", *after]
    lines += [f"if ({' && '.join(checks)}) {{", *marker(label), "} else {", *marker(label + "-AFTER"), "}"]
    return lines


def experiment(upstream, output):
    output.mkdir(parents=True, exist_ok=True)
    story, raw = seed()
    for verb in OPERATIONS:
        # Keep the snapshot variables in the authored symbol manifest.
        for key in SNAPSHOTS:
            raw = append_sequence_step(raw, ROOM, PANEL, verb, "Spielvariable setzen",
                                       None, None, "var:Reset" + key, 0)
        raw = append_sequence_step(raw, ROOM, PANEL, verb, CAPTION_SET_KIND,
                                   None, None, CAPTION, None, subtitle="ACTOR RESET " + verb)

    original = SetCaptionValueStep.scummc

    def replace(step, *args, **kwargs):
        if not step.text.startswith("ACTOR RESET "):
            return original(step, *args, **kwargs)
        verb = step.text.removeprefix("ACTOR RESET ")
        source = "\n".join(commands(verb)) + "\n"
        (output / f"source-{verb}.scummc.txt").write_text(source)
        return source

    with patch.object(SetCaptionValueStep, "scummc", replace):
        archive = export_native_project(raw, upstream, output / "actor-reset.zip", story_raw=story)
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(linked.read(name))

    def observe(folder, process):
        logfile = folder / "scummvm.log"
        marks = []
        for verb, (_, label, _) in OPERATIONS.items():
            click(VERBS[verb])
            click(PANELS["status"][2])
            marks.append(label)
            limit = time.monotonic() + 10
            while process.poll() is None and time.monotonic() < limit:
                seen = re.findall(r"AS_ACTOR_RESET:([A-Z_-]+)", logfile.read_text(errors="replace"))
                if any("-" in tag for tag in seen):
                    raise AssertionError(seen)
                if seen == marks:
                    break
                time.sleep(.10)
            else:
                raise AssertionError((marks, logfile.read_text(errors="replace")[-2000:]))
        return {"native_markers": marks, "old_room_position_and_costume_kept": True}

    test = play_station(game, output / "stock", game / "project.json", engine_debug=True,
                        service_check_only=True, service_observer=observe)
    assert test["service_check_passed"]
    (output / "native-actor-reset-research.json").write_text(json.dumps({
        "ordinary_studio_author_path": False,
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
        **test["service_observation"],
    }, indent=2) + "\n")


if __name__ == "__main__":
    experiment(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
