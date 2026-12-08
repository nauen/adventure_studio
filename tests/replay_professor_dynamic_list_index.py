"""Replay changes to two runtime-selected list slots and a no-op slot zero."""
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
NOTEBOOK = (432, 400)  # Existing world center (120,108).
WITNESS = (429, 342, 760, 371)  # Authored (120,81), below the photo hint.
PUSH, OPEN, CLOSE, PULL = (399, 524), (230, 524), (230, 552), (399, 552)


def observe_dynamic_list(game, output, mode=None):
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

        def look(point=PHOTO):
            _run(["xdotool", "mousemove", *map(str, point)])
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

        def expect_hint(name, *, point=PHOTO, box=HINT):
            baseline = capture()
            look(point)
            shown = wait(name, lambda image: ink(baseline, image, box) >= 200)
            wait(name + "-clear", lambda image: ink(baseline, image, box) < 40)
            return ink(baseline, shown, box)

        def expect_absent(name, *, point=PHOTO, box=HINT):
            baseline = capture()
            look(point)
            deadline = time.monotonic() + 3.2
            largest = None
            maximum = -1
            while time.monotonic() < deadline:
                image = capture()
                changed = ink(baseline, image, box)
                if changed > maximum:
                    largest, maximum = image, changed
                time.sleep(.045)
            largest.save(output / f"{name}.png")
            assert maximum < 70, f"Unexpected hint for {name}: {maximum}"
            return maximum

        def act(verb, point=PHOTO):
            _click(*verb)
            time.sleep(.28)
            _click(*point)
            park()
            time.sleep(.75)

        try:
            office("before-change")
            if mode == "choice":
                # These are the five distinct authored text positions, not popup
                # text from the room menus or a value inferred from the export.
                def choice_hint(code, label):
                    # Keep every box wholly within the room. The stock
                    # command line below it also draws "Look at Notizbuch".
                    positions = {41: 20, 7: 37, 83: 54, -9: 71, 12: 88}
                    y = 184 + 2 * positions[code]
                    return expect_hint(label, point=NOTEBOOK, box=(548, y - 8, 820, y + 24))

                act(PUSH)  # Sets the current value to 12 and selected position to 1.
                act(CLOSE)
                act(PULL)
                above = choice_hint(12, "position-four-preserves-value")
                act(CLOSE, NOTEBOOK)
                act(PULL)
                below = choice_hint(12, "position-zero-preserves-value")
                act(PUSH)
                act(PULL)
                first = choice_hint(41, "selected-code-41")
                act(OPEN)
                act(PULL)
                second = choice_hint(7, "selected-code-7")
                act(OPEN, NOTEBOOK)
                act(PULL, NOTEBOOK)
                third = choice_hint(83, "selected-code-83")
                act(CLOSE, NOTEBOOK)
                act(PULL, NOTEBOOK)
                fallback_below = choice_hint(-9, "position-zero-uses-fallback")
                act(OPEN, NOTEBOOK)
                act(PULL, NOTEBOOK)
                choice_hint(83, "valid-selection-replaces-fallback")
                act(CLOSE)
                act(PULL, NOTEBOOK)
                fallback_above = choice_hint(-9, "position-four-uses-fallback")
            elif mode == "compare":
                invalid_before = expect_absent("invalid-at-start", box=(HINT[0], HINT[1], WITNESS[2], WITNESS[3]))
                act(PUSH)  # Compare 11 to the live code in slot 2: 11.
                first_match = expect_hint("code-11-matches")
                act(OPEN)  # The entry remains 11; slot 4 contains code 23.
                mismatch = expect_hint("entry-11-does-not-match-code-23", box=WITNESS)
                act(PULL)  # Enter 23, now matching the current code.
                second_match = expect_hint("code-23-matches")
                act(CLOSE)
                invalid_after = expect_absent("invalid-after-matching-code", box=(HINT[0], HINT[1], WITNESS[2], WITNESS[3]))
                act(OPEN)  # Save a valid active code and entry.
            elif mode == "copy":
                act(PULL)
                invalid_before = expect_absent("invalid-at-start")
                act(PUSH)
                act(PULL)
                second = expect_hint("remembered-slot-two")
                act(OPEN)
                sticky = expect_hint("selection-alone-keeps-remembered-two")
                act(PULL)
                gone = expect_absent("remembered-two-replaced")
                fourth = expect_hint("remembered-slot-four", point=NOTEBOOK, box=WITNESS)
                act(CLOSE)
                act(PULL)
                unchanged = expect_hint("invalid-keeps-remembered-four", point=NOTEBOOK, box=WITNESS)
            else:
                act(PULL)  # The zero-initialized selector is not a valid native slot.
                invalid_before = expect_absent("invalid-at-start")
                act(PUSH)  # Select slot 2 through the existing verb UI.
                empty_second = expect_absent("second-slot-initially-empty")
                act(PULL)
                second = expect_hint("second-slot-changed")
                act(OPEN)  # Select slot 4; slot 2 being nonzero must not match.
                empty_fourth = expect_absent("fourth-slot-initially-empty")
                act(PULL)
                fourth = expect_hint("fourth-slot-changed")
                before = expect_hint("both-slots-and-unchanged-neighbours", point=NOTEBOOK, box=WITNESS)
                act(CLOSE)
                act(PULL)
                invalid_after = expect_absent("invalid-after-valid-writes")
                unchanged = expect_hint("invalid-write-keeps-both-slots", point=NOTEBOOK, box=WITNESS)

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
            _run(["xdotool", "type", "--clearmodifiers", "--delay", "60", "Professor Archivfaecher"])
            _click(618, 414)
            wait("saved-list", lambda image: slot.is_file() and slot.stat().st_size > 0
                 and close_rgb(image.getpixel((208, 224)), OFFICE_RGB, 10))
            digest = sha256(slot.read_bytes()).hexdigest()
            player.terminate()
            player.wait(timeout=10)
            player = start(load=True)
            office("loaded-office")
            if mode == "choice":
                restored = choice_hint(-9, "fallback-restored-after-load")
                assert sha256(slot.read_bytes()).hexdigest() == digest
                return {"position_pixels": [first, second, third], "unchanged_pixels": [below, above],
                        "fallback_pixels": [fallback_below, fallback_above, restored], "native_slot_sha256": digest}
            if mode == "compare":
                loaded = expect_hint("code-23-matches-after-load")
                assert sha256(slot.read_bytes()).hexdigest() == digest
                return {"match_pixels": [first_match, second_match, loaded], "mismatch_pixels": mismatch,
                        "invalid_pixels": [invalid_before, invalid_after], "native_slot_sha256": digest}
            if mode == "copy":
                loaded = expect_hint("remembered-four-loaded", point=NOTEBOOK, box=WITNESS)
                assert sha256(slot.read_bytes()).hexdigest() == digest
                return {"invalid_initial_pixels": invalid_before, "replaced_hint_pixels": gone,
                        "slot_two_pixels": [second, sticky], "slot_four_pixels": [fourth, unchanged, loaded],
                        "native_slot_sha256": digest}
            invalid_loaded = expect_absent("invalid-selector-loaded")
            loaded = expect_hint("both-slots-loaded", point=NOTEBOOK, box=WITNESS)
            act(PUSH)
            second_loaded = expect_hint("second-slot-loaded")
            act(OPEN)
            fourth_loaded = expect_hint("fourth-slot-loaded")
            assert sha256(slot.read_bytes()).hexdigest() == digest
            return {"slot_zero_pixels": [invalid_before, invalid_after, invalid_loaded],
                    "before_write_pixels": [empty_second, empty_fourth],
                    "valid_slot_pixels": {"2": [second, second_loaded], "4": [fourth, fourth_loaded]},
                    "whole_list_witness_pixels": [before, unchanged, loaded],
                    "native_slot_sha256": digest}
        finally:
            if player.poll() is None:
                player.terminate()
                player.wait(timeout=10)


def run(browser, output):
    report = json.loads((browser / "browser-dynamic-list.json").read_text())
    saved = browser / "professor-dynamic.studio.json"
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
    values = observe_dynamic_list(game, output / "dynamic-save", report.get("mode"))
    result = play_professor(game, output / "both-endings", professor=True,
                            bound_actor_rgb=(195, 40, 45), bound_actor_region=(192, 184, 832, 472))
    assert result["passed"] and result["uninterrupted_ending_exit_code"] == result["loaded_ending_exit_code"] == 0
    (output / "native-dynamic-list.json").write_text(json.dumps({
        **report, **values, "both_endings_passed": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
