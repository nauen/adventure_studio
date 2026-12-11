"""Observe the named speaker after a real transfer in the exact browser export."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import ImageChops, ImageGrab

from adventure_studio.scumm_dialogue_probe import actor_color_component
from adventure_studio.scumm_station_probe import ACTORS, ITEMS, PANELS, _walk_click, close_rgb, run
from check_v6_named_native_inspection import extract
from gradio_browser_v6_arriving_actor_speech import KEY, SUBTITLE
from probe_station_actor_presence_two_rooms import pull
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import sequence_step_fields
from check_v6_named_actor_room import ACTOR

CONTROL = (65, 88, 120)
SERVICE = (80, 105, 125)
CONTROL_FLOOR = (98, 101, 115)
# The authored arrival is x=200 at 2× scale (screen x=592). Keep the
# right edge clear of the player's blue costume highlights on room entry.
ACTOR_AREA = (545, 320, 635, 424)
# The cursor rests at x=813 and Ego's head reaches y=328 at the tool.
# The playfield crop covers the transferred speaker's overhead text.
CAPTION_AREA = (270, 184, 790, 326)


def observe(output, process):
    def frame():
        assert process.poll() is None, "ScummVM stopped during the arrival check"
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def wait(label, predicate):
        end = time.monotonic() + 13
        while time.monotonic() < end:
            image = frame()
            if predicate(image):
                image.save(output / f"arriving-speaker-{label}.png")
                return image
            time.sleep(.075)
        image.save(output / f"arriving-speaker-{label}-missing.png")
        raise AssertionError(f"Native speaker did not reach {label}")

    def control(image):
        # A transition can repaint the Control wall before replacing the
        # Service room actors and floor. Require both stable room markers.
        return (close_rgb(image.getpixel((208, 224)), CONTROL, 8)
                and sum(close_rgb(image.getpixel((x, 420)), CONTROL_FLOOR, 8)
                        for x in (400, 525, 650)) >= 2)

    def service(image):
        return close_rgb(image.getpixel((208, 224)), SERVICE, 8)

    def robot(image, area=ACTOR_AREA):
        return actor_color_component(image, area, ACTORS["robot"][0], 18)[0]

    def ink(old, new):
        delta = ImageChops.difference(old.crop(CAPTION_AREA), new.crop(CAPTION_AREA))
        return sum(delta.convert("L").histogram()[25:])

    def open_tool():
        tx, ty = ITEMS["tool"][2]
        subprocess.run(["xdotool", "mousemove", "230", "534", "sleep", ".15", "click", "1",
                        "sleep", ".25", "mousemove", str(tx), str(ty), "sleep", ".15",
                        "click", "1", "mousemove", "813", "232"], check=True, timeout=5)

    _walk_click(240, 400)
    absent = wait("control-before-transfer", lambda image: control(image) and robot(image) < 50)
    time.sleep(.5)
    absent = frame()
    assert control(absent) and robot(absent) < 50
    open_tool()
    until = time.monotonic() + 3
    maximum_absent_ink = 0
    while time.monotonic() < until:
        image = frame()
        if not control(image) or robot(image) >= 50:
            image.save(output / "arriving-speaker-pre-transfer-unexpected.png")
            raise AssertionError(f"Before transfer: Control={control(image)}, robot pixels={robot(image)}")
        maximum_absent_ink = max(maximum_absent_ink, ink(absent, image))
        time.sleep(.075)
    image.save(output / "arriving-speaker-no-caption.png")
    assert maximum_absent_ink < 40, f"Unexpected text before transfer ({maximum_absent_ink} pixels)"

    _walk_click(768, 400)
    service_area = ACTORS["robot"][1]
    wait("service", lambda image: service(image) and robot(image, service_area) >= 500)
    pull(PANELS["alarm"][2])
    wait("service-after-transfer", lambda image: service(image) and robot(image, service_area) < 50)
    _walk_click(240, 400)
    wait("control-after-transfer", control)
    # NPC drawing and native spoken text are separate outcomes. Here the
    # witness observes the authored speech in the playfield, not a costume.
    time.sleep(.35)
    present = frame()
    open_tool()
    visible = wait("caption", lambda image: control(image) and ink(present, image) >= 95)
    settled = wait("caption-cleared", lambda image: control(image) and ink(present, image) < 40)
    return {"absent_ink": maximum_absent_ink, "caption_ink": ink(present, visible),
            "cleared_ink": ink(present, settled), "arriving_robot_pixels": robot(present)}


def verify(browser, output):
    output.mkdir(parents=True, exist_ok=True)
    desktop, archive = browser / "1440.zip", browser / "430.zip"
    assert desktop.read_bytes() == archive.read_bytes()
    _, reopened = parse_studio_project((browser / "saved.studio.json").read_text())
    assert sequence_step_fields(reopened, KEY, 0)[:2] == ("Gesprochene Zeile", ACTOR)
    game = extract(archive, output / "game")
    names = ("tentacle.000", "tentacle.001")
    with ZipFile(archive) as linked:
        binaries = {name: sha256(linked.read(name)).hexdigest() for name in names}
    assert binaries == {name: sha256((game / name).read_bytes()).hexdigest() for name in names}
    assert SUBTITLE.encode() in (game / "tentacle.001").read_bytes().translate(bytes(i ^ 0x69 for i in range(256)))
    scoped = run(game, output / "arrival", game / "project.json", service_observer=observe, service_check_only=True)
    ends = run(game, output / "both-endings", game / "project.json")
    assert scoped["service_check_passed"] and ends["passed"]
    assert ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "native-arriving-speech.json").write_text(json.dumps({
        **scoped["service_observation"], "both_endings_passed": True, "checkpoint_unchanged": True,
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(), "linked_sha256": binaries,
    }, indent=2) + "\n")


if __name__ == "__main__":
    verify(Path(sys.argv[1]), Path(sys.argv[2]))
