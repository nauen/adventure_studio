"""Measure the continuous native blend and its Escape endpoint."""
import os
import subprocess
import time

from PIL import ImageGrab

from adventure_studio.scumm_dialogue_probe import _click
from adventure_studio.scumm_launch import close_rgb
from lighthouse_palette_transition_scenario import TARGET
from replay_lighthouse_room_palette_sets import CONTROL, PROBE

BASE = (120, 70, 180)


def observe_palette_transition(output, process):
    def frame():
        assert process.poll() is None, "ScummVM stopped"
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    original = frame()
    control = original.getpixel(CONTROL)
    assert close_rgb(original.getpixel(PROBE), BASE, 8)
    original.save(output / "palette-before.png")

    def press():
        _click(399, 552)
        time.sleep(.25)
        _click(448, 400)
        subprocess.run(["xdotool", "mousemove", "10", "10"], check=True, timeout=5)

    def await_color(label, rule, timeout=13):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            view = frame()
            assert view.getpixel(CONTROL) == control, "Neighboring palette slot changed"
            rgb = view.getpixel(PROBE)
            if rule(rgb):
                view.save(output / (label + ".png"))
                return time.monotonic(), rgb
            time.sleep(.05)
        view.save(output / (label + "-missing.png"))
        raise AssertionError(f"Native palette stage not observed: {label}")

    def intermediate(rgb):
        return 40 <= rgb[0] <= 90 and 85 <= rgb[2] <= 145

    press()
    mid_time, midpoint = await_color("palette-midpoint", intermediate)
    end_time, target = await_color("palette-target", lambda rgb: close_rgb(rgb, TARGET, 7))
    assert end_time - mid_time >= .35, "The transition did not expose a distinct intermediate state"
    await_color("palette-restored", lambda rgb: close_rgb(rgb, BASE, 7))
    time.sleep(1.3)
    press()
    await_color("palette-escape-midpoint", intermediate)
    now = time.monotonic()
    subprocess.run(["xdotool", "key", "Escape"], check=True, timeout=5)
    done, _ = await_color("palette-escape-restored", lambda rgb: close_rgb(rgb, BASE, 7), timeout=1.5)
    return {"midpoint": midpoint, "target": target, "escape_restored_seconds": done - now, "neighbor_preserved": True}


def run(output):
    from hashlib import sha256
    import json
    from zipfile import ZipFile

    from adventure_studio.scumm_dialogue_probe import run as play_lighthouse

    evidence = json.loads((output / "browser-palette-transition.json").read_text())
    digest = lambda path: sha256(path.read_bytes()).hexdigest()
    archive = output / "adventure.zip"
    assert evidence["passed"] and evidence["reopen_width"] == 430
    assert digest(archive) == digest(output / "desktop.zip") == evidence["archive_sha256"]
    assert digest(output / "palette-transition.studio.json") == evidence["saved_sha256"]
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as native:
        for name in ("tentacle.000", "tentacle.001", "project.json", "game-goal.json", "story.json"):
            (game / name).write_bytes(native.read(name))
    assert {name: digest(game / name) for name in evidence["linked_sha256"]} == evidence["linked_sha256"]
    played = play_lighthouse(game, output / "gameplay", reward_rgb=(255, 220, 75),
                            bound_actor_rgb=(195, 40, 45), bound_actor_region=(192, 184, 832, 472),
                            workshop_observer=observe_palette_transition)
    codes = [played.get("uninterrupted_native_ending_exit_code"), played.get("loaded_native_ending_exit_code")]
    assert played["passed"] and codes == [0, 0]
    (output / "native-palette-transition.json").write_text(json.dumps({
        **evidence, "ending_exit_codes": codes, **played["workshop_action_observation"],
    }, indent=2) + "\n")


if __name__ == "__main__":
    from pathlib import Path
    import sys

    run(Path(sys.argv[1]))
