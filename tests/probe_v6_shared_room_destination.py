"""Research probe for stock v6 room aliases, not an authoring workflow."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

from adventure_studio.scumm_toolchain import compile_story_game
from examples.build_lighthouse import main as build_lighthouse

ALIAS = 240


def checkpoint(label, room, *, actor=False, logical=None, entries=None):
    guard = f"VAR_ROOM_RESOURCE == {room}"
    if actor:
        identity = ALIAS if logical is None else logical
        guard += f" && getActorRoom(VAR_EGO) == {identity}"
    else:
        guard += " && VAR_ROOM == Harbor"
    if entries is not None:
        guard += f" && ProbeEntryCount == {entries}"
    prefix = (f"{label} room %i{{VAR_ROOM}} resource %i{{VAR_ROOM_RESOURCE}} "
              "ego %i{ProbeEgoRoom} entries %i{ProbeEntryCount}")
    return (f"        ProbeEgoRoom = getActorRoom(VAR_EGO);\n"
            f'        if ({guard}) {{ dbgPrint("AS ROUTE PASS {prefix}"); }}\n'
            f'        else {{ dbgPrint("AS ROUTE FAIL {prefix}"); }}\n')


def arrival(room, obj, label, *, assign_actor=False, logical=None, entries=None):
    if assign_actor:
        actions = (f"        startRoom({ALIAS});\n"
                   f"        putActorAt(VAR_EGO, 90, 120, {ALIAS});\n")
    else:
        actions = f"        startRoomWithEgo({room}::{obj}, {ALIAS}, -1, -1);\n"
    return ("        ProbeEntryCount = 0;\n" + actions + "        delaySeconds(1);\n"
            + checkpoint(label, room, actor=True, logical=logical, entries=entries))


def probe_body():
    return (
        "        dbgPrintBegin();\n"
        f"        setPseudoRooms(Workshop,[{ALIAS}]);\n"
        + arrival("Workshop", "Back2", "initial", assign_actor=True)
        + "        startRoom(Harbor);\n"
        + checkpoint("fixed-return", "Harbor")
        + f"        setPseudoRooms(LanternRoom,[{ALIAS}]);\n"
        + arrival("LanternRoom", "Back4", "switched", assign_actor=True)
        + "        startRoom(Harbor);\n"
        + "        VAR_GAME_LOADED = 0;\n"
        + "        saveLoadThing(1,1);\n"
        + "        delaySeconds(2);\n"
        + '        dbgPrint("AS ROUTE SAVE-CODE %i{VAR_GAME_LOADED}");\n'
        + "        if (VAR_GAME_LOADED != 203) {\n"
        + f"        setPseudoRooms(Workshop,[{ALIAS}]);\n"
        + arrival("Workshop", "Back2", "changed-after-save", assign_actor=True)
        + "        startRoom(Harbor);\n"
        + "        saveLoadThing(2,1);\n"
        + "        delaySeconds(4);\n"
        + '        dbgPrint("AS ROUTE FAIL checkpoint did not continue from saved state");\n'
        + "        shutdown();\n"
        + "        }\n"
        + '        dbgPrint("AS ROUTE LOAD completed");\n'
        + arrival("LanternRoom", "Back4", "restored", assign_actor=True)
        + "        startRoom(Harbor);\n"
        + arrival("LanternRoom", "Back4", "entry-object-default", logical="LanternRoom", entries=2)
        + "        startRoom(Harbor);\n"
        + "        ProbeKeepLogical = 1;\n"
        + arrival("LanternRoom", "Back4", "entry-object-compatible", entries=1)
        + "        startRoom(Harbor);\n"
        + "        ProbeActorX = getObjectX(SpeakerHarborMaster);\n"
        + "        ProbeActorY = getObjectY(SpeakerHarborMaster);\n"
        + "        ProbeCarryActor = 1;\n"
        + f"        setPseudoRooms(Harbor,[{ALIAS}]);\n"
        + f"        startRoom({ALIAS});\n"
        + "        delaySeconds(1);\n"
        + f"        if (VAR_ROOM == {ALIAS} && VAR_ROOM_RESOURCE == Harbor "
          f"&& getActorRoom(SpeakerHarborMaster) == {ALIAS} && "
          "getObjectX(SpeakerHarborMaster) == ProbeActorX && getObjectY(SpeakerHarborMaster) == ProbeActorY) { "
          'dbgPrint("AS ROUTE ACTOR present with saved position in alias"); }\n'
        + '        else { dbgPrint("AS ROUTE FAIL carried actor"); }\n'
        + "        startRoom(Workshop);\n"
        + "        startRoom(Harbor);\n"
        + "        delaySeconds(1);\n"
        + "        if (getActorRoom(SpeakerHarborMaster) == Harbor && "
          "getObjectX(SpeakerHarborMaster) == ProbeActorX && getObjectY(SpeakerHarborMaster) == ProbeActorY) { "
          'dbgPrint("AS ROUTE ACTOR returned to physical room with saved position"); }\n'
        + '        else { dbgPrint("AS ROUTE FAIL actor after return"); }\n'
        + "        shutdown();\n"
    )


def with_probe(source, header):
    marker = "        startRoom(Harbor);\n"
    if source.count(marker) != 1:
        raise ValueError("Unexpected Lighthouse boot entry")
    declarations = ""
    for room, obj in (("Workshop", "Back2"), ("LanternRoom", "Back4")):
        if f"room {room};" not in source + header:
            declarations += f"room {room};\n"
        if f"object {room}::{obj};" not in source + header:
            declarations += f"object {room}::{obj};\n"
    declarations += "int ProbeEgoRoom;\n"
    namespace = "room ResRoom {\n"
    if source.count(namespace) != 1:
        raise ValueError("Unexpected bootstrap namespace")
    return source.replace(namespace, declarations + namespace, 1).replace(marker, marker + probe_body(), 1)


def instrument_entry(text, room):
    before, marker, entry = text.partition("    local script entry() {\n")
    if not marker:
        raise ValueError(f"No fixture room entry for {room}")
    entry, end, after = entry.partition("    }\n}")
    if not end:
        raise ValueError(f"No end of entry for {room}")
    destination = re.compile(r"(putActorAt\(VAR_EGO, [^\n;]+, )" + room + r"\);")
    entry, count = destination.subn(
        lambda m: "if (ProbeKeepLogical) " + m[1] + "VAR_ROOM); else " + m[0], entry)
    if not count:
        raise ValueError(f"No standard ego placement for {room}")
    probe = '        ProbeEntryCount++;\n        dbgPrint("AS ROUTE ENTER %i{VAR_ROOM} resource %i{VAR_ROOM_RESOURCE}");\n'
    if room == "Harbor":
        probe += shift_harbor_actor("Harbor", "VAR_ROOM")
        if "    local script exit()" in text:
            raise ValueError("Unexpected existing Harbor exit in illustrative reference entry")
        end = "    }\n    local script exit() {\n" + shift_harbor_actor("VAR_ROOM", "Harbor") + "    }\n}"
    return before + marker + probe + entry + end + after


def shift_harbor_actor(source, target):
    actor = "SpeakerHarborMaster"
    return (f"        if (ProbeCarryActor && VAR_ROOM != VAR_ROOM_RESOURCE && getActorRoom({actor}) == {source}) {{\n"
            f"            putActorAt({actor}, getObjectX({actor}), getObjectY({actor}), {target});\n"
            "        }\n")


def run(compiler, output):
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    seed, game, saves = (output / name for name in ("seed", "game", "saves"))
    saves.mkdir(exist_ok=True)
    original_argv = sys.argv
    try:
        sys.argv = ["build_lighthouse", str(seed)]
        build_lighthouse()
    finally:
        sys.argv = original_argv

    def compiler_run(argv, **kwargs):
        if Path(argv[0]).name == "scc":
            source = Path(argv[-1])
            header = source.with_name("common.sch")
            if header.is_file() and "int ProbeEntryCount;" not in header.read_text():
                with header.open("a") as out:
                    out.write("\nint ProbeEntryCount;\nbit ProbeKeepLogical;\n"
                              "int ProbeActorX, ProbeActorY;\nbit ProbeCarryActor;\n")
            if source.name in ("Harbor.scc", "Workshop.scc", "LanternRoom.scc"):
                source.write_text(instrument_entry(source.read_text(), source.stem))
                (output / f"alias-{source.name}").write_text(source.read_text())
            if source.name == "bootstrap.scc":
                probe = with_probe(source.read_text(), header.read_text())
                source.write_text(probe)
                (output / "alias-bootstrap.scc").write_text(probe)
        return subprocess.run(argv, **kwargs)

    compile_story_game(seed, compiler, game, runner=compiler_run)
    args = ["scummvm", f"--path={game}", f"--savepath={saves}", f"--config={saves / 'scummvm.ini'}",
            "--debuglevel=3", "tentacle"]
    (output / "alias-scummvm-version.txt").write_text(
        subprocess.check_output(["scummvm", "--version"], text=True))
    log = output / "alias-scummvm.log"
    with log.open("w") as stream:
        process = subprocess.run(args, stdout=stream, stderr=subprocess.STDOUT, timeout=70,
                                 env={**os.environ, "SDL_AUDIODRIVER": "dummy"})
    raw = log.read_text(errors="replace")
    matches = re.findall(r"AS ROUTE PASS ([a-z-]+) room (\d+) resource (\d+) ego (\d+) entries (\d+)", raw)
    labels = [v[0] for v in matches]
    expected = ["initial", "fixed-return", "switched", "changed-after-save", "restored",
                "entry-object-default", "entry-object-compatible"]
    slot = saves / "tentacle.c01"
    carried = "AS ROUTE ACTOR present with saved position in alias" in raw
    returned = "AS ROUTE ACTOR returned to physical room with saved position" in raw
    report = {"passed": process.returncode == 0 and labels == expected and "AS ROUTE FAIL" not in raw
              and "AS ROUTE LOAD completed" in raw and slot.is_file() and carried and returned,
              "carried_actor": carried, "restored_actor": returned,
              "seen": [dict(zip(("stage", "room_variable", "resource_room", "ego_room", "room_entries"), item, strict=True))
                       for item in matches],
              "runtime_exit_code": process.returncode,
              "scripted_save_sha256": hashlib.sha256(slot.read_bytes()).hexdigest() if slot.exists() else None,
              "linked_sha256": {name: hashlib.sha256((game / name).read_bytes()).hexdigest()
                                 for name in ("tentacle.000", "tentacle.001")}}
    (output / "native-room-alias-report.json").write_text(json.dumps(report, indent=2) + "\n")
    assert report["passed"], report


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
