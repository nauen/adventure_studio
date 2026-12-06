"""Small isolated stock probe: raster text, modal text and its continuation."""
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


# Direct raster text and a modal message are separate SCUMM v6 channels.
QUERY = """        case Pull:
            cursorPrintBegin();
            cursorPrintAt(120,54);
            cursorPrintLeft();
            cursorPrint("RASTER LABEL");
            return;
        case Close:
            if (VAR_GUI_COLORS == 0) dimInt(VAR_GUI_COLORS,49);
            VAR_GUI_COLORS[25] = 3;
            VAR_GUI_COLORS[26] = 9;
            VAR_GUI_COLORS[27] = 11;
            VAR_GUI_COLORS[28] = 11;
            VAR_GUI_COLORS[29] = 11;
            VAR_GUI_COLORS[30] = 11;
            sysPrintBegin();
            sysPrint("CONFIRM TERMINAL");
            printBegin();
            printAt(120,28);
            printLeft();
            print("TERMINAL CONFIRMED");
            waitForMessage();
            printBegin();
            return;
"""
RASTER = (428, 287, 668, 320)
FOLLOW_UP = (428, 236, 668, 269)
MODAL = (380, 317, 650, 453)


def put_query(source):
    start = source.index("    object StatusPanel {")
    end = source.index("    object Technician {", start)
    panel = source[start:end]
    anchor = "        case LookAt:"
    if panel.count(anchor) != 1 or any(f"        case {verb}:" in panel for verb in ("Pull", "Close")):
        raise ValueError("This probe needs free Pull and Close cases on the StatusPanel")
    return source[:start] + panel.replace(anchor, QUERY + anchor) + source[end:]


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
    press((399, 552))  # Pull, direct text raster
    raster = await_frame("raster-label", lambda f: changed(start, f, RASTER) >= 70)
    raster_pixels = changed(start, raster, RASTER)
    before_modal = screenshot()
    press((232, 565))  # Close, modal text
    modal = await_frame("modal-shown", lambda f: changed(before_modal, f, MODAL) >= 1700)
    time.sleep(.45)
    held = screenshot()
    held.save(output / "modal-readable.png")
    assert changed(before_modal, held, MODAL) >= 1700, "Modal did not wait for acknowledgement"
    assert changed(before_modal, held, FOLLOW_UP) < 70, "Continuation started before acknowledgement"
    interior = held.crop((410, 347, 615, 369))
    # No yellow in this rectangle before the banner. Requiring its actual
    # interior ink prevents an uninitialised, solid rectangle from passing.
    ink = sum(red > 220 and green > 175 and blue < 115 for red, green, blue in interior.getdata())
    assert ink >= 100, f"Original GUI message has no readable contrasting print: {ink}"
    subprocess.run(["xdotool", "key", "Return"], check=True, timeout=5)
    continued = await_frame("modal-follow-up", lambda f: changed(before_modal, f, FOLLOW_UP) >= 80)
    return {"raster_pixels": raster_pixels, "modal_pixels": changed(before_modal, modal, MODAL), "banner_ink_pixels": ink,
            "follow_up_after_enter_pixels": changed(before_modal, continued, FOLLOW_UP)}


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
    (output / "native-text-channels.json").write_text(json.dumps({
        "passed": True, "source_only": True, "marks": service["service_observation"],
        "both_endings_passed": True, "checkpoint_unchanged": True,
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
        "linked_sha256": {name: sha256((game / name).read_bytes()).hexdigest()
                          for name in ("tentacle.000", "tentacle.001")},
    }, indent=2) + "\n")


if __name__ == "__main__":
    {"build": build, "play": play}[sys.argv[1]](*map(Path, sys.argv[2:]))
