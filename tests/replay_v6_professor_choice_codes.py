"""Diagnostic-only ScummC v6 selection/membership against a visible native oracle."""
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
from adventure_studio.studio_sequences import append_sequence_step
from examples.build_station import EXAMPLE, author_project


ROOM, PANEL, VERB = "Service", "StatusPanel", "Pull"
INSERT = "delaySeconds(13);"
PASS, FAIL = (48, 250, 240), (250, 48, 96)
MARK_AREA = (470, 244, 566, 298)

# Full author scenario is in Professor. Here only the three shared VM operations
# are exercised with an established native pixel oracle, without adding UI.
VALUES_100 = ",".join(map(str, range(1, 101)))
CHECKS = (
    "pickOneOf(0, [41,7,83]) == 41",
    "pickOneOf(1, [41,7,83]) == 7",
    "pickOneOf(2, [41,7,83]) == 83",
    "(pickOneOfDefault(2, [41,7,83], -9) == 83)",
    "(pickOneOfDefault(-1, [41,7,83], -9) == -9)",
    "(pickOneOfDefault(3, [41,7,83], -9) == -9)",
    "isAnyOf(7, [41,7,83])",
    "!isAnyOf(12, [41,7,83])",
    f"pickOneOf(99, [{VALUES_100}]) == 100",
    "isAnyOf(-9, [41,-9,7,-9,83])",
    "isAnyOf(0, [0])",
    f"isAnyOf(1, [{VALUES_100}])",
    f"isAnyOf(100, [{VALUES_100}])",
    f"!isAnyOf(101, [{VALUES_100}])",
    "(pickOneOfDefault(0, [], -9) == -9)",
    "!isAnyOf(7, [])",
)


def make_case(compiler, output, negative):
    with TemporaryDirectory() as work:
        story, native = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    native = append_sequence_step(native, ROOM, PANEL, VERB, "Warten", None, None, None, 13)
    checks = list(CHECKS)
    if negative:
        checks[-1] = "isAnyOf(7, [])"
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
            image.save(output / "choice-opcodes-marker.png")
            return {"marker": expected, "pixels": pixels}
        time.sleep(.045)
    image.save(output / "choice-opcodes-marker-missing.png")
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
    (output / "native-v6-choice-codes.json").write_text(json.dumps({
        "passed": True, "checks": CHECKS, "controls": results,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:3]))
