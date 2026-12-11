"""Source-only check for the stock centered text → bitmap hit-area boundary."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import time

from PIL import ImageGrab

from adventure_studio.scumm_action_room_image import ACTION_ROOM_IMAGE_KIND, RESTORE_ACTION_LABEL_KIND
from adventure_studio.scumm_dialogue_probe import _click
from adventure_studio.scumm_room_notice import ROOM_NOTICE_KIND
from adventure_studio.scumm_station_probe import PANELS, close_rgb, run as station
from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_sequences import append_sequence_step, compose_story_project
from check_v6_action_room_image import DARK, GREEN, INK, OBJECT, PANEL, ROOM, SCAN_ID, fixture
from probe_v6_text_action_geometry import extract
from replay_station_cue_capture import VERBS

MARKER = 'print("CENTER TEXT ACTION");'
SCENE_LIGHT = (400, 192)
IMAGE_WEST, IMAGE_EAST, IMAGE_Y = 432, 464, 550
INSIDE = ((IMAGE_WEST + IMAGE_EAST) // 2, IMAGE_Y)
LEFT_OF_BITMAP = (IMAGE_WEST - 14, IMAGE_Y)


def prepare():
    story, raw = fixture()
    raw = append_sequence_step(raw, ROOM, PANEL, "LookAt", ROOM_NOTICE_KIND, None, None, None,
                               None, subtitle="CENTER TEXT ACTION")
    raw = append_sequence_step(raw, ROOM, PANEL, "Open", ACTION_ROOM_IMAGE_KIND, OBJECT, None,
                               f"verb:{SCAN_ID}", None)
    raw = append_sequence_step(raw, ROOM, PANEL, "Close", RESTORE_ACTION_LABEL_KIND, None, None,
                               f"verb:{SCAN_ID}", None)
    return story, raw


def instrument(pristine):
    assert pristine.count(MARKER) == 1
    return pristine.replace(MARKER, f"setCurrentVerb({SCAN_ID}); verbCenter(); redrawVerb();")


def build(upstream, output):
    story, raw = prepare()
    instrumented = False

    def compiler(args, **kw):
        nonlocal instrumented
        source = Path(args[-1])
        if Path(args[0]).name == "scc" and source.name == "Service.scc":
            source.write_text(instrument(source.read_text()))
            (output / "Service-instrumented.scc").write_text(source.read_text())
            instrumented = True
        return subprocess.run(args, **kw)

    archive = output / "centered-text-icon-diagnostic.zip"
    export_native_project(compose_story_project(story, raw), upstream, archive, runner=compiler, story_raw=story)
    assert instrumented
    return extract(archive, output), archive


def observe(output, process):
    def frame():
        assert process.poll() is None
        return ImageGrab.grab().convert("RGB")

    def verb(button):
        if button == "z":
            subprocess.run(["xdotool", "key", "z"], check=True, timeout=5)
        else:
            _click(*(VERBS[button] if isinstance(button, str) else button))
        time.sleep(.16)
        _click(*PANELS["status"][2])
        subprocess.run(["xdotool", "mousemove", "813", "232"], check=True, timeout=5)

    def wait(label, predicate):
        end = time.monotonic() + 8
        while time.monotonic() < end:
            image = frame()
            if predicate(image):
                image.save(output / f"{label}.png")
                return image
            time.sleep(.08)
        frame().save(output / f"{label}-missing.png")
        raise AssertionError(label)

    def signal(color):
        return lambda image: close_rgb(image.getpixel(SCENE_LIGHT), color, 10)

    def bitmap_pix(image):
        return sum(count for count, value in image.crop((IMAGE_WEST, 544, IMAGE_EAST, 577)).getcolors(1100)
                   if close_rgb(value, INK, 8))

    # First ordinary bitmap, exact clicks and linked image held constant.
    verb("Open")
    wait("baseline-bitmap", lambda x: bitmap_pix(x) >= 500)
    verb("Pull")
    wait("baseline-neutral", signal(DARK))
    verb(LEFT_OF_BITMAP)
    stop = time.monotonic() + 1.4
    while time.monotonic() < stop:
        assert signal(DARK)(frame()), "The baseline left zone was not empty"
        time.sleep(.08)
    verb("z")
    wait("baseline-icon-key", signal(GREEN))
    verb("Pull")
    wait("baseline-neutral-before-inside", signal(DARK))
    verb(INSIDE)
    wait("baseline-inside-hit", signal(GREEN))
    verb("Pull")
    wait("neutral-before-text", signal(DARK))
    verb("Close")
    wait("text-restored", lambda x: bitmap_pix(x) < 10)
    verb("LookAt")
    time.sleep(.8)
    verb("Open")
    visible = wait("same-bitmap-after-centered-label", lambda x: bitmap_pix(x) >= 500)
    assert not close_rgb(visible.getpixel(LEFT_OF_BITMAP), INK, 8)
    # Pull itself shares the empty clickable band after centering. Do not
    # click it to reset the signal: the room is already dark after Open.
    wait("neutral-before-left-hit", signal(DARK))
    verb(LEFT_OF_BITMAP)
    wait("incorrect-left-hit-after-centered-text", signal(GREEN))
    return {"unchanged_native_bitmap": True, "baseline_left_excluded": LEFT_OF_BITMAP,
            "left_erroneously_clickable_after_centering": LEFT_OF_BITMAP, "baseline_key_works": True}


if __name__ == "__main__":
    upstream, folder = sys.argv[1:]
    output = Path(folder)
    output.mkdir(parents=True, exist_ok=True)
    if upstream == "--retained":
        archive = output / "centered-text-icon-diagnostic.zip"
        game = extract(archive, output)
    else:
        game, archive = build(Path(upstream), output)
    result = station(game, output / "observe", game / "project.json", service_check_only=True,
                     service_observer=observe)
    assert result["service_check_passed"]
    (output / "centered-text-icon-boundary.json").write_text(json.dumps({
        "passed": True, "source_probe_only": True, "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
        **result["service_observation"],
    }, indent=2) + "\n")
