"""Measure the linked layered costume in stock ScummVM, without rebuilding."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import time
from zipfile import ZipFile

from PIL import ImageGrab

from adventure_studio.scumm_costume_tracks import read_costume_tracks
from adventure_studio.scumm_costume_view import read_costume_palette, read_costume_picture
from adventure_studio.scumm_export_inspection import inspect_export
from adventure_studio.scumm_station_probe import color_mask, run as station
from check_v6_named_native_inspection import extract

# Station 7 Service: no existing foreground actor or object in this crop
# around the witness at (220, 125) in the authored west-facing start pose.
CROP = (592, 400, 670, 450)


def expected_pictures(game, resource):
    rows = inspect_export(game)
    target, = (r.data for r in rows if r.key == resource)
    service, = (read_costume_palette(r.data) for r in rows
                if r.tag == "PALS" and r.in_room and r.room == 3)
    front_track, rear_track = sorted(read_costume_tracks(target, 8), key=lambda t: t.limb)
    front, rear = (read_costume_picture(target, t.limb, t.commands[0])
                   for t in (front_track, rear_track))
    def color(picture):
        # The imported test figures are intentionally solid, asymmetric as a pose.
        local, = set(picture.pixels)
        assert local > 0
        return service[picture.palette_slots[local]]

    assert (front.x, front.y, front.width, front.height) == (3, -3, 3, 5)
    assert (rear.x, rear.y, rear.width, rear.height, rear.advance_x, rear.advance_y) == (-4, -4, 8, 8, 6, -3)
    colors = color(front), color(rear)
    assert colors[0] != colors[1]
    return colors


def screenshot_rgb(color):
    # The stock SDL surface in this Xvfb run expands RGB565 to RGB888.
    # The retained controlled screenshot matched this for the known rear
    # color (240,150,80) -> (246,149,82) and the room backgrounds.
    r, g, b = color
    return (r >> 3) * 255 // 31, (g >> 2) * 255 // 63, (b >> 3) * 255 // 31


def measure(image, colors):
    front, rear = tuple(color_mask(image, CROP, color, 3).getbbox() for color in colors)
    if not front or not rear:
        return None
    scale_x, scale_y = (rear[2]-rear[0])/8, (rear[3]-rear[1])/8
    if not (1 <= scale_x <= 3 and 1 <= scale_y <= 3):
        return None
    if abs((front[2]-front[0])-3*scale_x) > 2 or abs((front[3]-front[1])-5*scale_y) > 2:
        return None
    delta = (rear[0]-front[0], front[1]-rear[1])
    if front[2] >= rear[0] or abs(delta[0]-8*scale_x) > 2 or abs(delta[1]-4*scale_y) > 2:
        return None
    return {"front": front, "rear": rear, "delta": delta, "colors": colors}


def run(browser, out):
    out.mkdir(parents=True, exist_ok=True)
    data = json.loads((browser / "layout-browser.json").read_text())
    assert data["passed"]
    archive = browser / "game-430.zip"
    assert sha256(archive.read_bytes()).hexdigest() == data["archive_sha256"]
    assert (browser / "game-1440.zip").read_bytes() == archive.read_bytes()
    with ZipFile(archive) as linked:
        for name, digest in data["linked_sha256"].items():
            assert sha256(linked.read(name)).hexdigest() == digest
    colors = expected_pictures(archive, data["costume"])

    def observe(output, process):
        limit = time.monotonic() + 10
        while process.poll() is None and time.monotonic() < limit:
            image = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
            image.save(output / "west-costume.png")
            captured = tuple(map(screenshot_rgb, colors))
            outcome = measure(image, colors) or measure(image, captured)
            if outcome:
                return {**outcome, "linked_palette": colors}
            time.sleep(.15)
        raise AssertionError(f"Native west geometry did not match; exact linked colors were {colors}")

    game = extract(archive, out / "linked")
    result = station(game, out / "station", game / "project.json", service_observer=observe)
    assert result["passed"] and result["native_both_endings_same_visible_consequence"]
    assert result["native_checkpoint_unchanged"]
    (out / "layout-stock.json").write_text(json.dumps({
        "passed": True, "browser_archive_sha256": data["archive_sha256"],
        "linked_sha256": data["linked_sha256"], "native_west": result["service_observation"],
        "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))

