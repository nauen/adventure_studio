"""Small stock-only probe: the same StatusPanel verb reads the real actor layer."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
from zipfile import ZipFile

from PIL import ImageChops, ImageGrab

from adventure_studio.scumm_station_probe import PANELS, run as play_station
from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step
from examples.build_station import EXAMPLE, author_project
from replay_station_authored_animation_marker import click


ROOM, PANEL = "Service", "StatusPanel"
QUERY = """        case Close:
            printBegin();
            if (getActorLayer(SpeakerTechnician) == 0) {
                if (getActorLayer(SpeakerRobot) == 0) {
                    printAt(120,28);
                    printLeft();
                    print("NORMAL DEPTH");
                } else if (getActorLayer(SpeakerRobot) == 1) {
                    printAt(120,54);
                    printLeft();
                    print("POSITIVE DEPTH");
                } else if (getActorLayer(SpeakerRobot) == -1) {
                    printAt(120,76);
                    printLeft();
                    print("NEGATIVE DEPTH");
                }
            }
            waitForMessage();
            printBegin();
            return;
"""
VERBS = {"Query": (232, 565), "Raise": (230, 534), "Lower": (399, 552)}
ROWS = {
    "normal": (428, 236, 668, 269),
    "positive": (428, 287, 668, 320),
    "negative": (428, 332, 668, 365),
}


def put_query(source):
    start = source.index("    object StatusPanel {")
    end = source.index("    object Technician {", start)
    panel = source[start:end]
    anchor = "        case LookAt:"
    if panel.count(anchor) != 1 or "        case Close:" in panel:
        raise ValueError("This probe needs a free Close case on the StatusPanel")
    return source[:start] + panel.replace(anchor, QUERY + anchor) + source[end:]


def build(upstream, archive):
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    for verb, layer in (("Open", 1), ("Pull", -1)):
        raw = append_sequence_step(raw, ROOM, PANEL, verb, "Zeichenreihenfolge der Figur ändern",
                                   "SpeakerRobot", None, None, layer)
    seen = []

    def step(argv, *args, **kwargs):
        src = Path(argv[-1])
        if Path(argv[0]).name == "scc" and src.name == "Service.scc":
            src.write_text(put_query(src.read_text(encoding="utf-8")), encoding="utf-8")
            seen.append(src)
        return subprocess.run(argv, *args, **kwargs)

    export_native_project(raw, upstream, archive, runner=step, story_raw=story)
    assert len(seen) == 1, "The probe must affect only the Service compilation"


def observe(output, process):
    def screenshot():
        assert process.poll() is None, "ScummVM stopped before reading the native layer"
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def changed(baseline, frame, region):
        return sum(ImageChops.difference(baseline.crop(region), frame.crop(region)).convert("L").histogram()[20:])

    def press(verb):
        click(VERBS[verb])
        click(PANELS["status"][2])
        subprocess.run(["xdotool", "mousemove", "10", "10"], check=True, timeout=5)

    marks = {}
    for case, state_change in (("normal", None), ("positive", "Raise"), ("negative", "Lower")):
        if state_change:
            press(state_change)
            time.sleep(.8)
        baseline = screenshot()
        press("Query")
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            frame = screenshot()
            counts = {name: changed(baseline, frame, region) for name, region in ROWS.items()}
            if counts[case] >= 100:
                assert all(n < 20 for name, n in counts.items() if name != case), counts
                marks[case] = counts
                frame.save(output / f"{case}.png")
                break
            time.sleep(.08)
        else:
            frame.save(output / f"{case}-missing.png")
            raise AssertionError(f"{case}: no distinct result from the actual Actor layer: {counts}")
        deadline = time.monotonic() + 8
        while changed(baseline, screenshot(), ROWS[case]) >= 20:
            assert time.monotonic() < deadline, "Caption did not clear by itself"
            time.sleep(.08)
    return marks


def play(archive, output):
    output.mkdir(parents=True, exist_ok=True)
    game = output / "game"
    game.mkdir()
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    service = play_station(game, output / "read", game / "project.json",
                           service_check_only=True, service_observer=observe)
    assert service["service_check_passed"]
    ends = play_station(game, output / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "native-actor-layer-read.json").write_text(json.dumps({
        "passed": True, "source_only": True, "marks": service["service_observation"],
        "both_endings_passed": True, "checkpoint_unchanged": True,
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
        "linked_sha256": {name: sha256((game / name).read_bytes()).hexdigest()
                          for name in ("tentacle.000", "tentacle.001")},
    }, indent=2) + "\n")


if __name__ == "__main__":
    {"build": build, "play": play}[sys.argv[1]](*map(Path, sys.argv[2:]))
