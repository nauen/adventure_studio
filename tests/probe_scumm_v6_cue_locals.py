"""Isolated native source probe for actual mutable locals, not a Studio acceptance."""
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
import time
from unittest.mock import patch
from zipfile import ZipFile

from adventure_studio import scumm_toolchain
from adventure_studio.scumm_station_probe import PANELS, _click, run as play_station
from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_sequences import CAPTURE_CUE_VALUE_KIND, edit_room_cue_action, save_room_cue
from gradio_browser_station_cue_capture import CUE_TITLE, ROOM, fixture


SIGNATURE = "    local script ASRoomCue0(int ASCueInput0) {\n"
ASSIGNMENT = "        ASGameVar_ProbeResult = ASCueInput0;\n"
TOKEN = re.compile(r"AS-TEMP (begin|done) (-?\d+) (-?\d+)")


def instrument(render, room, *args, **kwargs):
    result = scumm_toolchain_original(render, room, *args, **kwargs)
    if room != ROOM:
        return result
    assert result.count(SIGNATURE) == result.count(ASSIGNMENT) == 1
    result = result.replace(SIGNATURE, SIGNATURE + (
        '        int ASCueLocal0;\n'
        '        dbgPrintBegin();\n'
        '        dbgPrint("AS-TEMP begin %i{ASCueInput0} %i{ASCueLocal0}");\n'
        '        ASCueLocal0 = ASCueInput0;\n'))
    return result.replace(ASSIGNMENT, (
        '        ASCueLocal0 += 1;\n'
        '        dbgPrintBegin();\n'
        '        dbgPrint("AS-TEMP done %i{ASCueInput0} %i{ASCueLocal0}");\n'
        '        ASGameVar_ProbeResult = ASCueLocal0;\n'))


scumm_toolchain_original = scumm_toolchain.inject_interaction_sequences


def observe(output, process):
    log = output / "scummvm.log"

    def press(x, y):
        _click(x, y)
        time.sleep(.15)
        _click(*PANELS["status"][2])
        subprocess.run(["xdotool", "mousemove", "10", "10"], check=True, timeout=5)

    def await_count(n):
        until = time.monotonic() + 10
        rows = []
        while time.monotonic() < until and process.poll() is None:
            rows = [(phase, int(seed), int(value))
                    for phase, seed, value in TOKEN.findall(log.read_text(errors="replace"))]
            if len(rows) >= n:
                return rows
            time.sleep(.07)
        raise AssertionError(f"Native trace lacks event {n}: {rows=}")

    press(420, 562)  # Pull – captured input 7.
    assert await_count(1) == [("begin", 7, 0)]
    press(230, 534)  # Open – captured input 41; first instance is still waiting.
    assert await_count(2) == [("begin", 7, 0), ("begin", 41, 0)]
    first_two = await_count(4)
    assert first_two == [("begin", 7, 0), ("begin", 41, 0), ("done", 7, 8), ("done", 41, 42)]
    press(420, 562)
    all_rows = await_count(6)
    assert all_rows == [*first_two, ("begin", 7, 0), ("done", 7, 8)]
    return {"script_invocations": all_rows, "overlap_observed": True, "separate_locals": True}


def run(compiler, output):
    output.mkdir(parents=True, exist_ok=True)
    story, raw, cue = fixture()
    raw = edit_room_cue_action(raw, ROOM, cue, "steps", "append", kind=CAPTURE_CUE_VALUE_KIND,
                              source="var:ProbeInput", target_id="var:ProbeResult")
    raw, _ = save_room_cue(raw, ROOM, cue, CUE_TITLE, allow_parallel_starts=True)
    archive = output / "diagnostic-only.zip"
    with patch.object(scumm_toolchain, "inject_interaction_sequences", side_effect=instrument):
        export_native_project(raw, compiler, archive, story_raw=story)
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    result = play_station(game, output / "runtime", game / "project.json", service_check_only=True,
                          service_observer=observe, engine_debug=True)
    assert result["service_check_passed"]
    (output / "native-cue-local-source-proof.json").write_text(json.dumps({
        "passed": True, "source_probe_only": True, "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
        **result["service_observation"],
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
