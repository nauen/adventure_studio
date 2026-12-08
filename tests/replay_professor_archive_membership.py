"""Use the exact Chrome export to test Professor conditions in stock ScummVM."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import ImageGrab

from adventure_studio.scumm_dialogue_probe import _click, _run, close_rgb, run as play_professor
from replay_professor_dynamic_list_index import CLOSE, NOTEBOOK, OFFICE_RGB, OPEN, PHOTO, PULL, PUSH


def observe(game, output):
    output.mkdir()
    with (output / "scummvm.log").open("w") as log:
        player = subprocess.Popen(
            ["scummvm", f"--path={game.resolve()}", f"--savepath={output.resolve()}",
             f"--config={output.resolve() / 'scummvm.ini'}", "tentacle"],
            stdout=log, stderr=subprocess.STDOUT, env={**os.environ, "SDL_AUDIODRIVER": "dummy"},
        )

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

        def act(verb, point=PHOTO):
            _click(*verb)
            time.sleep(.28)
            _click(*point)
            park()
            time.sleep(.75)

        def look(name, point, required, absent=(), *, original_text=False):
            baseline = capture()
            _run(["xdotool", "mousemove", *map(str, point)])
            time.sleep(.24)
            _run(["xdotool", "click", "3"])
            park()
            rows = set(absent)
            if required is not None:
                rows.add(required)

            def ink(image, row, rgb=(98, 72, 49)):
                y = 184 + 2 * row
                box = (548, y - 8, 820, y + 24)
                # Professor's authored screen notices are brown. Its regular
                # notebook description is pink and crosses the second row.
                # Count new pixels of the appropriate ink, not all changes.
                return sum(current == rgb and before != rgb
                           for before, current in zip(baseline.crop(box).getdata(),
                                                      image.crop(box).getdata()))

            if required is not None:
                shown = wait(name, lambda image: ink(image, required) >= 200)
                peaks = {row: ink(shown, row) for row in rows}
                wait(name + "-clear", lambda image: ink(image, required) < 40)
            else:
                deadline = time.monotonic() + 3.2
                peaks = {row: 0 for row in rows}
                default_peak = 0
                while time.monotonic() < deadline:
                    shown = capture()
                    for row in rows:
                        peaks[row] = max(peaks[row], ink(shown, row))
                    if original_text and (pink := ink(shown, 37, (230, 80, 180))) > default_peak:
                        default_peak = pink
                        shown.save(output / f"{name}-ordinary-notebook.png")
                    time.sleep(.045)
                shown.save(output / f"{name}.png")
                if original_text:
                    assert default_peak >= 200, "The original notebook response must still be visible"
                    peaks["ordinary-notebook"] = default_peak
            assert all(peaks[row] < 70 for row in absent), (name, peaks)
            return peaks

        try:
            wait("office", lambda image: close_rgb(image.getpixel((208, 224)), OFFICE_RGB, 10))
            time.sleep(2)
            park()
            proof = {}
            for verb, code in ((OPEN, 41), (CLOSE, 7), (PULL, 83)):
                act(verb)
                proof[f"accepted_{code}"] = look(f"accepted-{code}", NOTEBOOK, 20, absent=(37, 54))
            act(OPEN, NOTEBOOK)  # Sets 12 immediately before an empty choice without fallback.
            proof["separate_twelve"] = look("empty-unchanged-twelve", NOTEBOOK, 37, absent=(20, 54))
            act(CLOSE, NOTEBOOK)  # Same target, now with explicit -9 fallback.
            proof["empty_fallback"] = look("empty-default-minus-nine", NOTEBOOK, 54, absent=(20, 37))
            act(PUSH)  # Unlisted -8, without any alternative.
            proof["ignored_minus_eight"] = look("unlisted-minus-eight", NOTEBOOK, None, absent=(20, 37, 54), original_text=True)
            for verb, point, number, expected in ((PUSH, NOTEBOOK, 1, True), (PULL, NOTEBOOK, 2, False),
                                                  (PUSH, NOTEBOOK, 1, True), (CLOSE, NOTEBOOK, 0, False),
                                                  (PUSH, NOTEBOOK, 1, True), (OPEN, PHOTO, 3, False)):
                act(verb, point)
                name = f"register-slot-{number}"
                proof[name] = look(name, PHOTO, 71 if expected else None, absent=() if expected else (71,))
            return proof
        finally:
            if player.poll() is None:
                player.terminate()
                player.wait(timeout=10)


def run(browser, output):
    report = json.loads((browser / "browser-professor-membership.json").read_text())
    project, archive = browser / "professor-membership.studio.json", browser / "adventure.zip"
    assert sha256(project.read_bytes()).hexdigest() == report["project_sha256"]
    assert sha256(archive.read_bytes()).hexdigest() == report["archive_sha256"]
    game = output / "game"
    game.mkdir(parents=True)
    with ZipFile(archive) as bundle:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "story.json", "project.json"):
            (game / name).write_bytes(bundle.read(name))
    assert {name: sha256((game / name).read_bytes()).hexdigest()
            for name in ("project.json", "tentacle.000", "tentacle.001")} == report["linked_sha256"]
    observed = observe(game, output / "checks")
    result = play_professor(game, output / "both-endings", professor=True,
                            bound_actor_rgb=(195, 40, 45), bound_actor_region=(192, 184, 832, 472))
    assert result["passed"] and result["uninterrupted_ending_exit_code"] == result["loaded_ending_exit_code"] == 0
    (output / "native-professor-membership.json").write_text(json.dumps({
        **report, "observed_pixels": observed, "both_endings_passed": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:3]))
