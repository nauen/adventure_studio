"""L07 acceptance: a single Studio-authored hub, both native solution orders."""
from dataclasses import replace
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from PIL import ImageGrab
from adventure_studio.scumm_dialogue_probe import _fixed_room_ego_position, _run, _walk_click, color_mask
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


def author(output):
    story, native = parse_studio_project(canonical_studio_project(EXAMPLE.read_text(encoding="utf-8")))
    generated = parse_document(native)
    # Distinct, uniform authored backdrops identify the actual loaded rooms.
    # No generated passage or item position, rule or script is overridden.
    rooms = tuple(replace(
        room, authored_background=True,
        palette=(MARKERS[room.name], *room.palette[1:]),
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
    (output / "hub.studio.json").write_text(saved, encoding="utf-8")
    (output / "project.json").write_text(native, encoding="utf-8")
    export_document(project, output / "resources")


def replay(game, project_path, output, reverse):
    project = parse_document(project_path.read_text(encoding="utf-8"))
    rooms = {r.name: r for r in project.rooms}
    pickups = {h.id: (r, h) for r in project.rooms for h in r.hotspots if h.pickup}
    colors = {key: r.palette[h.sprite_pixels[0]] for key, (r, h) in pickups.items()}
    door = next(h for h in rooms["Hub"].hotspots if h.exit_destination == "Goal")
    closed_rgb = rooms["Hub"].palette[door.sprite_pixels[0]]
    open_rgb = rooms["Hub"].palette[door.open_sprite_pixels[0]]
    order = ("RightKey", "LeftKey") if reverse else ("LeftKey", "RightKey")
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
        return all(close_rgb(image.getpixel(point), MARKERS[name], 8)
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

    def enter(room, target, label, owned):
        passage, = [h for h in rooms[room].hotspots if h.exit_destination == target]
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

    def use_key(key, label, owned):
        wait(label, lambda f: in_room(f, "Hub") and inventory_matches(f, owned))
        icon = authored_item_center(output, label, colors[key], inventory=True)
        click(408, 506)
        time.sleep(.3)
        click(*icon)
        time.sleep(.3)
        click(*center(door))
        park_cursor()

    with (output / "scummvm.log").open("w", encoding="utf-8") as log:
        process = subprocess.Popen(
            ["scummvm", f"--path={game.resolve()}", f"--savepath={saves.resolve()}", "tentacle"],
            stdout=log, stderr=subprocess.STDOUT, env={**os.environ, "SDL_AUDIODRIVER": "dummy"})
        try:
            owned = set()
            wait("start", lambda f: in_room(f, "Hub") and door_state(f, False)
                 and inventory_matches(f, owned), 60)
            time.sleep(3)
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
            (output / "hub-report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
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
    elif len(sys.argv) == 5 and sys.argv[4] in ("forward", "reverse"):
        replay(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4] == "reverse")
    else:
        raise SystemExit("Usage: author OUTPUT | GAME PROJECT.json EVIDENCE forward|reverse")
