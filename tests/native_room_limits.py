"""L08: prove the direct native room-index boundary through regular Studio export."""
from dataclasses import replace
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from PIL import ImageGrab
from adventure_studio.scumm_dialogue_probe import _run, _walk_click
from adventure_studio.scumm_launch import close_rgb
from adventure_studio.scumm_project import canonical_json, export_document, parse_document
from adventure_studio.story import Item
from adventure_studio.story_document import canonical_story_json
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import author_exit_connection
from adventure_studio.targets import MAX_NATIVE_DIRECT_ROOM_ID, MAX_PROJECT_ROOMS
from room_limit_story import room_limit_story

START = "Room001"
PRE_FINAL = f"Room{MAX_PROJECT_ROOMS - 1:03d}"
FINAL = f"Room{MAX_PROJECT_ROOMS:03d}"
MARKERS = {START: (35, 75, 110), PRE_FINAL: (100, 100, 120), FINAL: (120, 70, 180)}


def author(output):
    # All rooms belong to a normal linear story. An authored native free
    # connection lets the real replay reach the final room without 125
    # repetitive clicks; no room, resource or original route is removed.
    story = replace(room_limit_story(MAX_PROJECT_ROOMS),
                    items=(Item("Shortcut", "Shortcut", "Travel to the last corridor",
                                START, "decoration"),))
    raw = canonical_story_json(story)
    _, native = parse_studio_project(canonical_studio_project(raw))
    document = parse_document(author_exit_connection(native, START, "Shortcut", PRE_FINAL))
    rooms = tuple(replace(room, authored_background=True,
                          palette=(MARKERS[room.name], *room.palette[1:]),
                          pixels=bytes(1 if y >= 150 else 0
                                       for y in range(room.geometry.room_height)
                                       for _ in range(room.geometry.room_width)))
                  if room.name in MARKERS else room for room in document.rooms)
    saved = canonical_studio_project(raw, canonical_json(replace(document, rooms=rooms)))
    story_raw, native = parse_studio_project(saved)
    if canonical_studio_project(story_raw, native) != saved:
        raise RuntimeError("Maximum-room Studio project failed roundtrip")
    project = parse_document(native)
    if len(project.rooms) != MAX_PROJECT_ROOMS or project.rooms[-1].name != FINAL:
        raise RuntimeError("Studio roundtrip lost rooms")
    output.mkdir(parents=True, exist_ok=True)
    (output / "room-limit.studio.json").write_text(saved, encoding="utf-8")
    (output / "project.json").write_text(native, encoding="utf-8")
    export_document(project, output / "resources")


def linked_room_ids(game):
    # ScummC's -key 0x69 output: LECF contains LOFF as its first chunk.
    # LOFF: one byte count, then (one byte room ID, four byte LE offset).
    with (game / "tentacle.001").open("rb") as stream:
        header = bytes(value ^ 0x69 for value in stream.read(16))
        if header[:4] != b"LECF" or header[8:12] != b"LOFF":
            raise RuntimeError("Missing linked SCUMM room offset table")
        size = int.from_bytes(header[12:16], "big")
        if size != 9 + 5 * MAX_NATIVE_DIRECT_ROOM_ID:
            raise RuntimeError(f"Unexpected LOFF size: {size}")
        data = bytes(value ^ 0x69 for value in stream.read(size - 8))
    if len(data) != size - 8 or data[0] != MAX_NATIVE_DIRECT_ROOM_ID:
        raise RuntimeError("Incorrect linked room count")
    ids = sorted(data[1::5])
    if ids != list(range(1, MAX_NATIVE_DIRECT_ROOM_ID + 1)):
        raise RuntimeError(f"Invalid native direct room IDs: {ids}")
    return ids


def replay(game, project_path, output):
    project = parse_document(project_path.read_text(encoding="utf-8"))
    rooms = {room.name: room for room in project.rooms}
    ids = linked_room_ids(game)
    output.mkdir(parents=True, exist_ok=True)
    saves = output / "saves"
    saves.mkdir(exist_ok=True)
    report = {"passed": False, "authored_room_count": len(rooms),
              "linked_room_ids": ids, "checks": []}

    def wait(room, label, timeout=60):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if process.poll() is not None:
                raise RuntimeError(f"ScummVM exited before {label}: {process.returncode}")
            image = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
            image.save(output / f"scummvm-{label}.png")
            if all(close_rgb(image.getpixel(point), MARKERS[room], 8)
                   for point in ((208, 224), (400, 224), (600, 224))):
                report["checks"].append(label)
                return
            time.sleep(.25)
        raise RuntimeError(f"Native room not reached: {room}")

    def travel(origin, destination, label):
        hotspot, = (h for h in rooms[origin].hotspots if h.exit_destination == destination)
        _walk_click(192 + 2 * hotspot.x + hotspot.width,
                    184 + 2 * hotspot.y + hotspot.height)
        _run(["xdotool", "mousemove", "900", "650"])
        wait(destination, label)

    with (output / "scummvm.log").open("w", encoding="utf-8") as log:
        process = subprocess.Popen(
            ["scummvm", f"--path={game.resolve()}", f"--savepath={saves.resolve()}",
             f"--config={(output / 'scummvm.ini').resolve()}", "tentacle"],
            stdout=log, stderr=subprocess.STDOUT,
            env={**os.environ, "SDL_AUDIODRIVER": "dummy"})
        try:
            wait(START, "start")
            time.sleep(2)
            travel(START, PRE_FINAL, "authored-shortcut")
            travel(PRE_FINAL, FINAL, "final-authored-room")
            time.sleep(3)
            wait(FINAL, "goal-still-visible")
            report["passed"] = True
        finally:
            (output / "room-limit-report.json").write_text(
                json.dumps(report, indent=2) + "\n", encoding="utf-8")
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=5)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "author":
        author(Path(sys.argv[2]))
    elif len(sys.argv) == 4:
        replay(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]))
    else:
        raise SystemExit("Usage: author OUTPUT | GAME PROJECT.json EVIDENCE")
