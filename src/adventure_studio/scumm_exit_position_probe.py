"""Author room exits and verify real native forward and return transitions."""
import json
from pathlib import Path
import sys

from .scumm_launch import launch_smoke, door_center, colored_item_center, open_door_center, screenshot_frame, scene_pixel, close_rgb
from .scumm_project import export_document, parse_document
from .scumm_toolchain import compile_story_game
from .studio_project import canonical_studio_project, parse_studio_project
from .studio_sequences import author_exit_position, author_exit_connection, author_room_camera_plan, compose_story_project, import_room_background
from .studio_service import add_decoration, change_position


def run(upstream: Path, destination: Path, *, arrival: bool = False) -> dict:
    destination.mkdir(parents=True, exist_ok=True)
    story = (Path(__file__).resolve().parents[2] / "examples" /
             "mini_story_chain.json").read_text(encoding="utf-8")
    raw = compose_story_project(story)
    placements = (("Harbor", "Door", 480, 80), ("Cellar", "Door2", 496, 80),
                  ("Cellar", "Back2", 144, 80), ("Archive", "Back3", 152, 80))
    arrivals = {("Harbor", "Door"): (400, 88), ("Archive", "Back3"): (440, 128)} if arrival else {}
    if arrival:
        raw = author_room_camera_plan(raw, "Cellar", 60, 100, "follow_ego", True)
        placements = tuple((room, hotspot, 320 if hotspot == "Back2" else x, y)
                           for room, hotspot, x, y in placements)
    for room, hotspot, x, y in placements:
        raw = author_exit_position(raw, room, hotspot, x, y, arrival_position=arrivals.get((room, hotspot)))
    saved = destination / "adventure.studio.json"
    saved.write_text(canonical_studio_project(story, raw), encoding="utf-8")
    restored_story, restored = parse_studio_project(saved.read_text(encoding="utf-8"))
    raw = compose_story_project(restored_story, restored)
    document = parse_document(raw)
    for room, hotspot, x, y in placements:
        selected = next(h for r in document.rooms if r.name == room for h in r.hotspots if h.id == hotspot)
        if (selected.x, selected.y, selected.authored_exit_position) != (x, y, True) or selected.arrival_position != arrivals.get((room, hotspot)):
            raise RuntimeError(f"Authored exit position lost on reload: {room}/{hotspot}")
    build = destination / "build"
    build.mkdir(exist_ok=True)
    (build / "project.json").write_text(raw, encoding="utf-8")
    export_document(document, build / "resources")
    game = compile_story_game(build, upstream, destination / "game")
    screenshots = destination / "screenshots"
    launch_smoke(game, screenshots, seconds=8, verify_chain=True)
    report = json.loads((screenshots / "scummvm-chain-report.json").read_text(encoding="utf-8"))
    if (report["room_route"] != ["Harbor", "Cellar", "Archive"]
            or not all(report[key] for key in ("first_door_opened", "intermediate_room_visible",
                                              "second_item_acquired", "second_door_opened",
                                              "goal_reached", "returns_preserved"))):
        raise RuntimeError(f"Authored exits did not preserve native story progression: {report}")
    back_rgb = (160, 230, 55)
    samples = {"Door": door_center(screenshots, "locked-before"),
               "Door2": door_center(screenshots, "chain-arrival"),
               "Back2": colored_item_center(screenshots, "chain-middle-back", back_rgb),
               "Back3": colored_item_center(screenshots, "chain-goal", back_rgb)}
    # The viewport never scrolls vertically; the goal room is exactly one viewport wide.
    if any(abs(y - (184 + 2 * (80 + 8))) > 8 for x, y in samples.values()):
        raise RuntimeError(f"Rendered exit Y does not match the authored position: {samples}")
    if abs(samples["Back3"][0] - (192 + 2 * (152 + 8))) > 8:
        raise RuntimeError(f"Rendered goal exit X does not match the authored position: {samples}")
    report.update(native_authored_exit_positions_verified=True, screen_centers=samples)
    if arrival:
        from PIL import Image
        from statistics import median
        def actor_center(frame):
            with Image.open(screenshot_frame(screenshots, frame)) as source:
                image = source.convert("RGB")
                points = [(x, y) for y in range(288, 470) for x in range(245, 805)
                          if max(image.getpixel((x, y))) < 32]
            if len(points) < 80:
                raise RuntimeError(f"No native actor in {frame}: {len(points)} pixels")
            return median(x for x, y in points), median(y for x, y in points)

        # The first return frame can contain a partial room redraw.
        # The state frame is captured after entry, before any further input;
        # this fixture disables the Cellar entry demo walk.
        measurements = {}
        for frame, expected_x, expected_y, door in (
                ("chain-arrival", 400, 88, door_center),
                ("chain-second-before-pickup", 400, 88, door_center),
                ("chain-middle-state", 440, 128, open_door_center)):
            sx, sy = actor_center(frame)
            door_x, _ = door(screenshots, frame)
            world_x = 504 + (sx - door_x) / 2
            measurements[frame] = {"world_x": world_x, "screen_y": sy, "expected_y": expected_y}
            if abs(world_x - expected_x) > 10:
                raise RuntimeError(f"Native arrival X differs from authored coordinate: {measurements}")
        default_x, default_y = actor_center("chain-goal")
        if abs(default_x - (192 + 2 * 60)) > 20:
            raise RuntimeError(f"Unconfigured goal arrival changed: {(default_x, default_y)}")
        for frame, sample in measurements.items():
            if abs((sample["screen_y"] - default_y) - 2 * (sample["expected_y"] - 100)) > 16:
                raise RuntimeError(f"Native arrival Y differs from authored coordinate: {measurements}")
        report.update(native_authored_arrivals_verified=True, arrival_measurements=measurements,
                      default_goal_actor_center=[default_x, default_y])
    (destination / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def run_connections(upstream: Path, destination: Path) -> dict:
    from PIL import Image

    destination.mkdir(parents=True, exist_ok=True)
    story = (Path(__file__).resolve().parents[2] / "examples" /
             "mini_story_chain.json").read_text(encoding="utf-8")
    for room, object_id in (("Harbor", "Passage"), ("Cellar", "ReturnPassage")):
        story = add_decoration(story, room, object_id, object_id, "A passage.").story_json
        story = change_position(story, object_id, 80, 100).story_json
    raw = compose_story_project(story)
    colors = {"Harbor": (70, 130, 190), "Cellar": (18, 166, 111), "Archive": (120, 70, 180)}
    for room in parse_document(raw).rooms:
        png = destination / f"{room.name}.png"
        Image.new("RGB", (room.geometry.room_width, room.geometry.room_height), colors[room.name]).save(png)
        raw = import_room_background(raw, room.name, str(png))
        raw = author_room_camera_plan(raw, room.name, 60, 100, "follow_ego", True)
    raw = author_exit_connection(raw, "Harbor", "Passage", "Cellar")
    raw = author_exit_connection(raw, "Cellar", "ReturnPassage", "Harbor")
    changed = author_exit_connection(raw, "Harbor", "Passage", "Archive")
    removed = author_exit_connection(changed, "Harbor", "Passage", None)
    measurements = {}
    for variant, project, route in (
            ("created", raw, ("Cellar", "Harbor")),
            ("retargeted", changed, ("Archive",)),
            ("removed", removed, ("Harbor",))):
        folder = destination / variant
        folder.mkdir(exist_ok=True)
        saved = canonical_studio_project(story, project)
        (folder / "adventure.studio.json").write_text(saved, encoding="utf-8")
        restored_story, restored = parse_studio_project(saved)
        project = compose_story_project(restored_story, restored)
        build = folder / "build"
        build.mkdir(exist_ok=True)
        (build / "project.json").write_text(project, encoding="utf-8")
        export_document(parse_document(project), build / "resources")
        game = compile_story_game(build, upstream, folder / "game")
        screenshots = folder / "screenshots"
        clicks = tuple((f"connection-{i}", 368, 400) for i in range(len(route)))
        launch_smoke(game, screenshots, seconds=2, scene_only=True, allow_static_scene=True,
                     scene_walk_clicks=clicks, scene_ready_rgb=colors["Harbor"])
        measurements[variant] = []
        for (label, _, _), expected in zip(clicks, route):
            actual = scene_pixel(screenshots, label)
            measurements[variant].append({"expected_room": expected, "rgb": actual})
            if not close_rgb(actual, colors[expected], tolerance=8):
                raise RuntimeError(f"Native free connection {variant}/{label}: expected {expected}, got {actual}")
    report = {"native_free_connections_verified": True, "measurements": measurements}
    (destination / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def run_player(upstream: Path, destination: Path) -> dict:
    from PIL import Image
    from statistics import median
    from .studio_actors import create_costume, set_ego_costume

    destination.mkdir(parents=True, exist_ok=True)
    story = (Path(__file__).resolve().parents[2] / "examples" / "mini_story_chain.json").read_text()
    story = add_decoration(story, "Harbor", "Passage", "Passage", "A passage.").story_json
    story = change_position(story, "Passage", 140, 100).story_json
    raw = compose_story_project(story)
    colors = {"Harbor": (70, 130, 190), "Cellar": (18, 166, 111), "Archive": (120, 70, 180)}
    for room in parse_document(raw).rooms:
        png = destination / f"{room.name}.png"
        Image.new("RGB", (room.geometry.room_width, room.geometry.room_height), colors[room.name]).save(png)
        raw = import_room_background(raw, room.name, str(png))
        raw = author_room_camera_plan(raw, room.name, 60, 100, "follow_ego", True)
    raw = author_exit_connection(raw, "Harbor", "Passage", "Cellar")
    png = destination / "player.png"
    color = (220, 35, 190)
    Image.new("RGBA", (16, 24), (*color, 255)).save(png)
    raw = set_ego_costume(create_costume(raw, str(png), "StudioPlayerArt", True), "StudioPlayerArt")
    saved = canonical_studio_project(story, raw)
    (destination / "adventure.studio.json").write_text(saved)
    restored_story, restored = parse_studio_project(saved)
    raw = compose_story_project(restored_story, restored)
    doc = parse_document(raw)
    if doc.ego_costume != "StudioPlayerArt":
        raise RuntimeError("Player costume lost on project reload")
    build = destination / "build"
    build.mkdir(exist_ok=True)
    (build / "project.json").write_text(raw)
    export_document(doc, build / "resources")
    game = compile_story_game(build, upstream, destination / "game")
    screenshots = destination / "screenshots"
    launch_smoke(game, screenshots, seconds=2, scene_only=True, allow_static_scene=True,
                 scene_ready_rgb=colors["Harbor"],
                 scene_walk_clicks=(("walked", 412, 384), ("arrived", 488, 400)))
    measurements = {}
    for label, room, expected_x in (("end", "Harbor", 60), ("walked", "Harbor", 110),
                                    ("arrived", "Cellar", 60)):
        with Image.open(screenshot_frame(screenshots, label)) as frame:
            image = frame.convert("RGB")
            points = [(x, y) for y in range(260, 465) for x in range(220, 820)
                      if close_rgb(image.getpixel((x, y)), color, tolerance=8)]
        if len(points) < 100 or not close_rgb(scene_pixel(screenshots, label), colors[room], tolerance=8):
            raise RuntimeError(f"Native player costume missing in {label}: {len(points)} pixels")
        center_x = median(x for x, _ in points)
        if abs(center_x - (192 + 2 * expected_x)) > 20:
            raise RuntimeError(f"Native player position differs in {label}: {center_x}")
        measurements[label] = {"room": room, "pixels": len(points), "center_x": center_x}
    report = {"native_player_costume_verified": True, "measurements": measurements}
    (destination / "report.json").write_text(json.dumps(report, indent=2))
    return report


if __name__ == "__main__":
    print(json.dumps(run(Path(sys.argv[1]), Path(sys.argv[2])), indent=2))
    print(json.dumps(run(Path(sys.argv[1]), Path(sys.argv[2]) / "arrival", arrival=True), indent=2))
    print(json.dumps(run_connections(Path(sys.argv[1]), Path(sys.argv[2]) / "connections"), indent=2))
    print(json.dumps(run_player(Path(sys.argv[1]), Path(sys.argv[2]) / "player"), indent=2))
