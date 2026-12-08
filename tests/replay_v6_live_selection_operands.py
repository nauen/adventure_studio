"""Prove live operands in native v6 selection and membership, not Studio authoring."""
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
from zipfile import ZipFile

from PIL import ImageGrab

from adventure_studio.scumm_dialogue_probe import _run
from adventure_studio.scumm_station_probe import PANELS, _measure, run as play_station
from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, save_state_list
from adventure_studio.scumm_state_lists import state_list_symbol
from examples.build_station import EXAMPLE, author_project


ROOM, PANEL, VERB = "Service", "StatusPanel", "Pull"
INSERT = "delaySeconds(13);"
PASS, FAIL = (48, 250, 240), (250, 48, 96)
MARK_AREA = (470, 244, 566, 298)

# Current archive work uses literal lists; this probe changes a real variable
# and reads a typed state-list slot before evaluating the same expressions.
CHECKS = (
    "isAnyOf(41, [ASGameVar_ArchiveStored, 13])",
    "!isAnyOf(12, [ASGameVar_ArchiveStored, 13])",
    "pickOneOf(0, [ASGameVar_ArchiveStored, 13]) == 41",
    "pickOneOf(1, [ASGameVar_ArchiveStored, 13]) == 13",
    "pickOneOfDefault(2, [41,7], ASGameVar_ArchiveStored - 50) == -9",
    "pickOneOf(1, [0, SLOT + 6]) == 18",
    "isAnyOf(12, [SLOT, 83])",
    "!isAnyOf(7, [SLOT, 83])",
    "pickOneOfDefault(0, [ASGameVar_ArchiveStored - 34], 0) == 7",
    "isAnyOf(7, [ASGameVar_ArchiveStored - 34, 83])",
)

def make_case(compiler, output, negative):
    with TemporaryDirectory() as work:
        story, native = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    native, list_id = save_state_list(native, None, "Archivregister", (7, 12))
    for name, value in (("ArchiveStored", 41), ("ArchiveSlot", 2)):
        native = append_sequence_step(native, ROOM, PANEL, VERB, "Spielvariable setzen",
                                      None, None, f"var:{name}", value)
    native = append_sequence_step(native, ROOM, PANEL, VERB, "Warten", None, None, None, 13)
    # A legitimate native expression reads a known valid slot. Do not exercise
    # out-of-bounds ScummVM array reads; Studio must guard those separately.
    slot = f"{state_list_symbol(list_id)}[ASGameVar_ArchiveSlot - 1]"
    checks = [entry.replace("SLOT", slot) for entry in CHECKS]
    if negative:
        # Valid expression, wrong expected value: detects a non-specific marker.
        checks[-1] = checks[-1].replace("isAnyOf(7,", "isAnyOf(12,")
    condition = " && ".join(f"({item})" for item in checks)
    marked = 0

    def compiler_runner(args, **kwargs):
        nonlocal marked
        source = Path(args[-1])
        if Path(args[0]).name == "scc" and source.name in ("Service.scc", "Service.compiler.scc"):
            text = source.read_text()
            assert text.count(INSERT) == 1
            color = lambda triplet: f"setRoomColor({','.join(map(str, triplet))},12);"
            text = text.replace(INSERT, f"if ({condition}) {color(PASS)} else {color(FAIL)}\n{INSERT}", 1)
            source.write_text(text)
            (output / "fixture-Service.scc").write_text(text)
            marked += 1
        return subprocess.run(args, **kwargs)

    archive = export_native_project(native, compiler, output / "trial.zip", runner=compiler_runner, story_raw=story)
    assert marked == 1
    game = output / "game"
    game.mkdir()
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json"):
            (game / name).write_bytes(linked.read(name))
    return game


def observe(output, process, expected):
    def measure():
        image = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
        return image, _measure(image, MARK_AREA, expected)[0]

    assert measure()[1] < 40, "Probe marker was visible before the click"
    _run(["xdotool", "mousemove", "414", "562", "sleep", ".15", "click", "1",
          "sleep", ".20", "mousemove", *map(str, PANELS["status"][2]),
          "sleep", ".15", "click", "1", "mousemove", "10", "10"], timeout=8)
    deadline = time.monotonic() + 8
    while time.monotonic() < deadline and process.poll() is None:
        image, pixels = measure()
        if pixels >= 40:
            image.save(output / "live-selection-operands-marker.png")
            return {"marker": expected, "pixels": pixels}
        time.sleep(.045)
    image.save(output / "live-selection-operands-marker-missing.png")
    raise AssertionError(f"Native marker missing: {expected}")


def run(compiler, output):
    results = {}
    for case, negative in (("matching", False), ("changed-expectation", True)):
        root = output / case
        root.mkdir(parents=True, exist_ok=True)
        game = make_case(compiler, root, negative)
        result = play_station(game, root / "trace", game / "project.json", service_check_only=True,
                              service_observer=lambda folder, player: observe(folder, player, FAIL if negative else PASS))
        assert result["service_check_passed"]
        results[case] = result["service_observation"]
    (output / "native-v6-live-selection-operands.json").write_text(json.dumps({
        "passed": True, "checks": CHECKS, "controls": results,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:3]))
