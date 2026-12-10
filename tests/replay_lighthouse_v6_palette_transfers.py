"""Observe live palette copy/swap and Escape before and after the swap."""
import os
import subprocess
import time

from PIL import ImageGrab

from adventure_studio.scumm_dialogue_probe import _click
from adventure_studio.scumm_launch import close_rgb
from lighthouse_palette_transfers_scenario import BASE, LIVE
from replay_lighthouse_room_palette_sets import CONTROL, PROBE

SLOTS = (PROBE, (254, 398), (566, 398))
CHANGED = (LIVE, BASE[1], BASE[2])
COPIED = (LIVE, LIVE, BASE[2])
SWAPPED = (LIVE, BASE[2], LIVE)


def observe_palette_transfers(output, process):
    def frame():
        assert process.poll() is None, "ScummVM stopped"
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    control = frame().getpixel(CONTROL)

    def await_colors(label, expected, timeout=9):
        stop = time.monotonic() + timeout
        while time.monotonic() < stop:
            seen = frame()
            colors = tuple(seen.getpixel(point) for point in SLOTS)
            assert seen.getpixel(CONTROL) == control, "A neighbor changed"
            if all(close_rgb(pixel, target, 8) for pixel, target in zip(colors, expected, strict=True)):
                seen.save(output / (label + ".png"))
                return colors
            time.sleep(.045)
        seen.save(output / (label + "-missing.png"))
        raise AssertionError(f"{label}: observed {colors}, expected {expected}")

    def act(verb_bar):
        _click(*verb_bar)
        time.sleep(.25)
        _click(448, 400)
        subprocess.run(["xdotool", "mousemove", "10", "10"], check=True, timeout=5)

    def escape():
        subprocess.run(["xdotool", "key", "Escape"], check=True, timeout=5)

    def reset():
        act((230, 534))
        await_colors("baseline-restored", BASE)

    await_colors("baseline", BASE)
    act((399, 552))
    await_colors("live-source", CHANGED)
    copied = await_colors("copied-with-source-unchanged", COPIED)
    swapped = await_colors("swapped", SWAPPED)
    time.sleep(3.5)
    reset()

    act((399, 552))
    await_colors("before-copy", CHANGED)
    escape()
    await_colors("escape-before-copy-and-swap", SWAPPED, timeout=1.8)
    reset()

    act((399, 552))
    await_colors("before-escape-swap-already-applied", SWAPPED)
    escape()
    # Do not let an immediate screenshot of a stale frame mask a double swap.
    time.sleep(.55)
    await_colors("escape-does-not-swap-again", SWAPPED, timeout=.9)
    reset()
    return {"copy": copied, "swap": swapped, "escape_before": True, "escape_after": True,
            "neighbor_unchanged": True}


def run(output):
    from hashlib import sha256
    import json
    from zipfile import ZipFile

    from adventure_studio.scumm_dialogue_probe import run as play_lighthouse

    evidence = json.loads((output / "browser-palette-transfers.json").read_text())
    digest = lambda path: sha256(path.read_bytes()).hexdigest()
    archive = output / "adventure.zip"
    assert evidence["passed"] and evidence["reopen_width"] == 430
    assert digest(archive) == digest(output / "desktop.zip") == evidence["archive_sha256"]
    assert digest(output / "palette-transfers.studio.json") == evidence["saved_sha256"]
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as native:
        for name in ("tentacle.000", "tentacle.001", "project.json", "game-goal.json", "story.json"):
            (game / name).write_bytes(native.read(name))
    assert {name: digest(game / name) for name in evidence["linked_sha256"]} == evidence["linked_sha256"]
    played = play_lighthouse(game, output / "gameplay", reward_rgb=(255, 220, 75),
                            bound_actor_rgb=(195, 40, 45), bound_actor_region=(192, 184, 832, 472),
                            workshop_observer=observe_palette_transfers)
    codes = [played.get("uninterrupted_native_ending_exit_code"), played.get("loaded_native_ending_exit_code")]
    assert played["passed"] and codes == [0, 0]
    (output / "native-palette-transfers.json").write_text(json.dumps({
        **evidence, "ending_exit_codes": codes, **played["workshop_action_observation"],
    }, indent=2) + "\n")


if __name__ == "__main__":
    from pathlib import Path
    import sys

    run(Path(sys.argv[1]))
