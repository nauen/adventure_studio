"""O07 native replay: two ingredient rooms, a distinct result room and a fourth active room."""
from __future__ import annotations

from dataclasses import replace
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from PIL import ImageGrab

from .scumm_dialogue_probe import _run, _walk_click, color_mask
from .scumm_launch import INVENTORY_REGION, authored_item_center, close_rgb
from .scumm_project import canonical_json, export_document, parse_document
from .studio_project import canonical_studio_project, parse_studio_project
from .studio_sequences import compose_story_project
from .studio_service import add_inventory_recipe, change_puzzle

ROOM_MARKERS = {
    "Garden": (35, 75, 110),
    "Shed": (100, 100, 120),
    "Store": (125, 55, 90),
    "Hall": (50, 105, 155),
    "Laboratory": (120, 70, 180),
}


def author_project(output: Path):
    route = tuple(ROOM_MARKERS)
    items = [
        {"id": item, "name": item, "description": "An inventory item.",
         "scene_id": owner, "role": "pickup", "keep_unreferenced": True}
        for item, owner in (("Wire", "Garden"), ("Wrong", "Garden"), ("Fuse", "Shed"))
    ]
    puzzles = [
        {"id": f"Pass{i}", "title": f"Pass to {target}.", "scene_id": room,
         "requires": ["Wrong"] if target == "Laboratory" else [], "opens_scene_id": target}
        for i, (room, target) in enumerate(zip(route, route[1:]), 1)
    ]
    raw = json.dumps({"format_version": 4, "story": {
        "chapters": [{"id": "Repair", "title": "Repair", "synopsis": "Combine two distant objects."}],
        "scenes": [{"id": room, "chapter_id": "Repair", "title": room,
                    "description": f"The {room}."} for room in route],
        "characters": [], "items": items, "puzzles": puzzles,
        "starting_scene_id": route[0], "final_puzzle_id": "Pass4",
        "recipes": [], "placements": [], "dialogues": [], "dialogue_nodes": [],
        "dialogue_choices": [], "assets": [],
    }})
    raw = add_inventory_recipe(raw, "RepairFuse", "The fuse is repaired.",
                               "Wire", "Fuse", "RepairedFuse", "Repaired fuse",
                               "A working fuse.", "Store").story_json
    raw = change_puzzle(raw, "Pass4", "The laboratory is open.", ("RepairedFuse",)).story_json
    generated = parse_document(compose_story_project(raw))
    # Distinct authored backgrounds are only screenshot markers. Move the
    # final door into the visible viewport; no gameplay scripts are patched.
    rooms = tuple(replace(
        room, authored_background=True, palette=(ROOM_MARKERS[room.name], *room.palette[1:]),
        pixels=bytes(1 if y >= 150 else 0
                     for y in range(room.geometry.room_height)
                     for _ in range(room.geometry.room_width)),
        demo_walk_to_x=None,
        hotspots=tuple(replace(h, x=224, authored_exit_position=True)
                       if room.name == "Hall" and h.exit_destination == "Laboratory" else h
                       for h in room.hotspots))
        for room in generated.rooms)
    saved = canonical_studio_project(raw, canonical_json(replace(generated, rooms=rooms)))
    story, native = parse_studio_project(saved)
    if canonical_studio_project(story, native) != saved:
        raise RuntimeError("Cross-room recipe did not roundtrip through Studio")
    output.mkdir(parents=True, exist_ok=True)
    (output / "cross-room.studio.json").write_text(saved, encoding="utf-8")
    (output / "project.json").write_text(native, encoding="utf-8")
    project = parse_document(native)
    export_document(project, output / "resources")
    return project


def replay(game: Path, project_path: Path, output: Path, reverse: bool):
    project = parse_document(project_path.read_text(encoding="utf-8"))
    rooms = {room.name: room for room in project.rooms}
    inventory = {h.id: (room, h) for room in project.rooms for h in room.hotspots if h.pickup}
    colors = {item: room.palette[h.sprite_pixels[0]] for item, (room, h) in inventory.items()}
    output.mkdir(parents=True, exist_ok=True)
    saves = output / "saves"
    saves.mkdir(exist_ok=True)
    report = {"reverse": reverse, "passed": False}

    def click(x, y):
        _run(["xdotool", "mousemove", str(x), str(y), "sleep", "0.15", "click", "1"], timeout=5)

    def capture(label):
        if process.poll() is not None:
            raise RuntimeError(f"Interpreter exited during {label}: {process.returncode}")
        image = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
        image.save(output / f"scummvm-{label}.png")
        return image

    def wait(label, predicate):
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline:
            image = capture(label)
            if predicate(image):
                return image
            time.sleep(.25)
        raise RuntimeError(f"Native cross-room recipe did not reach {label}")

    def in_room(image, room):
        return close_rgb(image.getpixel((208, 224)), ROOM_MARKERS[room], 8)

    def pixels(image, region, rgb):
        return color_mask(image, region, rgb, 15).histogram()[255]

    def count(image, item):
        return pixels(image, INVENTORY_REGION, colors[item])

    def owned(image, *items):
        return all(count(image, item) >= 40 for item in items)

    def absent(image, *items):
        return all(count(image, item) < 10 for item in items)

    def location(h):
        return 192 + 2 * h.x + h.width, 184 + 2 * h.y + h.height

    def object_region(h):
        return (192 + 2*h.x, 184 + 2*h.y,
                192 + 2*(h.x+h.width), 184 + 2*(h.y+h.height))

    def enter(room, target, label):
        door = next(h for h in rooms[room].hotspots if h.exit_destination == target)
        _walk_click(*location(door))
        wait(label, lambda f: in_room(f, target))
        time.sleep(1)

    def pickup(item):
        room, h = inventory[item]
        wait(item + "-before", lambda f: in_room(f, room.name)
             and absent(f, item) and pixels(f, object_region(h), colors[item]) >= 40)
        click(328, 506)
        time.sleep(.3)
        click(*location(h))
        wait(item + "-picked", lambda f: owned(f, item)
             and pixels(f, object_region(h), colors[item]) < 10)

    def use_inventory(first, second, label):
        wait(label + "-before", lambda f: owned(f, first, second))
        centers = [authored_item_center(output, label + "-before", colors[item], inventory=True)
                   for item in (first, second)]
        click(408, 506)
        time.sleep(.3)
        for center in centers:
            click(*center)
            time.sleep(.3)
        _run(["xdotool", "mousemove", "900", "650"])

    with (output / "scummvm.log").open("w", encoding="utf-8") as log:
        process = subprocess.Popen(
            ["scummvm", f"--path={game.resolve()}", f"--savepath={saves.resolve()}", "tentacle"],
            stdout=log, stderr=subprocess.STDOUT, env={**os.environ, "SDL_AUDIODRIVER": "dummy"})
        try:
            wait("start", lambda f: in_room(f, "Garden"))
            time.sleep(8)
            pickup("Wire")
            pickup("Wrong")
            enter("Garden", "Shed", "shed")
            pickup("Fuse")
            enter("Shed", "Store", "store-before")
            result = inventory["RepairedFuse"][1]
            wait("hidden-before", lambda f: in_room(f, "Store") and absent(f, "RepairedFuse")
                 and pixels(f, object_region(result), colors["RepairedFuse"]) < 10)
            enter("Store", "Hall", "hall")
            use_inventory("Wire", "Wrong", "wrong")
            time.sleep(3)
            wait("wrong-unchanged", lambda f: in_room(f, "Hall")
                 and owned(f, "Wire", "Fuse", "Wrong") and absent(f, "RepairedFuse"))
            order = ("Fuse", "Wire") if reverse else ("Wire", "Fuse")
            use_inventory(*order, "correct")
            wait("combined", lambda f: in_room(f, "Hall") and owned(f, "RepairedFuse", "Wrong")
                 and absent(f, "Wire", "Fuse"))
            report["consumed_once"] = True
            time.sleep(8)
            enter("Hall", "Store", "store-after")
            wait("hidden-after", lambda f: in_room(f, "Store") and owned(f, "RepairedFuse", "Wrong")
                 and absent(f, "Wire", "Fuse") and pixels(f, object_region(result), colors["RepairedFuse"]) < 10)
            enter("Store", "Shed", "shed-after")
            wait("fuse-still-absent", lambda f: absent(f, "Fuse")
                 and pixels(f, object_region(inventory["Fuse"][1]), colors["Fuse"]) < 10)
            enter("Shed", "Garden", "garden-after")
            wait("wire-still-absent", lambda f: owned(f, "RepairedFuse", "Wrong") and absent(f, "Wire")
                 and pixels(f, object_region(inventory["Wire"][1]), colors["Wire"]) < 10)
            enter("Garden", "Shed", "shed-return")
            enter("Shed", "Store", "store-return")
            enter("Store", "Hall", "hall-return")
            wait("ready-use", lambda f: owned(f, "RepairedFuse", "Wrong") and absent(f, "Wire", "Fuse"))
            result_center = authored_item_center(output, "ready-use", colors["RepairedFuse"], inventory=True)
            door = next(h for h in rooms["Hall"].hotspots if h.exit_destination == "Laboratory")
            click(408, 506)
            time.sleep(.3)
            click(*result_center)
            time.sleep(.3)
            click(*location(door))
            wait("door-open", lambda f: in_room(f, "Hall")
                 and pixels(f, (192, 184, 832, 472), (50, 220, 220)) >= 40
                 and owned(f, "RepairedFuse", "Wrong"))
            time.sleep(8)
            door_center = authored_item_center(output, "door-open", (50, 220, 220))
            _walk_click(*door_center)
            wait("goal", lambda f: in_room(f, "Laboratory")
                 and owned(f, "RepairedFuse", "Wrong") and absent(f, "Wire", "Fuse"))
            report.update(passed=True, order=order, wrong_preserved=True,
                          origins_revisited=True, goal_reached=True)
        finally:
            (output / "cross-room-report.json").write_text(json.dumps(report, indent=2) + "\n")
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=5)
    return report


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "author":
        author_project(Path(sys.argv[2]))
    elif len(sys.argv) == 5:
        replay(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4] == "reverse")
    else:
        raise SystemExit("Usage: author OUTPUT | GAME PROJECT.json EVIDENCE forward|reverse")
