"""Verify the DOTT iMUSE master setter and actual flushed getter in stock ScummVM."""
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

STAGES = (("MASTER_ZERO", 0), ("MASTER_LOW", 31), ("MASTER_HIGH", 127))


def script():
    lines = ["imGetMasterVolume();", "soundKludge([-1]);", "ASGameVar_OriginalMaster = VAR_SOUNDRESULT;"]
    for label, amount in STAGES:
        lines += [f"imSetMasterVolume({amount});", "imGetMasterVolume();", "soundKludge([-1]);",
                  f"if (VAR_SOUNDRESULT == {amount}) {{", "dbgPrintBegin();", f'dbgPrint("AS_MIX_RESEARCH_{label}");',
                  "} else {", "dbgPrintBegin();", f'dbgPrint("AS_MIX_RESEARCH_FAIL_{label}");', "}"]
    lines += ["imSetMasterVolume(ASGameVar_OriginalMaster);", "imGetMasterVolume();", "soundKludge([-1]);",
              "if (VAR_SOUNDRESULT == ASGameVar_OriginalMaster) {", "dbgPrintBegin();",
              'dbgPrint("AS_MIX_RESEARCH_RESTORED");', "}"]
    return "\n".join(lines) + "\n"


def experiment(upstream, output):
    output.mkdir(parents=True, exist_ok=True)
    story, raw = seed()
    raw = append_sequence_step(raw, ROOM, PANEL, "Open", "Spielvariable setzen",
                               None, None, "var:OriginalMaster", 0)
    raw = append_sequence_step(raw, ROOM, PANEL, "Open", CAPTION_SET_KIND,
                               None, None, CAPTION, None, subtitle="IMUSE MASTER WITNESS")
    original = SetCaptionValueStep.scummc

    def replacement(step, *args, **kwargs):
        if step.text != "IMUSE MASTER WITNESS":
            return original(step, *args, **kwargs)
        scummc = script()
        (output / "native-mix.scummc.txt").write_text(scummc)
        return scummc

    with patch.object(SetCaptionValueStep, "scummc", replacement):
        archive = export_native_project(raw, upstream, output / "imuse-master-mix.zip", story_raw=story)
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(linked.read(name))

    def observe(folder, process):
        log = folder / "scummvm.log"
        expected = [label for label, _ in STAGES] + ["RESTORED"]
        click(VERBS["Open"])
        click(PANELS["status"][2])
        limit = time.monotonic() + 10
        while process.poll() is None and time.monotonic() < limit:
            seen = re.findall(r"DEBUG: AS_MIX_RESEARCH_([A-Z_]+)", log.read_text(errors="replace"))
            if any(label.startswith("FAIL_") for label in seen):
                raise AssertionError(seen)
            if seen == expected:
                return {"markers": seen, "master_round_trip": [amount for _, amount in STAGES]}
            time.sleep(.10)
        raise AssertionError((expected, log.read_text(errors="replace")[-2000:]))

    test = play_station(game, output / "stock", game / "project.json", engine_debug=True,
                        service_check_only=True, service_observer=observe)
    assert test["service_check_passed"]
    (output / "stock-imuse-master-mix.json").write_text(json.dumps({
        "ordinary_studio_author_path": False,
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
        **test["service_observation"],
    }, indent=2) + "\n")


if __name__ == "__main__":
    experiment(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())

