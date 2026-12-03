"""L07 acceptance: a single Studio-authored hub, both native solution orders."""
from dataclasses import replace
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from PIL import ImageGrab
from adventure_studio.scumm_dialogue_probe import (
    _fixed_room_ego_position, _run, _walk_click, color_mask,
    _manual_save_paths, _new_manual_save,
)
from adventure_studio.scumm_save_load_probe import (
    open_native_global_menu, verify_global_menu_ready, verify_save_menu_open,
    verify_no_original_menu_behind_gmm,
)
from adventure_studio.scumm_launch import INVENTORY_REGION, authored_item_center, close_rgb
from adventure_studio.scumm_project import canonical_json, export_document, parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project

EXAMPLE = Path(__file__).resolve().parents[1] / "examples/room_graph_hub_story.json"
MARKERS = {
    "Hub": (35, 75, 110),
    "LeftRoom": (100, 100, 120),
    "RightRoom": (125, 55, 90),
    "Goal": (120, 70, 180),
}


CYCLE_EXAMPLE = EXAMPLE.with_name("room_graph_cycle_story.json")
CYCLE_MARKERS = {**MARKERS, "West": (100, 100, 120), "East": (125, 55, 90), "Shared": (70, 95, 135)}


def author(output, cycle=False):
    story, native = parse_studio_project(canonical_studio_project((CYCLE_EXAMPLE if cycle else EXAMPLE).read_text(encoding="utf-8")))
    generated = parse_document(native)
    # Distinct, uniform authored backdrops identify the actual loaded rooms.
    # No generated passage or item position, rule or script is overridden.
    rooms = tuple(replace(
        room, authored_background=True,
        palette=((CYCLE_MARKERS if cycle else MARKERS)[room.name], *room.palette[1:]),
        pixels=bytes(1 if y >= 150 else 0
                     for y in range(room.geometry.room_height)
                     for _ in range(room.geometry.room_width)),
        demo_walk_to_x=None,
    ) for room in generated.rooms)
    saved = canonical_studio_project(story, canonical_json(replace(generated, rooms=rooms)))
    story, native = parse_studio_project(saved)
    if canonical_studio_project(story, native) != saved:
        raise RuntimeError("Hub Studio project failed roundtrip")
    project = parse_document(native)
    for before, after in zip(generated.rooms, project.rooms):
        if before.hotspots != after.hotspots or before.use_rules != after.use_rules:
            raise RuntimeError("Replay must use unmodified generated interactions")
    output.mkdir(parents=True, exist_ok=True)
    (output / ("cycle.studio.json" if cycle else "hub.studio.json")).write_text(saved, encoding="utf-8")
    (output / "project.json").write_text(native, encoding="utf-8")
    export_document(project, output / "resources")


def replay(game, project_path, output, reverse, cycle=False):
    project = parse_document(project_path.read_text(encoding="utf-8"))
    rooms = {r.name: r for r in project.rooms}
    pickups = {h.id: (r, h) for r in project.rooms for h in r.hotspots if h.pickup}
    colors = {key: r.palette[h.sprite_pixels[0]] for key, (r, h) in pickups.items()}
    door = next(h for h in rooms["Hub"].hotspots if h.exit_destination == "Goal")
    closed_rgb = rooms["Hub"].palette[door.sprite_pixels[0]]
    open_rgb = rooms["Hub"].palette[door.open_sprite_pixels[0]]
    order = (("East", "West") if reverse else ("West", "East")) if cycle else (("RightKey", "LeftKey") if reverse else ("LeftKey", "RightKey"))
    output.mkdir(parents=True, exist_ok=True)
    saves = output / "saves"
    saves.mkdir(exist_ok=True)
    report = {"passed": False, "order": order, "checks": []}

    def click(x, y):
        _run(["xdotool", "mousemove", str(x), str(y), "sleep", "0.15", "click", "1"], timeout=5)

    def park_cursor():
        # The black native crosshair must not be counted as Ego's silhouette
        # or obscure the door-state marker after an actual click.
        _run(["xdotool", "mousemove", "900", "650"])

    def walk_click(x, y):
        _walk_click(x, y)
        park_cursor()

    def center(h):
        return 192 + 2*h.x + h.width, 184 + 2*h.y + h.height

    def region(h):
        return (192 + 2*h.x, 184 + 2*h.y,
                192 + 2*(h.x+h.width), 184 + 2*(h.y+h.height))

    def capture(label):
        if process.poll() is not None:
            raise RuntimeError(f"Interpreter exited during {label}: {process.returncode}")
        image = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
        image.save(output / f"scummvm-{label}.png")
        return image

    def wait(label, predicate, seconds=30):
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            image = capture(label)
            if predicate(image):
                report["checks"].append(label)
                return image
            time.sleep(.25)
        raise RuntimeError(f"Native hub did not reach {label}")

    def in_room(image, name):
        return all(close_rgb(image.getpixel(point), (CYCLE_MARKERS if cycle else MARKERS)[name], 8)
                   for point in ((208, 224), (400, 224), (600, 224)))

    def pixels(image, area, rgb):
        return color_mask(image, area, rgb, 15).histogram()[255]

    def inventory_matches(image, owned):
        return all(pixels(image, INVENTORY_REGION, rgb) >= 40 if key in owned
                   else pixels(image, INVENTORY_REGION, rgb) < 10
                   for key, rgb in colors.items())

    def ego_at(label, x, y):
        actual_x, actual_y = _fixed_room_ego_position(output / f"scummvm-{label}.png")
        return (actual_x is not None and actual_y is not None
                and abs(actual_x - x) <= 12 and abs(actual_y - y) <= 12)

    def clear_foreground(room, label):
        walk_click(192 + 2*72, 184 + 2*112)
        wait(label, lambda f: in_room(f, room) and ego_at(label, 72, 112))

    def door_state(image, opened):
        present, absent = (open_rgb, closed_rgb) if opened else (closed_rgb, open_rgb)
        return (pixels(image, region(door), present) >= 50
                and pixels(image, region(door), absent) < 10)

    def enter(room, target, label, owned, passage_id=None):
        passage, = [h for h in rooms[room].hotspots if h.exit_destination == target
                    and (passage_id is None or h.id == passage_id)]
        walk_click(*center(passage))
        wait(label, lambda f: in_room(f, target) and inventory_matches(f, owned))
        time.sleep(1)

    def deny(label, owned):
        walk_click(*center(door))
        approached = label + "-approached"
        wait(approached, lambda f: in_room(f, "Hub") and ego_at(approached, door.x, door.y))
        time.sleep(3)
        if not in_room(capture(label + "-settled"), "Hub"):
            raise RuntimeError("Goal entered before both keys were acquired")
        clear_foreground("Hub", label + "-cleared")
        wait(label, lambda f: in_room(f, "Hub") and door_state(f, False)
             and inventory_matches(f, owned))

    def use_key(key, label, owned, room="Hub", target=None):
        wait(label, lambda f: in_room(f, room) and inventory_matches(f, owned))
        icon = authored_item_center(output, label, colors[key], inventory=True)
        click(408, 506)
        time.sleep(.3)
        click(*icon)
        time.sleep(.3)
        click(*center(target if target is not None else door))
        park_cursor()

    def stop():
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)

    def save_reload(owned):
        nonlocal process
        before = _manual_save_paths(saves)
        time.sleep(3)
        ready = lambda f: in_room(f, "Shared") and inventory_matches(f, owned)
        wait("cycle-save-ready", ready)
        open_native_global_menu()
        time.sleep(2)
        capture("cycle-save-menu")
        menu = output / "scummvm-cycle-save-menu.png"
        verify_global_menu_ready(menu)
        verify_no_original_menu_behind_gmm(menu)
        verify_save_menu_open(output / "scummvm-cycle-save-ready.png", menu)
        click(512, 367)
        time.sleep(2)
        capture("cycle-save-picker")
        verify_save_menu_open(menu, output / "scummvm-cycle-save-picker.png")
        click(298, 285)
        time.sleep(2)
        _run(["xdotool", "type", "--clearmodifiers", "--delay", "60", "Cycle partial route"], timeout=15)
        click(618, 414)
        park_cursor()
        wait("cycle-saved", lambda f: _new_manual_save(saves, before) is not None and ready(f))
        slot = _new_manual_save(saves, before)
        if slot is None:
            raise RuntimeError("Missing new native cycle save")
        digest = hashlib.sha256(slot.read_bytes()).hexdigest()
        stop()
        process = subprocess.Popen([*args, f"--save-slot={int(slot.suffix[2:])}", "tentacle"],
                                   stdout=log, stderr=subprocess.STDOUT, env=environment)
        wait("cycle-loaded", ready, 75)
        time.sleep(2)
        if hashlib.sha256(slot.read_bytes()).hexdigest() != digest:
            raise RuntimeError("Native cycle save changed during reload")
        report["save_slot"] = slot.name
        report["save_sha256"] = digest
        report["fresh_interpreter_reload"] = True

    def cycle_replay(owned):
        def hotspot(room, identifier):
            return next(h for h in rooms[room].hotspots if h.id == identifier)

        def travel(room, target, identifier, label):
            enter(room, target, label, owned, identifier)

        def blocked(room, identifier, label):
            passage = hotspot(room, identifier)
            walk_click(*center(passage))
            approached = label + "-approached"
            wait(approached, lambda f: in_room(f, room)
                 and ego_at(approached, passage.x, passage.y))
            time.sleep(3)
            wait(label, lambda f: in_room(f, room) and inventory_matches(f, owned))

        def pickup(key):
            room, item = pickups[key]
            wait(key + "-visible", lambda f: in_room(f, room.name)
                 and pixels(f, region(item), colors[key]) >= 50)
            click(328, 506)
            time.sleep(.3)
            click(*center(item))
            park_cursor()
            owned.add(key)
            wait(key + "-picked", lambda f: inventory_matches(f, owned))
            clear_foreground(room.name, key + "-cleared")
            wait(key + "-hidden", lambda f: pixels(f, region(item), colors[key]) < 10)

        def unlock(room, identifier, key, label):
            target = hotspot(room, identifier)
            use_key(key, label + "-use", owned, room, target)
            time.sleep(8)
            clear_foreground(room, label + "-cleared")
            palette = rooms[room].palette
            wait(label, lambda f: in_room(f, room) and inventory_matches(f, owned)
                 and pixels(f, region(target), palette[target.open_sprite_pixels[0]]) >= 50
                 and pixels(f, region(target), palette[target.sprite_pixels[0]]) < 10)

        travel("Hub", "Shared", "DoorRouteSharedWay", "shared-first")
        blocked("Shared", "BackRouteWestJoin", "unvisited-west-denied")
        blocked("Shared", "BackRouteEastJoin", "unvisited-east-denied")
        travel("Shared", "Hub", "BackRouteSharedWay", "initial-return")
        pickup("HubKey")
        for index, wing in enumerate(order):
            unlock("Hub", "DoorRoute" + wing + "Gate", "HubKey", wing + "-gate-open")
            travel("Hub", wing, "DoorRoute" + wing + "Gate", wing + "-entered")
            pickup(wing + "Key")
            if wing == "East":
                unlock("East", "DoorRouteEastJoin", "EastKey", "east-join-open")
            travel(wing, "Shared", "DoorRoute" + wing + "Join", wing + "-shared")
            if index == 0:
                other = order[1]
                blocked("Shared", "BackRoute" + other + "Join", other + "-still-denied")
                save_reload(owned)
                blocked("Shared", "BackRoute" + other + "Join", other + "-denied-after-load")
            travel("Shared", wing, "BackRoute" + wing + "Join", wing + "-authorized-return")
            travel(wing, "Shared", "DoorRoute" + wing + "Join", wing + "-shared-again")
            travel("Shared", "Hub", "DoorRouteSharedCycle", wing + "-explicit-cycle")
            travel("Hub", "Shared", "BackRouteSharedCycle", wing + "-reverse-cycle")
            travel("Shared", wing, "BackRoute" + wing + "Join", wing + "-persistent-return")
            travel(wing, "Hub", "BackRoute" + wing + "Gate", wing + "-hub-return")
        # A reverse traversal must remain available after visiting the other wing.
        travel("Hub", "Shared", "DoorRouteSharedWay", "shared-revisit")
        for wing in order:
            travel("Shared", wing, "BackRoute" + wing + "Join", wing + "-later-return")
            travel(wing, "Shared", "DoorRoute" + wing + "Join", wing + "-later-shared")
        travel("Shared", "Hub", "BackRouteSharedWay", "final-hub")
        unlock("Hub", "DoorRouteFinish", "WestKey", "final-open")
        travel("Hub", "Goal", "DoorRouteFinish", "goal")

    args = ["scummvm", f"--path={game.resolve()}", f"--savepath={saves.resolve()}",
            f"--config={(output / 'scummvm.ini').resolve()}"]
    environment = {**os.environ, "SDL_AUDIODRIVER": "dummy"}
    with (output / "scummvm.log").open("w", encoding="utf-8") as log:
        process = subprocess.Popen([*args, "tentacle"], stdout=log,
                                   stderr=subprocess.STDOUT, env=environment)
        try:
            owned = set()
            wait("start", lambda f: in_room(f, "Hub") and door_state(f, False)
                 and inventory_matches(f, owned), 60)
            time.sleep(3)
            if cycle:
                cycle_replay(owned)
                report["passed"] = True
                return
            deny("no-keys", owned)
            for key in order:
                room, item = pickups[key]
                enter("Hub", room.name, key + "-room", owned)
                wait(key + "-visible", lambda f: in_room(f, room.name)
                     and inventory_matches(f, owned)
                     and pixels(f, region(item), colors[key]) >= 50)
                click(328, 506)
                time.sleep(.3)
                click(*center(item))
                owned.add(key)
                wait(key + "-picked", lambda f: inventory_matches(f, owned))
                clear_foreground(room.name, key + "-cleared")
                wait(key + "-hidden", lambda f: pixels(f, region(item), colors[key]) < 10)
                enter(room.name, "Hub", key + "-return", owned)
                if len(owned) == 1:
                    use_key(key, "one-key-use", owned)
                    wait("one-key-use-approached", lambda f: in_room(f, "Hub")
                         and ego_at("one-key-use-approached", door.x, door.y))
                    time.sleep(8)
                    clear_foreground("Hub", "one-key-use-cleared")
                    wait("one-key-use-denied", lambda f: in_room(f, "Hub")
                         and door_state(f, False) and inventory_matches(f, owned))
                    deny("one-key-walk", owned)
            use_key("LeftKey", "both-keys-use", owned)
            time.sleep(8)
            clear_foreground("Hub", "both-keys-cleared")
            wait("unlocked", lambda f: in_room(f, "Hub") and door_state(f, True)
                 and inventory_matches(f, owned))
            # Both original resources must remain absent and the lock must
            # stay open across actual room transitions.
            for key in order:
                room, item = pickups[key]
                enter("Hub", room.name, key + "-revisit", owned)
                wait(key + "-still-hidden", lambda f: pixels(f, region(item), colors[key]) < 10)
                enter(room.name, "Hub", key + "-revisit-return", owned)
                wait(key + "-door-still-open", lambda f: door_state(f, True)
                     and inventory_matches(f, owned))
            enter("Hub", "Goal", "goal", owned)
            report["passed"] = True
        finally:
            (output / ("cycle-report.json" if cycle else "hub-report.json")).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
            stop()


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] in ("author", "author-cycle"):
        author(Path(sys.argv[2]), sys.argv[1] == "author-cycle")
    elif len(sys.argv) == 5 and sys.argv[4] in ("forward", "reverse", "cycle-forward", "cycle-reverse"):
        replay(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]),
               sys.argv[4].endswith("reverse"), sys.argv[4].startswith("cycle-"))
    else:
        raise SystemExit("Usage: author|author-cycle OUTPUT | GAME PROJECT.json EVIDENCE forward|reverse|cycle-forward|cycle-reverse")
