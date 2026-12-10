"""Research only: show two ordinary verbs through the existing v6 input script."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
from unittest.mock import patch
from zipfile import ZipFile

from PIL import ImageGrab

from adventure_studio import scumm_toolchain
from adventure_studio.scumm_station_probe import PANELS, close_rgb, run as play_station
from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step
from examples.build_station import EXAMPLE, author_project

COLORS = {"LookAt": (250, 48, 96), "Open": (48, 250, 240)}
MARKER = "        // A verb was clicked\n"


def install(source):
    state = "int* invObj;\n"
    assert source.count(MARKER) == source.count(state) == 1
    source = source.replace(state, state + "int ASCursorActiveVerb;\n", 1)
    return source.replace(MARKER,
        "        if (area == 1 && (cmd == Open || cmd == LookAt)) ASCursorActiveVerb = cmd;\n"
        "        if (area == 2 && btn == 2) {\n"
        "            ASCursorActiveVerb = ASCursorActiveVerb == Open ? LookAt : Open;\n"
        "            resetSntc(ASCursorActiveVerb);\n"
        "            mouseWatch();\n"
        "            return;\n"
        "        }\n\n" + MARKER, 1)


def observe(output, process):
    def click_at(point, button=1):
        assert process.poll() is None
        subprocess.run(["xdotool", "mousemove", *map(str, point)], check=True, timeout=5)
        time.sleep(.15)
        subprocess.run(["xdotool", "click", str(button)], check=True, timeout=5)
        time.sleep(.12)

    def await_color(key, selected):
        deadline = time.monotonic() + 8
        point = (400, 192)
        while time.monotonic() < deadline:
            seen = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
            actual = seen.getpixel(point)
            if close_rgb(actual, COLORS[selected], 12):
                seen.save(output / (key + ".png"))
                return actual
            time.sleep(.05)
        raise AssertionError(f"Expected {selected} for {key}, saw pixel {actual}")

    scene = PANELS["status"][2]
    click_at((337, 534))  # Existing action strip chooses Look at.
    click_at(scene)
    initial = await_color("toolbar-look", "LookAt")
    click_at(scene, 3)
    still = await_color("right-does-not-execute", "LookAt")
    click_at(scene)
    first = await_color("right-then-left-opens", "Open")
    click_at(scene, 3)
    click_at(scene)
    second = await_color("next-cycle-looks", "LookAt")
    assert initial == still == second and first != second
    return {"strip": initial, "right_only_preserved": still, "cycle_open": first, "cycle_look": second}


def run(upstream, output):
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    for verb, rgb in COLORS.items():
        raw = append_sequence_step(raw, "Service", "StatusPanel", verb, "Raumfarbe setzen",
                                   None, None, None, 9, subtitle="#%02x%02x%02x" % rgb)
    original = scumm_toolchain.retarget_upstream_bootstrap
    def modified(*args, **kwargs):
        return install(original(*args, **kwargs))
    with patch.object(scumm_toolchain, "retarget_upstream_bootstrap", modified):
        zip_path = export_native_project(raw, upstream, output / "cursor-probe.zip", story_raw=story)
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(zip_path) as bundle:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(bundle.read(name))
    result = play_station(game, output / "stock", game / "project.json",
                          service_check_only=True, service_observer=observe, engine_debug=True)
    assert result["service_check_passed"]
    (output / "native-cursor-cycle.json").write_text(json.dumps({
        "linked_fixture_sha256": sha256(zip_path.read_bytes()).hexdigest(),
        "native_input_script_only": True, "author_ui_exists": False,
        "observed": result["service_observation"],
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
