"""Diagnostic only: switch, preload, and reselect existing native glyph sets."""
import json
import os
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
import time
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from PIL import ImageChops, ImageGrab

from adventure_studio.scumm_room_notice import ROOM_NOTICE_KIND
from adventure_studio.scumm_station_probe import PANELS, run as station
from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, compose_story_project
from examples.build_station import EXAMPLE, author_project
from replay_station_cue_capture import VERBS

STANDARD = "ResRoom::chtest"
SMALL = "ResRoom::dialogCharset"
OPS = (
    ("Open", "CHAR OPEN", (f"initCharset({STANDARD});",)),
    ("LookAt", "CHAR LOOK", (f"loadCharset({SMALL});", f"initCharset({SMALL});")),
    ("Close", "CHAR CLOSE", (f"initCharset({STANDARD});", f"nukeCharset({SMALL});")),
    ("Pull", "CHAR PULL", (f"initCharset({SMALL});",)),
)
MESSAGE = "STATION CONTROL"
AREA = (399, 293, 700, 356)


def assemble(upstream, output):
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    for verb, marker, _ in OPS:
        raw = append_sequence_step(raw, "Service", "StatusPanel", verb, ROOM_NOTICE_KIND,
                                   None, None, None, None, 110, 60, subtitle=marker)

    patched = False

    def compiler(args, **kw):
        nonlocal patched
        source = Path(args[-1])
        if Path(args[0]).name == "scc" and source.name == "Service.scc":
            # The pinned OpenQuest header declares the same Room-qualified
            # resources. Road already defines both but does not publish them.
            header = source.with_name("common.sch")
            data = header.read_text()
            marker = "room ResRoom {"
            assert data.count(marker) == 1
            header.write_text(data.replace(marker, marker + "\n    chset chtest;\n    chset dialogCharset;"))
            script = source.read_text()
            for _, snippet, commands in OPS:
                target = f'print("{snippet}");'
                assert script.count(target) == 1, target
                prefix = " ".join(commands)
                # Select before printBegin loads the slot's native defaults.
                opening, selected = script.split(target, 1)
                begin = opening.rindex("printBegin();")
                opening = opening[:begin] + prefix + "\n            " + opening[begin:]
                script = opening + f'print("{MESSAGE}");' + selected
            source.write_text(script)
            (output / "Service-instrumented.scc").write_text(script)
            patched = True
        return subprocess.run(args, **kw)

    archive = output / "charset-runtime.zip"
    export_native_project(compose_story_project(story, raw), upstream, archive, runner=compiler, story_raw=story)
    assert patched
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
    for verb, _, _ in OPS:
        subprocess.run(["xdotool", "mousemove", "813", "232"], check=True, timeout=5)
        time.sleep(.35)
        baseline = crop()
        command = ["xdotool"]
        for x, y in (VERBS[verb], PANELS["status"][2]):
            command += ["mousemove", str(x), str(y), "sleep", ".15", "click", "1", "sleep", ".19"]
        subprocess.run([*command, "mousemove", "813", "232"], check=True, timeout=5)
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            candidate = crop()
            mask = ImageChops.difference(baseline, candidate).convert("L").point(lambda x: 255 if x >= 35 else 0)
            pixels = mask.histogram()[255]
            if pixels > 140:
                candidate.save(output / f"{verb}-charset.png")
                observed[verb] = {"ink": pixels, "bounds": mask.getbbox()}
                masks[verb] = mask.tobytes()
                break
            time.sleep(.06)
        else:
            candidate.save(output / f"{verb}-missing.png")
            raise AssertionError(f"{verb} did not display a measurable charset")
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            if ImageChops.difference(baseline, crop()).getbbox() is None:
                break
            time.sleep(.06)
        else:
            raise AssertionError(f"{verb} did not clear to the same background")
    assert masks["Open"] == masks["Close"], observed
    assert masks["LookAt"] == masks["Pull"], observed
    assert masks["Open"] != masks["LookAt"], observed
    return observed


def run(upstream, output):
    output.mkdir(parents=True, exist_ok=True)
    game, archive = assemble(upstream, output)
    proof = station(game, output / "observations", game / "project.json",
                    service_check_only=True, service_observer=witness)
    assert proof["service_check_passed"]
    (output / "charset-runtime.json").write_text(json.dumps({
        "passed": True, "diagnostic_only": True, "native_sha256": sha256(archive.read_bytes()).hexdigest(),
        "measurements": proof["service_observation"],
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
