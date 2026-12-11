"""Native contract probe; never an authoring path."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from adventure_studio.scumm_binary import parse_chunks
from adventure_studio.scumm_dialogue_probe import _click
from adventure_studio.scumm_project import export_document, parse_document
from adventure_studio.scumm_station_probe import PANELS, run as station
from adventure_studio.scumm_toolchain import compile_story_game

MARKERS = ("AS-VERB-EXPLICIT", "AS-VERB-FALLBACK")
OBJ = "    object StatusPanel {\n"


def compiler(args, **options):
    source = Path(args[-1])
    if Path(args[0]).name != "scc" or source.name not in ("Service.scc", "Service.compiler.scc"):
        return subprocess.run(args, **options)
    original = source.read_text()
    assert original.count(OBJ) == 1
    begin = original.index(OBJ)
    end = original.index("\n    }", begin)
    obj = original[begin:end]
    assert obj.count("        case LookAt:\n") == 1
    assert "case Open:" not in obj and "default:" not in obj
    pos = obj.rindex("\n        }")
    explicit = '        case LookAt:\n            dbgPrintBegin();\n            dbgPrint("AS-VERB-EXPLICIT");\n'
    default = '\n        default:\n            dbgPrintBegin();\n            dbgPrint("AS-VERB-FALLBACK");\n            return;'
    obj = obj[:pos] + default + obj[pos:]
    obj = obj.replace("        case LookAt:\n", explicit)
    changed = original[:begin] + obj + original[end:]
    source.with_name("Service.fallback.original.scc").write_text(original)
    source.with_name("Service.fallback.witness.scc").write_text(changed)
    try:
        source.write_text(changed)
        return subprocess.run(args, **options)
    finally:
        source.write_text(original)


def linked_verb_order(game):
    data = bytes(n ^ 0x69 for n in (game / "tentacle.001").read_bytes())
    objs = [obj for root in parse_chunks(data) for lflf in root.find("LFLF")
            for room in lflf.find("ROOM") for obj in room.find("OBCD")]
    selected = []
    for obj in objs:
        names = obj.find("OBNA")
        if len(names) != 1 or data[names[0].offset+8:names[0].end].split(b"\0")[0] != b"Alarm quittieren":
            continue
        verb, = obj.find("VERB")
        table = data[verb.offset + 8:verb.end]
        ids = []
        pos = 0
        while table[pos]:
            ids.append(table[pos])
            pos += 3
        selected.append(ids)
    assert len(selected) == 1, selected
    ids = selected[0]
    assert len(ids) >= 3 and ids[-1] == 255 and ids.count(255) == 1, ids
    return ids


def run(evidence, upstream, output):
    output.mkdir(parents=True, exist_ok=True)
    with ZipFile(evidence) as ar:
        source = ar.read("recorded-baseline.zip")
        assert sha256(source).hexdigest() == "2db75b9690869568218596256900cc90b30773356b3f7b737e282f013a08f0a7"
        with ZipFile(BytesIO(source)) as game:
            raw = game.read("project.json").decode()
            story = game.read("story.json")
    doc = parse_document(raw)
    build = output / "compiled"
    build.mkdir()
    (build / "project.json").write_text(raw)
    (build / "story.json").write_bytes(story)
    export_document(doc, build / "resources")
    game = compile_story_game(build, upstream, output / "game", runner=compiler)
    (game / "project.json").write_text(raw)
    ids = linked_verb_order(game)

    def witness(native, proc):
        log = native / "scummvm.log"
        def hits():
            lines = log.read_text(errors="replace").splitlines()
            return [mark for line in lines for mark in MARKERS if "DEBUG: " + mark in line]
        assert hits() == []
        for coordinate, expected in (((335, 534), [MARKERS[0]]),
                                     ((230, 534), list(MARKERS))):
            _click(*coordinate)
            time.sleep(.25)
            _click(*PANELS["status"][2])
            deadline = time.monotonic() + 14
            while proc.poll() is None and time.monotonic() < deadline:
                if hits() == expected:
                    break
                time.sleep(.15)
            assert hits() == expected, (coordinate, hits(), expected)
            time.sleep(2)
        return {"actual_actions": hits(), "linked_verb_table": ids}

    proof = station(game, output / "native", game / "project.json",
                    engine_debug=True, service_observer=witness, service_check_only=True)
    assert proof["service_check_passed"]
    (output / "object-fallback-native.json").write_text(json.dumps({
        "passed": True, "source_probe_only": True, **proof["service_observation"],
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]))
