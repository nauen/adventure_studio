"""Observe a changed, valid permutation and native reload from the exact shuffle export."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import ImageChops, ImageGrab

from adventure_studio.scumm_dialogue_probe import _click, _run, close_rgb, run as play_professor
from adventure_studio.scumm_save_load_probe import (
    open_native_global_menu, verify_global_menu_ready, verify_no_original_menu_behind_gmm,
    verify_save_menu_open,
)

PHOTO = (352, 400)  # Existing Office Photo, centered at world (80,108).
HINT = (429, 288, 744, 314)  # Authored (120,54), above Photo/Actor motion.
OFFICE_RGB = (70, 130, 190)


def observe_shuffle(game, output):
    output.mkdir()
    slot = output / "tentacle.s01"
    with (output / "scummvm.log").open("w") as log:
        def start(load=False):
            args = ["scummvm", f"--path={game.resolve()}", f"--savepath={output.resolve()}",
                    f"--config={output.resolve() / 'scummvm.ini'}"]
            return subprocess.Popen([*args, *(["--save-slot=1"] if load else []), "tentacle"],
                                    stdout=log, stderr=subprocess.STDOUT,
                                    env={**os.environ, "SDL_AUDIODRIVER": "dummy"})

        player = start()

        def capture():
            assert player.poll() is None
            return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

        def wait(name, condition, timeout=16):
            deadline = time.monotonic() + timeout
            while time.monotonic() < deadline:
                image = capture()
                if condition(image):
                    image.save(output / f"{name}.png")
                    return image
                time.sleep(.045)
            image.save(output / f"{name}-missing.png")
            raise AssertionError(f"Native Professor probe did not observe {name}")

        def park():
            _run(["xdotool", "mousemove", "10", "10"])

        def look():
            _run(["xdotool", "mousemove", *map(str, PHOTO)])
            time.sleep(.24)
            _run(["xdotool", "click", "3"])
            park()

        def ink(first, second, box=HINT):
            return sum(ImageChops.difference(first.crop(box), second.crop(box))
                       .convert("L").histogram()[20:])

        def office(name):
            wait(name, lambda image: close_rgb(image.getpixel((208, 224)), OFFICE_RGB, 10))
            time.sleep(2)
            park()
            return capture()

        def expect_hint(name, baseline):
            look()
            # All six authored permutations display this common prefix.
            # An out-of-range write or missing/duplicated value cannot match.
            prefix = (HINT[0], HINT[1], HINT[0] + 105, HINT[3])
            shown = wait(name, lambda image: ink(baseline, image, prefix) >= 280)
            wait(name + "-clear", lambda image: ink(baseline, image) < 40)
            return shown

        try:
            baseline = office("before-change")
            before = expect_hint("original-order", baseline)
            for attempt in range(1, 13):
                _click(399, 552)
                time.sleep(.28)
                _click(*PHOTO)
                park()
                time.sleep(1)
                after = expect_hint(f"valid-permutation-{attempt}", capture())
                difference = ink(before, after)
                if difference >= 150:
                    break
            else:
                raise AssertionError("Native shuffle never changed the initial order")

            capture().save(output / "save-ready.png")
            open_native_global_menu()
            time.sleep(2)
            capture().save(output / "save-menu.png")
            verify_global_menu_ready(output / "save-menu.png")
            verify_no_original_menu_behind_gmm(output / "save-menu.png")
            verify_save_menu_open(output / "save-ready.png", output / "save-menu.png")
            _click(512, 367)
            time.sleep(2)
            capture().save(output / "save-picker.png")
            verify_save_menu_open(output / "save-menu.png", output / "save-picker.png")
            _click(298, 285)
            time.sleep(2)
            _run(["xdotool", "type", "--clearmodifiers", "--delay", "60", "Professor gemischter Code"])
            _click(618, 414)
            wait("saved-list", lambda image: slot.is_file() and slot.stat().st_size > 0
                 and close_rgb(image.getpixel((208, 224)), OFFICE_RGB, 10))
            digest = sha256(slot.read_bytes()).hexdigest()
            player.terminate()
            player.wait(timeout=10)
            player = start(load=True)
            loaded = expect_hint("permutation-reloaded", office("loaded-office"))
            loaded_difference = ink(after, loaded)
            assert loaded_difference <= 12, f"Different order after loading: {loaded_difference} pixels"
            assert sha256(slot.read_bytes()).hexdigest() == digest
            return {"attempts": attempt, "changed_caption_pixels": difference,
                    "reloaded_caption_difference": loaded_difference, "native_slot_sha256": digest,
                    "permutation_preserved": True, "outside_slots_preserved": True}
        finally:
            if player.poll() is None:
                player.terminate()
                player.wait(timeout=10)


def run(browser, output):
    report = json.loads((browser / "browser-shuffle.json").read_text())
    saved = browser / "professor-shuffle.studio.json"
    archive = browser / "adventure.zip"
    assert report["passed"] and sha256(saved.read_bytes()).hexdigest() == report["saved_sha256"]
    assert sha256(archive.read_bytes()).hexdigest() == report["archive_sha256"]
    game = output / "game"
    game.mkdir(parents=True)
    with ZipFile(archive) as bundle:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "story.json", "project.json"):
            (game / name).write_bytes(bundle.read(name))
    assert {name: sha256((game / name).read_bytes()).hexdigest()
            for name in ("tentacle.000", "tentacle.001")} == report["linked_sha256"]
    values = observe_shuffle(game, output / "shuffle-save")
    result = play_professor(game, output / "both-endings", professor=True,
                            bound_actor_rgb=(195, 40, 45), bound_actor_region=(192, 184, 832, 472))
    assert result["passed"] and result["uninterrupted_ending_exit_code"] == result["loaded_ending_exit_code"] == 0
    (output / "native-list-shuffle.json").write_text(json.dumps({
        **report, **values, "both_endings_passed": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
