"""Proof preparation: start a Studio export from a clean player's directory."""
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import ImageGrab

ARTIFACT_SHA = "9fe2f6b282fe964ea0332439071e552747e3fd60a1c8e46aa3d84ecbbbeb5938"
EXPORT_SHA = "dd1a59a808aa6eab1fbf72b163db9f3e3ee8b09662fcd52bb89a1abb07b7dde4"
FILES = {
    "tentacle.000": "61c143664cf6d65c96199f90b35dbfac972a669d4c7ad9e708e7b2d0cb0fddab",
    "tentacle.001": "b57eea70dd4eb302e4c0a83c8a756d1276afd16f81acac4debcb7a0ce197bb16",
}


def stage(artifact, game):
    assert sha256(artifact.read_bytes()).hexdigest() == ARTIFACT_SHA
    with ZipFile(artifact) as proven:
        export = proven.read("430.zip")
        assert export == proven.read("1440.zip")
    assert sha256(export).hexdigest() == EXPORT_SHA
    game.mkdir()
    with ZipFile(BytesIO(export)) as zipped:
        assert {"project.json", "story.json", "game-goal.json"} <= set(zipped.namelist())
        for name, fingerprint in FILES.items():
            value = zipped.read(name)
            assert sha256(value).hexdigest() == fingerprint, name
            (game / name).write_bytes(value)
    assert sorted(p.name for p in game.iterdir()) == sorted(FILES)


def control_room_windows(frame):
    # The Control room's three light-blue windows are spaced across its
    # dark-blue control wall. Do not equate any non-black frame with a launch.
    image = frame.convert("RGB")
    pixels = sum(count for count, (r, g, b) in image.getcolors(1024 * 768)
                 if abs(r - 108) <= 8 and abs(g - 166) <= 8 and abs(b - 185) <= 8)
    return pixels


def run(artifact, output):
    output.mkdir(parents=True, exist_ok=True)
    home, game, saves = (output / name for name in ("player-home", "Player copy", "saves"))
    home.mkdir()
    saves.mkdir()
    stage(artifact, game)
    args = ["scummvm", f"--path={game.resolve()}", f"--savepath={saves.resolve()}",
            f"--config={home.resolve() / 'clean.ini'}", "--music-volume=0", "-d1", "tentacle"]
    log = output / "player.log"
    with log.open("w") as stream:
        process = subprocess.Popen(args, cwd=home, stdout=stream, stderr=subprocess.STDOUT,
                                   env={**os.environ, "HOME": str(home.resolve()),
                                        "XDG_CONFIG_HOME": str(home.resolve())})
        try:
            for _ in range(90):
                if process.poll() is not None:
                    raise RuntimeError(log.read_text(errors="replace")[-3500:])
                frame = ImageGrab.grab(xdisplay=os.environ["DISPLAY"])
                if (windows := control_room_windows(frame)) > 1500:
                    frame.save(output / "station-control-room.png")
                    break
                time.sleep(.25)
            else:
                frame.save(output / "unexpected-frame.png")
                raise AssertionError("The Control room windows were not painted")
        finally:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=5)
    assert sorted(p.name for p in game.iterdir()) == sorted(FILES)
    (output / "player-start.json").write_text(json.dumps({
        "from_clean_player_directory": True, "window_color_pixels": windows,
        "export_sha256": EXPORT_SHA, "linked_sha256": FILES,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
