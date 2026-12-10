"""Measure absolute native pointer/input changes independently of the Studio UI."""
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

STAGES = (
    (("cursorOn();", "userPutOn();", "softCursorOff();", "softCursorOff();",
      "softUserPutOff();", "softUserPutOff();"), "NESTED", -1, -1),
    (("cursorOn();",), "POINTER_ON", 1, -1),
    (("userPutOn();",), "INPUT_ON", 1, 1),
    (("cursorOff();",), "POINTER_OFF", 0, 1),
    (("userPutOff();",), "INPUT_OFF", 0, 0),
    (("cursorOn();", "userPutOn();"), "RESTORED", 1, 1),
)


def script():
    lines = []
    for actions, label, cursor, input_ in STAGES:
        lines += [*actions, f"if (VAR_CURSORSTATE == {cursor} && VAR_USERPUT == {input_}) {{",
                  "dbgPrintBegin();", f'dbgPrint("AS_HARD_CONTROL_{label}");', "} else {",
                  "dbgPrintBegin();", f'dbgPrint("AS_HARD_CONTROL_FAIL_{label}");', "}"]
    return "\n".join(lines) + "\n"


def experiment(upstream, output):
    output.mkdir(parents=True, exist_ok=True)
    story, raw = seed()
    raw = append_sequence_step(raw, ROOM, PANEL, "Open", CAPTION_SET_KIND,
                               None, None, CAPTION, None, subtitle="HARD INPUT WITNESS")
    original = SetCaptionValueStep.scummc

    def replacement(step, *args, **kwargs):
        if step.text != "HARD INPUT WITNESS":
            return original(step, *args, **kwargs)
        scummc = script()
        (output / "native-controls.scummc.txt").write_text(scummc)
        return scummc

    with patch.object(SetCaptionValueStep, "scummc", replacement):
        archive = export_native_project(raw, upstream, output / "hard-input-reset.zip", story_raw=story)
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(linked.read(name))

    def observe(folder, process):
        log = folder / "scummvm.log"
        expected = [label for _, label, _, _ in STAGES]
        click(VERBS["Open"])
        click(PANELS["status"][2])
        limit = time.monotonic() + 10
        while process.poll() is None and time.monotonic() < limit:
            seen = re.findall(r"DEBUG: AS_HARD_CONTROL_([A-Z_]+)", log.read_text(errors="replace"))
            if any(label.startswith("FAIL_") for label in seen):
                raise AssertionError(seen)
            if seen == expected:
                return {"markers": seen, "state_pairs": [list(row[2:]) for row in STAGES]}
            time.sleep(.10)
        raise AssertionError((expected, log.read_text(errors="replace")[-2000:]))

    test = play_station(game, output / "stock", game / "project.json", engine_debug=True,
                        service_check_only=True, service_observer=observe)
    assert test["service_check_passed"]
    (output / "stock-hard-input-reset.json").write_text(json.dumps({
        "ordinary_studio_author_path": False,
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
        **test["service_observation"],
    }, indent=2) + "\n")


if __name__ == "__main__":
    experiment(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
