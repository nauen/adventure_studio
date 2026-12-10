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


def checkpoint(label, room, *, actor=False):
    guard = f"VAR_ROOM_RESOURCE == {room}"
    if actor:
        guard += f" && getActorRoom(VAR_EGO) == {ALIAS}"
    else:
        guard += " && VAR_ROOM == Harbor"
    prefix = f"{label} room %i{{VAR_ROOM}} resource %i{{VAR_ROOM_RESOURCE}} ego %i{{ProbeEgoRoom}}"
    return (f"        ProbeEgoRoom = getActorRoom(VAR_EGO);\n"
            f'        if ({guard}) {{ dbgPrint("AS ROUTE PASS {prefix}"); }}\n'
            f'        else {{ dbgPrint("AS ROUTE FAIL {prefix}"); }}\n')


def arrival(room, obj, label, *, assign_actor=False):
    if assign_actor:
        actions = (f"        startRoom({ALIAS});\n"
                   f"        putActorAt(VAR_EGO, 90, 120, {ALIAS});\n")
    else:
        actions = f"        startRoomWithEgo({room}::{obj}, {ALIAS}, -1, -1);\n"
    return actions + "        delaySeconds(1);\n" + checkpoint(label, room, actor=True)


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
        + arrival("LanternRoom", "Back4", "entry-object")
        + "        delaySeconds(1);\n"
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
        if Path(argv[0]).name == "scc" and Path(argv[-1]).name == "bootstrap.scc":
            source = Path(argv[-1])
            probe = with_probe(source.read_text(), source.with_name("common.sch").read_text())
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
    matches = re.findall(r"AS ROUTE PASS ([a-z-]+) room (\d+) resource (\d+) ego (\d+)", raw)
    labels = [v[0] for v in matches]
    expected = ["initial", "fixed-return", "switched", "changed-after-save", "restored", "entry-object"]
    slot = saves / "tentacle.c01"
    report = {"passed": process.returncode == 0 and labels == expected and "AS ROUTE FAIL" not in raw
              and "AS ROUTE LOAD completed" in raw and slot.is_file(),
              "seen": [dict(zip(("stage", "room_variable", "resource_room", "ego_room"), item, strict=True))
                       for item in matches],
              "runtime_exit_code": process.returncode,
              "scripted_save_sha256": hashlib.sha256(slot.read_bytes()).hexdigest() if slot.exists() else None,
              "linked_sha256": {name: hashlib.sha256((game / name).read_bytes()).hexdigest()
                                 for name in ("tentacle.000", "tentacle.001")}}
    (output / "native-room-alias-report.json").write_text(json.dumps(report, indent=2) + "\n")
    assert report["passed"], report


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
