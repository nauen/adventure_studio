"""Diagnostic only: compare speakerless flags and raster imprint in stock v6."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import Image, ImageChops, ImageGrab

from adventure_studio.scumm_room_notice import ROOM_NOTICE_KIND
from adventure_studio.scumm_station_probe import PANELS, run as station
from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_sequences import append_sequence_step, compose_story_project, replace_sequence_step
from replay_station_cue_capture import VERBS
from station_raster_text_lifetime_scenario import LABELS, PANEL, ROOM, input_project, observe

LINE = "CONTROL PANEL READY"
ZONE = (408, 226, 706, 267)


def assemble(upstream, folder, flag):
    story, raw = input_project()
    x, y, label = LABELS[1]
    raw = replace_sequence_step(raw, f"{ROOM}|{PANEL}|Open", 1, "Bildtext zeichnen",
                                None, None, None, None, x, y, subtitle=label, raster_imprint=False)
    raw = append_sequence_step(raw, ROOM, PANEL, "LookAt", ROOM_NOTICE_KIND,
                               None, None, None, None, 120, 27, subtitle=LINE)
    game = folder / "game"
    game.mkdir(parents=True)
    archive = folder / "game.zip"
    changes = []

    def runner(args, **kw):
        file = Path(args[-1])
        if flag and Path(args[0]).name == "scc" and file.name == "Service.scc":
            source = file.read_text()
            replacements = {f'print("{LINE}");': f'{flag}();\n            print("{LINE}");'}
            if flag == "printOverhead":
                target = f'cursorPrint("{LABELS[0][2]}");'
                replacements[target] = "cursorPrintMumble();\n            cursorPrintOverhead();\n            " + target
            for old, new in replacements.items():
                assert source.count(old) == 1, old
                source = source.replace(old, new)
                changes.append(new)
            file.write_text(source)
            (folder / "Service-instrumented.scc").write_text(source)
        return subprocess.run(args, **kw)

    export_native_project(compose_story_project(story, raw), upstream, archive, runner=runner, story_raw=story)
    assert len(changes) == (0 if flag is None else 2 if flag == "printOverhead" else 1)
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    return game, sha256(archive.read_bytes()).hexdigest()


def observer(output, process):
    raster = observe(output, process)

    def crop():
        assert process.poll() is None
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB").crop(ZONE)

    base = crop()
    command = ["xdotool"]
    for x, y in (VERBS["LookAt"], PANELS["status"][2]):
        command += ["mousemove", str(x), str(y), "sleep", ".15", "click", "1", "sleep", ".23"]
    subprocess.run([*command, "mousemove", "813", "232"], check=True, timeout=5)

    def ink(target):
        return sum(ImageChops.difference(base, target).convert("L").histogram()[35:])

    end = time.monotonic() + 8
    while time.monotonic() < end:
        frame = crop()
        pixels = ink(frame)
        if pixels > 140:
            frame.save(output / "notice.png")
            return {**raster, "notice_pixels": pixels}
        time.sleep(.045)
    frame.save(output / "notice-missing.png")
    raise AssertionError(f"No speakerless notice observed; last change {pixels}")


def run(upstream, output):
    results = {}
    baseline = None
    for name in ("normal", "printMumble", "printOverhead"):
        folder = output / name
        game, digest = assemble(upstream, folder, None if name == "normal" else name)
        native = folder / "native"
        report = station(game, native, game / "project.json",
                         service_check_only=True, service_observer=observer)
        assert report["service_check_passed"]
        proof = report["service_observation"]
        notice = Image.open(native / "notice.png").convert("RGB").tobytes()
        if baseline is None:
            baseline = (notice, proof["before_repaint_ink"], proof["after_repaint_ink"])
        else:
            assert (notice, proof["before_repaint_ink"], proof["after_repaint_ink"]) == baseline, proof
        results[name] = {**proof, "sha256": digest}
    assert len({r["sha256"] for r in results.values()}) == 3
    (output / "remaining-text-modes.json").write_text(json.dumps({
        "passed": True, "diagnostic_only": True, "notice_and_imprint_unchanged": results,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
