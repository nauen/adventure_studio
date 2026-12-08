"""Diagnostic-only native cursor image/anchor/transparency probe for Station 7."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import ImageChops, ImageGrab

from adventure_studio.scumm_assets import _indexed_bmp
from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_station_probe import PANELS, _measure, run as play_station
from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step
from examples.build_station import EXAMPLE, author_project
from replay_station_authored_animation_marker import click


PROBES = (
    ("Pull", (399, 552), (2, 2, 0)),
    ("Close", (232, 565), (9, 5, 0)),
    ("Open", (230, 534), (9, 5, 1)),
)
POINT = (250, 232)
AREA = (218, 198, 288, 268)
WITNESS_AREA = (470, 244, 566, 298)
COLORS = dict(zip((x[0] for x in PROBES), ("#30faf0", "#fab822", "#66f459")))


def instrument(s, needle, replacement):
    if s.count(needle) != 1:
        raise AssertionError(f"Native cursor witness expected one {needle!r}")
    return s.replace(needle, replacement, 1)


def fixture(compiler, output):
    root = output / "fixture"
    root.mkdir()
    story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), root))
    for verb, _, _ in PROBES:
        raw = append_sequence_step(raw, "Service", "StatusPanel", verb, "Testmarke protokollieren",
                                   None, None, None, None, subtitle=f"CURSOR {verb}")
        raw = append_sequence_step(raw, "Service", "StatusPanel", verb, "Raumfarbe setzen",
                                   None, None, None, 12, subtitle=COLORS[verb])
    service = next(room for room in parse_document(raw).rooms if room.name == "Service")
    pixels = bytes(11 if 2 <= x < 6 and 2 <= y < 9 else 4 if 9 <= x < 14 and 9 <= y < 14 else 31
                   for y in range(16) for x in range(16))
    bmp = _indexed_bmp(16, 16, pixels, service.palette)
    (output / "cursor.bmp").write_bytes(bmp)

    def compiler_witness(cmd, **kwargs):
        scc = Path(cmd[-1])
        if scc.name in ("Service.scc", "Service.compiler.scc"):
            text = scc.read_text()
            for verb, _, args in PROBES:
                needle = f'dbgPrint("CURSOR {verb}");'
                call = f"ResRoom::asTestCursor({', '.join(map(str, args))});"
                text = instrument(text, needle, call + " " + needle)
            scc.write_text(text)
            (output / "fixture-Service.scc").write_text(text)
            header = scc.parent / "common.sch"
            header.write_text(instrument(header.read_text(), "    script showCursor();",
                             "    script showCursor();\n    script asTestCursor(int x, int y, int hideAccent);"))
        elif scc.name == "bootstrap.scc":
            text = scc.read_text()
            hook = """    script asTestCursor(int x, int y, int hideAccent) {
        unless(cursorLoaded) {
            cursorLoaded = 1;
            loadFlObject(cursor,ResRoom);
        }
        setCursorImage(cursor,ResRoom);
        setCursorHotspot(x,y);
        setCursorTransparency(31);
        if(hideAccent) setCursorTransparency(4);
    }

"""
            scc.write_text(instrument(text, "    script showCursor() {", hook + "    script showCursor() {"))
            (output / "fixture-bootstrap.scc").write_text(scc.read_text())
            (Path(cmd[cmd.index("-R") + 1]) / "cursor.bmp").write_bytes(bmp)
        return subprocess.run(cmd, **kwargs)

    archive = output / "trial.zip"
    export_native_project(raw, compiler, archive, runner=compiler_witness, story_raw=story)
    game = output / "game"
    game.mkdir()
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json"):
            (game / name).write_bytes(linked.read(name))
    return game


def observe(output, process):
    def frame(x, y):
        assert process.poll() is None
        subprocess.run(["xdotool", "mousemove", str(x), str(y)], check=True, timeout=5)
        time.sleep(.16)
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def get(label):
        a, b = frame(*POINT), frame(680, 225)
        diff = ImageChops.difference(a.crop(AREA), b.crop(AREA))
        a.save(output / f"{label}-near.png")
        b.save(output / f"{label}-far.png")
        bbox = diff.getbbox()
        assert bbox is not None, f"{label}: no cursor near physical pointer"
        return {"bbox": bbox, "pixels": sum(p != (0, 0, 0) for p in diff.getdata())}

    found = {"default": get("default")}
    for label, verb, _ in PROBES:
        click(verb)
        click(PANELS["status"][2])
        deadline = time.monotonic() + 8
        rgb = tuple(bytes.fromhex(COLORS[label][1:]))
        detected = 0
        while time.monotonic() < deadline and detected < 100:
            assert process.poll() is None
            image = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
            detected = _measure(image, WITNESS_AREA, rgb)[0]
            time.sleep(.08)
        assert detected >= 100, f"{label}: no real verb click"
        found[label] = get(label)

    a, b, c = (found[k] for k in ("Pull", "Close", "Open"))
    assert a != found["default"], "The supplied indexed picture did not replace the default"
    assert tuple(y - x for x, y in zip(a["bbox"], b["bbox"])) == (-14, -6, -14, -6), found
    assert a["pixels"] == b["pixels"], found
    assert 0 < c["pixels"] < b["pixels"] and c["bbox"][:2] == b["bbox"][:2], found
    return found


def run(compiler, output):
    output.mkdir()
    game = fixture(compiler, output)
    report = play_station(game, output / "trace", game / "project.json",
                          service_check_only=True, service_observer=observe)
    assert report["service_check_passed"]
    (output / "native-cursor-appearance.json").write_text(json.dumps({
        "trial_sha256": sha256((output / "trial.zip").read_bytes()).hexdigest(),
        "cursor": report["service_observation"],
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:3]))
