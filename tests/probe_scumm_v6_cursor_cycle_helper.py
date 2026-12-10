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

from adventure_studio.scumm_verb_presentation import VERB_PRESENTATION_KIND, inject_cursor_action_cycle


COLORS = {"LookAt": (250, 48, 96), "Open": (48, 250, 240), "neutral": (39, 49, 62)}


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
    # Push uses the existing normal verb availability action to disable Open.
    click_at((404, 534))
    click_at(scene)
    disabled = await_color("disable-open", "neutral")
    click_at((337, 534))  # Ensure LookAt is selected before attempting to cycle.
    click_at(scene, 3)  # Open is next in the order but is now disabled.
    click_at(scene)
    skipped = await_color("skips-disabled-open", "LookAt")
    assert initial == still == second == skipped and first != second and disabled != skipped
    return {"strip": initial, "right_only_preserved": still, "cycle_open": first, "cycle_look": second,
            "disabled_marker": disabled, "skips_disabled_open": skipped}


def run(upstream, output):
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    for verb in ("LookAt", "Open"):
        raw = append_sequence_step(raw, "Service", "StatusPanel", verb, "Raumfarbe setzen",
                                   None, None, None, 9, subtitle="#%02x%02x%02x" % COLORS[verb])
    raw = append_sequence_step(raw, "Service", "StatusPanel", "Push", VERB_PRESENTATION_KIND,
                               None, None, "verb:Open", "disabled")
    raw = append_sequence_step(raw, "Service", "StatusPanel", "Push", "Raumfarbe setzen",
                               None, None, None, 9, subtitle="#%02x%02x%02x" % COLORS["neutral"])
    original = scumm_toolchain.inject_classic_verb_availability
    def modified(source, header):
        bootstrap, commands = original(source, header)
        return inject_cursor_action_cycle(bootstrap, ("LookAt", "Open")), commands
    with patch.object(scumm_toolchain, "inject_classic_verb_availability", modified):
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
