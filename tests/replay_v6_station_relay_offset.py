"""Native v6 relay offset from two current game values: negative, zero and positive."""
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

# RelaySignal starts before, at, and after ReactorSignal. As the game runs
# the same ordinary confirmation can tolerate a 3-unit difference.
CHECKS = (
    "abs(ASGameVar_RelaySignal - ASGameVar_ReactorSignal) == 3",
    "abs(ASGameVar_ReactorSignal - ASGameVar_RelaySignal) == 3",
    "abs((ASGameVar_RelaySignal + 3) - ASGameVar_ReactorSignal) == 0",
    "abs((ASGameVar_RelaySignal + 6) - ASGameVar_ReactorSignal) == 3",
    "abs((ASGameVar_RelaySignal + 7) - ASGameVar_ReactorSignal) == 4",
    "abs(ASGameVar_RelaySignal - ASGameVar_ReactorSignal) <= 3",
    "abs((ASGameVar_RelaySignal + 7) - ASGameVar_ReactorSignal) > 3",
)
WORD_EDGE_CHECKS = (
    "abs(-32768) > 32767",
    "abs(-32768) == (ASGameVar_SignedCeil + 1)",
)


def make_case(compiler, output, checks):
    with TemporaryDirectory() as work:
        story, native = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    for name, value in (("ReactorSignal", 48), ("RelaySignal", 45), ("SignedCeil", 32767)):
        native = append_sequence_step(native, ROOM, PANEL, VERB, "Spielvariable setzen",
                                      None, None, f"var:{name}", value)
    native = append_sequence_step(native, ROOM, PANEL, VERB, "Warten", None, None, None, 13)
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
            image.save(output / "relay-offset-marker.png")
            return {"marker": expected, "pixels": pixels}
        time.sleep(.045)
    image.save(output / "relay-offset-marker-missing.png")
    raise AssertionError(f"Native marker missing: {expected}")


def run(compiler, output):
    results = {}
    report = output / "native-v6-station-relay-offset.json"
    changed = (*CHECKS[:4], "abs((ASGameVar_RelaySignal + 7) - ASGameVar_ReactorSignal) == 3", *CHECKS[5:])
    for name, checks, color in (("matching", CHECKS, PASS), ("changed-expectation", changed, FAIL),
                                ("word-edge", WORD_EDGE_CHECKS, PASS)):
        root = output / name
        root.mkdir(parents=True, exist_ok=True)
        game = make_case(compiler, root, checks)
        result = play_station(game, root / "trace", game / "project.json", service_check_only=True,
                              service_observer=lambda folder, player: observe(folder, player, color))
        assert result["service_check_passed"]
        results[name] = result["service_observation"]
        report.write_text(json.dumps({
            "passed": len(results) == 3, "checks": CHECKS, "word_edge_checks": WORD_EDGE_CHECKS,
            "controls": results,
        }, indent=2) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:3]))
