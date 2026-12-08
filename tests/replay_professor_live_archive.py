"""Replay the exact Studio ZIP in stock ScummVM and measure distinct room notices."""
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
from professor_live_archive_fixture import CASES, MATCH_ROW, RESULT_ROWS
from replay_professor_dynamic_list_index import CLOSE, NOTEBOOK, OFFICE_RGB, OPEN, PHOTO, PULL, PUSH


POINT = {"Photo": PHOTO, "Notebook": NOTEBOOK}
VERB = {"Open": OPEN, "Close": CLOSE, "Pull": PULL, "Push": PUSH}
INK = (98, 72, 49)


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

        def act(verb, point=NOTEBOOK):
            _click(*verb)
            time.sleep(.28)
            _click(*point)
            park()
            time.sleep(.75)

        def look(name, point, required, absent=()):
            baseline = capture()
            _run(["xdotool", "mousemove", *map(str, point)])
            time.sleep(.24)
            _run(["xdotool", "click", "3"])
            park()
            rows = set(absent)
            if required is not None:
                rows.add(required)

            def ink(image, row):
                y = 184 + 2 * row
                box = (548, y - 8, 820, y + 24)
                # The ordinary notebook description is pink; only count the
                # authored brown glyph pixels, not actor/background changes.
                return sum(current == INK and before != INK
                           for before, current in zip(baseline.crop(box).getdata(),
                                                      image.crop(box).getdata()))

            if required is not None:
                shown = wait(name, lambda image: ink(image, required) >= 200)
                peaks = {row: ink(shown, row) for row in rows}
                wait(name + "-clear", lambda image: ink(image, required) < 40)
            else:
                deadline = time.monotonic() + 3.2
                peaks = {row: 0 for row in rows}
                while time.monotonic() < deadline:
                    shown = capture()
                    for row in rows:
                        peaks[row] = max(peaks[row], ink(shown, row))
                    time.sleep(.045)
                shown.save(output / f"{name}.png")
            assert all(peaks[row] < 70 for row in absent), (name, peaks)
            return peaks

        try:
            wait("office", lambda image: close_rgb(image.getpixel((208, 224)), OFFICE_RGB, 10))
            time.sleep(2)
            park()
            proof = []
            for hotspot, verb, changes, matches, chosen in CASES:
                name = f"{hotspot.lower()}-{verb.lower()}"
                act(VERB[verb], POINT[hotspot])
                membership = look(name + "-allowed", NOTEBOOK, MATCH_ROW if matches else None,
                                  absent=() if matches else (MATCH_ROW,))
                act(PUSH)
                result_row = RESULT_ROWS[chosen]
                selection = look(name + "-chosen", PHOTO, result_row,
                                 absent=tuple(row for row in RESULT_ROWS.values() if row != result_row))
                proof.append({"input": changes, "match": matches, "membership_pixels": membership[MATCH_ROW],
                              "chosen_code": chosen, "selection_pixels": selection[result_row]})
            return proof
        finally:
            if player.poll() is None:
                player.terminate()
                player.wait(timeout=10)


def run(browser, output):
    report = json.loads((browser / "browser-professor-live-archive.json").read_text())
    project, archive = browser / "professor-live-archive.studio.json", browser / "adventure.zip"
    assert sha256(project.read_bytes()).hexdigest() == report["project_sha256"]
    assert sha256(archive.read_bytes()).hexdigest() == report["archive_sha256"]
    game = output / "game"
    game.mkdir(parents=True)
    with ZipFile(archive) as bundle:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "story.json", "project.json"):
            (game / name).write_bytes(bundle.read(name))
    assert {name: sha256((game / name).read_bytes()).hexdigest()
            for name in ("project.json", "tentacle.000", "tentacle.001")} == report["linked_sha256"]
    proof = observe(game, output / "checks")
    result = play_professor(game, output / "both-endings", professor=True,
                            bound_actor_rgb=(195, 40, 45), bound_actor_region=(192, 184, 832, 472))
    assert result["passed"] and result["uninterrupted_ending_exit_code"] == result["loaded_ending_exit_code"] == 0
    (output / "native-professor-live-archive.json").write_text(json.dumps({
        **report, "observed": proof, "both_endings_passed": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:3]))
