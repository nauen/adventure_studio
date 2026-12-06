"""Stock-only proof of two inclusive random value ranges and equal endpoints."""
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
from examples.build_station import EXAMPLE, author_project
from replay_station_authored_animation_marker import click


DECLARATIONS = """            int ASChanceTry;
            int ASChanceSample;
            int ASChanceMask;
            int ASChanceSignedMask;
"""
QUERY = """        case Close:
            ASChanceTry = 0;
            ASChanceMask = 0;
            ASChanceSignedMask = 0;
            if (getRandomNumber(0) != 0 || getRandomNumberRange(-1,-1) != -1) return;
            while (ASChanceTry < 96) {
                ASChanceSample = getRandomNumber(2);
                if (ASChanceSample < 0 || ASChanceSample > 2) return;
                if (ASChanceSample == 0) ASChanceMask = ASChanceMask | 1;
                if (ASChanceSample == 1) ASChanceMask = ASChanceMask | 2;
                if (ASChanceSample == 2) ASChanceMask = ASChanceMask | 4;
                ASChanceSample = getRandomNumberRange(-2,0);
                if (ASChanceSample < -2 || ASChanceSample > 0) return;
                if (ASChanceSample == -2) ASChanceSignedMask = ASChanceSignedMask | 1;
                if (ASChanceSample == -1) ASChanceSignedMask = ASChanceSignedMask | 2;
                if (ASChanceSample == 0) ASChanceSignedMask = ASChanceSignedMask | 4;
                ASChanceTry = ASChanceTry + 1;
            }
            if (ASChanceMask == 7 && ASChanceSignedMask == 7) {
                printBegin();
                printAt(120,54);
                printLeft();
                print("BOTH RANGES PASSED");
                waitForMessage();
                printBegin();
            }
            return;
"""
WITNESS = (428, 287, 668, 320)


def put_query(source):
    start = source.index("    object StatusPanel {")
    end = source.index("    object Technician {", start)
    panel = source[start:end]
    anchor = "        case LookAt:"
    if panel.count(anchor) != 1 or "        case Close:" in panel:
        raise ValueError("This probe needs a free Close case on the StatusPanel")
    header = "        verb(int vrb, int objA, int objB) {\n"
    if panel.count(header) != 1:
        raise ValueError("This probe needs the ordinary verb signature")
    panel = panel.replace(header, header + DECLARATIONS, 1)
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
        assert process.poll() is None, "Stock player terminated before the text probe finished"
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def changed(first, second, region):
        return sum(ImageChops.difference(first.crop(region), second.crop(region)).convert("L").histogram()[20:])

    def press(verb):
        click(verb)
        click(PANELS["status"][2])
        subprocess.run(["xdotool", "mousemove", "10", "10"], check=True, timeout=5)

    def await_frame(label, predicate):
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            seen = screenshot()
            if predicate(seen):
                seen.save(output / f"{label}.png")
                return seen
            time.sleep(.045)
        seen.save(output / f"{label}-missing.png")
        raise AssertionError(f"Native text state not observed: {label}")

    start = screenshot()
    press((232, 565))
    seen = await_frame("both-native-ranges", lambda f: changed(start, f, WITNESS) >= 160)
    return {"caption_pixels": changed(start, seen, WITNESS),
            "inclusive_ranges_observed": [[0, 2], [-2, 0]],
            "fixed_endpoint_checks": [0, -1], "draws_per_range": 96}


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
    (output / "native-random-values.json").write_text(json.dumps({
        "passed": True, "source_only": True, "marks": service["service_observation"],
        "both_endings_passed": True, "checkpoint_unchanged": True,
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
        "linked_sha256": {name: sha256((game / name).read_bytes()).hexdigest()
                          for name in ("tentacle.000", "tentacle.001")},
    }, indent=2) + "\n")


if __name__ == "__main__":
    {"build": build, "play": play}[sys.argv[1]](*map(Path, sys.argv[2:]))
