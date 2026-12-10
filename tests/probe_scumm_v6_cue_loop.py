"""Research only: two simultaneous native loops keep separate slot-local counters."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
import time
from unittest.mock import patch
from zipfile import ZipFile

from adventure_studio import scumm_toolchain
from adventure_studio.scumm_station_probe import PANELS, run as play_station
from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import (
    CAPTURE_CUE_VALUE_KIND, ROOM_CUE_START, append_sequence_step, edit_room_cue_action, save_room_cue,
)
from examples.build_station import EXAMPLE, author_project
from replay_station_authored_animation_marker import click
from replay_station_cue_capture import VERBS

ROOM, PANEL = "Service", "StatusPanel"
MARKS = {"FIRST": 2, "SECOND": 3, "FIRST_DONE": 1, "SECOND_DONE": 1}
GENERATED = re.compile(
    r"(?P<head>    local script ASRoomCue\d+\(int ASCueInput0\) \{\n)"
    r"        ASGameVar_LoopProbeOutside = ASCueInput0;\n(?P<tail>    \})"
)


def research_body():
    return """        int ASCueLoopIndex;
        for (ASCueLoopIndex = 0; ASCueLoopIndex < ASCueInput0; ASCueLoopIndex += 1) {
            dbgPrintBegin();
            if (ASCueInput0 == 2) dbgPrint("AS_LOOP_FIRST");
            else dbgPrint("AS_LOOP_SECOND");
            breakScript();
        }
        dbgPrintBegin();
        if (ASCueInput0 == 2) dbgPrint("AS_LOOP_FIRST_DONE");
        else dbgPrint("AS_LOOP_SECOND_DONE");
"""


def seed():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    raw, cue = save_room_cue(raw, ROOM, None, "Wiederholbarer Warnablauf", allow_parallel_starts=True)
    raw = edit_room_cue_action(raw, ROOM, cue, "steps", "append", kind=CAPTURE_CUE_VALUE_KIND,
                               source="var:LoopProbeCount", target_id="var:LoopProbeOutside")
    for value in (2, 3):
        raw = append_sequence_step(raw, ROOM, PANEL, "Open", "Spielvariable setzen",
                                   None, None, "var:LoopProbeCount", value)
        raw = append_sequence_step(raw, ROOM, PANEL, "Open", ROOM_CUE_START, None, None, cue, None)
    return story, raw


def run(upstream, output):
    output.mkdir(parents=True, exist_ok=True)
    story, raw = seed()
    original = scumm_toolchain.inject_interaction_sequences

    def replacement(source, room, *args, **kwargs):
        rendered = original(source, room, *args, **kwargs)
        if room != ROOM:
            return rendered
        [block] = list(GENERATED.finditer(rendered))
        body = research_body()
        (output / "native-cue-loop.scummc.txt").write_text(block["head"] + body + block["tail"] + "\n")
        return rendered[:block.start()] + block["head"] + body + block["tail"] + rendered[block.end():]

    with patch.object(scumm_toolchain, "inject_interaction_sequences", replacement):
        archive = export_native_project(raw, upstream, output / "cue-loop.zip", story_raw=story)
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(linked.read(name))

    def observe(folder, process):
        log = folder / "scummvm.log"
        click(VERBS["Open"])
        click(PANELS["status"][2])
        limit = time.monotonic() + 10
        while process.poll() is None and time.monotonic() < limit:
            seen = re.findall(r"DEBUG: AS_LOOP_([A-Z_]+)", log.read_text(errors="replace"))
            counts = Counter(seen)
            assert all(count <= MARKS[label] for label, count in counts.items()), seen
            if counts == MARKS:
                for label in ("FIRST", "SECOND"):
                    assert max(i for i, marker in enumerate(seen) if marker == label) < seen.index(label + "_DONE")
                return {"events": seen, "counts": dict(counts)}
            time.sleep(.10)
        raise AssertionError((seen, log.read_text(errors="replace")[-2000:]))

    observed = play_station(game, output / "stock", game / "project.json", service_check_only=True,
                            service_observer=observe, engine_debug=True)
    assert observed["service_check_passed"]
    (output / "stock-v6-cue-loop.json").write_text(json.dumps({
        "ordinary_studio_author_path": False,
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
        **observed["service_observation"],
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
