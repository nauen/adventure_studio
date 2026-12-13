"""Source-only experiment for v6 bit storage; not evidence of Studio authoring."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import time
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from adventure_studio.scumm_binary import parse_chunks
from adventure_studio.scumm_dialogue_probe import _click
from adventure_studio.scumm_project import game_variable_symbol
from adventure_studio.scumm_room_notice import DEBUG_CHECKPOINT_KIND
from adventure_studio.scumm_station_probe import PANELS, run as replay
from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import (append_sequence_step, duplicate_sequence_variant,
                                               replace_sequence_step, sequence_choices, set_sequence_condition)
from examples.build_station import EXAMPLE, author_project
from replay_station_cue_capture import VERBS

FIRST, SECOND, CONTROL = "PuzzleFlagProbeA", "PuzzleFlagProbeB", "PuzzleFlagProbeWord"
ROOM, PANEL = "Service", "StatusPanel"


def fixture():
    with TemporaryDirectory() as work:
        _, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    for verb, actions in (
        ("Open", ((FIRST, 1), (CONTROL, 37))),
        ("Pull", ((FIRST, 0), (SECOND, 1))),
    ):
        for name, value in actions:
            raw = append_sequence_step(raw, ROOM, PANEL, verb, "Spielvariable setzen",
                                       None, None, "var:" + name, value)
        raw = append_sequence_step(raw, ROOM, PANEL, verb, DEBUG_CHECKPOINT_KIND,
                                   None, None, None, None, subtitle="ASFLAG_" + verb.upper())
    key = f"{ROOM}|{PANEL}|Close"
    first, second, numeric = ("var:" + value for value in (FIRST, SECOND, CONTROL))
    raw = append_sequence_step(raw, ROOM, PANEL, "Close", DEBUG_CHECKPOINT_KIND,
                               None, None, None, None, subtitle="ASFLAG_FRESH")
    raw = set_sequence_condition(raw, key, first, 0, second_target=second, second_value=0,
                                 additional_conditions=(("and", numeric, "==", 0),))
    origin, = (value for _, value in sequence_choices(raw) if value.startswith(key + "|"))
    for a, b, label in ((1, 0, "A"), (0, 1, "B")):
        old = {value for _, value in sequence_choices(raw)}
        raw = duplicate_sequence_variant(raw, origin, first, a, second_target=second, second_value=b,
                                         additional_conditions=(("and", numeric, "==", 37),))
        added, = (value for _, value in sequence_choices(raw) if value not in old)
        raw = replace_sequence_step(raw, added, 0, DEBUG_CHECKPOINT_KIND,
                                    None, None, None, None, subtitle="ASFLAG_" + label)
    return raw


def run(compiler, output):
    output.mkdir(parents=True, exist_ok=True)
    typed_header = set()
    for mode in ("word", "bit"):
        def compile_tools(args, **kw):
            if mode == "bit" and Path(args[0]).name == "scc":
                header = Path(args[-1]).parent / "common.sch"
                if header not in typed_header:
                    text = header.read_text()
                    for name in (FIRST, SECOND):
                        word = "int " + game_variable_symbol(name) + ";"
                        assert text.count(word) == 1
                        text = text.replace(word, "bit " + game_variable_symbol(name) + ";")
                    assert "int " + game_variable_symbol(CONTROL) + ";" in text
                    header.write_text(text)
                    typed_header.add(header)
            return subprocess.run(args, **kw)

        export_native_project(fixture(), compiler, output / f"{mode}.zip", runner=compile_tools)

def replay_export(output):
    def capacity(name):
        with ZipFile(output / f"{name}.zip") as z:
            unmasked = bytes(byte ^ 0x69 for byte in z.read("tentacle.000"))
        limits, = (part for part in parse_chunks(unmasked) if part.tag == "MAXS")
        offset = limits.offset + 8
        return (int.from_bytes(unmasked[offset:offset+2], "little"),
                int.from_bytes(unmasked[offset+4:offset+6], "little"))

    word, bit = capacity("word"), capacity("bit")
    assert bit[0] == word[0] - 2 and bit[1] >= word[1] and bit[1] % 8 == 0, (word, bit)
    archive = output / "bit.zip"
    game = output / "linked"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json"):
            (game / name).write_bytes(linked.read(name))

    def witness(folder, process):
        log = folder / "scummvm.log"
        marks = []
        for verb, mark in (("Close", "FRESH"), ("Open", "OPEN"), ("Close", "A"),
                           ("Pull", "PULL"), ("Close", "B")):
            offset = log.stat().st_size
            _click(*VERBS[verb])
            time.sleep(.25)
            _click(*PANELS["status"][2])
            deadline = time.monotonic() + 14
            while process.poll() is None and time.monotonic() < deadline:
                with log.open("rb") as stream:
                    stream.seek(offset)
                    if ("DEBUG: ASFLAG_" + mark + "\n").encode() in stream.read():
                        marks.append(mark)
                        break
                time.sleep(.1)
            else:
                raise RuntimeError(f"Native marker missing: {mark}")
        return marks

    result = replay(game, output / "played", game / "project.json", service_observer=witness,
                    service_check_only=True, engine_debug=9)
    assert result["service_check_passed"]
    (output / "native-bit-source-proof.json").write_text(json.dumps({
        "passed": True, "source_probe_only": True, "word_index_capacity": word,
        "bit_index_capacity": bit, "markers": result["service_observation"],
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


if __name__ == "__main__":
    if sys.argv[1] != "--replay-existing":
        run(Path(sys.argv[1]), Path(sys.argv[2]))
    replay_export(Path(sys.argv[2]))
