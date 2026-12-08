"""Native research fixture; no product authoring or acceptance claim."""
from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

from PIL import ImageChops, ImageGrab, Image
from adventure_studio.scumm_project import export_document, parse_document
from adventure_studio.scumm_station_probe import PANELS, run as play_station
from adventure_studio.scumm_toolchain import compile_story_game
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, compose_story_project
from examples.build_station import EXAMPLE, author_project

MODES = ("text", "image-alone", "image-with-caption")
OPEN = (224, 533)
SENTENCE = (392, 472, 632, 496)
VERB = (208, 522, 248, 552)
NOTICE = (407, 282, 634, 321)


def once(source, before, after):
    assert source.count(before) == 1, before
    return source.replace(before, after, 1)


def replace_bootstrap(source, header, mode):
    if mode == "text":
        return source, header
    assert mode in MODES
    prefix = "        setCurrentVerb(Open);\n        initVerb();\n"
    if mode == "image-with-caption":
        alias = ("        setCurrentVerb(ASOpenCaption);\n        initVerb();\n"
                 '        setVerbName("Open");\n        setVerbOff();\n\n')
        source = once(source, '        sntcVerb = WalkTo;', '        sntcVerb = WalkTo;\n        ASCaption = WalkTo;')
        source = once(source, '                sntcVerb = vrb;',
                      '                sntcVerb = vrb;\n                ASCaption = vrb == Open ? ASOpenCaption : vrb;')
        source = once(source, '%v{sntcVerb}', '%v{ASCaption}')
        header += "\nverb ASOpenCaption;\nint ASCaption;\n"
    else:
        alias = ""
    return once(source, prefix + '        setVerbName("Open");',
                alias + prefix + "        setVerbObject(RelayIcon,ResRoom);"), header


def build(mode, upstream, work, output):
    work.mkdir(parents=True)
    story, native = parse_studio_project(author_project(EXAMPLE.read_text(), work))
    raw = append_sequence_step(native, "Service", "StatusPanel", "Open",
                               "Raummeldung anzeigen", None, None, None, None,
                               120, 54, subtitle="OPEN COMMAND ACTIVE")
    raw = compose_story_project(story, raw)
    (work / "project.json").write_text(raw)
    export_document(parse_document(raw), work / "resources")

    def compiler_run(command, **kwargs):
        path = Path(command[-1])
        if path.name == "bootstrap.scc" and mode != "text":
            header = path.with_name("common.sch")
            boot, sch = replace_bootstrap(path.read_text(), header.read_text(), mode)
            path.write_text(boot)
            header.write_text(sch)
        return subprocess.run(command, **kwargs)

    compile_story_game(work, upstream, output, runner=compiler_run)
    return work / "project.json"


def pixels(a, b):
    return sum(pixel != (0, 0, 0) for pixel in ImageChops.difference(a, b).getdata())


def witness(output, proc):
    def xdo(*args):
        subprocess.run(["xdotool", *map(str, args)], check=True, timeout=5)

    def shot():
        assert proc.poll() is None
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def click(x, y):
        xdo("mousemove", x, y, "sleep", ".12", "click", 1)

    def park():
        xdo("mousemove", 10, 10)
        time.sleep(.2)

    counts = {}
    park()
    baseline = shot()
    baseline.crop(VERB).save(output / "open-button.png")
    for how in ("keyboard", "mouse"):
        xdo("key", "w")
        park()
        if how == "keyboard":
            xdo("key", "o")
        else:
            click(*OPEN)
        park()
        shot().crop(SENTENCE).save(output / f"{how}-caption.png")
        click(*PANELS["status"][2])
        park()
        until = time.monotonic() + 8
        while time.monotonic() < until:
            seen = shot()
            count = pixels(baseline.crop(NOTICE), seen.crop(NOTICE))
            if count >= 100:
                seen.save(output / f"{how}-same-open-action.png")
                counts[how] = count
                break
            time.sleep(.05)
        else:
            raise AssertionError(f"{how} did not dispatch original Open")
        time.sleep(3)
    return counts


def run(upstream, output):
    results = {}
    for mode in MODES:
        folder = output / mode
        # The compiler stages linked assets in its Road example tree.
        local_toolchain = folder / "toolchain"
        shutil.copytree(upstream, local_toolchain, ignore=shutil.ignore_patterns(".git"))
        model = build(mode, local_toolchain, folder / "build", folder / "game")
        results[mode] = play_station(folder / "game", folder / "proof", model,
                                     service_observer=witness, service_check_only=True)["service_observation"]
    def load(mode, name):
        return Image.open(output / mode / "proof" / name).convert("RGB")
    assert pixels(load("text", "open-button.png"), load("image-alone", "open-button.png")) >= 100
    assert pixels(load("image-alone", "open-button.png"), load("image-with-caption", "open-button.png")) == 0
    for how in ("keyboard", "mouse"):
        name = f"{how}-caption.png"
        assert pixels(load("text", name), load("image-alone", name)) >= 15, how
        assert pixels(load("text", name), load("image-with-caption", name)) == 0, how
    (output / "native-image-verb.json").write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
