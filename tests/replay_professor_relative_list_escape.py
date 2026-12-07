"""Verify actual normal and Escape paths after a relative list update."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import ImageChops, ImageGrab

from adventure_studio.scumm_dialogue_probe import _click, _run, close_rgb
from replay_professor_state_lists import HINT, OFFICE_RGB, PHOTO


def observe(game, output, *, escape):
    output.mkdir()
    with (output / "scummvm.log").open("w") as log:
        player = subprocess.Popen(
            ["scummvm", f"--path={game.resolve()}", f"--savepath={output.resolve()}",
             f"--config={output.resolve() / 'scummvm.ini'}", "tentacle"],
            stdout=log, stderr=subprocess.STDOUT,
            env={**os.environ, "SDL_AUDIODRIVER": "dummy"},
        )
        def capture():
            assert player.poll() is None
            return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

        def park():
            _run(["xdotool", "mousemove", "10", "10"])

        def look():
            _run(["xdotool", "mousemove", *map(str, PHOTO)])
            time.sleep(.24)
            _run(["xdotool", "click", "3"])
            park()

        def sample(seconds, name, baseline):
            deadline = time.monotonic() + seconds
            best, pixels = None, 0
            while time.monotonic() < deadline:
                image = capture()
                changed = sum(ImageChops.difference(baseline.crop(HINT), image.crop(HINT))
                              .convert("L").histogram()[20:])
                if changed > pixels or best is None:
                    best, pixels = image, changed
                time.sleep(.035)
            (best or capture()).save(output / f"{name}.png")
            return pixels

        try:
            deadline = time.monotonic() + 16
            while not close_rgb(capture().getpixel((208, 224)), OFFICE_RGB, 10):
                assert time.monotonic() < deadline, "Professor's office did not load"
                time.sleep(.06)
            time.sleep(2)
            park()
            baseline = capture()
            look()
            before = sample(3, "before-pull", baseline)
            assert before < 70, f"Unexpected hint before Pull: {before}"

            _click(399, 552)
            time.sleep(.28)
            _click(*PHOTO)
            park()
            time.sleep(.22)
            if escape:
                _run(["xdotool", "key", "Escape"])
                time.sleep(.2)
            look()
            early = sample(.65, "early-look", baseline)
            if escape:
                assert early >= 200, f"Escape should restore input and show the one-change hint: {early}"
            else:
                assert early < 70, f"Normal input should remain blocked during the delay: {early}"

            time.sleep(3)
            reference = capture()
            look()
            final = sample(2, "final-look", reference)
            assert final >= 200, f"The list value was missed or changed twice: {final}"
            return {"before_pixels": before, "early_pixels": early, "final_pixels": final}
        finally:
            if player.poll() is None:
                player.terminate()
                player.wait(timeout=10)


def run(compiler, output):
    report = json.loads((compiler / "snapshot-export.json").read_text())
    archive = compiler / "adventure.zip"
    assert report["passed"] and sha256(archive.read_bytes()).hexdigest() == report["archive_sha256"]
    game = output / "game"
    game.mkdir(parents=True)
    with ZipFile(archive) as bundle:
        for name, digest in report["linked_sha256"].items():
            data = bundle.read(name)
            assert sha256(data).hexdigest() == digest
            (game / name).write_bytes(data)
    normal = observe(game, output / "normal", escape=False)
    skipped = observe(game, output / "escape", escape=True)
    (output / "relative-list-escape.json").write_text(json.dumps({
        **report, "normal": normal, "escape": skipped,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
