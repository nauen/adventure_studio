"""Distinguish queued actor turns and immediate heading in stock ScummVM."""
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

FIGURE = "SpeakerTechnician"
STAGES = ("TURN_QUEUED", "TURN_ARRIVED", "LOCK_PRESERVES_HEADING", "IMMEDIATE_SWITCH")


def script():
    actor = FIGURE
    face = f"getObjectNewDir({actor})"
    moving = f"isActorMoving({actor})"
    same_position = f"getObjectX({actor}) == ASGameVar_TurnX && getObjectY({actor}) == ASGameVar_TurnY"
    code = [f"setCurrentActor({actor});", "setActorDirection(90);", f"waitForActor({actor});",
            f"ASGameVar_TurnX = getObjectX({actor});", f"ASGameVar_TurnY = getObjectY({actor});"]

    def marker(label, pred):
        code.extend([f"if ({pred}) {{", "dbgPrintBegin();", f'dbgPrint("AS_TURN_RESEARCH_{label}");',
                     "} else {", "dbgPrintBegin();", f'dbgPrint("AS_TURN_RESEARCH_FAIL_{label}");', "}"])

    code.extend([f"setCurrentActor({actor});", "actorTurnToDirection(270);"])
    marker(STAGES[0], f"{face} == 90 && {moving} != 0 && {same_position}")
    code.append(f"waitForActor({actor});")
    marker(STAGES[1], f"{face} == 270 && {moving} == 0 && {same_position}")
    code.extend([f"setCurrentActor({actor});", "setActorIgnoreTurnsOn();", "actorTurnToDirection(90);", "breakScript();"])
    marker(STAGES[2], f"{face} == 270 && {moving} == 0 && {same_position}")
    code.extend([f"setCurrentActor({actor});", "setActorIgnoreTurnsOff();", "setActorDirection(90);"])
    marker(STAGES[3], f"{face} == 90 && {same_position}")
    return "\n".join(code) + "\n"


def experiment(upstream, output):
    output.mkdir(parents=True, exist_ok=True)
    story, raw = seed()
    for value in ("TurnX", "TurnY"):
        raw = append_sequence_step(raw, ROOM, PANEL, "Open", "Spielvariable setzen",
                                   None, None, "var:" + value, 0)
    raw = append_sequence_step(raw, ROOM, PANEL, "Open", CAPTION_SET_KIND,
                               None, None, CAPTION, None, subtitle="TURN RESEARCH WITNESS")
    original = SetCaptionValueStep.scummc

    def replacement(step, *args, **kwargs):
        if step.text != "TURN RESEARCH WITNESS":
            return original(step, *args, **kwargs)
        scummc = script()
        (output / "native-turn.scummc.txt").write_text(scummc)
        return scummc

    with patch.object(SetCaptionValueStep, "scummc", replacement):
        archive = export_native_project(raw, upstream, output / "actor-queued-turn.zip", story_raw=story)
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(linked.read(name))

    def observe(folder, process):
        log = folder / "scummvm.log"
        expected = list(STAGES)
        click(VERBS["Open"])
        click(PANELS["status"][2])
        limit = time.monotonic() + 10
        while process.poll() is None and time.monotonic() < limit:
            seen = re.findall(r"DEBUG: AS_TURN_RESEARCH_([A-Z_]+)", log.read_text(errors="replace"))
            if any(label.startswith("FAIL_") for label in seen):
                raise AssertionError(seen)
            if seen == expected:
                return {"markers": seen, "position_unchanged": True}
            time.sleep(.10)
        raise AssertionError((expected, log.read_text(errors="replace")[-2000:]))

    test = play_station(game, output / "stock", game / "project.json", engine_debug=True,
                        service_check_only=True, service_observer=observe)
    assert test["service_check_passed"]
    (output / "stock-actor-queued-turn.json").write_text(json.dumps({
        "ordinary_studio_author_path": False,
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
        **test["service_observation"],
    }, indent=2) + "\n")


if __name__ == "__main__":
    experiment(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())

