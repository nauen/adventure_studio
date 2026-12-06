"""Observe native parent-state appearance and hit testing separately."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
from zipfile import ZipFile

from PIL import Image, ImageChops, ImageGrab

from adventure_studio.scumm_station_probe import PANELS, close_rgb, run as play_station
from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.story import Item, Placement
from adventure_studio.story_document import canonical_story_json, parse_story_document
from adventure_studio.studio_sequences import import_object_base_image, import_object_open_image
from dataclasses import replace
from examples.build_station import EXAMPLE, author_project
from replay_station_authored_animation_marker import click



ROOM = "Service"
COVER = "CabinetCover"
CHILD = "BehindCabinet"
COVER_AREA = (608, 328, 640, 360)
CHILD_AREA = (672, 328, 704, 360)
TALK_AREA = (428, 256, 692, 281)
COVER_C1, COVER_C2, CHILD_COLOR = (240, 175, 95), (160, 230, 55), (225, 80, 180)
QUERY = f"""        case Open:
            setObjectState({COVER},2);
            return;
        case Pull:
            setObjectState({CHILD},getObjectState({CHILD}));
            return;
        case Close:
            setObjectState({COVER},1);
            setObjectState({CHILD},getObjectState({CHILD}));
            return;
"""


def put_query(source):
    room_marker = f"room {ROOM} {{\n"
    assert source.count(room_marker) == 1
    source = source.replace(room_marker, room_marker + f"    object {COVER};\n    object {CHILD};\n", 1)
    start = source.index("    object StatusPanel {")
    end = source.index("    object ", start + len("    object StatusPanel {"))
    panel = source[start:end]
    assert panel.count("        case LookAt:") == 1
    assert all(f"case {verb}:" not in panel for verb in ("Open", "Pull", "Close"))
    source = source[:start] + panel.replace("        case LookAt:", QUERY + "        case LookAt:", 1) + source[end:]
    marker = f"    object {CHILD} {{\n"
    assert source.count(marker) == 1
    start = source.index(marker)
    tail = source[start:]
    anchor = "        case LookAt:\n"
    assert anchor in tail
    return (source[:start] + tail.replace(marker, marker + f"        parent = {COVER};\n        parent_state = 2;\n", 1)
            .replace(anchor, anchor + '            printBegin();\n            printAt(120,38);\n            printLeft();\n            print("INNER SWITCH");\n            waitForMessage();\n            printBegin();\n            return;\n', 1))


def build(upstream, archive):
    with TemporaryDirectory() as work:
        work = Path(work)
        story = parse_story_document(EXAMPLE.read_text())
        story = replace(story, items=(*story.items,
                        Item(COVER, "Abdeckung", "Schrankabdeckung.", ROOM, role="decoration"),
                        Item(CHILD, "Schalter", "Schalter im Schrank.", ROOM, role="decoration")),
                        placements=(*story.placements, Placement(COVER, 208, 72), Placement(CHILD, 240, 72)))
        story_raw, raw = parse_studio_project(author_project(canonical_story_json(story), work))
        for index, (object_id, color, alternate) in enumerate((
            (COVER, COVER_C1, False), (COVER, COVER_C2, True), (CHILD, CHILD_COLOR, False)
        )):
            file = work / f"native-parent-{index}.png"
            Image.new("RGB", (16, 16), color).save(file)
            importer = import_object_open_image if alternate else import_object_base_image
            raw = importer(raw, ROOM, object_id, str(file))

    seen = []

    def step(argv, *args, **kwargs):
        src = Path(argv[-1])
        if Path(argv[0]).name == "scc" and src.name == "Service.scc":
            src.write_text(put_query(src.read_text(encoding="utf-8")), encoding="utf-8")
            seen.append(src)
        return subprocess.run(argv, *args, **kwargs)

    export_native_project(raw, upstream, archive, runner=step, story_raw=story_raw)
    assert len(seen) == 1


def observe(output, process):
    def screenshot():
        assert process.poll() is None
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def parked():
        subprocess.run(["xdotool", "mousemove", "10", "10"], check=True, timeout=5)

    def act(verb_xy, obj_xy):
        click(verb_xy)
        click(obj_xy)
        parked()

    def color(frame, area, wanted):
        return sum(close_rgb(pixel, wanted, 8) for pixel in frame.crop(area).getdata())

    def changed(first, second, area):
        return sum(ImageChops.difference(first.crop(area), second.crop(area)).convert("L").histogram()[20:])

    def wait(label, predicate):
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            frame = screenshot()
            if predicate(frame):
                frame.save(output / f"{label}.png")
                return frame
            time.sleep(.07)
        frame.save(output / f"{label}-missing.png")
        raise AssertionError(f"Native parent-state probe did not see {label}")

    def look(label, permitted):
        before = screenshot()
        act((335, 534), (688, 344))
        if permitted:
            frame = wait(label, lambda f: changed(before, f, TALK_AREA) >= 100)
            wait(label + "-clear", lambda f: changed(before, f, TALK_AREA) < 20)
            return changed(before, frame, TALK_AREA)
        until = time.monotonic() + 2.3
        peak = 0
        while time.monotonic() < until:
            peak = max(peak, changed(before, screenshot(), TALK_AREA))
            time.sleep(.06)
        screenshot().save(output / f"{label}.png")
        assert peak < 40, "Ineligible child still executes LookAt"
        return peak

    parked()
    initial = wait("cabinet-closed", lambda f: color(f, COVER_AREA, COVER_C1) >= 600)
    assert color(initial, CHILD_AREA, CHILD_COLOR) < 20, "Child drawn through closed parent"
    no_hit_before = look("closed-not-selectable", False)
    act((230, 534), PANELS["status"][2])
    raw = wait("native-parent-state-two", lambda f: color(f, COVER_AREA, COVER_C2) >= 600)
    before_refresh = color(raw, CHILD_AREA, CHILD_COLOR)
    # The binary hit check follows the actual hierarchy even if a dirty
    # rectangle needs to be refreshed after the parent changes.
    clicked = look("open-selectable", True)
    act((399, 552), PANELS["status"][2])
    shown = wait("child-confirmed-after-refresh", lambda f: color(f, CHILD_AREA, CHILD_COLOR) >= 600)
    act((232, 565), PANELS["status"][2])
    wait("child-hidden-after-reset", lambda f: color(f, COVER_AREA, COVER_C1) >= 600
         and color(f, CHILD_AREA, CHILD_COLOR) < 20)
    no_hit_after = look("reset-not-selectable", False)
    return {"pixels_after_parent_only": before_refresh,
            "pixels_after_child_refresh": color(shown, CHILD_AREA, CHILD_COLOR),
            "hidden_click_pixels_before": no_hit_before, "visible_click_pixels": clicked,
            "hidden_click_pixels_after": no_hit_after}


def play(archive, output):
    output.mkdir(parents=True, exist_ok=True)
    game = output / "game"
    game.mkdir()
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    service = play_station(game, output / "parent", game / "project.json",
                           service_check_only=True, service_observer=observe)
    assert service["service_check_passed"]
    (output / "source-native-parent-state.json").write_text(json.dumps({
        "passed": True, "source_only": True, "marks": service["service_observation"],
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
        "linked_sha256": {name: sha256((game / name).read_bytes()).hexdigest()
                          for name in ("tentacle.000", "tentacle.001")},
    }, indent=2) + "\n")


if __name__ == "__main__":
    {"build": build, "play": play}[sys.argv[1]](*map(Path, sys.argv[2:]))
