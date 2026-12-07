"""Measure both real browser-exported room-start holds in unmodified ScummVM."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import ImageGrab

from adventure_studio.scumm_dialogue_probe import run as play_lighthouse
from adventure_studio.scumm_project import parse_document
from lighthouse_camera_cut_oracle import HarborViewport


def measure(game, output):
    output.mkdir()
    native = parse_document((game / "project.json").read_text())
    viewport = HarborViewport(next(room for room in native.rooms if room.name == "Harbor"))
    args = ["scummvm", f"--path={game.resolve()}", f"--savepath={output.resolve()}",
            f"--config={output.resolve() / 'scummvm.ini'}", "tentacle"]
    log = (output / "scummvm.log").open("w")
    with log, subprocess.Popen(args, stdout=log, stderr=subprocess.STDOUT,
                               env={**os.environ, "SDL_AUDIODRIVER": "dummy"}) as process:
        try:
            first = None
            until = time.monotonic() + 55
            trace = []
            frame = None
            while time.monotonic() < until and process.poll() is None:
                frame = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
                position = viewport.read(frame)
                now = time.monotonic()
                if position == 480 and first is None:
                    first = now
                    frame.save(output / "hold-at-right.png")
                if first is not None and position:
                    if not trace or trace[-1][1] != position:
                        trace.append((round(now - first, 3), position))
                    if position == 160:
                        frame.save(output / "cut-to-left.png")
                        return {"hold_seconds": now - first, "observed_positions": trace}
                time.sleep(.035)
            if frame is not None:
                frame.save(output / "last.png")
            raise AssertionError(f"Native room did not complete the witnessed hold: {trace}")
        finally:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()


def run(browser, output):
    output.mkdir(parents=True, exist_ok=True)
    evidence = json.loads((browser / "browser-room-camera-hold.json").read_text())
    assert evidence["passed"]
    result = {}
    played = {}
    for branch, project in (("short", "lighthouse-base.studio.json"),
                            ("long", "lighthouse-long.studio.json")):
        saved = browser / project
        archive = browser / f"{branch}.zip"
        info = evidence[branch]
        assert sha256(saved.read_bytes()).hexdigest() == info["saved_sha256"]
        assert sha256(archive.read_bytes()).hexdigest() == info["archive_sha256"]
        game = output / f"{branch}-game"
        game.mkdir()
        with ZipFile(archive) as linked:
            for file in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
                (game / file).write_bytes(linked.read(file))
        assert {file: sha256((game / file).read_bytes()).hexdigest() for file in
                ("tentacle.000", "tentacle.001")} == info["linked_sha256"]
        result[branch] = {**info, **measure(game, output / branch)}
        played[branch] = game
    before, after = (result[k]["hold_seconds"] for k in ("short", "long"))
    assert .6 <= before <= 4.5 and 7 <= after <= 16 and after - before >= 5, result
    story = play_lighthouse(played["long"], output / "gameplay", reward_rgb=(255, 220, 75),
                            bound_actor_rgb=(195, 40, 45), bound_actor_region=(192, 184, 832, 472))
    assert story["passed"]
    assert story["uninterrupted_native_ending_exit_code"] == story["loaded_native_ending_exit_code"] == 0
    (output / "native-room-camera-hold.json").write_text(json.dumps({
        "passed": True, **result, "endings_passed": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
