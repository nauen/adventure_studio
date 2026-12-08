"""Native-only research: an extra visible verb has its own object entry."""
from hashlib import sha256
import json
import os
from pathlib import Path
from subprocess import run
import sys
import time
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile

from PIL import ImageGrab

from adventure_studio import scumm_toolchain
from adventure_studio.scumm_dialogue_probe import _click
from adventure_studio.scumm_station_probe import PANELS, close_rgb, run as play_station
from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step
from examples.build_station import EXAMPLE, author_project


VERB = "ASResearchScan"
ROOF = (400, 192)
SCAN_BUTTON = (700, 218)
LEGACY_CLOSE = (232, 565)
KEY = "z"
COLORS = ((138, 178, 67), (190, 132, 59), (48, 250, 240))


def one(source, before, after):
    if source.count(before) != 1:
        raise AssertionError(f"Unexpected source around {before!r}: {source.count(before)}")
    return source.replace(before, after, 1)


def bootstrap(source):
    text = (
        f"        setCurrentVerb({VERB});\n"
        "        initVerb();\n"
        '        setVerbName("SCAN");\n'
        "        setVerbXY(245,14);\n"
        "        setVerbColor(color);\n"
        "        setVerbHiColor(hiColor);\n"
        "        setVerbDimColor(dimColor);\n"
        f"        setVerbKey('{KEY}');\n\n"
    )
    marker = "        setCurrentVerb(invUp);\n"
    source = one(source, marker, text + marker)
    source = one(source, "Pull, SntcLine, invUp, invDown ];",
                 f"Pull, SntcLine, invUp, invDown, {VERB} ];")
    source = one(source, "for(i = 0 ; i < 12 ; i++) {", "for(i = 0 ; i < 13 ; i++) {")
    return one(source, "Close, TalkTo, Pull ])) {", f"Close, TalkTo, Pull, {VERB} ])) {{")


def service_source(source):
    prefix, mid, suffix = source.partition("    object StatusPanel {\n")
    assert mid and "        case Close:\n" in suffix
    anchor = "        case Close:\n"
    witness = (
        f"        case {VERB}:\n"
        "            if (!ASResearchScans) {\n"
        "                ASResearchScans = 1;\n"
        "                setRoomColor(138,178,67,9);\n"
        "            } else {\n"
        "                setRoomColor(190,132,59,9);\n"
        "            }\n"
        "            return;\n"
    )
    return prefix + mid + suffix.replace(anchor, witness + anchor, 1)


def witness(output, process):
    def take():
        assert process.poll() is None, "ScummVM stopped"
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def test(name, expected):
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            image = take()
            rgb = image.getpixel(ROOF)
            if close_rgb(rgb, expected, 10):
                image.save(output / f"{name}.png")
                return list(rgb)
            time.sleep(.045)
        image = take()
        image.save(output / f"{name}-missing.png")
        raise AssertionError(f"{name}: roof remained {image.getpixel(ROOF)}, expected {expected}")

    def target():
        _click(*PANELS["status"][2])
        run(["xdotool", "mousemove", "10", "10"], check=True, timeout=5)

    before = take()
    assert close_rgb(before.getpixel(ROOF), (39, 49, 62), 10), before.getpixel(ROOF)
    before.save(output / "visible-scan-and-classic-verbs.png")
    _click(*SCAN_BUTTON)
    time.sleep(.15)
    target()
    click = test("added-verb-click-first", COLORS[0])
    run(["xdotool", "key", KEY], check=True, timeout=5)
    time.sleep(.15)
    target()
    shortcut = test("added-verb-key-next", COLORS[1])
    _click(*LEGACY_CLOSE)
    time.sleep(.15)
    target()
    close = test("existing-close-remains-distinct", COLORS[2])
    return {"custom_click_color": click, "custom_key_color": shortcut, "existing_close_color": close}


def probe(compiler, output):
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    raw = append_sequence_step(raw, "Service", "StatusPanel", "Close", "Raumfarbe setzen",
                               None, None, None, 9, subtitle="#30faf0")

    raw_boot = scumm_toolchain.inject_inventory_objects
    raw_header = scumm_toolchain.inject_inventory_declarations
    raw_rooms = scumm_toolchain.inject_interaction_sequences

    def boot(*args, **kwargs):
        original = raw_boot(*args, **kwargs)
        (output / "normal-bootstrap.scc").write_text(original)
        added = bootstrap(original)
        (output / "research-bootstrap.scc").write_text(added)
        return added

    def header(*args, **kwargs):
        original = raw_header(*args, **kwargs)
        (output / "normal-common.sch").write_text(original)
        added = original + f"\nverb {VERB} @ 118;\nint ASResearchScans;\n"
        (output / "research-common.sch").write_text(added)
        return added

    def rooms(source, name, *args, **kwargs):
        original = raw_rooms(source, name, *args, **kwargs)
        if name != "Service":
            return original
        (output / "normal-Service.scc").write_text(original)
        added = service_source(original)
        (output / "research-Service.scc").write_text(added)
        return added

    with (patch.object(scumm_toolchain, "inject_inventory_objects", boot),
          patch.object(scumm_toolchain, "inject_inventory_declarations", header),
          patch.object(scumm_toolchain, "inject_interaction_sequences", rooms)):
        archive = export_native_project(raw, compiler, output / "research.zip", story_raw=story)
    (output / "initial.studio.json").write_text(canonical_studio_project(story, raw))
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    report = play_station(game, output / "witness", game / "project.json",
                          service_check_only=True, service_observer=witness)
    assert report["service_check_passed"]
    (output / "report.json").write_text(json.dumps({
        "scope": "native source experiment; no Studio authoring claim",
        "compiled_payload": {name: sha256((game / name).read_bytes()).hexdigest()
                             for name in ("tentacle.000", "tentacle.001")},
        "observed": report["service_observation"],
    }, indent=2) + "\n")


if __name__ == "__main__":
    probe(*map(Path, sys.argv[1:]))
