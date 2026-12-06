"""Observe classic v6 actor elevation separately from the Studio authoring change."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
from zipfile import ZipFile

from PIL import ImageGrab

from adventure_studio.scumm_station_probe import ACTORS, PANELS, close_rgb, run as play_station
from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_project import parse_studio_project
from examples.build_station import EXAMPLE, author_project
from replay_station_authored_animation_marker import click


ROBOT = "SpeakerRobot"
VERBS = {"Open": (230, 534, 24), "Pull": (399, 552, -8), "Close": (232, 565, 0)}
ROBOT_REGION = (730, 340, 817, 471)
CHECK_REGION = (428, 287, 692, 320)
QUERY = "".join(
    f"""        case {verb}:
            setCurrentActor({ROBOT});
            setActorElevation({height});
            setCurrentActor(VAR_EGO);
            if(getActorElevation({ROBOT}) == {height}) {{
                printBegin();
                printAt(120,54);
                printLeft();
                print("HEIGHT CONFIRMED");
                waitForMessage();
                printBegin();
            }}
            return;
"""
    for verb, (_, _, height) in VERBS.items()
)


def put_query(source):
    start = source.index("    object StatusPanel {")
    end = source.index("    object Technician {", start)
    panel = source[start:end]
    anchor = "        case LookAt:"
    if panel.count(anchor) != 1 or any(f"        case {verb}:" in panel for verb in ("Open", "Pull", "Close")):
        raise ValueError("This probe needs free Open, Pull and Close cases on the status panel")
    return source[:start] + panel.replace(anchor, QUERY + anchor, 1) + source[end:]


def build(upstream, archive):
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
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
        assert process.poll() is None
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def parked():
        subprocess.run(["xdotool", "mousemove", "10", "10"], check=True, timeout=5)

    def geometry(image):
        x0, y0, x1, y1 = ROBOT_REGION
        pixel = image.load()
        pts = [(x, y) for y in range(y0, y1) for x in range(x0, x1)
               if close_rgb(pixel[x, y], ACTORS["robot"][0], 14)]
        assert pts, "Native Robot costume is not visible"
        return (min(x for x, _ in pts), min(y for _, y in pts),
                max(x for x, _ in pts), max(y for _, y in pts), len(pts))

    parked()
    time.sleep(.5)
    origin = screenshot()
    origin.save(output / "height-baseline.png")
    before = geometry(origin)
    assert before[4] >= 600
    marks = {}
    for verb, (x, y, height) in VERBS.items():
        click((x, y))
        click(PANELS["status"][2])
        parked()
        deadline = time.monotonic() + 10
        expected = (before[0], before[1]-2*height, before[2], before[3]-2*height, before[4])
        while time.monotonic() < deadline:
            frame = screenshot()
            actual = geometry(frame)
            witness = frame.crop(CHECK_REGION).tobytes() != origin.crop(CHECK_REGION).tobytes()
            if actual == expected and witness:
                frame.save(output / f"height-{verb.lower()}.png")
                marks[verb] = {"height": height, "rendered_bounds_and_pixels": actual}
                break
            time.sleep(.08)
        else:
            frame.save(output / f"height-{verb.lower()}-missing.png")
            raise AssertionError(f"{verb} expected {expected}; observed {actual}")
        while time.monotonic() < deadline and screenshot().crop(CHECK_REGION).tobytes() != origin.crop(CHECK_REGION).tobytes():
            time.sleep(.08)
        if time.monotonic() >= deadline:
            raise AssertionError("Previous native value witness has not cleared")
    return {"original_bounds_and_pixels": before, "states": marks}


def play(archive, output):
    output.mkdir(parents=True, exist_ok=True)
    game = output / "game"
    game.mkdir()
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    service = play_station(game, output / "height", game / "project.json",
                           service_check_only=True, service_observer=observe)
    assert service["service_check_passed"]
    (output / "source-native-actor-elevation.json").write_text(json.dumps({
        "passed": True, "source_only": True, "marks": service["service_observation"],
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
        "linked_sha256": {name: sha256((game / name).read_bytes()).hexdigest()
                          for name in ("tentacle.000", "tentacle.001")},
    }, indent=2) + "\n")


if __name__ == "__main__":
    {"build": build, "play": play}[sys.argv[1]](*map(Path, sys.argv[2:]))
