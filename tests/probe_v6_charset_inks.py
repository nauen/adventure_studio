"""Diagnostic only: map one ink index in the current native CHAR."""
from dataclasses import replace
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from PIL import Image, ImageChops, ImageGrab

from adventure_studio.localization import LanguageCatalog
from adventure_studio.scumm_charset_switch import TEXT_CHARSET_LABELS
from adventure_studio.scumm_font import render_scumm_font_bitmap
from adventure_studio.scumm_native_charset import parse_scummc_charset
from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.scumm_room_notice import ROOM_NOTICE_KIND
from adventure_studio.scumm_station_probe import PANELS, close_rgb, run as station
from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_native_charset_assignment import NativeCharsetAssignment
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, compose_story_project
from examples.build_station import EXAMPLE, author_project
from replay_station_cue_capture import VERBS

MESSAGES = (("Open", "COLOR FIRST", 4, (60, 220, 90)),
            ("LookAt", "COLOR SECOND", 7, (225, 80, 180)))
AREA = (399, 293, 700, 356)


def two_inks(upstream, output):
    ttf = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
    source = output / "base.bmp"
    render_scumm_font_bitmap(LanguageCatalog("en", ("en",), ()), ttf, ttf, source)
    bitmap = output / "two-inks.bmp"
    with Image.open(source) as image:
        result = Image.new("P", image.size)
        result.putpalette([0, 0, 0, 255, 255, 255, 0, 255, 0, 0, 0, 255, 255, 0, 255])
        result.putdata([4 if value == 2 else 1 + (i // image.width) % 2 if value == 1 else 0
                        for i, value in enumerate(image.getdata())])
        result.save(bitmap)
    target = output / "two-inks.char"
    char = next((path for path in upstream.rglob("char")
                 if path.is_file() and os.access(path, os.X_OK)), None)
    if char is None:
        raise FileNotFoundError("ScummC charset converter was not built")
    subprocess.run([str(char), "-ibmp", str(bitmap), "-ochar", str(target)], check=True)
    data = target.read_bytes()
    native = parse_scummc_charset(data)
    assert native.bits_per_pixel == 2 and {1, 2} <= set(native.glyphs[ord("S")].pixels)
    return NativeCharsetAssignment(data, ())


def generate(upstream, output):
    font = two_inks(upstream, output)
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    for verb, marker, _, _ in MESSAGES:
        raw = append_sequence_step(raw, "Service", "StatusPanel", verb,
                                   TEXT_CHARSET_LABELS["alternate"], None, None, None, None)
        raw = append_sequence_step(raw, "Service", "StatusPanel", verb,
                                   ROOM_NOTICE_KIND, None, None, None, None, 110, 60, subtitle=marker)
    doc = replace(parse_document(compose_story_project(story, raw)), alternate_charset=font)
    archive = output / "two-inks.zip"
    changed = False

    def compiler(args, **kw):
        nonlocal changed
        source = Path(args[-1])
        if Path(args[0]).name == "scc" and source.name == "Service.scc":
            text = source.read_text()
            for _, marker, slot, _ in MESSAGES:
                cue = f'print("{marker}");'
                assert text.count(cue) == 1, cue
                table = ",".join(map(str, (0, 3, slot, *([0] * 13))))
                text = text.replace(cue, f'setCharsetColors([{table}]);\n            print("STATION CONTROL");')
            source.write_text(text)
            (output / "Service-instrumented.scc").write_text(text)
            changed = True
        return subprocess.run(args, **kw)

    export_native_project(canonical_json(doc), upstream, archive, runner=compiler, story_raw=story)
    assert changed
    game = output / "game"
    game.mkdir()
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    return game, archive


def witness(output, proc):
    def crop():
        assert proc.poll() is None
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB").crop(AREA)

    observed, masks = {}, {}
    for verb, _, slot, expected in MESSAGES:
        subprocess.run(["xdotool", "mousemove", "813", "232"], check=True, timeout=5)
        time.sleep(.35)
        baseline = crop()
        command = ["xdotool"]
        for x, y in (VERBS[verb], PANELS["status"][2]):
            command += ["mousemove", str(x), str(y), "sleep", ".15", "click", "1", "sleep", ".19"]
        subprocess.run([*command, "mousemove", "813", "232"], check=True, timeout=5)
        end = time.monotonic() + 8
        while time.monotonic() < end:
            image = crop()
            matching = bytes(close_rgb(value, expected, 10) for value in image.getdata())
            if sum(matching) > 80:
                image.save(output / f"{verb}-ink.png")
                masks[verb] = matching
                observed[verb] = {"palette_index": slot, "ink_pixels": sum(matching), "rgb": list(expected)}
                break
            time.sleep(.06)
        else:
            image.save(output / f"{verb}-missing.png")
            raise AssertionError(f"No remapped glyph ink for {verb}: {expected}")
        end = time.monotonic() + 8
        while time.monotonic() < end:
            if ImageChops.difference(baseline, crop()).getbbox() is None:
                break
            time.sleep(.06)
        else:
            raise AssertionError(f"{verb} did not clear to the same background")
    assert masks["Open"] == masks["LookAt"], observed
    return observed


if __name__ == "__main__":
    upstream, output = map(Path, sys.argv[1:])
    output.mkdir(parents=True, exist_ok=True)
    game, archive = generate(upstream, output)
    report = station(game, output / "observations", game / "project.json",
                     service_check_only=True, service_observer=witness)
    assert report["service_check_passed"]
    (output / "charset-inks.json").write_text(json.dumps({
        "passed": True, "diagnostic_only": True, "measurements": report["service_observation"],
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
    }, indent=2) + "\n")
