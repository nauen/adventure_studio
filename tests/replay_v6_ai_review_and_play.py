"""Play the exact accepted browser export, including the rejected old key."""
import json
from hashlib import sha256
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import ImageGrab

from adventure_studio.scumm_launch import INVENTORY_REGION, close_rgb
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.story_document import parse_story_document


SCENE = (192, 184, 832, 472)
ROOM_SAMPLE = (700, 280)
CLOSED = (60, 220, 90)
OPEN = (50, 220, 220)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def marker(image, region, rgb):
    crop = image.crop(region)
    seen = [(index % crop.width, index // crop.width)
            for index, pixel in enumerate(crop.getdata()) if close_rgb(pixel, rgb, 12)]
    if len(seen) < 40:
        return None
    x, y = zip(*seen)
    center = (region[0] + (min(x) + max(x)) // 2, region[1] + (min(y) + max(y)) // 2)
    return center


def click(point):
    subprocess.run(["xdotool", "mousemove", *map(str, point), "click", "1"], check=True, timeout=5)


def verify(authored, output):
    output.mkdir(parents=True, exist_ok=True)
    metadata = json.loads((authored / "browser-review-and-play.json").read_text())
    project = authored / "accepted.studio.json"
    archive = authored / "game-1440.zip"
    assert metadata["passed"] and metadata["provider_mode"] == "fixture"
    assert metadata["mobile_export_identical"] and archive.read_bytes() == (authored / "game-430.zip").read_bytes()
    assert digest(project) == metadata["saved_sha256"] and digest(archive) == metadata["accepted_archive_sha256"]
    story, _ = parse_studio_project(project.read_text())
    assert parse_story_document(story).puzzles[0].requires == ("CopperKey",)
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001"):
            (game / name).write_bytes(linked.read(name))
        goal = json.loads(linked.read("game-goal.json"))
        document = parse_document(linked.read("project.json").decode())
    harbor = next(r for r in document.rooms if r.name == "Harbor")
    keys = {h.id: harbor.palette[h.sprite_pixels[0]] for h in harbor.hotspots if h.pickup}
    assert set(keys) == {"Key", "CopperKey"} and keys["Key"] != keys["CopperKey"]
    cellar = tuple(goal["fixture_probe_rgb"])
    with (output / "scummvm.log").open("w") as log:
        proc = subprocess.Popen(["scummvm", f"--path={game.resolve()}", "tentacle"], stdout=log,
                                stderr=subprocess.STDOUT, env={**os.environ, "SDL_AUDIODRIVER": "dummy"})
        try:
            def frame():
                assert proc.poll() is None, "Stock ScummVM exited"
                return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

            def wait(label, condition, timeout=12, nudge=None):
                start = time.monotonic()
                next_move = start + 2
                while time.monotonic() - start < timeout:
                    image = frame()
                    result = condition(image)
                    if result:
                        image.save(output / f"{label}.png")
                        return result
                    if nudge and time.monotonic() >= next_move:
                        nudge()
                        next_move = time.monotonic() + 4
                    time.sleep(.28)
                frame().save(output / f"{label}-failed.png")
                raise AssertionError(f"Native stage not observed: {label}")

            def pickup(name, search_side):
                color = keys[name]
                wait(f"{name}-visible", lambda image: marker(image, SCENE, color),
                     nudge=lambda: click(search_side))
                # Camera follows the actor. A sprite observed while walking
                # is not a valid coordinate for a click seconds later.
                time.sleep(2)

                def pick_now():
                    click((328, 506))
                    time.sleep(.25)
                    where = marker(frame(), SCENE, color)
                    if where:
                        click(where)

                pick_now()
                return wait(f"{name}-held", lambda image: marker(image, INVENTORY_REGION, color),
                            timeout=18, nudge=pick_now)

            def use(slot, where):
                for point in ((408, 506), slot, where):
                    click(point)
                    time.sleep(.28)

            old = pickup("Key", (794, 405))
            door = wait("initially-locked", lambda image: marker(image, SCENE, CLOSED),
                        nudge=lambda: click((794, 402)))
            use(old, door)
            time.sleep(4)
            denied = frame()
            assert marker(denied, SCENE, CLOSED) and not marker(denied, SCENE, OPEN)
            assert not close_rgb(denied.getpixel(ROOM_SAMPLE), cellar, 15)
            assert marker(denied, INVENTORY_REGION, keys["Key"])
            assert not marker(denied, INVENTORY_REGION, keys["CopperKey"])
            denied.save(output / "old-key-rejected.png")
            new = pickup("CopperKey", (226, 405))
            wait("still-locked", lambda image: marker(image, SCENE, CLOSED),
                 nudge=lambda: click((794, 402)))
            time.sleep(2)
            door = wait("steady-locked-door", lambda image: marker(image, SCENE, CLOSED),
                        nudge=lambda: click((794, 402)))
            # The inventory locations are fixed, but sample the current
            # framebuffer in case scrolling changed the visible row.
            new = marker(frame(), INVENTORY_REGION, keys["CopperKey"])
            assert new
            use(new, door)
            opened = wait("new-key-opened-door", lambda image: marker(image, SCENE, OPEN))
            click(opened)
            wait("cellar-visited", lambda image: close_rgb(image.getpixel(ROOM_SAMPLE), cellar, 15),
                 nudge=lambda: click(opened))
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=8)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
    (output / "native-review-and-play.json").write_text(json.dumps({
        **metadata, "old_key_rejected": True, "new_key_opened_door": True, "goal_cellar_entered": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    verify(*map(Path, sys.argv[1:3]))
