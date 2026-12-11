"""Source-instrumented contract only: three native entry points share slot 0."""
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from PIL import ImageChops, ImageGrab

from adventure_studio.scumm_dialogue_probe import _click
from adventure_studio.scumm_room_notice import ROOM_NOTICE_KIND
from adventure_studio.scumm_station_probe import PANELS, run as station
from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, compose_story_project
from examples.build_station import EXAMPLE, author_project
from replay_station_cue_capture import VERBS

LABELS = ("SET BASELINE", "SET DEFAULT", "CURRENT PLAYER", "LOCAL OVERRIDE", "SHARED AGAIN", "RESET POSITION")
# Local native game picture is at screen (192,184) with a 2x scale.
POSITIONS = {"initial": (18, 30), "default": (38, 48), "override": (104, 72)}


def assemble(upstream, output):
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    for i, marker in enumerate(LABELS):
        kind = "Gesprochene Zeile" if i == 2 else ROOM_NOTICE_KIND
        raw = append_sequence_step(raw, "Service", "StatusPanel", "Close", kind,
                                   None, None, None, None, subtitle=marker)
    calls = {
        0: ("printBegin(); printAt(18,30); printLeft(); printEnd(); printBegin();", "print"),
        1: ("printBegin(); printAt(38,48); printLeft(); printEnd(); printBegin();", "print"),
        2: ("", "egoSay"),
        3: ("printBegin(); printAt(104,72); printLeft();", "print"),
        4: ("printBegin();", "print"),
        5: ("printBegin(); printAt(18,30); printLeft(); printEnd(); printBegin();", "print"),
    }
    instrumented = False

    def compiler(args, **kw):
        nonlocal instrumented
        if Path(args[0]).name == "scc" and Path(args[-1]).name == "Service.scc":
            source = Path(args[-1])
            text = source.read_text()
            for i, marker in enumerate(LABELS):
                prefix, printer = calls[i]
                match = f'{printer}("{marker}");'
                assert text.count(match) == 1, (marker, printer)
                content = "YOU CAN HEAR ME" if i == 2 else "SCOPE"
                text = text.replace(match, f'{prefix} {printer}("{content}");')
            source.write_text(text)
            (output / "Service-instrumented.scc").write_text(text)
            instrumented = True
        return subprocess.run(args, **kw)

    archive = output / "native-default-diagnostic.zip"
    export_native_project(compose_story_project(story, raw), upstream, archive, runner=compiler, story_raw=story)
    assert instrumented
    game = output / "linked"
    game.mkdir()
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    return game, archive


def witness(output, proc):
    def screen():
        assert proc.poll() is None
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    boxes = {name: (192 + 2*x-4, 184 + 2*y-4, 192 + 2*x + 224, 184 + 2*y + 24)
             for name, (x, y) in POSITIONS.items()}
    baseline = screen()
    _click(*VERBS["Close"])
    time.sleep(.2)
    _click(*PANELS["status"][2])
    subprocess.run(["xdotool", "mousemove", "10", "10"], check=True, timeout=5)

    # Window crops are disjoint vertically. The actor moves below these
    # crops, so selecting a verb or walking cannot count as text at all.
    order = ["initial", "default", "speech", "override", "default", "initial"]
    seen = []
    previous = None
    deadline = time.monotonic() + 24
    while time.monotonic() < deadline:
        actual = screen()
        changed = {}
        for name, box in boxes.items():
            delta = ImageChops.difference(baseline.crop(box), actual.crop(box)).convert("L")
            mask = delta.point(lambda value: 255 if value > 38 else 0)
            bounds = mask.getbbox()
            if bounds and 100 <= mask.histogram()[255] <= 3200 and 20 < bounds[2]-bounds[0] < 215:
                stage = "speech" if name == "default" and bounds[2]-bounds[0] > 108 else name
                changed[stage] = bounds
        if len(changed) == 1:
            name = next(iter(changed))
            if name != previous:
                seen.append(name)
                actual.save(output / f"{len(seen)}-{name}.png")
                previous = name
        if seen == order:
            return {"positions": seen, "counts": dict(Counter(seen))}
        time.sleep(.07)
    screen().save(output / "unmatched-positions.png")
    raise AssertionError((seen, order))


if __name__ == "__main__":
    output = Path(sys.argv[2])
    output.mkdir(parents=True, exist_ok=True)
    game, archive = assemble(Path(sys.argv[1]), output)
    native = station(game, output / "runtime", game / "project.json", service_check_only=True, service_observer=witness)
    assert native["service_check_passed"]
    (output / "shared-text-contract.json").write_text(json.dumps({
        "passed": True, "source_probe_only": True, "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
        **native["service_observation"]
    }, indent=2) + "\n")
