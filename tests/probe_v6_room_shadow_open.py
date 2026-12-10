"""Diagnostic only: distinguish dispatch/settling from a real render issue."""

from hashlib import sha256
import json
import os
from pathlib import Path
from subprocess import run
import sys
import time
from zipfile import ZipFile

from PIL import ImageChops, ImageGrab

from adventure_studio.scumm_station_probe import PANELS, color_mask, run as play_station
from replay_station_cue_capture import VERBS
from replay_station_v6_room_shadow import ORIGINAL, DESTINATION, ORANGE, SHADOW

NOTICE = (388, 277, 829, 342)


def observe(output, process):
    def frame():
        assert process.poll() is None
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def act(verb):
        x, y = PANELS["status"][2]
        run(["xdotool", "mousemove", *map(str, VERBS[verb]), "sleep", ".15", "click", "1",
             "sleep", ".25", "mousemove", str(x), str(y), "sleep", ".15", "click", "1",
             "mousemove", "813", "232"], check=True, timeout=5)

    def state(label):
        image = frame()
        image.save(output / (label + ".png"))
        return {f"{box_name}-{color_name}": color_mask(image, box, color, 8).histogram()[255]
                for box_name, box in (("x32", ORIGINAL), ("x72", DESTINATION))
                for color_name, color in (("orange", ORANGE), ("shadow", SHADOW))}

    act("Open")
    time.sleep(1.7)
    before = state("after-open-before-motion")
    control = frame().crop(NOTICE)
    act("LookAt")
    deadline = time.monotonic() + 6
    peak = 0
    while time.monotonic() < deadline:
        image = frame()
        changed = sum(ImageChops.difference(image.crop(NOTICE), control).convert("L").histogram()[35:])
        if changed > peak:
            peak = changed
            image.save(output / "open-dispatch-confirmation.png")
        time.sleep(.07)
    act("Pull")
    time.sleep(3)
    after = state("shadow-after-settled-movement")
    return {"before": before, "after": after, "notice_pixels": peak}


def main(output):
    meta = json.loads((output / "browser-room-shadow.json").read_text())
    archive = output / "adventure.zip"
    assert sha256(archive.read_bytes()).hexdigest() == meta["archive_sha256"]
    game = output / "game"
    game.mkdir()
    with ZipFile(archive) as linked:
        for path, digest in meta["linked_sha256"].items():
            assert sha256(linked.read(path)).hexdigest() == digest
        for path in ("project.json", "game-goal.json", "story.json", "tentacle.000", "tentacle.001"):
            (game / path).write_bytes(linked.read(path))
    report = play_station(game, output / "dispatch", game / "project.json", service_observer=observe, service_check_only=True)
    (output / "diagnostic-only.json").write_text(json.dumps(report["service_observation"], indent=2) + "\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
