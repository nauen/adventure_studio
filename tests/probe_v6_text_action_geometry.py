"""Diagnostic only: observe the classic text-action anchor and old-area fill."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import Image, ImageGrab

from adventure_studio.scumm_dialogue_probe import _click
from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_room_notice import ROOM_NOTICE_KIND
from adventure_studio.scumm_station_probe import PANELS, close_rgb, run as station
from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_sequences import append_sequence_step, compose_story_project, save_custom_verb
from check_v6_live_action_bar import CHECK, CYAN, DARK, GREEN, PANEL, ROOM, SCAN, SCAN_ID, fixture
from replay_station_cue_capture import VERBS

ACTION_X, CONTROL_X, ACTION_Y = 132, 248, 192
SCREEN_ORIGIN = (192, 184)
INK = (123, 68, 180)
LABELS = {"Open": "ACTION ANCHOR", "Close": "ACTION LENGTH", "LookAt": "ACTION BACKGROUND"}
LONG, SHORT = "Scannen jetzt alles", "Scan"


def prepare():
    story, raw = fixture()
    raw, _ = save_custom_verb(raw, SCAN_ID, SCAN, ACTION_X, ACTION_Y, ord("z"))
    raw, _ = save_custom_verb(raw, "ASCustomVerb1", CHECK, CONTROL_X, ACTION_Y, ord("v"))
    for trigger, text in LABELS.items():
        raw = append_sequence_step(raw, ROOM, PANEL, trigger, ROOM_NOTICE_KIND,
                                   None, None, None, None, subtitle=text)
    room = next(room for room in parse_document(raw).rooms if room.name == ROOM)
    index, color = max(((i, rgb) for i, rgb in enumerate(room.palette) if i not in (0, 9, 13)),
                       key=lambda pair: max(pair[1]) - min(pair[1]))
    assert max(color) - min(color) >= 50, color
    return story, raw, index, color


def source_for(text, color):
    commands = {"Open": "verbCenter();", "Close": f'setVerbName("{LONG}");',
                "LookAt": f'setVerbBackColor({color}); setVerbName("{SHORT}");'}
    for trigger, token in LABELS.items():
        original = f'print("{token}");'
        assert text.count(original) == 1, (trigger, original)
        text = text.replace(original, f"setCurrentVerb({SCAN_ID}); {commands[trigger]} redrawVerb();")
    return text


def build(upstream, output, story, raw, color):
    changed = False

    def compiler(args, **kw):
        nonlocal changed
        source = Path(args[-1])
        if Path(args[0]).name == "scc" and source.name == "Service.scc":
            source.write_text(source_for(source.read_text(), color))
            (output / "Service-instrumented.scc").write_text(source.read_text())
            changed = True
        return subprocess.run(args, **kw)

    archive = output / "text-action-diagnostic.zip"
    export_native_project(compose_story_project(story, raw), upstream, archive, runner=compiler, story_raw=story)
    assert changed
    return extract(archive, output), archive


def extract(archive, output):
    game = output / "linked"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    return game


def observe(output, process, background):
    ox, oy = SCREEN_ORIGIN
    roof = (400, 192)
    # The main verb row and scroll arrow extend as far as y=573 at 2x.
    # Measure only the isolated custom text below them, before the edge.
    bar = (ox + 2 * 60, oy + 2 * ACTION_Y + 6, ox + 2 * 203, oy + 2 * ACTION_Y + 16)
    control = (ox + 2 * 230, bar[1], ox + 2 * 300, bar[3])
    anchor = ox + 2 * ACTION_X

    def frame():
        assert process.poll() is None
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def verb(button):
        if isinstance(button, str) and button not in VERBS:
            subprocess.run(["xdotool", "key", button], check=True, timeout=5)
        else:
            _click(*(VERBS[button] if isinstance(button, str) else button))
        time.sleep(.16)
        _click(*PANELS["status"][2])
        subprocess.run(["xdotool", "mousemove", "10", "10"], check=True, timeout=5)

    def ink(image, box):
        pixels = image.crop(box)
        mask = Image.new("L", pixels.size)
        mask.putdata([255 if close_rgb(rgb, INK, 10) else 0 for rgb in pixels.getdata()])
        bounds = mask.getbbox()
        return ((bounds[0] + box[0], bounds[1] + box[1], bounds[2] + box[0], bounds[3] + box[1])
                if bounds and mask.histogram()[255] >= 55 else None)

    def wait(label, predicate):
        end = time.monotonic() + 8
        while time.monotonic() < end:
            image = frame()
            if predicate(image):
                image.save(output / f"{label}.png")
                return image
            time.sleep(.10)
        frame().save(output / f"{label}-missing.png")
        raise AssertionError(label)

    def signal(color):
        return lambda image: close_rgb(image.getpixel(roof), color, 10)

    def anchored(image, width):
        box = ink(image, bar)
        return bool(box and abs((box[0] + box[2]) / 2 - anchor) < 10
                    and (box[2] - box[0] >= 100 if width == "long" else box[2] - box[0] < 100))

    def no_scan(point):
        verb(point)
        end = time.monotonic() + 1.4
        while time.monotonic() < end:
            assert signal(DARK)(frame()), "Rejected action hit area ran the scan"
            time.sleep(.08)

    first = wait("left-text", lambda i: ink(i, bar) and ink(i, control))
    old = ink(first, bar)
    assert abs(old[0] - anchor) < 8, (old, anchor)
    verb("Open")
    middle = wait("centered-text", lambda i: anchored(i, "short"))
    mid = ink(middle, bar)
    assert mid[0] + 8 < old[0] < mid[2] + 3 < old[2] - 4, (old, mid)
    assert ink(first, control) == ink(middle, control)
    click_y = (mid[1] + mid[3]) // 2
    new_hit = ((mid[0] + old[0]) // 2, click_y)
    old_hit = ((mid[2] + old[2]) // 2, click_y)
    verb("Pull")
    wait("neutral-before-negative-hit", signal(DARK))
    no_scan(old_hit)
    verb(new_hit)
    wait("new-hit-activates-scan", signal(GREEN))
    verb("Pull")
    wait("neutral-before-key", signal(DARK))
    verb("z")
    wait("scan-shortcut-still-works", signal(GREEN))
    verb("v")
    wait("other-action-still-works", signal(CYAN))

    verb("Close")
    long_image = wait("centered-long-text", lambda i: anchored(i, "long"))
    long_box = ink(long_image, bar)
    verb("LookAt")
    short_image = wait("centered-short-text", lambda i: anchored(i, "short"))
    short_box = ink(short_image, bar)
    strip = (short_box[2] + 4, long_box[1], long_box[2] - 2, long_box[3])
    assert strip[2] - strip[0] >= 12, (short_box, long_box)
    sample_x = strip[2] + 12
    before = sum(close_rgb(c, background, 9) for c in middle.crop(strip).getdata())
    after = sum(close_rgb(c, background, 9) for c in short_image.crop(strip).getdata())
    assert after >= 35 and before < after / 3, (before, after, background, strip)
    assert not close_rgb(short_image.getpixel((sample_x, (strip[1] + strip[3]) // 2)), background, 9)
    assert ink(long_image, control) == ink(short_image, control) == ink(first, control)
    return {"left": old, "center": mid, "center_long": long_box, "center_short": short_box,
            "old_hit_rejected": old_hit, "new_hit_accepted": new_hit,
            "old_text_background_pixels": after, "baseline_same_color_pixels": before}


def main(upstream, out):
    out.mkdir(parents=True, exist_ok=True)
    story, raw, index, color = prepare()
    if upstream is None:
        archive = out / "text-action-diagnostic.zip"
        game = extract(archive, out)
    else:
        game, archive = build(upstream, out, story, raw, index)
    result = station(game, out / "observe", game / "project.json", service_check_only=True,
                     service_observer=lambda folder, proc: observe(folder, proc, color))
    assert result["service_check_passed"]
    (out / "text-action-contract.json").write_text(json.dumps({
        "passed": True, "source_probe_only": True, "palette_index": index,
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(), **result["service_observation"],
    }, indent=2) + "\n")


if __name__ == "__main__":
    upstream, output = sys.argv[1:]
    main(None if upstream == '--retained' else Path(upstream), Path(output))
