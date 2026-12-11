"""Isolated native feasibility witness; not a Studio authoring acceptance."""
from dataclasses import replace
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import ImageGrab

from adventure_studio.scumm_assets import RoomHotspot
from adventure_studio.scumm_dialogue_probe import _walk_click, color_mask
from adventure_studio.scumm_launch import close_rgb
from adventure_studio.scumm_project import canonical_json, export_document, parse_document
from adventure_studio.scumm_station_probe import run as station
from adventure_studio.scumm_toolchain import compile_story_game

MARKER = "ExitProbeMarker"
ROOM = "Service"
X, Y, W, H = 224, 64, 16, 16
BEFORE, AFTER = 6, 4
REGION = (192 + 2*X, 184 + 2*Y, 192 + 2*(X+W), 184 + 2*(Y+H))


def with_marker(raw):
    d = parse_document(raw)
    room = next(r for r in d.rooms if r.name == ROOM)
    asset = RoomHotspot(MARKER, "Pruefanzeige", "Departing room test", X, Y, W, H,
                        sprite_pixels=bytes([BEFORE]) * (W*H),
                        open_sprite_pixels=bytes([AFTER]) * (W*H),
                        authored_sprite=True, indexed_sprite_states=(1, 2))
    assert MARKER not in {h.id for h in room.hotspots}
    assert not any(X < h.x+h.width and X+W > h.x and Y < h.y+h.height and Y+H > h.y
                   for h in room.hotspots)
    return replace(d, rooms=tuple(replace(r, hotspots=(*r.hotspots, asset)) if r == room else r
                                  for r in d.rooms))


def compile_exit_marker(compiler_arguments, **options):
    source = Path(compiler_arguments[-1])
    if source.name in ("Service.scc", "Service.compiler.scc") and Path(compiler_arguments[0]).name == "scc":
        original = source.read_text()
        action = f"        setObjectState({MARKER},2);\n"
        marker = "    local script exit() {\n"
        if marker not in original:
            mark2 = "    local script entry() {\n"
            assert original.count(mark2) == 1
            adjusted = original.replace(mark2, marker + action + "    }\n" + mark2, 1)
        else:
            assert original.count(marker) == 1
            adjusted = original.replace(marker, marker + action, 1)
        assert action not in original
        # The only experimental code is the ordinary call in the real EXCD.
        # Save original and changed text for the inspection artifact.
        source.with_name("Service.exit-control.before.scc").write_text(original)
        source.with_name("Service.exit-control.probe.scc").write_text(adjusted)
        try:
            source.write_text(adjusted)
            return subprocess.run(compiler_arguments, **options)
        finally:
            source.write_text(original)
    return subprocess.run(compiler_arguments, **options)


def test_native(game, target, document, *, full=False):
    service = next(r for r in document.rooms if r.name == ROOM)
    before, after = service.palette[BEFORE], service.palette[AFTER]

    def observe(output, process):
        def wait(label, condition):
            deadline = time.monotonic() + 26
            while process.poll() is None and time.monotonic() < deadline:
                image = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
                image.save(output / f"{label}.png")
                indices = tuple(color_mask(image, REGION, c, 8).histogram()[255] for c in (before, after))
                if condition(image.getpixel((208, 224)), indices):
                    return indices
                time.sleep(.25)
            raise AssertionError(f"Native room state not observed: {label}")

        before_result = wait("exit-marker-original", lambda room, counts:
                             close_rgb(room, (80, 105, 125), 8) and counts[0] >= 800 and counts[1] < 15)
        _walk_click(240, 400)
        wait("exit-marker-back-in-control", lambda room, counts: close_rgb(room, (65, 88, 120), 8))
        _walk_click(768, 400)
        after_result = wait("exit-marker-on-return", lambda room, counts:
                            close_rgb(room, (80, 105, 125), 8) and counts[1] >= 800 and counts[0] < 15)
        return {"first": before_result, "returned": after_result}

    result = station(game, target, game / "project.json", service_observer=observe, service_check_only=not full)
    if full:
        assert result["passed"] and result["native_both_endings_same_visible_consequence"]
        assert result["native_checkpoint_unchanged"]
    else:
        assert result["service_check_passed"]
    return result["service_observation"]


def run(browser, upstream, output):
    output.mkdir(parents=True, exist_ok=True)
    with ZipFile(browser) as ar:
        raw = ar.read("project.json").decode()
        story = ar.read("story.json")
    doc = with_marker(raw)
    generated = output / "compiled"
    generated.mkdir(exist_ok=True)
    (generated / "project.json").write_text(canonical_json(doc))
    (generated / "story.json").write_bytes(story)
    export_document(doc, generated / "resources")
    game = compile_story_game(generated, upstream, output / "game", runner=compile_exit_marker)
    (game / "project.json").write_bytes((generated / "project.json").read_bytes())
    source = (generated / "resources/Service.exit-control.probe.scc").read_text()
    assert f"setObjectState({MARKER},2);" in source.split("local script exit()", 1)[1]
    result = test_native(game, output / "native", doc)
    (output / "local-exit-proof.json").write_text(json.dumps({
        "passed": True, "source_probe_only": True, "room": ROOM, "state_pixels": result,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]))
