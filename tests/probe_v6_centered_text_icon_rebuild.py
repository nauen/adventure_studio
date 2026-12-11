"""Diagnostic: safely rebuild a centered text verb as an uncentered icon."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import time

from PIL import ImageGrab

from adventure_studio.scumm_dialogue_probe import _click
from adventure_studio.scumm_project import game_variable_symbol
from adventure_studio.scumm_station_probe import PANELS, close_rgb, run as station
from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_sequences import append_sequence_step, compose_story_project
from probe_v6_centered_text_icon_boundary import (
    DARK, GREEN, IMAGE_EAST, IMAGE_WEST, INK, INSIDE, LEFT_OF_BITMAP, MARKER, OBJECT,
    PANEL, ROOM, SCAN_ID, SCENE_LIGHT, VERBS, extract, prepare,
)

KEY_NAME = "ProbeActionKey"
KEY = game_variable_symbol(KEY_NAME)
TEXT = 'setVerbName("Scan");\n            setVerbXY(124,180);'


def fixture():
    story, raw = prepare()
    raw = append_sequence_step(raw, ROOM, PANEL, "LookAt", "Spielvariable setzen", None, None,
                               "var:" + KEY_NAME, ord("x"))
    return story, raw


def instrument(pristine):
    image = f"setVerbImage({OBJECT});"
    assert pristine.count(MARKER) == pristine.count(image) == pristine.count(TEXT) == 1
    s = pristine.replace(MARKER, f"setCurrentVerb({SCAN_ID}); setVerbKey(120); verbCenter(); redrawVerb();")
    rebuild = ("initVerb(); setVerbColor(VERB_COLOR); setVerbHiColor(VERB_HI_COLOR); "
               f"setVerbDimColor(VERB_DIM_COLOR); if({KEY}) setVerbKey({KEY}); else setVerbKey(122); "
               + image)
    return s.replace(image, rebuild).replace(TEXT, TEXT + f"\n            if({KEY}) verbCenter();")


def build(upstream, output):
    story, raw = fixture()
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
        if button in ("x", "z"):
            subprocess.run(["xdotool", "key", button], check=True, timeout=5)
        else:
            # The centered control partly overlaps Pull's usual click point.
            # Its western-most letters remain outside both possible hit boxes.
            point = (396, 565) if button == "Pull" else VERBS[button] if isinstance(button, str) else button
            _click(*point)
        time.sleep(.16)
        _click(*PANELS["status"][2])
        subprocess.run(["xdotool", "mousemove", "813", "232"], check=True, timeout=5)

    def signal(color):
        return lambda image: close_rgb(image.getpixel(SCENE_LIGHT), color, 10)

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

    def negative(action):
        verb(action)
        until = time.monotonic() + 1.4
        while time.monotonic() < until:
            assert signal(DARK)(frame()), f"Unexpected action accepted: {action}"
            time.sleep(.08)

    def bitmap_pix(image):
        return sum(count for count, value in image.crop((IMAGE_WEST, 544, IMAGE_EAST, 577)).getcolors(1100)
                   if close_rgb(value, INK, 8))

    def centered_ink(image):
        return {(x, y) for x in range(408, 466) for y in range(546, 564)
                if close_rgb(image.getpixel((x, y)), (123, 68, 180), 8)}

    # Change layout and shortcut in the original text action before replacing its visuals.
    baseline = centered_ink(frame())
    verb("LookAt")
    centered = wait("centered-text", lambda image: sum(
        x < 433 for x, _ in centered_ink(image) - baseline) >= 16)
    original = centered_ink(centered)
    assert min(x for x, _ in original) < 433 and max(x for x, _ in original) > 445
    verb("x")
    wait("centered-text-changed-key", signal(GREEN))
    verb("Pull")
    wait("neutral-before-bitmap", signal(DARK))
    verb("Open")
    wait("rebuilt-bitmap", lambda x: bitmap_pix(x) >= 500)
    negative(LEFT_OF_BITMAP)
    negative("z")
    verb(INSIDE)
    wait("rebuilt-bitmap-click", signal(GREEN))
    verb("Pull")
    wait("neutral-before-new-key", signal(DARK))
    verb("x")
    wait("rebuilt-bitmap-preserves-changed-key", signal(GREEN))
    verb("Pull")
    wait("neutral-before-text", signal(DARK))
    verb("Close")
    # The fixture deliberately places Scan partly over Pull. The native
    # bitmap erases a sliver of that older verb on removal. Compare both
    # sides of the actual centered label outside the overlapping strip.
    def glyph_edges(ink):
        return {(x, y) for x, y in ink if x < 433 or x > 441}
    wait("restored-centered-text", lambda x: bitmap_pix(x) < 10 and
         glyph_edges(centered_ink(x)) == glyph_edges(original))
    negative("z")
    verb("x")
    wait("restored-text-preserves-changed-key", signal(GREEN))
    return {"bitmap_left_excluded": LEFT_OF_BITMAP, "bitmap_inside_works": INSIDE,
            "changed_key_before_and_after_icon": "x", "old_key_not_revived": "z"}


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
    (output / "centered-text-icon-rebuild.json").write_text(json.dumps({
        "passed": True, "source_probe_only": True, "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
        **result["service_observation"],
    }, indent=2) + "\n")
