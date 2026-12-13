"""Real ScummVM visibility/input gate for the bounded choice-object prototype.

Requires xvfb-run, xdotool, xwd, ImageMagick, ScummVM. The SCUMM gameplay
fixture is generated independently via dialogue_demo --choices.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from .scumm_launch import (close_rgb, count_color_pixels, parse_key_bounds, scene_pixel,
                           colored_item_pixels, authored_item_center, door_center,
                           door_pixels, open_door_center, inventory_slot_marker_pixels,
                           inventory_marker_pixels, scene_marker_pixels, door_state_pixels)


ACTOR_RGB = (120, 70, 180)
ANSWER_RGB = (225, 80, 180)
_CROP = "640x288+192+184"


def detect_answer_transition(before: int, displayed: int, dismissed: int) -> bool:
    """Separate unshown, shown and dismissed states; no guessed outcome."""
    if any(type(x) is not int or x < 0 for x in (before, displayed, dismissed)):
        raise ValueError("Invalid answer pixel counts")
    return before < 10 and displayed >= 50 and dismissed < 10


def initial_dialogue_ready(scene_visible: bool, actor_pixels: int, answer_pixels: int) -> bool:
    """Wait for the actor as well as the backdrop before attempting input."""
    return scene_visible and actor_pixels >= 40 and answer_pixels < 10


def detect_gesture_return(peak_pixels: int, after_pixels: list[int]) -> bool:
    """Require transient gesture pixels above a stable, nonzero stand baseline."""
    if (type(peak_pixels) is not int or peak_pixels < 0 or len(after_pixels) != 6
        or any(type(value) is not int or value < 0 for value in after_pixels)):
        raise ValueError("Invalid gesture pixel measurements")
    return len(set(after_pixels)) == 1 and peak_pixels - after_pixels[0] >= 16


def _run(command: list[str], timeout: int = 10) -> str:
    result = subprocess.run(command, capture_output=True, text=True, timeout=timeout, check=False)
    if result.returncode:
        raise RuntimeError(f"Command failed: {command[0]}: {result.stderr[:300]}")
    return result.stdout


def validate_lighthouse_inventory_colors(project, recipe: dict,
                                         reward_rgb: tuple[int, int, int],
                                         note_rgb: tuple[int, int, int],
                                         additional_markers=()) -> dict[str, tuple[int, int, int]]:
    """Guard the Lighthouse probe's RGB markers against ambiguous exported art.

    Only actual used colors count: unused palette slots are harmless. The
    inventory strip is measured in every room; whole-scene item measurements
    occur only for reward/note in Harbor and recipe items in Workshop.
    This is a fixture contract, not a restriction on general game exports.
    """
    markers = {"WorkshopKey": reward_rgb, "HarborNote": note_rgb, **dict(additional_markers)}
    recipe_ids = []
    for item in (*recipe["ingredients"], recipe["result"]):
        item_id = item["item_id"]
        markers[item_id] = tuple(item["rgb"])
        recipe_ids.append(item_id)
    if set(recipe_ids) != {"Wire", "BrokenFuse", "RepairedFuse"} or len(recipe_ids) != 3:
        raise ValueError("Invalid Lighthouse recipe color markers")
    inventory = {h.id: (room, h) for room in project.rooms for h in room.hotspots if h.pickup}
    for item_id, rgb in markers.items():
        room, hotspot = inventory[item_id]
        if (hotspot.sprite_pixels is None
                or room.palette[hotspot.sprite_pixels[0]] != rgb):
            raise ValueError(f"Lighthouse marker differs from exported sprite: {item_id}")

    def conflicting(colors, rgb):
        # The probe accepts +/-15 per channel. Disjoint tolerance cubes
        # also account for native palette rounding near the expected color.
        return any(close_rgb(color, rgb, tolerance=30) for color in colors)

    def colors(room, pixels):
        return {room.palette[index] for index in set(pixels or b"")}

    for item_id, rgb in markers.items():
        for other_id, (room, hotspot) in inventory.items():
            if other_id != item_id and conflicting(colors(room, hotspot.sprite_pixels), rgb):
                raise ValueError(f"Lighthouse inventory {other_id} conflicts with marker {item_id}")
        owner, _ = inventory[item_id]
        if owner.name not in ("Harbor", "Workshop"):
            raise ValueError(f"Unexpected Lighthouse marker room: {item_id}")
        if conflicting(colors(owner, owner.pixels), rgb):
            raise ValueError(f"Lighthouse {owner.name} background conflicts with marker {item_id}")
        # inject_actor_talk_bindings hides the legacy sprite on entry
        # (state 0 and untouchable class). Its palette is not visible evidence.
        hidden_talk_objects = {actor.talk_hotspot for actor in project.actors
                               if actor.room == owner.name and actor.talk_hotspot is not None}
        for hotspot in owner.hotspots:
            if hotspot.id == item_id or hotspot.id in hidden_talk_objects:
                continue
            used = set()
            for pixels in (hotspot.sprite_pixels, hotspot.open_sprite_pixels,
                           hotspot.third_sprite_pixels):
                used.update(colors(owner, pixels))
            if conflicting(used, rgb):
                raise ValueError(f"Lighthouse {owner.name}/{hotspot.id} conflicts with marker {item_id}")
    return markers


def _manual_save_paths(directory: Path) -> set[Path]:
    """Native SCUMM manual slots (exclude autosave 00 and temporary saves)."""
    return {path for path in directory.iterdir()
            if path.is_file() and re.fullmatch(r"tentacle\.s(?:0[1-9]|[1-9][0-9])", path.name)}


def _new_manual_save(directory: Path, before: set[Path]) -> Path | None:
    created = [path for path in _manual_save_paths(directory) - before
               if path.stat().st_size > 0]
    if len(created) > 1:
        raise RuntimeError("Native save created multiple manual slots")
    return created[0] if created else None


def _capture(directory: Path, label: str) -> None:
    xwd = directory / f"dialogue-{label}.xwd"
    _run(["xwd", "-root", "-silent", "-out", str(xwd)])
    _run(["convert", str(xwd), str(directory / f"scummvm-{label}.png")])
    xwd.unlink()


def _color_count(directory: Path, label: str, rgb: tuple[int, int, int]) -> int:
    frame = directory / f"scummvm-{label}.png"
    histogram = _run(["convert", str(frame), "-crop", _CROP, "+repage",
                      "-format", "%c", "histogram:info:"])
    return count_color_pixels(histogram, rgb)


def _answer_row_counts(directory: Path, label: str, y: int) -> tuple[tuple[int, int], ...]:
    """Measure the two authored answer slots, not the matching speech color.

    The fixture's 16x16 sprites have a magenta border and yellow center.
    The second row overlaps the NPC's Y range, so crop by X as well.
    """
    from PIL import Image

    top = 184 + y * 2
    bottom = min(top + 32, 472)
    with Image.open(directory / f"scummvm-{label}.png") as source:
        if source.width < 832 or source.height < 472:
            raise ValueError("Screenshot does not contain the native dialogue viewport")
        counts = []
        for x in (672, 720):
            pixels = list(source.crop((x, top, x + 32, bottom)).convert("RGB").getdata())
            counts.append((sum(close_rgb(pixel, ANSWER_RGB, 15) for pixel in pixels),
                           sum(close_rgb(pixel, (255, 220, 75), 15) for pixel in pixels)))
        return tuple(counts)


def _answer_row_visible(counts: tuple[tuple[int, int], ...]) -> bool:
    return all(border >= 50 and center >= 50 for border, center in counts)


def _color_center(directory: Path, label: str, rgb: tuple[int, int, int]) -> tuple[int, int]:
    frame = directory / f"scummvm-{label}.png"
    color = "#" + "".join(f"{value:02X}" for value in rgb)
    bounds = _run(["convert", str(frame), "-crop", _CROP, "+repage",
                   "-fuzz", "8%", "-fill", "white", "-opaque", color,
                   "-fill", "black", "+opaque", "white", "-trim",
                   "-format", "%wx%h%O", "info:"])
    return parse_key_bounds(bounds)


def _bound_actor_measure(directory: Path, label: str, rgb: tuple[int, int, int],
                         region: tuple[int, int, int, int]) -> tuple[int, tuple[int, int] | None]:
    """Measure only the authored NPC's separated body region, not Ego's palette."""
    from PIL import Image
    with Image.open(directory / f"scummvm-{label}.png") as image:
        pixels = image.convert("RGB")
        points = [(x, y) for y in range(region[1], region[3])
                  for x in range(region[0], region[2])
                  if close_rgb(pixels.getpixel((x, y)), rgb, 20)]
    if not points:
        return 0, None
    xs, ys = zip(*points)
    return len(points), ((min(xs) + max(xs)) // 2, (min(ys) + max(ys)) // 2)


def color_mask(image, region, rgb, tolerance):
    """Exact channel-wise close_rgb predicate, evaluated in Pillow's C loops."""
    from PIL import ImageChops
    channels = image.crop(region).convert("RGB").split()
    masks = [channel.point([255 if abs(value - expected) <= tolerance else 0
                            for value in range(256)])
             for channel, expected in zip(channels, rgb)]
    return ImageChops.multiply(ImageChops.multiply(masks[0], masks[1]), masks[2])


def actor_color_component(image, region, rgb, tolerance=20):
    """Measure the largest connected body-color component, not remote Ego ink."""
    mask = color_mask(image, region, rgb, tolerance)
    bounds = mask.getbbox()
    if bounds is None:
        return 0, None
    crop = mask.crop(bounds)
    points = {(i % crop.width + bounds[0] + region[0],
               i // crop.width + bounds[1] + region[1])
              for i, pixel in enumerate(crop.getdata()) if pixel}
    best = []
    tied = False
    while points:
        pending = [points.pop()]
        component = []
        while pending:
            x, y = pending.pop()
            component.append((x, y))
            for neighbor in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                if neighbor in points:
                    points.remove(neighbor)
                    pending.append(neighbor)
        if len(component) > len(best):
            best, tied = component, False
        elif len(component) == len(best):
            tied = True
    if not best or tied:
        return len(best), None
    xs, ys = zip(*best)
    return len(best), ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2)


def _actor_body_measure(directory, label, rgb, region):
    from PIL import Image

    with Image.open(directory / f"scummvm-{label}.png") as image:
        count, center = actor_color_component(image, region, rgb)
        return count, None if center is None else tuple(int(v) for v in center)


def _lighthouse_dialogue_actor_center(directory, label, rgb, region):
    count, center = _actor_body_measure(directory, label, rgb, region)
    return center if count >= 1200 else None


def verify_workshop_scale_profile(far: int, near: int, profile: str) -> None:
    """Compare visible silhouette area at settled Y95 and Y135."""
    if profile not in ("perspective", "fixed"):
        raise ValueError("Unknown Workshop scale observation profile")
    if min(far, near) < 80:
        raise RuntimeError(f"Ego is not sufficiently visible in each scale sample: far={far}, near={near}")
    if profile == "perspective" and near < far * 1.65:
        raise RuntimeError(f"Imported SCAL did not visibly grow Ego: far={far}, near={near}")
    if profile == "fixed" and not 0.8 <= near / far <= 1.25:
        raise RuntimeError(f"The supposedly fixed scale changed with depth: far={far}, near={near}")


def _fixed_room_ego_position(frame: Path, *, bottom: int = 470) -> tuple[float | None, float | None]:
    """Measure the silhouette's median X and lowest pixel in room coordinates."""
    from PIL import Image
    from statistics import median

    # As in the native exit-position probe, the default Ego has near-black
    # pixels. The authored workshop/machine backgrounds and object sprites do not.
    with Image.open(frame) as source:
        image = source.convert("RGB")
        points = [(x, y) for y in range(288, bottom) for x in range(192, 832)
                  if max(image.getpixel((x, y))) < 32]
    if len(points) < 80:
        return None, None
    return ((median(x for x, _ in points) - 192) / 2,
            (max(y for _, y in points) - 184) / 2)


def _workshop_exchange_pose(frame: Path, expected_x: int) -> tuple[int, float | None, float | None]:
    """Measure Ego in the black-free Workshop corridor, including small near-80 scales."""
    from PIL import Image
    from statistics import median

    # Use the known click column rather than counting black pixels anywhere
    # on the screen. The far-away actor can have fewer than the ordinary
    # fixed-room detector's 80 pixels even after reaching the target.
    start = 192 + 2 * (expected_x - 20)
    end = 192 + 2 * (expected_x + 20)
    with Image.open(frame) as source:
        image = source.convert("RGB")
        points = [(x, y) for y in range(288, 470) for x in range(start, end)
                  if max(image.getpixel((x, y))) < 32]
    if len(points) < 32:
        return len(points), None, None
    return (len(points), (median(x for x, _ in points) - 192) / 2,
            (max(y for _, y in points) - 184) / 2)


def _fixed_room_ego_x(frame: Path) -> float | None:
    return _fixed_room_ego_position(frame)[0]


def lighthouse_switch_arrived(frame: Path, position: tuple[int, int]) -> bool:
    # The LanternRoom background has no near-black scenery. The ordinary
    # native walk-to-object must finish before an unchanged lamp proves denial.
    x, y = _fixed_room_ego_position(frame)
    return x is not None and y is not None and abs(x - position[0]) <= 10 and abs(y - position[1]) <= 8


def _lantern_ego_measure(frame: Path) -> tuple[int, float | None, float | None]:
    """Full costume area, horizontal center and lowest pixel in room coordinates.

    The authored left wall and floor are uniform across each row. Compare
    the isolated walking lane to its unobstructed reference pixel in the
    same row, including all costume colors but excluding wall, floor and UI.
    """
    from PIL import Image
    from statistics import median

    with Image.open(frame) as source:
        image = source.convert("RGB")
        points = [(x, y) for y in range(184, 472) for x in range(280, 424)
                  if image.getpixel((x, y)) != image.getpixel((208, y))]
    if not points:
        return 0, None, None
    return (len(points), (median(x for x, _ in points) - 192) / 2,
            (max(y for _, y in points) - 184) / 2)


def _speech_ink(frame: Path, rgb=(0, 0, 0), *, bottom: int = 344) -> set[tuple[int, int]]:
    """Black glyphs above the actors, including wrapped speech at authored Y100.

    The dialogue fixtures use a solid blue background. The native viewport
    begins at (192,184); the actors and Ego occupy the lower part. In
    particular the Witness's four-line caption ends at Y337, before Ego's
    silhouette begins. Do not count the actors or verb bar as speech.
    """
    from PIL import Image
    with Image.open(frame) as source:
        if source.width < 832 or source.height < bottom:
            raise ValueError("Screenshot does not contain the native speech viewport")
        region = source.crop((192, 184, 832, bottom)).convert("RGB")
        return {(192 + i % region.width, 184 + i // region.width)
                for i, pixel in enumerate(region.getdata())
                if close_rgb(pixel, rgb, 10)}


def professor_caption_color(rooms, marker):
    """Match the actual room background at screen (208,224), world (8,20)."""
    candidates = [room for room in rooms
                  if close_rgb(marker, room.palette[room.pixels[20 * room.geometry.room_width + 8]], 10)]
    if len(candidates) != 1:
        raise ValueError(f"Unknown Professor caption room marker: {marker}")
    palette = candidates[0].palette
    # Export pads unused palette entries with black.
    return palette[15] if len(palette) > 15 else (0, 0, 0)


def _professor_speech_ink(frame: Path, npc_rgb=None) -> set[tuple[int, int]]:
    """Ego uses magenta; the NPC initActor default is room palette index 15."""
    ink = _speech_ink(frame, (230, 80, 180))
    if npc_rgb is not None:
        ink |= _speech_ink(frame, npc_rgb)
    return ink


def professor_laboratory_visible(frame: Path) -> bool:
    """Identify the authored unobstructed upper-left wall, not Ego's walking lane."""
    from PIL import Image
    with Image.open(frame) as source:
        image = source.convert("RGB")
        return close_rgb(image.getpixel((208, 224)), (110, 145, 100), 8)


def archive_caption_ink(ink: set[tuple[int, int]]) -> set[tuple[int, int]]:
    """Archive NPC speech is above the Ego walk silhouette at Y330+."""
    return {(x, y) for x, y in ink if y < 328}


def lighthouse_legacy_marker_pixels(frame: Path, harbor) -> int:
    """Measure the former NPC sprite at its actual visible world position.

    The authored door's full 16x16 color border supplies a camera anchor,
    including in the scrolling Harbor. Purple GUI/scene pixels elsewhere
    are not evidence of the retired NPC. Fail closed if its expected
    rectangle cannot be seen in full or the anchor is ambiguous.
    """
    from PIL import Image, ImageChops

    door = next(h for h in harbor.hotspots if h.id == "Door")
    npc = next(h for h in harbor.hotspots if h.id == "HarborMaster")
    viewport = (192, 184, 832, 472)
    with Image.open(frame) as source:
        image = source.convert("RGB")
        closed = color_mask(image, viewport, (60, 220, 90), 15)
        opened = color_mask(image, viewport, (50, 220, 220), 15)
        bounds = ImageChops.lighter(closed, opened).getbbox()
        if (bounds is None or bounds[2] - bounds[0] != door.width * 2
                or bounds[3] - bounds[1] != door.height * 2
                or bounds[1] != door.y * 2):
            raise ValueError("Lighthouse door marker does not establish a unique camera anchor")
        left = viewport[0] + bounds[0] + (npc.x - door.x) * 2
        top = viewport[1] + npc.y * 2
        region = (left, top, left + npc.width * 2, top + npc.height * 2)
        if not (viewport[0] <= region[0] < region[2] <= viewport[2]
                and viewport[1] <= region[1] < region[3] <= viewport[3]):
            raise ValueError("Lighthouse former NPC marker is outside the visible viewport")
        return color_mask(image, region, ACTOR_RGB, 15).histogram()[255]


def lighthouse_caption_ink(frame: Path, harbor) -> set[tuple[int, int]]:
    # Native initActor uses palette index 15, which is not black for an
    # authored room. Subtract the caller's pre-dialogue baseline.
    color = harbor.palette[15] if len(harbor.palette) > 15 else (0, 0, 0)
    # Lighthouse Harbor has a four-line pre-light caption ending at
    # Y397 in the native 2x viewport. The generic dialogue crop at Y344
    # truncates it and invalidates the shorter-success-caption comparison.
    # Keep the lower costume/verb region excluded and subtract the baseline.
    return _speech_ink(frame, color, bottom=400) | _speech_ink(frame, (230, 80, 180), bottom=400)


def _click(x: int, y: int) -> None:
    _run(["xdotool", "mousemove", str(x), str(y), "click", "1"], timeout=5)


def _push_terminal(x: int, y: int) -> None:
    """Perform a genuine Push; keep the cursor out of screenshot color probes."""
    _click(392, 524)
    time.sleep(0.25)
    _click(x, y)
    time.sleep(0.25)
    # Keep the pointer inside the rendered game viewport. At an outer black
    # border the engine may leave its last software cursor over the terminal.
    _run(["xdotool", "mousemove", "--sync", "210", "200"])


def _observe_workshop_room_transition(output, prefix, *, skip, process):
    from PIL import ImageGrab
    from .scumm_room_transition_observation import room_transition_counts, room_transition_phase

    def capture():
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    baseline = capture()
    old_baseline, initial_fill, initial_dock = room_transition_counts(baseline)
    if old_baseline < 4000 or initial_fill > 1500 or initial_dock > 1000:
        raise RuntimeError(f"{prefix}: invalid Workshop signature: {old_baseline}, {initial_fill}, {initial_dock}")
    baseline.save(output / f"scummvm-{prefix}-before.png")
    _click(399, 552)
    time.sleep(0.25)
    _click(448, 400)  # real Pull on the existing Back2 object
    _run(["xdotool", "mousemove", "10", "10"])
    start = time.monotonic()
    hits = {}
    evidence = []
    skipped = False
    stable_since = None
    try:
        while (now := time.monotonic() - start) < 16:
            if process.poll() is not None:
                raise RuntimeError(f"{prefix}: ScummVM exited during the transition: {process.returncode}")
            if skip and not skipped and now >= 1.65:
                _run(["xdotool", "key", "Escape"])
                skipped = True
            frame = capture()
            counts = room_transition_counts(frame)
            phase = room_transition_phase(counts, old_baseline)
            evidence.append([round(now, 3), phase, *counts])
            if phase != "other" and phase not in hits:
                hits[phase] = now
                frame.save(output / f"scummvm-{prefix}-{phase}.png")
            if phase == "arrived":
                if stable_since is None:
                    stable_since = now
                if now - stable_since > 0.3:
                    break
            else:
                stable_since = None
            time.sleep(0.012)
    finally:
        (output / f"{prefix}-trace.json").write_text(json.dumps(evidence) + "\n", encoding="utf-8")
    if (set(hits) != {"exit-partial", "entry-partial", "arrived"} or stable_since is None
            or not hits["exit-partial"] < hits["entry-partial"] < hits["arrived"]):
        raise RuntimeError(f"{prefix}: missing outgoing column dissolve, incoming pixel dissolve, or settled Harbor: {hits}")
    return hits


def _observe_lantern_fade(output, prefix, target, *, skip, fill_rgb):
    from PIL import ImageGrab
    from .scumm_fade_observation import fade_sample, fade_phase

    # Static Lantern wall at 2x, not a cursor, costume, or moving LampCover.
    regions = ((232, 224, 370, 270), (700, 224, 785, 270))
    origin, destination = (512, 312, 544, 344), (608, 408, 640, 440)

    def capture():
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def lamp_count(frame, region):
        return sum(close_rgb(pixel, (60, 220, 90), 12)
                   for pixel in frame.crop(region).getdata())

    baseline = capture()
    before = [lamp_count(baseline, region) for region in (origin, destination)]
    if before[0] < 40 or before[1] >= 10:
        raise RuntimeError(f"{prefix}: relocated lamp not distinct from baseline: {before}")
    baseline.save(output / f"scummvm-{prefix}-before.png")
    _click(399, 552)  # real Pull verb, same 2x common.scc layout as Station
    time.sleep(0.25)
    _click(*target)
    _run(["xdotool", "mousemove", "10", "10"])

    start = time.monotonic()
    evidence = []
    first = {}
    escaped = stable_since = None
    after = None
    last_measurement = None
    try:
        while (now := time.monotonic() - start) < 18:
            frame = capture()
            sample = fade_sample(baseline, frame, regions, fill_rgb=fill_rgb)
            phase = fade_phase(sample)
            evidence.append([round(now, 3), phase, sample])
            if phase == "covered" or (phase == "partial" and "covered" in first):
                stable_since = None
                if phase not in first:
                    first[phase] = now
                    frame.save(output / f"scummvm-{prefix}-{phase}.png")
                if skip and phase == "covered" and escaped is None:
                    _run(["xdotool", "key", "Escape"])
                    escaped = time.monotonic() - start
            elif phase == "clear" and "covered" in first:
                measured = [lamp_count(frame, region) for region in (origin, destination)]
                last_measurement = measured
                if measured[0] < 10 and measured[1] >= 40:
                    if stable_since is None:
                        stable_since = now
                    if now - stable_since >= 0.45:
                        after = measured
                        frame.save(output / f"scummvm-{prefix}-after.png")
                        break
                else:
                    stable_since = None
            else:
                stable_since = None
            time.sleep(0.015)
    finally:
        (output / f"{prefix}-trace.json").write_text(json.dumps(evidence) + "\n", encoding="utf-8")
    if after is None:
        frame.save(output / f"scummvm-{prefix}-unverified.png")
        raise RuntimeError(f"{prefix}: expected fill {fill_rgb} and restored room with moved lamp; "
                           f"observed phases {first}, lamp pixel counts {last_measurement}")
    if skip:
        if escaped is None or escaped - first["covered"] > 0.8 or stable_since - escaped > 2.0:
            raise RuntimeError(f"{prefix}: Escape did not reveal the authored end state promptly")
    elif "partial" not in first or first["partial"] - first["covered"] < 2.5:
        raise RuntimeError(f"{prefix}: no observed dissolve after the authored covered hold: {first}")
    return {"covered_s": first["covered"], "partial_s": first.get("partial"), "escape_s": escaped,
            "fill_rgb": list(fill_rgb), "clear_s": stable_since, "lamp_before": before, "lamp_after": after}


def professor_terminal_visible(selected: bool, ending_pixels: int, closed_pixels: int) -> bool:
    # The actual consequence caption and Ego can cover the terminal. Still
    # require a majority of the full 32x32 revealed state and no old cover.
    return (ending_pixels >= 512 and closed_pixels < 10 if selected
            else ending_pixels < 10 and closed_pixels >= 40)


def terminal_caption_delta(ink, baseline, terminal_regions):
    """Do not count the newly revealed terminal artwork as spoken glyphs."""
    return {(x, y) for x, y in ink - baseline
            if not any(left <= x < right and top <= y < bottom
                       for left, top, right, bottom in terminal_regions)}


def _walk_click(x: int, y: int) -> None:
    _run(["xdotool", "key", "w"])
    # The native mouse watcher must sample the new object position before
    # the button event. This remains a real mouse click, not a script call.
    _run(["xdotool", "mousemove", str(x), str(y), "sleep", "0.15", "click", "1"], timeout=5)


def run(game_directory: Path, output: Path, voice: bool = False,
        nested: bool = False, multispeaker: bool = False,
        linear_multispeaker: bool = False, gesture: bool = False,
        two_poses: bool = False, bound_actor_rgb: tuple[int, int, int] | None = None,
        bound_actor_region: tuple[int, int, int, int] | None = None,
        reward_rgb: tuple[int, int, int] | None = None,
        professor: bool = False, professor_cafe_first: bool = False,
        professor_project_path: Path | None = None, professor_notebook: bool = False,
        professor_added_route: bool = False, workshop_exchange_scale: bool = False,
        workshop_scale_profile: str = "perspective", workshop_room_transition: bool = False,
        workshop_observer=None, harbor_observer=None, professor_office_observer=None,
        lantern_observer=None, workshop_inventory_observer=None,
        workshop_handoff_observer=None, lighthouse_before_note_observer=None,
        lighthouse_return_checkpoint_only=False, professor_office_choice_label: str | None = None,
        professor_archive_choice_label: str | None = None,
        workshop_boundary_x: int | None = None, lighthouse_key_replacement: str | None = None) -> dict:
    if lighthouse_key_replacement is not None and (reward_rgb is None or professor):
        raise ValueError("A replacement key requires the native Lighthouse route")
    if lighthouse_return_checkpoint_only and (reward_rgb is None or harbor_observer is None):
        raise ValueError("A focused Lighthouse return requires the room observer")
    if workshop_scale_profile not in ("perspective", "fixed"):
        raise ValueError("Unknown Workshop scale observation profile")
    note_rgb, replacement_rgb = (225, 80, 180), None
    if reward_rgb is not None:
        # Preflight and process startup can fail before the report-writing
        # finally block. Never leave a previous Lighthouse success visible.
        (output / "dialogue-report.json").unlink(missing_ok=True)
        from .scumm_project import parse_document
        project_bytes = (game_directory / "project.json").read_bytes()
        manifest_bytes = (game_directory / "game-goal.json").read_bytes()
        exported = parse_document(project_bytes.decode("utf-8"))
        manifest = json.loads(manifest_bytes.decode("utf-8"))
        recipe, = [r for r in manifest["fixture_combinations"]
                   if r["room_id"] == "Workshop" and r["result"]["item_id"] == "RepairedFuse"]
        extra_markers = ()
        if lighthouse_key_replacement is not None:
            room = next(r for r in exported.rooms if r.name == "Harbor")
            replacement, = [h for h in room.hotspots if h.id == lighthouse_key_replacement and h.pickup]
            note, = [h for h in room.hotspots if h.id == "HarborNote" and h.pickup]
            rules = {rule.item_id for rule in room.use_rules if rule.target_id == "Door"}
            if rules != {replacement.id}:
                raise ValueError("The replacement is not the exported Workshop requirement")
            note_rgb = room.palette[note.sprite_pixels[0]]
            replacement_rgb = room.palette[replacement.sprite_pixels[0]]
            extra_markers = ((replacement.id, replacement_rgb),)
        validate_lighthouse_inventory_colors(exported, recipe, reward_rgb, note_rgb, extra_markers)
    if (bound_actor_rgb is None) != (bound_actor_region is None):
        raise ValueError("Bound NPC evidence needs both its color and authored position region")
    if not os.environ.get("DISPLAY"):
        raise RuntimeError("Virtual X display required")
    if not all((game_directory / f"tentacle.{part}").is_file() for part in ("000", "001")):
        raise ValueError("Linked SCUMM dialogue game is missing")
    output.mkdir(parents=True, exist_ok=True)
    report: dict = {"game": "dialogue-choices", "passed": False, "voice": voice,
                    "nested": nested, "multispeaker": multispeaker,
                    "linear_multispeaker": linear_multispeaker, "gesture": gesture,
                    "two_poses": two_poses}
    if reward_rgb is not None:
        from .reference_acceptance import linked_digests, run_context

        report["native_linked_before_sha256"] = linked_digests(game_directory)
        if report["native_linked_before_sha256"]["game-goal.json"] != hashlib.sha256(manifest_bytes).hexdigest():
            raise RuntimeError("Lighthouse goal manifest changed during preflight")
        report["native_project_before_sha256"] = hashlib.sha256(project_bytes).hexdigest()
        report["native_run_context"] = run_context()
    pcm_path = output / "dialogue-voice.raw"
    args = ["scummvm", f"--path={game_directory.resolve()}"]
    if professor_office_observer is not None:
        args += ["--subtitles", "--speech-volume=255"]
    capture_speech = voice or professor_office_observer is not None
    saves = None
    if reward_rgb is not None or professor:
        saves = Path(tempfile.mkdtemp(prefix="professor-saves-" if professor else "lighthouse-saves-", dir=output))
        args += [f"--config={saves.resolve() / 'scummvm.ini'}",
                 f"--savepath={saves.resolve()}"]
    with (output / "scummvm.log").open("w", encoding="utf-8") as log:
        environment = {**os.environ, "SDL_AUDIODRIVER": "disk" if capture_speech else "dummy",
                       **({"SDL_DISKAUDIOFILE": str(pcm_path)} if capture_speech else {})}
        process = subprocess.Popen([*args, "tentacle"], stdout=log,
                                   stderr=subprocess.STDOUT, env=environment)
        epoch = time.monotonic()
        try:
            ready = False
            before = 0
            actor_count = 0
            # An overloaded CI runner may map its first SDL frame after
            # the previous ~15-second window. Keep the exact same actual
            # scene, actor and absent-answer requirements before any click.
            startup_deadline = time.monotonic() + 75
            while time.monotonic() < startup_deadline:
                if process.poll() is not None:
                    raise RuntimeError("ScummVM exited before dialogue test")
                _capture(output, "before")
                scene_visible = close_rgb(scene_pixel(output, "before"), (70, 130, 190))
                if scene_visible:
                    # Reward replay has no answer objects; its optional note
                    # intentionally uses the answer fixture color.
                    before = (sum(_bound_actor_measure(output, "before", ANSWER_RGB, region)[0]
                                  for region in ((672, 424, 704, 456), (720, 424, 752, 456)))
                              if professor else _color_count(output, "before", ANSWER_RGB)
                              if reward_rgb is None else 0)
                    if bound_actor_rgb is not None:
                        actor_count, center = _actor_body_measure(output, "before", bound_actor_rgb,
                                                                  bound_actor_region)
                        report["bound_actor_start"] = center
                    else:
                        actor_count = _color_count(output, "before", ACTOR_RGB)
                if (initial_dialogue_ready(scene_visible, actor_count, before)
                        and (bound_actor_rgb is None or actor_count >= 1200)):
                    ready = True
                    break
                time.sleep(0.3)
            report["actor_pixels"] = actor_count
            if reward_rgb is None:
                report["answer_pixels_before"] = before
            if not ready:
                raise RuntimeError(f"Initial scene/character not ready: {report}")
            click_frame = "before"
            if bound_actor_rgb is not None:
                report["legacy_npc_pixels_before"] = (
                    lighthouse_legacy_marker_pixels(
                        output / "scummvm-before.png",
                        next(room for room in exported.rooms if room.name == "Harbor"))
                    if reward_rgb is not None else _color_count(output, "before", ACTOR_RGB))
                if report["legacy_npc_pixels_before"] >= 10:
                    raise RuntimeError("Bound NPC still shows the separate Story placeholder")
                # Negative control: the fixture's original Talk object at
                # world (185,110) must no longer respond to a native click.
                _click(330, 560)
                _click(192 + 185 * 2 + 16, 184 + 110 * 2 + 16)
                deadline = time.monotonic() + 6
                peak = 0
                while time.monotonic() < deadline:
                    _capture(output, "legacy-click")
                    observed = (colored_item_pixels(output, "legacy-click", reward_rgb, inventory=True)
                                if reward_rgb is not None else
                                sum(_bound_actor_measure(output, "legacy-click", ANSWER_RGB, region)[0]
                                    for region in ((672, 424, 704, 456), (720, 424, 752, 456)))
                                if professor else _color_count(output, "legacy-click", ANSWER_RGB))
                    peak = max(peak, observed)
                    time.sleep(0.25)
                report["legacy_click_reward_peak" if reward_rgb is not None else "legacy_click_answer_peak"] = peak
                if peak >= 10:
                    raise RuntimeError("Former NPC hotspot still responds to Talk")
                # Walking to the old location may have moved the camera.
                click_frame = "bound-ready"
                _capture(output, click_frame)
            if gesture:
                from PIL import Image
                with Image.open(output / "scummvm-before.png") as image:
                    rgb = image.convert("RGB")
                    report["gesture_initial_pixels"] = sum(
                        close_rgb(rgb.getpixel((col, row)), (220, 80, 80), 25)
                        for row in range(330, 430) for col in range(680, 810))
                    if two_poses:
                        report["second_pose_initial_pixels"] = sum(
                            close_rgb(rgb.getpixel((col, row)), (35, 225, 35), 25)
                            for row in range(330, 430) for col in range(680, 810))
            if voice:
                _run(["xdotool", "key", "1"])  # sorted languages: de, en
                time.sleep(0.6)
            if reward_rgb is not None:

                def door_transition_pixels(frame):
                    # Closed door, open door, key, optional note.
                    return [*door_state_pixels(output, frame),
                            *inventory_marker_pixels(output, frame, (reward_rgb, note_rgb))]

                if door_pixels(output, click_frame) < 40:
                    raise RuntimeError("Initial workshop door is not visible")
                _walk_click(*door_center(output, click_frame))
                time.sleep(3)
                _capture(output, "locked")
                locked = door_transition_pixels("locked")
                report["native_door_state_pixels"] = {"locked": locked}
                report["locked_before_reward"] = (
                    locked[0] >= 40 and max(locked[1:]) < 10
                    and close_rgb(scene_pixel(output, "locked"), (70, 130, 190)))
                if not report["locked_before_reward"]:
                    raise RuntimeError(f"Door allowed entry without the key: {report}")
                click_frame = "locked"
            if professor_office_observer is not None:
                report["office_native_voice"] = professor_office_observer(output, process, pcm_path)
            # The inherited DOTT verb GUI is in fixed 1024x768 Xvfb coords.
            _click(330, 560)  # Talk to
            if bound_actor_rgb is not None:
                count, center = _actor_body_measure(output, click_frame, bound_actor_rgb,
                                                     bound_actor_region)
                report["bound_actor_pixels_at_click"] = count
                if count < 1200 or center is None:
                    raise RuntimeError(f"Authored NPC not visible at its expected position: {report}")
                x, y = center
                report["bound_actor_click"] = [x, y]
            else:
                x, y = ((192 + 185 * 2 + 16, 184 + 110 * 2 + 16)
                        if multispeaker or linear_multispeaker else
                        _color_center(output, click_frame, ACTOR_RGB))
            if reward_rgb is not None:
                # The locked-door attempt and legacy hotspot click precede
                # TalkTo. Require absence at startup AND immediately before
                # clicking the authored NPC, not just in the startup image.
                for phase, frame in (("start", "before"), ("pretalk", click_frame)):
                    scene_count = colored_item_pixels(output, frame, reward_rgb)
                    inventory_count = colored_item_pixels(output, frame, reward_rgb, inventory=True)
                    report[f"reward_{phase}_scene_pixels"] = scene_count
                    report[f"reward_{phase}_inventory_pixels"] = inventory_count
                    if scene_count >= 10 or inventory_count >= 10:
                        raise RuntimeError(f"Dialogue reward was visible or owned before speaking ({phase}): {report}")
            _click(x, y)
            if professor:
                from PIL import Image
                from .scumm_project import parse_document
                source_project = professor_project_path or game_directory / "project.json"
                professor_project = parse_document(source_project.read_text(encoding="utf-8"))

                def professor_ink(frame, *, npc_only=False):
                    with Image.open(frame) as source:
                        marker = source.convert("RGB").getpixel((208, 224))
                    # ScummVM Actor::initActor sets _talkColor=15; Ego is separate.
                    color = professor_caption_color(professor_project.rooms, marker)
                    return (_speech_ink(frame, color) if npc_only else
                            _professor_speech_ink(frame, color))

                notebook_rgb = (255, 220, 75)
                notebook_region = (416, 384, 448, 416)
                answer_regions = ((672, 424, 704, 456), (720, 424, 752, 456))
                new_answer = None
                if professor_office_choice_label is not None:
                    office = next(room for room in professor_project.rooms if room.name == "Office")
                    new_answer, = [h for h in office.hotspots
                                   if h.id.startswith("AnswerAssistant") and h.label == professor_office_choice_label]
                    region = (192 + 2 * new_answer.x, 184 + 2 * new_answer.y,
                              192 + 2 * (new_answer.x + new_answer.width),
                              184 + 2 * (new_answer.y + new_answer.height))
                    assert all(region[0] >= right or region[2] <= left or region[1] >= bottom or region[3] <= top
                               for left, top, right, bottom in answer_regions), "Added answer overlaps a previous answer"
                    answer_regions = (*answer_regions, region)
                    added_answer_click = ((region[0] + region[2]) // 2, (region[1] + region[3]) // 2)


                def wait_for(label, predicate, timeout=30):
                    deadline = time.monotonic() + timeout
                    while time.monotonic() < deadline:
                        if process.poll() is not None:
                            raise RuntimeError(f"Professor exited during {label}")
                        _capture(output, label)
                        if predicate(label):
                            return
                        time.sleep(0.35)
                    raise RuntimeError(f"Professor dialogue did not reach {label}: {report}")

                def option_pixels(frame):
                    return tuple(_bound_actor_measure(output, frame, ANSWER_RGB, region)[0]
                                 for region in answer_regions)

                def menu(frame, unlocked=False):
                    first, *gated = option_pixels(frame)
                    return first >= 40 and all(count >= 40 if unlocked else count < 10 for count in gated)

                def closed(frame):
                    return max(option_pixels(frame)) < 10

                wait_for("professor-locked", menu)
                report["unknown_option_hidden"] = True
                if colored_item_pixels(output, "professor-locked", notebook_rgb, inventory=True) >= 10:
                    raise RuntimeError("Notebook already owned before pickup")
                _click(330, 560)
                _click(736, 440)  # hidden hint answer
                time.sleep(4)
                _capture(output, "professor-hidden-click")
                if not menu("professor-hidden-click"):
                    raise RuntimeError("Hidden answer was selectable")
                report["unknown_option_not_selectable"] = True
                if new_answer is not None:
                    _click(330, 560)
                    _click(*added_answer_click)
                    time.sleep(2)
                    _capture(output, "professor-new-answer-blocked")
                    if not menu("professor-new-answer-blocked"):
                        raise RuntimeError("The added response was selectable without its notebook requirement")
                    report["ai_answer_blocked_without_notebook"] = True
                _click(330, 560)
                _click(688, 440)  # unconditional farewell
                wait_for("professor-closed", closed)
                time.sleep(4)
                _capture(output, "professor-notebook-ready")
                count, center = _bound_actor_measure(output, "professor-notebook-ready",
                                                     notebook_rgb, notebook_region)
                if count < 40 or center is None:
                    raise RuntimeError("Notebook not visible before pickup")
                _click(328, 506)
                _click(*center)
                wait_for("professor-notebook-owned", lambda f:
                         colored_item_pixels(output, f, notebook_rgb, inventory=True) >= 40
                         and _bound_actor_measure(output, f, notebook_rgb, notebook_region)[0] < 10)
                owned = colored_item_pixels(output, "professor-notebook-owned", notebook_rgb, inventory=True)
                count, center = _actor_body_measure(output, "professor-notebook-owned",
                                                     bound_actor_rgb, bound_actor_region)
                if count < 1200 or center is None:
                    raise RuntimeError("Professor NPC missing after notebook pickup")
                _click(330, 560)
                _click(*center)
                wait_for("professor-unlocked", lambda f: menu(f, unlocked=True))
                report["notebook_unlocked_option"] = True
                if new_answer is not None:
                    report["ai_office_answer_id"] = new_answer.id
                    report["ai_office_answer_pixels_with_notebook"] = option_pixels("professor-unlocked")[-1]
                baseline = professor_ink(output / "scummvm-professor-unlocked.png")
                _click(330, 560)
                _click(*(added_answer_click if new_answer is not None else (736, 440)))
                def spoken_ink(frame):
                    return professor_ink(output / f"scummvm-{frame}.png") - baseline

                wait_for("professor-question", lambda f: closed(f)
                         and len(spoken_ink(f)) >= 40)
                question = spoken_ink("professor-question")
                npc_baseline = professor_ink(output / "scummvm-professor-unlocked.png", npc_only=True)

                def reply_ink(frame):
                    return professor_ink(output / f"scummvm-{frame}.png", npc_only=True) - npc_baseline

                wait_for("professor-hint", lambda f: closed(f)
                         and len(reply_ink(f)) >= 40
                         and len(reply_ink(f) ^ question) >= 40)
                wait_for("professor-hint-finished", lambda f: closed(f)
                         and len(spoken_ink(f)) < 10
                         and colored_item_pixels(output, f, notebook_rgb, inventory=True) == owned)
                report["native_question_and_distinct_reply_visible"] = True
                report["hint_selected_notebook_preserved"] = True

                # PF02 archive comparison: the notebook remains the original
                # Office object. Missing additional inventory must block Use.
                fragment_rgb = (160, 230, 55)
                photo_rgb = (225, 80, 180)
                fragment_region = (352, 384, 384, 416)
                comparison_region = (240, 384, 272, 416)
                comparison = (256, 400)

                def comparison_state(frame, solved=False):
                    expected, absent = (((50, 220, 220), (60, 220, 90)) if solved else
                                        ((60, 220, 90), (50, 220, 220)))
                    return (close_rgb(scene_pixel(output, frame), (120, 70, 180))
                            and _bound_actor_measure(output, frame, expected, comparison_region)[0] >= 40
                            and _bound_actor_measure(output, frame, absent, comparison_region)[0] < 10)

                def use_item(frame, rgb):
                    _click(408, 506)
                    time.sleep(0.3)
                    _click(*authored_item_center(output, frame, rgb, inventory=True))
                    time.sleep(0.3)
                    _click(*comparison)

                def go_to_archive():
                    _walk_click(768, 400)

                card_rgb = (245, 100, 60)
                card_region = (432, 312, 464, 344)
                archivist_rgb = (105, 155, 215)
                archivist_region = (550, 340, 635, 460)
                archive_topic = None
                if professor_archive_choice_label:
                    archive = next(room for room in professor_project.rooms if room.name == "Archive")
                    archive_topic, = [h for h in archive.hotspots
                                      if h.id.startswith("AnswerArchivist") and h.label == professor_archive_choice_label]
                pass_rgb = (85, 95, 245)
                pass_region = (480, 384, 512, 416)
                fragment_owned = card_owned = photo_owned = pass_owned = 0

                def inventory_preserved(frame):
                    for rgb, expected in ((notebook_rgb, owned), (fragment_rgb, fragment_owned),
                                          (card_rgb, card_owned), (photo_rgb, photo_owned),
                                          (pass_rgb, pass_owned)):
                        count = colored_item_pixels(output, frame, rgb, inventory=True)
                        if (count != expected if expected else count >= 10):
                            return False
                    return True

                def archivist_ready(frame):
                    return _actor_body_measure(output, frame, archivist_rgb, archivist_region)[0] >= 1000

                def talk_to_archivist(prefix):
                    _capture(output, prefix + "-ready")
                    count, center = _actor_body_measure(output, prefix + "-ready", archivist_rgb, archivist_region)
                    if count < 1000 or center is None:
                        raise RuntimeError("Visible Archivist missing")
                    baseline = archive_caption_ink(professor_ink(
                        output / f"scummvm-{prefix}-ready.png", npc_only=True))
                    def ink(frame):
                        return archive_caption_ink(professor_ink(
                            output / f"scummvm-{frame}.png", npc_only=True)) - baseline
                    _click(330, 560)
                    time.sleep(0.25)
                    _click(*center)
                    wait_for(prefix + "-caption", lambda f: archivist_ready(f) and len(ink(f)) >= 40)
                    caption = ink(prefix + "-caption")
                    left = min(x for x, _ in caption)
                    top = min(y for _, y in caption)
                    wait_for(prefix + "-done", lambda f: archivist_ready(f) and len(ink(f)) < 10
                             and colored_item_pixels(output, f, card_rgb, inventory=True) >= 40)
                    return {(x - left, y - top) for x, y in caption}

                def take_archive_pass(frame):
                    nonlocal pass_owned
                    count, center = _bound_actor_measure(output, frame, pass_rgb, pass_region)
                    if count < 40 or center is None:
                        raise RuntimeError("Archive pass is not available")
                    _click(328, 506)
                    _click(*center)
                    wait_for("archive-pass-owned", lambda f: comparison_state(f)
                             and colored_item_pixels(output, f, pass_rgb, inventory=True) >= 40
                             and _bound_actor_measure(output, f, pass_rgb, pass_region)[0] < 10)
                    pass_owned = colored_item_pixels(output, "archive-pass-owned", pass_rgb, inventory=True)
                    report["pass_acquired_in_archive"] = True

                def learn_archive():
                    nonlocal fragment_owned, card_owned
                    wait_for("archive-uncompared", comparison_state)
                    time.sleep(3)
                    use_item("archive-uncompared", notebook_rgb)
                    time.sleep(4)
                    _capture(output, "archive-missing-fragment")
                    if not comparison_state("archive-missing-fragment") or colored_item_pixels(
                            output, "archive-missing-fragment", notebook_rgb, inventory=True) != owned:
                        raise RuntimeError("Archive comparison succeeded without the fragment or consumed notebook")
                    report["archive_missing_fragment_blocks_use"] = True
                    count, center = _bound_actor_measure(output, "archive-missing-fragment",
                                                         fragment_rgb, fragment_region)
                    if count < 40 or center is None:
                        raise RuntimeError("Archive fragment not visible before pickup")
                    _click(328, 506)
                    _click(*center)
                    wait_for("archive-fragment-owned", lambda f: comparison_state(f)
                             and colored_item_pixels(output, f, fragment_rgb, inventory=True) >= 40
                             and _bound_actor_measure(output, f, fragment_rgb, fragment_region)[0] < 10)
                    fragment_owned = colored_item_pixels(output, "archive-fragment-owned", fragment_rgb, inventory=True)
                    if (colored_item_pixels(output, "archive-fragment-owned", card_rgb, inventory=True) >= 10
                            or _bound_actor_measure(output, "archive-fragment-owned", card_rgb, card_region)[0] >= 10):
                        raise RuntimeError("Archive card is visible before the Archivist grants it")
                    _click(328, 506)
                    _click(448, 328)
                    time.sleep(3)
                    _capture(output, "archive-hidden-card-click")
                    if colored_item_pixels(output, "archive-hidden-card-click", card_rgb, inventory=True) >= 10:
                        raise RuntimeError("Hidden archive card can be picked up")
                    use_item("archive-hidden-card-click", notebook_rgb)
                    time.sleep(4)
                    _capture(output, "archive-missing-card")
                    if (not comparison_state("archive-missing-card")
                            or colored_item_pixels(output, "archive-missing-card", notebook_rgb, inventory=True) != owned
                            or colored_item_pixels(output, "archive-missing-card", fragment_rgb, inventory=True) != fragment_owned):
                        raise RuntimeError("Archive comparison succeeded without its card or consumed inventory")
                    report["archive_missing_card_blocks_use"] = True

                    greeting_card = talk_to_archivist("archive-card-granted")
                    card_owned = colored_item_pixels(output, "archive-card-granted-done", card_rgb, inventory=True)
                    if _bound_actor_measure(output, "archive-card-granted-done", card_rgb, card_region)[0] >= 10:
                        raise RuntimeError("Granted card appears as a room pickup")
                    talk_to_archivist("archive-repeat-reward")
                    if colored_item_pixels(output, "archive-repeat-reward-done", card_rgb, inventory=True) != card_owned:
                        raise RuntimeError("Repeated Archivist talk changed the card inventory")
                    report["native_archivist_card_granted_once"] = True
                    frame = "archive-repeat-reward-done"
                    if archive_topic:
                        x, y = 192 + 2 * archive_topic.x, 184 + 2 * archive_topic.y
                        region = (x, y, x + 2 * archive_topic.width, y + 2 * archive_topic.height)
                        topic_pixels = lambda label: _bound_actor_measure(output, label, ANSWER_RGB, region)[0]
                        assert topic_pixels(frame) >= 40, "Archivist topic did not appear after his original greeting"
                        _click(330, 560)
                        time.sleep(.25)
                        _click(x + archive_topic.width, y + archive_topic.height)
                        baseline = archive_caption_ink(professor_ink(output / f"scummvm-{frame}.png", npc_only=True))
                        def topic_ink(label):
                            return archive_caption_ink(professor_ink(output / f"scummvm-{label}.png", npc_only=True)) - baseline
                        wait_for("archive-topic-reply", lambda f: len(topic_ink(f)) >= 40 and topic_pixels(f) < 10)
                        wait_for("archive-topic-finished", lambda f: len(topic_ink(f)) < 10 and topic_pixels(f) < 10
                                 and colored_item_pixels(output, f, card_rgb, inventory=True) == card_owned)
                        report["archivist_topic_and_original_reward"] = True
                        frame = "archive-topic-finished"
                    use_item(frame, notebook_rgb)
                    wait_for("archive-compared", lambda f: comparison_state(f, solved=True)
                             and colored_item_pixels(output, f, notebook_rgb, inventory=True) == owned
                             and colored_item_pixels(output, f, fragment_rgb, inventory=True) == fragment_owned
                             and colored_item_pixels(output, f, card_rgb, inventory=True) == card_owned)
                    report["cross_room_use_preserves_both_items"] = True
                    report["cross_room_use_preserves_archive_card"] = True
                    time.sleep(5)
                    archive_hint = talk_to_archivist("archive-hint")
                    if len(greeting_card & archive_hint) / len(greeting_card | archive_hint) >= 0.85:
                        raise RuntimeError("Archive comparison did not unlock the Archivist's knowledge dialogue")
                    report["native_archive_knowledge_learned"] = True
                    if archive_topic:
                        assert topic_pixels("archive-hint-done") < 10, "The guarded alternative left an old topic active"
                        report["archivist_guarded_reply_preserved_without_stale_topic"] = True
                    return archive_hint

                def take_photo(frame):
                    nonlocal photo_owned
                    photo_region = (336, 384, 368, 416)
                    count, center = _bound_actor_measure(output, frame, photo_rgb, photo_region)
                    if count < 40 or center is None:
                        raise RuntimeError("Photo missing in its original room")
                    _click(328, 506)
                    _click(*center)
                    wait_for("professor-photo-owned", lambda f:
                             colored_item_pixels(output, f, photo_rgb, inventory=True) >= 40
                             and _bound_actor_measure(output, f, photo_rgb, photo_region)[0] < 10)
                    photo_owned = colored_item_pixels(output, "professor-photo-owned", photo_rgb, inventory=True)

                witness_rgb = (50, 165, 190)
                witness_region = (470, 340, 560, 460)
                def witness_ready(frame):
                    return (close_rgb(scene_pixel(output, frame), (45, 100, 110))
                            and _actor_body_measure(output, frame, witness_rgb, witness_region)[0] >= 1000)

                def enter_cafe():
                    _walk_click(768, 400)

                lab_greetings = {}
                lab_learned = {}
                lab_npcs = {
                    "professor": ((210, 180, 65), (485, 340, 575, 460)),
                    "assistant": ((195, 40, 45), (645, 340, 735, 460)),
                }

                def laboratory_ready(frame):
                    return (professor_laboratory_visible(output / f"scummvm-{frame}.png")
                            and inventory_preserved(frame)
                            and all(_actor_body_measure(output, frame, rgb, region)[0] >= 1000
                                    for rgb, region in lab_npcs.values()))

                decisions = {
                    "publish": ((35, 180, 235), (560, 312, 592, 344), (576, 328)),
                    "protect": ((210, 85, 145), (752, 312, 784, 344), (768, 328)),
                }

                def terminal_state(frame, selected=None):
                    return (laboratory_ready(frame)
                            and all(professor_terminal_visible(
                                    choice == selected,
                                    _bound_actor_measure(output, frame, rgb, region)[0],
                                    _bound_actor_measure(output, frame, (60, 220, 90), region)[0])
                                    for choice, (rgb, region, _) in decisions.items()))

                def choose_terminal(choice):
                    _push_terminal(*decisions[choice][2])

                def assert_decisions_blocked(prefix):
                    for choice in decisions:
                        choose_terminal(choice)
                        deadline = time.monotonic() + 4
                        while time.monotonic() < deadline:
                            if process.poll() is not None:
                                raise RuntimeError("Decision ended the game before both briefings")
                            frame = f"{prefix}-{choice}-blocked"
                            _capture(output, frame)
                            if not terminal_state(frame):
                                raise RuntimeError("Decision changed a terminal before both briefings")
                            time.sleep(0.35)
                    report[prefix + "_both_decisions_blocked"] = True

                def laboratory_conversations(prefix):
                    _capture(output, prefix + "-lab-ready")
                    if not laboratory_ready(prefix + "-lab-ready"):
                        raise RuntimeError("Two visible laboratory Actors or preserved inventory missing")
                    centers = {}
                    for npc, (rgb, region) in lab_npcs.items():
                        _, center = _actor_body_measure(output, prefix + "-lab-ready", rgb, region)
                        if center is None:
                            raise RuntimeError(f"Laboratory Actor missing: {npc}")
                        centers[npc] = center
                    baseline = professor_ink(output / f"scummvm-{prefix}-lab-ready.png")

                    def ink(frame):
                        return professor_ink(output / f"scummvm-{frame}.png") - baseline

                    def shape(frame):
                        points = ink(frame)
                        if not points:
                            return set()
                        x = min(p[0] for p in points)
                        y = min(p[1] for p in points)
                        return {(px - x, py - y) for px, py in points}

                    def same(first, second):
                        return bool(first | second) and len(first & second) / len(first | second) >= 0.85

                    def talk(npc, stage):
                        label = f"{prefix}-lab-{npc}-{stage}"
                        _click(330, 560)
                        _click(*centers[npc])
                        wait_for(label + "-speech", lambda f: laboratory_ready(f) and len(ink(f)) >= 40)
                        caption = shape(label + "-speech")
                        wait_for(label + "-done", lambda f: laboratory_ready(f) and len(ink(f)) < 10)
                        return caption

                    def show(npc, stage, rgb):
                        frame = f"{prefix}-lab-{npc}-{stage}-before"
                        _capture(output, frame)
                        if not laboratory_ready(frame):
                            raise RuntimeError("Inventory or Actors changed before laboratory Use")
                        _click(408, 506)
                        time.sleep(0.3)
                        _click(*authored_item_center(output, frame, rgb, inventory=True))
                        time.sleep(0.3)
                        _click(*centers[npc])

                    if lab_learned:
                        for npc in lab_npcs:
                            if not same(lab_learned[npc], talk(npc, "revisit")):
                                raise RuntimeError(f"Laboratory knowledge lost on return: {npc}")
                        report["laboratory_both_dialogues_persisted"] = True
                        return

                    assert_decisions_blocked(prefix + "-no-briefings")
                    for npc in lab_npcs:
                        lab_greetings[npc] = talk(npc, "greeting")
                    if same(lab_greetings["professor"], lab_greetings["assistant"]):
                        raise RuntimeError("Laboratory Actors did not have distinct greetings")
                    first, second = (("assistant", "professor") if professor_cafe_first
                                     else ("professor", "assistant"))
                    if not professor_notebook:
                        # The photo has a real native Use preposition (Witness),
                        # unlike the pass; it can therefore exercise the wrong
                        # two-object sentence against either laboratory Actor.
                        show(first, "wrong-item", photo_rgb)
                        deadline = time.monotonic() + 6
                        while time.monotonic() < deadline:
                            frame = prefix + "-lab-wrong-item"
                            _capture(output, frame)
                            if not laboratory_ready(frame) or len(ink(frame)) >= 40:
                                raise RuntimeError("Wrong laboratory item changed dialogue or inventory")
                            time.sleep(0.35)
                        if not same(lab_greetings[first], talk(first, "wrong-item-followup")):
                            raise RuntimeError("Wrong laboratory item changed knowledge")

                    for npc in (first, second):
                        show(npc, "notebook", notebook_rgb)
                        label = f"{prefix}-lab-{npc}-notebook"
                        wait_for(label + "-shown", lambda f: laboratory_ready(f) and len(ink(f)) >= 40)
                        shown = shape(label + "-shown")
                        wait_for(label + "-reply", lambda f: laboratory_ready(f) and len(ink(f)) >= 40
                                 and not same(shown, shape(f)))
                        wait_for(label + "-done", lambda f: laboratory_ready(f) and len(ink(f)) < 10)
                        learned = talk(npc, "learned")
                        if same(lab_greetings[npc], learned):
                            raise RuntimeError(f"Showing notebook did not unlock {npc} knowledge")
                        lab_learned[npc] = learned
                        other = second if npc == first else first
                        expected = lab_learned.get(other, lab_greetings[other])
                        if not same(expected, talk(other, "independence")):
                            raise RuntimeError(f"Showing notebook to {npc} changed {other} knowledge")
                        if npc == first:
                            assert_decisions_blocked(prefix + "-one-briefing")
                    if same(lab_learned[first], lab_learned[second]):
                        raise RuntimeError("Laboratory learned dialogues are not distinct")
                    report["laboratory_npc_order"] = [first, second]
                    report["laboratory_both_visible_and_independently_addressable"] = True
                    report["laboratory_wrong_item_preserved_knowledge"] = not professor_notebook
                    report["laboratory_notebook_preserved_after_both_use_actions"] = True
                    report["laboratory_independent_knowledge"] = True

                def lab_roundtrip(prefix, allowed):
                    # Exercise the actual existing exit; inventory ownership by
                    # itself must not authorize it. A successful entry also
                    # exercises the two independently bound native Actors.
                    _walk_click(768, 400)
                    if not allowed:
                        deadline = time.monotonic() + 6
                        while time.monotonic() < deadline:
                            if process.poll() is not None:
                                raise RuntimeError("ScummVM exited on a denied Laboratory transition")
                            _capture(output, prefix + "-blocked")
                            if (not close_rgb(scene_pixel(output, prefix + "-blocked"), (45, 100, 110))
                                    or not inventory_preserved(prefix + "-blocked")):
                                raise RuntimeError("Laboratory access without knowledge or inventory changed")
                            time.sleep(0.35)
                        report[prefix + "_laboratory_blocked"] = True
                        return
                    wait_for(prefix + "-laboratory", laboratory_ready)
                    time.sleep(4)
                    laboratory_conversations(prefix)
                    _walk_click(448, 400)
                    wait_for(prefix + "-cafe-return", lambda f: witness_ready(f) and inventory_preserved(f))
                    report[prefix + "_laboratory_roundtrip"] = True

                witness_learned = set()

                def learn_witness(archive_known):
                    nonlocal pass_owned, witness_learned
                    wait_for("cafe-arrival", witness_ready)
                    time.sleep(3)
                    lab_roundtrip("archive-only" if archive_known else "no-hints", archive_known)
                    time.sleep(5)
                    _capture(output, "cafe-ready")
                    _, witness_center = _actor_body_measure(output, "cafe-ready", witness_rgb, witness_region)
                    if witness_center is None:
                        raise RuntimeError("Visible Witness missing")
                    base = professor_ink(output / "scummvm-cafe-ready.png")
                    def speech(frame):
                        return professor_ink(output / f"scummvm-{frame}.png") - base
                    def caption_shape(frame):
                        ink = speech(frame)
                        if not ink:
                            return set()
                        left = min(x for x, _ in ink)
                        top = min(y for _, y in ink)
                        return {(x - left, y - top) for x, y in ink}

                    def same_caption(first, second):
                        return bool(first | second) and len(first & second) / len(first | second) >= 0.85

                    def witness_talk(prefix):
                        _click(330, 560)
                        _click(*witness_center)
                        wait_for(prefix + "-caption", lambda f: witness_ready(f) and len(speech(f)) >= 40)
                        caption = caption_shape(prefix + "-caption")
                        wait_for(prefix + "-done", lambda f: witness_ready(f) and len(speech(f)) < 10)
                        return caption

                    # Possession alone is not knowledge. Talk before and after the
                    # wrong item; both must retain the original greeting.
                    greeting = witness_talk("cafe-before-show")
                    # A wrong held item must not run the authored Use response.
                    def show(frame, rgb):
                        _click(408, 506)
                        time.sleep(0.3)
                        _click(*authored_item_center(output, frame, rgb, inventory=True))
                        time.sleep(0.3)
                        _click(*witness_center)
                    if professor_notebook:
                        show("cafe-before-show-done", notebook_rgb)
                        wait_for("cafe-notebook-shown", lambda f: witness_ready(f) and len(speech(f)) >= 40)
                        wait_for("cafe-notebook-shown-done", lambda f: witness_ready(f)
                                 and len(speech(f)) < 10 and inventory_preserved(f))
                        lab_roundtrip("notebook-before-dialogue", False)
                        learned = witness_talk("cafe-notebook-dialogue")
                        wait_for("cafe-notebook-pass-owned", lambda f: witness_ready(f)
                                 and colored_item_pixels(output, f, pass_rgb, inventory=True) >= 40)
                        if same_caption(learned, greeting):
                            raise RuntimeError("The notebook did not unlock a distinct Witness reply")
                        pass_owned = colored_item_pixels(output, "cafe-notebook-pass-owned", pass_rgb,
                                                         inventory=True)
                        if not inventory_preserved("cafe-notebook-pass-owned"):
                            raise RuntimeError("Third route changed the notebook or used the original clues")
                        witness_learned = learned
                        report["notebook_only_witness_reply_preserved_inventory"] = True
                        lab_roundtrip("notebook-only", True)
                        return
                    photo_frame = "cafe-before-show-done"
                    # Notebook is deliberately a valid new route in PF06;
                    # keep the baseline wrong-item check on the original project.
                    if not professor_added_route:
                        show("cafe-before-show-done", notebook_rgb)
                        deadline = time.monotonic() + 6
                        peak = 0
                        while time.monotonic() < deadline:
                            _capture(output, "cafe-wrong-item")
                            peak = max(peak, len(speech("cafe-wrong-item")))
                            time.sleep(0.3)
                        if (not witness_ready("cafe-wrong-item") or peak >= 40
                                or colored_item_pixels(output, "cafe-wrong-item", notebook_rgb, inventory=True) != owned
                                or colored_item_pixels(output, "cafe-wrong-item", photo_rgb, inventory=True) != photo_owned):
                            raise RuntimeError("Wrong item produced an NPC Use response or changed inventory")
                        report["wrong_npc_item_caption_peak"] = peak
                        if not same_caption(greeting, witness_talk("cafe-after-wrong-item")):
                            raise RuntimeError("Wrong item changed the Witness knowledge dialogue")
                        report["witness_knowledge_not_granted_by_possession_or_wrong_use"] = True
                        photo_frame = "cafe-after-wrong-item-done"
                    show(photo_frame, photo_rgb)
                    wait_for("cafe-photo-shown", lambda f: witness_ready(f) and len(speech(f)) >= 40)
                    shown_caption = caption_shape("cafe-photo-shown")
                    wait_for("cafe-witness-hint", lambda f: witness_ready(f) and len(speech(f)) >= 40
                             and not same_caption(shown_caption, caption_shape(f))
                             and not same_caption(greeting, caption_shape(f)))
                    wait_for("cafe-photo-finished", lambda f: witness_ready(f) and len(speech(f)) < 10
                             and inventory_preserved(f))
                    if not archive_known:
                        lab_roundtrip("witness-hint-without-pass", False)
                    learned = witness_talk("cafe-learned")
                    witness_learned = learned
                    wait_for("cafe-pass-owned", lambda f: witness_ready(f)
                             and colored_item_pixels(output, f, pass_rgb, inventory=True) >= 40)
                    gained = colored_item_pixels(output, "cafe-pass-owned", pass_rgb, inventory=True)
                    if pass_owned and gained != pass_owned:
                        raise RuntimeError("Witness duplicated the archive pass")
                    if not pass_owned:
                        report["pass_acquired_from_witness"] = True
                    pass_owned = gained
                    if not same_caption(learned, witness_talk("cafe-pass-repeat")):
                        raise RuntimeError("Repeated Witness talk changed the learned dialogue")
                    if not inventory_preserved("cafe-pass-repeat-done"):
                        raise RuntimeError("Repeated Witness talk duplicated or changed inventory")
                    report["pass_granted_once"] = True
                    if same_caption(greeting, learned):
                        raise RuntimeError("Successful photo Use did not unlock the knowledge dialogue")
                    lab_roundtrip("both-hints" if archive_known else "witness-only", True)
                    _walk_click(448, 400)
                    wait_for("cafe-archive-return", lambda f: comparison_state(f, solved=archive_known))
                    _walk_click(768, 400)
                    wait_for("cafe-revisit", witness_ready)
                    time.sleep(3)
                    _capture(output, "cafe-revisit-ready")
                    base = professor_ink(output / "scummvm-cafe-revisit-ready.png")
                    _, witness_center = _actor_body_measure(output, "cafe-revisit-ready", witness_rgb, witness_region)
                    if witness_center is None or not same_caption(learned, witness_talk("cafe-revisit-learned")):
                        raise RuntimeError("Witness knowledge lost on room return")
                    report["native_photo_shown_without_consumption"] = True
                    report["native_witness_talk_preserved"] = True
                    report["native_witness_knowledge_persisted"] = True

                if professor_notebook:
                    report["professor_hint_order"] = "notebook-only"
                    go_to_archive()
                    wait_for("archive-transit-without-clue", comparison_state)
                    enter_cafe()
                    learn_witness(False)
                    lab_roundtrip("notebook-reentry", True)
                else:
                    report["professor_hint_order"] = "witness-first" if professor_cafe_first else "archive-first"
                    if professor_cafe_first:
                        take_photo("professor-hint-finished")
                        go_to_archive()
                        wait_for("archive-before-witness", comparison_state)
                        enter_cafe()
                        learn_witness(False)
                        _walk_click(448, 400)
                    else:
                        go_to_archive()
                        wait_for("archive-before-pass", comparison_state)
                        time.sleep(3)
                        take_archive_pass("archive-before-pass")
                        time.sleep(3)
                        enter_cafe()
                        wait_for("cafe-pass-without-hint", witness_ready)
                        time.sleep(3)
                        lab_roundtrip("pass-without-hint", False)
                        _walk_click(448, 400)
                    wait_for("archive-pass-return", comparison_state)
                    if (_bound_actor_measure(output, "archive-pass-return", pass_rgb, pass_region)[0] >= 10
                            or not inventory_preserved("archive-pass-return")):
                        raise RuntimeError("Pass duplicated in its original room or inventory lost")
                    report["pass_original_room_empty"] = True
                    archive_hint = learn_archive()
                    _walk_click(448, 400)
                    wait_for("archive-office-return", lambda f:
                             close_rgb(scene_pixel(output, f), (70, 130, 190))
                             and _bound_actor_measure(output, f, notebook_rgb, notebook_region)[0] < 10
                             and colored_item_pixels(output, f, notebook_rgb, inventory=True) == owned
                             and colored_item_pixels(output, f, fragment_rgb, inventory=True) == fragment_owned
                             and colored_item_pixels(output, f, card_rgb, inventory=True) == card_owned)
                    if professor_cafe_first:
                        if not inventory_preserved("archive-office-return"):
                            raise RuntimeError("Inventory changed after the alternate clue order")
                    else:
                        take_photo("archive-office-return")
                    go_to_archive()
                    wait_for("archive-comparison-persisted", lambda f: comparison_state(f, solved=True)
                             and _bound_actor_measure(output, f, fragment_rgb, fragment_region)[0] < 10
                             and colored_item_pixels(output, f, notebook_rgb, inventory=True) == owned
                             and colored_item_pixels(output, f, fragment_rgb, inventory=True) == fragment_owned)
                    report["archive_comparison_persisted"] = True
                    time.sleep(3)
                    restored_hint = talk_to_archivist("archive-revisit-hint")
                    if (len(archive_hint & restored_hint) / len(archive_hint | restored_hint) < 0.85
                            or colored_item_pixels(output, "archive-revisit-hint-done", card_rgb, inventory=True) != card_owned):
                        raise RuntimeError("Archive knowledge or card lost on room return")
                    report["native_archive_knowledge_persisted"] = True

                    enter_cafe()
                    if professor_cafe_first:
                        wait_for("cafe-after-archive", witness_ready)
                        time.sleep(3)
                        lab_roundtrip("both-hints", True)
                    else:
                        learn_witness(True)
                if not report.get("laboratory_both_dialogues_persisted"):
                    raise RuntimeError("Laboratory knowledge was not verified after room return")

                # PF05: both ends originate at the same native saved checkpoint.
                manifest = json.loads((game_directory / "game-goal.json").read_text(encoding="utf-8"))
                if (manifest.get("condition") != "end_game" or
                        {(e["room_id"], e["hotspot_id"], e["verb"]) for e in manifest["endings"]}
                        != {("Labor", "PublishResearch", "Push"), ("Labor", "ProtectResearch", "Push")}):
                    raise RuntimeError("Professor must declare both authored terminal endings")
                _walk_click(768, 400)
                wait_for("decision-laboratory", terminal_state)
                time.sleep(4)
                laboratory_conversations("decision")
                wait_for("decision-save-ready", terminal_state)
                from .scumm_save_load_probe import (
                    open_native_global_menu, verify_global_menu_ready,
                    verify_no_original_menu_behind_gmm, verify_save_menu_open,
                )
                open_native_global_menu()
                time.sleep(2)
                _capture(output, "decision-save-menu")
                report["native_save_menu"] = verify_global_menu_ready(output / "scummvm-decision-save-menu.png")
                verify_no_original_menu_behind_gmm(output / "scummvm-decision-save-menu.png")
                verify_save_menu_open(output / "scummvm-decision-save-ready.png",
                                      output / "scummvm-decision-save-menu.png")
                _click(512, 367)
                time.sleep(2)
                _capture(output, "decision-save-picker")
                verify_save_menu_open(output / "scummvm-decision-save-menu.png",
                                      output / "scummvm-decision-save-picker.png")
                _click(298, 285)
                time.sleep(2)
                _run(["xdotool", "type", "--clearmodifiers", "--delay", "60",
                      "Professor Entscheidung"], timeout=15)
                _click(618, 414)
                slot = saves / "tentacle.s01"
                wait_for("decision-saved", lambda f: slot.is_file() and slot.stat().st_size > 0
                         and terminal_state(f))
                digest = hashlib.sha256(slot.read_bytes()).hexdigest()
                report["native_save_created"] = True
                report["native_save_slot"] = str(slot.relative_to(output))

                def finish_decision(choice, prefix):
                    ready = prefix + "-decision-ready"
                    wait_for(ready, terminal_state)
                    baseline = professor_ink(output / f"scummvm-{ready}.png")
                    choose_terminal(choice)
                    caption = prefix + "-" + choice + "-consequence"
                    terminal_regions = tuple(region for _rgb, region, _click_point in decisions.values())
                    def consequence_ink(frame):
                        return terminal_caption_delta(
                            professor_ink(output / f"scummvm-{frame}.png"),
                            baseline, terminal_regions)
                    # Keep every real frame until the game ends, rather than
                    # overwriting the last visible caption with a blank exit.
                    from PIL import ImageGrab
                    observations = report.setdefault("ending_observations", {}).setdefault(prefix, [])
                    deadline = time.monotonic() + 30
                    points = None
                    while time.monotonic() < deadline and process.poll() is None:
                        frame = f"{caption}-{len(observations):03d}"
                        image = ImageGrab.grab(xdisplay=os.environ["DISPLAY"])
                        if image.size != (1024, 768):
                            raise RuntimeError(f"Unexpected Professor viewport: {image.size}")
                        image.save(output / f"scummvm-{frame}.png", compress_level=1)
                        # Exit may occur between poll and capture.
                        if not professor_laboratory_visible(output / f"scummvm-{frame}.png"):
                            observations.append({"frame": frame, "laboratory": False})
                            time.sleep(0.1)
                            continue
                        ink = consequence_ink(frame)
                        state = terminal_state(frame, choice)
                        observations.append({"frame": frame, "state": state, "glyphs": len(ink),
                                             "markers": {name: [
                                                 _bound_actor_measure(output, frame, rgb, region)[0],
                                                 _bound_actor_measure(output, frame, (60, 220, 90), region)[0]]
                                                 for name, (rgb, region, _) in decisions.items()}})
                        if state and len(ink) >= 40:
                            points = ink
                            image.save(output / f"scummvm-{caption}.png", compress_level=1)
                            break
                        time.sleep(0.1)
                    if points is None:
                        raise RuntimeError(f"Professor did not show {choice} consequence before exit: {observations[-3:]}")
                    left, top = min(x for x, _ in points), min(y for _, y in points)
                    try:
                        exit_code = process.wait(timeout=30)
                    except subprocess.TimeoutExpired as error:
                        raise RuntimeError(f"{choice}: native game did not end") from error
                    if exit_code != 0:
                        raise RuntimeError(f"{choice}: native game exited with {exit_code}")
                    report[prefix + "_ending"] = choice
                    report[prefix + "_ending_exit_code"] = exit_code
                    return {(x - left, y - top) for x, y in points}

                first, second = (("protect", "publish") if professor_cafe_first
                                 else ("publish", "protect"))
                first_caption = finish_decision(first, "uninterrupted")
                if hashlib.sha256(slot.read_bytes()).hexdigest() != digest:
                    raise RuntimeError("Decision changed the saved checkpoint")
                process = subprocess.Popen([*args, "--save-slot=1", "tentacle"],
                                           stdout=log, stderr=subprocess.STDOUT, env=environment)
                wait_for("loaded-decision", terminal_state, timeout=75)
                time.sleep(4)
                laboratory_conversations("loaded")
                report["loaded_both_lab_knowledge_and_inventory_restored"] = True

                if not professor_notebook:
                    # Verify the original archive clue after load and prove the
                    # saved pass still authorizes the ordinary return route.
                    _walk_click(448, 400)
                    wait_for("loaded-cafe", lambda f: witness_ready(f) and inventory_preserved(f))
                    time.sleep(3)
                    _capture(output, "loaded-witness-ready")
                    _, center = _actor_body_measure(output, "loaded-witness-ready", witness_rgb, witness_region)
                    if center is None:
                        raise RuntimeError("Witness missing after loading")
                    witness_baseline = professor_ink(output / "scummvm-loaded-witness-ready.png")
                    def loaded_witness_ink(frame):
                        return professor_ink(output / f"scummvm-{frame}.png") - witness_baseline
                    _click(330, 560)
                    _click(*center)
                    wait_for("loaded-witness-hint", lambda f: witness_ready(f) and inventory_preserved(f)
                             and len(loaded_witness_ink(f)) >= 40)
                    points = loaded_witness_ink("loaded-witness-hint")
                    left, top = min(x for x, _ in points), min(y for _, y in points)
                    loaded_witness_hint = {(x - left, y - top) for x, y in points}
                    if len(witness_learned & loaded_witness_hint) / len(witness_learned | loaded_witness_hint) < 0.85:
                        raise RuntimeError("Witness knowledge lost in native save")
                    wait_for("loaded-witness-done", lambda f: witness_ready(f) and inventory_preserved(f)
                             and len(loaded_witness_ink(f)) < 10)
                    report["loaded_witness_knowledge_restored"] = True
                    _walk_click(448, 400)
                    wait_for("loaded-archive", lambda f: comparison_state(f, solved=True)
                             and inventory_preserved(f))
                    time.sleep(3)
                    loaded_archive_hint = talk_to_archivist("loaded-archive-hint")
                    if len(archive_hint & loaded_archive_hint) / len(archive_hint | loaded_archive_hint) < 0.85:
                        raise RuntimeError("Archive knowledge lost in native save")
                    report["loaded_archive_knowledge_restored"] = True
                    enter_cafe()
                    wait_for("loaded-cafe-reentry", lambda f: witness_ready(f) and inventory_preserved(f))
                    time.sleep(3)
                _walk_click(768, 400)
                wait_for("loaded-lab-return", terminal_state)
                time.sleep(4)
                laboratory_conversations("loaded-return")
                second_caption = finish_decision(second, "loaded")
                overlap = len(first_caption & second_caption) / len(first_caption | second_caption)
                if overlap >= 0.85:
                    raise RuntimeError("Both native endings displayed the same consequence caption")
                if hashlib.sha256(slot.read_bytes()).hexdigest() != digest:
                    raise RuntimeError("Saved checkpoint changed during alternate ending replay")
                report["native_save_sha256"] = digest
                report["native_ending_caption_overlap"] = overlap
                report["native_both_endings_from_same_checkpoint"] = True
                report["passed"] = True
                return report
            if reward_rgb is not None:
                def await_frame(label, predicate, timeout=20):
                    deadline = time.monotonic() + timeout
                    while time.monotonic() < deadline:
                        if process.poll() is not None:
                            raise RuntimeError(f"ScummVM exited during {label}")
                        _capture(output, label)
                        if predicate(label):
                            return
                        time.sleep(0.35)
                    raise RuntimeError(f"Lighthouse gameplay did not reach {label}: {report}")

                deadline = time.monotonic() + 30
                pixels = 0
                while time.monotonic() < deadline:
                    _capture(output, "reward")
                    pixels = colored_item_pixels(output, "reward", reward_rgb, inventory=True)
                    if pixels >= 40:
                        break
                    time.sleep(0.35)
                report["reward_inventory_pixels"] = pixels
                report["reward_scene_pixels"] = colored_item_pixels(output, "reward", reward_rgb)
                if pixels < 40 or report["reward_scene_pixels"] >= 10:
                    raise RuntimeError(f"Conversation did not transfer hidden reward: {report}")
                harbor = next(room for room in exported.rooms if room.name == "Harbor")

                def harbor_ink(frame):
                    return lighthouse_caption_ink(output / f"scummvm-{frame}.png", harbor)

                baseline = harbor_ink("reward")

                def repeat_ink(frame):
                    return len(harbor_ink(frame) - baseline)

                _click(330, 560)
                time.sleep(0.25)
                if bound_actor_rgb is not None:
                    count, center = _actor_body_measure(output, "reward", bound_actor_rgb, bound_actor_region)
                    if count < 1200 or center is None:
                        raise RuntimeError("Authored NPC disappeared after the first conversation")
                    _click(*center)
                else:
                    _click(*_color_center(output, "reward", ACTOR_RGB))
                await_frame("reward-repeat-caption", lambda f: repeat_ink(f) >= 40
                            and close_rgb(scene_pixel(output, f), (70, 130, 190)))
                report["repeated_reward_caption_ink"] = repeat_ink("reward-repeat-caption")
                await_frame("reward-repeated", lambda f: repeat_ink(f) < 10
                            and close_rgb(scene_pixel(output, f), (70, 130, 190)))
                report["repeated_reward_dismissed_ink"] = repeat_ink("reward-repeated")
                repeated = colored_item_pixels(output, "reward-repeated", reward_rgb, inventory=True)
                report["repeated_inventory_pixels"] = repeated
                report["repeated_reward_scene_pixels"] = colored_item_pixels(output, "reward-repeated", reward_rgb)
                if repeated != pixels or report["repeated_reward_scene_pixels"] >= 10:
                    raise RuntimeError(f"Repeated conversation changed reward visibility or inventory: {report}")

                # A deliberately optional pickup is neither a door requirement
                # nor a decoration. Try it on the locked door in this same game.
                note = authored_item_center(output, "reward-repeated", note_rgb)
                if lighthouse_before_note_observer is not None:
                    report["harbor_note_observation"] = lighthouse_before_note_observer(output, process, note)
                _click(328, 506)
                _click(*note)
                def note_picked(frame):
                    closed, opened, key_count, note_count = door_transition_pixels(frame)
                    return (close_rgb(scene_pixel(output, frame), (70, 130, 190))
                            and closed >= 40 and opened < 10 and key_count == pixels
                            and note_count >= 40
                            and colored_item_pixels(output, frame, note_rgb) < 10)

                await_frame("note-picked", note_picked)
                picked = door_transition_pixels("note-picked")
                report["native_door_state_pixels"]["note-picked"] = picked
                note_pixels = picked[3]
                for point in ((408, 506),
                              authored_item_center(output, "note-picked", note_rgb, inventory=True),
                              door_center(output, "note-picked")):
                    _click(*point)
                    time.sleep(0.3)
                time.sleep(3)
                _capture(output, "wrong-item")
                wrong_item = door_transition_pixels("wrong-item")
                report["native_door_state_pixels"]["wrong-item"] = wrong_item
                report["wrong_item_preserved"] = (
                    wrong_item[0] >= 40 and wrong_item[1] < 10
                    and close_rgb(scene_pixel(output, "wrong-item"), (70, 130, 190))
                    and wrong_item[2:] == [pixels, note_pixels])
                if not report["wrong_item_preserved"]:
                    raise RuntimeError(f"Optional item incorrectly changed door or inventory: {report}")

                # Continue the same game and inventory, rather than starting
                # a separate door/return fixture.
                key_frame, key_rgb = "wrong-item", reward_rgb
                if replacement_rgb is not None:
                    old_key = authored_item_center(output, "wrong-item", reward_rgb, inventory=True)
                    for point in ((408, 506), old_key, door_center(output, "wrong-item")):
                        _click(*point)
                        time.sleep(0.3)
                    time.sleep(3)
                    _capture(output, "old-key-blocked")
                    blocked = door_transition_pixels("old-key-blocked")
                    assert (close_rgb(scene_pixel(output, "old-key-blocked"), (70, 130, 190))
                            and blocked[0] >= 40 and blocked[1] < 10 and blocked[2:] == [pixels, note_pixels]
                            and colored_item_pixels(output, "old-key-blocked", replacement_rgb, inventory=True) < 10)
                    marker = authored_item_center(output, "old-key-blocked", replacement_rgb)
                    _click(328, 506)
                    _click(*marker)
                    def replacement_picked(frame):
                        closed, opened, key_count, note_count = door_transition_pixels(frame)
                        return (close_rgb(scene_pixel(output, frame), (70, 130, 190))
                                and closed >= 40 and opened < 10 and [key_count, note_count] == [pixels, note_pixels]
                                and colored_item_pixels(output, frame, replacement_rgb, inventory=True) >= 40
                                and colored_item_pixels(output, frame, replacement_rgb) < 10)
                    await_frame("replacement-picked", replacement_picked)
                    report["old_reward_did_not_open_workshop"] = True
                    report["lighthouse_replacement_pickup"] = {"click": list(marker), "item": lighthouse_key_replacement}
                    key_frame, key_rgb = "replacement-picked", replacement_rgb
                key = authored_item_center(output, key_frame, key_rgb, inventory=True)
                target = door_center(output, key_frame)
                for point in ((408, 506), key, target):
                    _click(*point)
                    time.sleep(0.3)
                def door_opened(frame):
                    closed, opened, key_count, note_count = door_transition_pixels(frame)
                    return (close_rgb(scene_pixel(output, frame), (70, 130, 190))
                            and closed < 10 and opened >= 40
                            and [key_count, note_count] == [pixels, note_pixels])

                await_frame("opened", door_opened)
                report["native_door_state_pixels"]["opened"] = door_transition_pixels("opened")
                report["door_opened"] = True
                _walk_click(*open_door_center(output, "opened"))
                await_frame("workshop", lambda f: close_rgb(scene_pixel(output, f), (120, 70, 180))
                            and door_pixels(output, f) >= 40)
                report["workshop_arrived"] = True
                # Measure the settled arrival before any further gameplay input.
                _run(["xdotool", "mousemove", "10", "10"])
                time.sleep(3)
                _capture(output, "workshop-arrival")
                arrival_x, arrival_y = _fixed_room_ego_position(output / "scummvm-workshop-arrival.png")
                if arrival_x is None or arrival_y is None:
                    raise RuntimeError("Native Ego not visible at workshop arrival")
                report["native_workshop_arrival_x"] = arrival_x
                report["native_workshop_arrival_y"] = arrival_y
                workshop_room = next(r for r in exported.rooms if r.name == "Workshop")
                fuse_hotspot = next(h for h in workshop_room.hotspots if h.id == "DoorLocalRestorePower")
                if fuse_hotspot.authored_hotspot_position:
                    from PIL import Image
                    with Image.open(output / "scummvm-workshop-arrival.png") as frame:
                        # Convert the fixed native room coordinates to the 2x viewport.
                        marker = frame.convert("RGB").getpixel((192 + 2 * 57, 184 + 2 * 85))
                    if not close_rgb(marker, (39, 197, 173), 8):
                        raise RuntimeError(f"Lighthouse authored background not visible: {marker}")
                    report["native_workspace_background_marker"] = list(marker)
                    report["native_workspace_fuse_position"] = [fuse_hotspot.x, fuse_hotspot.y]
                if workshop_boundary_x is None:
                    workshop_box, = workshop_room.walkboxes
                    expected_boundary = min(x for x, _ in workshop_box.corners)
                else:
                    expected_boundary = workshop_boundary_x
                # A blank-scene click outside the authored left walking edge
                # must stop Ego at the boundary, not at the requested X=4.
                _walk_click(200, 424)
                _run(["xdotool", "mousemove", "10", "10"])
                time.sleep(3)
                def workshop_boundary(frame):
                    x = _fixed_room_ego_x(output / f"scummvm-{frame}.png")
                    return (close_rgb(scene_pixel(output, frame), (120, 70, 180))
                            and x is not None and abs(x - expected_boundary) <= 8)

                await_frame("workshop-boundary", workshop_boundary)
                time.sleep(2)
                _capture(output, "workshop-boundary-settled")
                if not workshop_boundary("workshop-boundary-settled"):
                    raise RuntimeError("Ego did not stop at the authored workshop walking edge")
                report["native_workshop_boundary_x"] = _fixed_room_ego_x(
                    output / "scummvm-workshop-boundary-settled.png")
                if workshop_exchange_scale:
                    # Sample the same costume and direction at one X, walking
                    # down toward both Y positions in the imported perspective.
                    def exchange_pose(y):
                        label = f"workshop-scale-y{y}"
                        _walk_click(192 + 2 * 80, 184 + 2 * y)
                        _run(["xdotool", "mousemove", "10", "10"])

                        def measure(frame):
                            return _workshop_exchange_pose(output / f"scummvm-{frame}.png", 80)

                        def at_pose(frame):
                            _, x, foot = measure(frame)
                            return (close_rgb(scene_pixel(output, frame), (120, 70, 180))
                                    and x is not None and abs(x - 80) <= 8 and abs(foot - y) <= 7)

                        await_frame(label, at_pose)
                        time.sleep(1.3)
                        _capture(output, label)
                        if not at_pose(label):
                            raise RuntimeError(f"Imported perspective sample did not settle: {label}: {measure(label)}")
                        return measure(label)[0]

                    exchange_pose(85)
                    far = exchange_pose(95)
                    near = exchange_pose(135)
                    report["native_workshop_exchange_scale"] = {"y95_pixels": far, "y135_pixels": near}
                    verify_workshop_scale_profile(far, near, workshop_scale_profile)
                if workshop_room_transition:
                    phases = {}
                    for transition_mode in ("normal", "escape"):
                        prefix = f"workshop-transition-{transition_mode}"
                        _walk_click(192 + 2 * 116, 184 + 2 * 119)
                        _run(["xdotool", "mousemove", "10", "10"])
                        await_frame(prefix + "-at-door", lambda frame:
                                    lighthouse_switch_arrived(output / f"scummvm-{frame}.png", (116, 119)))
                        time.sleep(1.0)
                        phases[transition_mode] = _observe_workshop_room_transition(
                            output, prefix, skip=transition_mode == "escape", process=process)
                        ready = prefix + "-harbor"
                        await_frame(ready, lambda f: close_rgb(scene_pixel(output, f), (70, 130, 190))
                                    and door_state_pixels(output, f)[1] >= 40)
                        _walk_click(*open_door_center(output, ready))
                        await_frame(prefix + "-return", lambda f: close_rgb(scene_pixel(output, f), (120, 70, 180))
                                    and door_pixels(output, f) >= 40)
                        time.sleep(1.0)
                    report["native_room_transition"] = phases
                    if phases["normal"]["exit-partial"] - phases["escape"]["exit-partial"] < 1:
                        raise RuntimeError("The Escape replay did not skip the authored 3-second hold.")
                if workshop_observer is not None:
                    _walk_click(192 + 2 * 116, 184 + 2 * 119)
                    _run(["xdotool", "mousemove", "10", "10"])
                    await_frame("workshop-observation-ready", lambda frame:
                                lighthouse_switch_arrived(output / f"scummvm-{frame}.png", (116, 119)))
                    report["workshop_action_observation"] = workshop_observer(output, process)
                # Continue the same reference game with its authored local recipe.
                if manifest.get("condition") != "end_game" or (
                        manifest.get("room_id"), manifest.get("hotspot_id"), manifest.get("verb")) != (
                        "Harbor", "HarborMaster", "TalkTo"):
                    raise RuntimeError("Lighthouse must declare an actual NPC-triggered ending")
                ingredient_rgbs = [tuple(i["rgb"]) for i in recipe["ingredients"]]
                result_rgb = tuple(recipe["result"]["rgb"])
                # The local fuse box is distinct from the free return exit.
                # Workshop is a fixed 320px viewport; use separated authored regions.
                left = 192 + 2 * fuse_hotspot.x
                top = 184 + 2 * fuse_hotspot.y
                box_region = (left, top, left + 2 * fuse_hotspot.width, top + 2 * fuse_hotspot.height)
                box_click = (left + fuse_hotspot.width, top + fuse_hotspot.height)
                return_click = (448, 400)
                closed_rgb, powered_rgb = (60, 220, 90), (50, 220, 220)

                def box_state(frame, powered=False):
                    expected, absent = ((powered_rgb, closed_rgb) if powered
                                        else (closed_rgb, powered_rgb))
                    return (_bound_actor_measure(output, frame, expected, box_region)[0] >= 40
                            and _bound_actor_measure(output, frame, absent, box_region)[0] < 10)

                def passage_ready(frame, rgb, x):
                    region = (x - 16, 384, x + 16, 416)
                    return (close_rgb(scene_pixel(output, frame), rgb)
                            and _bound_actor_measure(output, frame, closed_rgb, region)[0] >= 40)

                lamp_region = (512, 312, 544, 344)

                def lamp_pixels(frame):
                    # Fixed order in every report: unlit, lit.
                    return [_bound_actor_measure(output, frame, rgb, lamp_region)[0]
                            for rgb in (closed_rgb, (255, 220, 75))]

                def lamp_state(frame, lit=False):
                    if not close_rgb(scene_pixel(output, frame), (40, 45, 75)):
                        return False
                    counts = lamp_pixels(frame)
                    return counts[int(lit)] >= 40 and counts[int(not lit)] < 10

                def record_lamp(frame):
                    report.setdefault("native_lamp_state_pixels", {})[frame] = lamp_pixels(frame)

                def verify_machine_foreground():
                    from .scumm_room_visual_probe import black_costume_pixels

                    # This route walks at world Y=100. Ignore the floor band
                    # from Y=136, where scene redraw/GUI edge pixels are not
                    # part of Ego or the foreground-mask observation.
                    def costume_pixels(frame):
                        return black_costume_pixels(output / f"scummvm-{frame}.png",
                                                    crop="640x168+192+288")

                    def machine_actor_at(frame, expected):
                        x, foot = _fixed_room_ego_position(output / f"scummvm-{frame}.png", bottom=456)
                        return (close_rgb(scene_pixel(output, frame), (80, 95, 115))
                                and x is not None and abs(x - expected) <= 10 and abs(foot - 100) <= 8
                                and costume_pixels(frame) >= 100)

                    _run(["xdotool", "mousemove", "10", "10"])
                    await_frame("machine-foreground-before", lambda f: machine_actor_at(f, 60))
                    _walk_click(192 + 184 * 2, 384)
                    _run(["xdotool", "mousemove", "10", "10"])
                    await_frame("machine-foreground-hidden", lambda f:
                                close_rgb(scene_pixel(output, f), (80, 95, 115))
                                and costume_pixels(f) <= 10)
                    time.sleep(2)
                    _capture(output, "machine-foreground-hidden-settled")
                    if (not close_rgb(scene_pixel(output, "machine-foreground-hidden-settled"), (80, 95, 115))
                            or costume_pixels("machine-foreground-hidden-settled") > 10):
                        raise RuntimeError("Ego did not stay hidden behind the foreground machinery")
                    _walk_click(192 + 240 * 2, 384)
                    _run(["xdotool", "mousemove", "10", "10"])
                    await_frame("machine-foreground-after", lambda f: machine_actor_at(f, 240))
                    report["native_machine_foreground_pixels"] = [
                        costume_pixels(f) for f in ("machine-foreground-before",
                                                     "machine-foreground-hidden-settled",
                                                     "machine-foreground-after")]

                def verify_lantern_perspective():
                    lantern = next(room for room in exported.rooms if room.name == "LanternRoom")
                    width = lantern.geometry.room_width
                    if width != 320 or any(
                            lantern.pixels[y * width + x] != lantern.pixels[y * width + 8]
                            for y in range(144) for x in range(44, 116)):
                        raise RuntimeError("Lantern perspective lane is not an unobstructed uniform authored backdrop")
                    counts = []
                    # Keep every requested point inside the 144-line playable
                    # viewport; Y145 would fall into the native GUI boundary.
                    for index, y in enumerate((90, 115, 140, 90)):
                        label = f"lantern-perspective-{index}-{y}"
                        _walk_click(192 + 80 * 2, 184 + y * 2)
                        _run(["xdotool", "mousemove", "10", "10"])

                        def actor_at(frame):
                            count, x, bottom = _lantern_ego_measure(
                                output / f"scummvm-{frame}.png")
                            return (close_rgb(scene_pixel(output, frame), (40, 45, 75))
                                    and count >= 300 and x is not None
                                    and abs(x - 80) <= 8 and abs(bottom - y) <= 8)

                        await_frame(label, actor_at)
                        time.sleep(2)
                        _capture(output, label)
                        if not actor_at(label):
                            raise RuntimeError(f"Ego did not settle at perspective sample Y={y}")
                        counts.append(_lantern_ego_measure(output / f"scummvm-{label}.png")[0])
                    report["native_lantern_perspective_pixels"] = counts

                def visit_lantern(prefix, verify_foreground=False):
                    _walk_click(768, 400)
                    await_frame(prefix + "-machine", lambda f: passage_ready(f, (80, 95, 115), 768))
                    if verify_foreground:
                        verify_machine_foreground()
                    _walk_click(768, 400)
                    await_frame(prefix + "-lantern", lambda f: passage_ready(f, (40, 45, 75), 448))
                    time.sleep(3)

                def return_to_workshop(prefix, predicate):
                    _walk_click(448, 400)
                    await_frame(prefix + "-machine-return", lambda f: passage_ready(f, (80, 95, 115), 448))
                    _walk_click(448, 400)
                    await_frame(prefix + "-workshop", predicate)

                switch = next(h for r in exported.rooms if r.name == "LanternRoom"
                              for h in r.hotspots if h.id == "LightSwitch")

                def push_switch():
                    _push_terminal(192 + switch.x * 2 + switch.width,
                                   184 + switch.y * 2 + switch.height)

                visit_lantern("without-power", verify_foreground=True)
                verify_lantern_perspective()
                await_frame("lamp-before", lamp_state)
                record_lamp("lamp-before")
                if lantern_observer is not None:
                    report["lantern_action_observation"] = lantern_observer(output, process)
                push_switch()

                def blocked_after_approach(frame):
                    return (lamp_state(frame) and lighthouse_switch_arrived(
                        output / f"scummvm-{frame}.png", (switch.x, switch.y)))

                await_frame("lamp-blocked-approached", blocked_after_approach)
                time.sleep(2)
                _capture(output, "lamp-blocked")
                if not blocked_after_approach("lamp-blocked"):
                    raise RuntimeError("Lamp changed without power or Ego did not settle at switch")
                report["native_lamp_blocked_ego_position"] = _fixed_room_ego_position(
                    output / "scummvm-lamp-blocked.png")
                record_lamp("lamp-blocked")
                report["light_blocked_without_power"] = True
                return_to_workshop("without-power", lambda f:
                                   close_rgb(scene_pixel(output, f), (120, 70, 180)) and box_state(f))

                # Count in manifest order: ingredient A, ingredient B, result, key, note.
                def recipe_inventory(frame):
                    return inventory_marker_pixels(
                        output, frame, (*ingredient_rgbs, result_rgb, reward_rgb, note_rgb))

                from .scumm_save_load_probe import (
                    open_native_global_menu, verify_global_menu_ready,
                    verify_no_original_menu_behind_gmm, verify_save_menu_open,
                )

                def save_checkpoint(prefix, name, predicate):
                    before = _manual_save_paths(saves)
                    time.sleep(3)
                    await_frame(prefix + "save-ready", predicate)
                    open_native_global_menu()
                    time.sleep(2)
                    _capture(output, prefix + "save-menu")
                    menu = output / f"scummvm-{prefix}save-menu.png"
                    report[prefix.replace("-", "_") + "native_save_menu"] = verify_global_menu_ready(menu)
                    verify_no_original_menu_behind_gmm(menu)
                    verify_save_menu_open(output / f"scummvm-{prefix}save-ready.png", menu)
                    _click(512, 367)
                    time.sleep(2)
                    _capture(output, prefix + "save-picker")
                    verify_save_menu_open(menu, output / f"scummvm-{prefix}save-picker.png")
                    _click(298, 285)  # New Save
                    time.sleep(2)
                    _run(["xdotool", "type", "--clearmodifiers", "--delay", "60", name], timeout=15)
                    _click(618, 414)
                    await_frame(prefix + "saved-checkpoint", lambda f:
                                _new_manual_save(saves, before) is not None and predicate(f))
                    saved = _new_manual_save(saves, before)
                    if saved is None:
                        raise RuntimeError("New native manual save disappeared")
                    return saved

                def reload_checkpoint(slot):
                    nonlocal process
                    # Intentional probe restart, not a game ending.
                    process.terminate()
                    try:
                        process.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait(timeout=5)
                    process = subprocess.Popen([*args, f"--save-slot={int(slot.suffix[2:])}", "tentacle"],
                                               stdout=log, stderr=subprocess.STDOUT, env=environment)

                def observe_handoff(stage):
                    if workshop_handoff_observer is None:
                        return
                    observations = workshop_handoff_observer(
                        output, stage, await_frame, save_checkpoint, reload_checkpoint,
                        (ingredient_rgbs, reward_rgb, note_rgb), return_click,
                        (bound_actor_rgb, bound_actor_region))
                    report.setdefault("workshop_handoff_observation", {}).update(observations or {})

                _capture(output, "recipe-ready")
                wrong_fuse_before = recipe_inventory("recipe-ready")
                report["wrong_fuse_before_inventory"] = wrong_fuse_before
                if (not close_rgb(scene_pixel(output, "recipe-ready"), (120, 70, 180))
                        or not box_state("recipe-ready")
                        or max(wrong_fuse_before[:3]) >= 10
                        or wrong_fuse_before[3:] != [pixels, note_pixels]):
                    raise RuntimeError("Unexpected Workshop state before wrong fuse use")
                for point in ((408, 506),
                              authored_item_center(output, "recipe-ready", note_rgb, inventory=True),
                              box_click):
                    _click(*point)
                    time.sleep(0.3)
                time.sleep(3)
                _capture(output, "wrong-fuse")
                wrong_fuse_after = recipe_inventory("wrong-fuse")
                report["wrong_fuse_after_inventory"] = wrong_fuse_after
                if (not close_rgb(scene_pixel(output, "wrong-fuse"), (120, 70, 180))
                        or not box_state("wrong-fuse")
                        or wrong_fuse_after != wrong_fuse_before):
                    raise RuntimeError("Wrong item changed the fuse box or inventory")
                report["wrong_fuse_preserved"] = True
                # Preserve the pre-action recipe-ready screenshot for
                # diagnosis of the recorded wrong_fuse_before_inventory.
                _capture(output, "recipe-pickup-ready")
                if colored_item_pixels(output, "recipe-pickup-ready", result_rgb, inventory=True) >= 10 or (
                        colored_item_pixels(output, "recipe-pickup-ready", result_rgb) >= 10):
                    raise RuntimeError("Crafted result already exists before the recipe")
                if workshop_inventory_observer is not None:
                    report["workshop_inventory_observation"] = {
                        "before": workshop_inventory_observer(output, process, "before"),
                    }
                    _capture(output, "recipe-pickup-ready")
                if workshop_handoff_observer is not None:
                    observe_handoff("before-pickup")
                    _capture(output, "recipe-pickup-ready")
                frame = "recipe-pickup-ready"
                for index, rgb in enumerate(ingredient_rgbs):
                    center = authored_item_center(output, frame, rgb)
                    # Allow the stock mouse watcher to sample each target.
                    # Without this, this route can walk to the ingredient
                    # with the previous verb instead of picking it up.
                    _run(["xdotool", "mousemove", "328", "506", "sleep", "0.15", "click", "1",
                          "sleep", "0.25", "mousemove", *map(str, center), "sleep", "0.15", "click", "1"],
                         timeout=5)
                    frame = f"ingredient-{index}"
                    await_frame(frame, lambda f: colored_item_pixels(output, f, rgb, inventory=True) >= 40
                                and colored_item_pixels(output, f, rgb) < 10)
                _run(["xdotool", "mousemove", "10", "10"])
                if workshop_inventory_observer is not None:
                    report["workshop_inventory_observation"]["held"] = workshop_inventory_observer(
                        output, process, "held")
                observe_handoff("after-pickup")
                _capture(output, "recipe-before-combination")
                frame = "recipe-before-combination"
                before_recipe = recipe_inventory(frame)
                report["wrong_recipe_before_inventory"] = before_recipe
                if (any(count < 40 for count in before_recipe[:2])
                        or before_recipe[2] >= 10 or before_recipe[3:] != [pixels, note_pixels]):
                    raise RuntimeError("Recipe ingredients or unrelated inventory missing before combination")
                # Wrong pair: one ingredient and the previously collected note.
                for point in ((408, 506),
                              authored_item_center(output, frame, ingredient_rgbs[0], inventory=True),
                              authored_item_center(output, frame, note_rgb, inventory=True)):
                    _click(*point)
                    time.sleep(0.3)
                _run(["xdotool", "mousemove", "10", "10"])
                time.sleep(3)
                _capture(output, "wrong-recipe")
                wrong_recipe_after = recipe_inventory("wrong-recipe")
                report["wrong_recipe_after_inventory"] = wrong_recipe_after
                if (not close_rgb(scene_pixel(output, "wrong-recipe"), (120, 70, 180))
                        or not box_state("wrong-recipe")
                        or wrong_recipe_after != before_recipe):
                    raise RuntimeError("Wrong combination modified the Workshop or inventory")
                report["wrong_recipe_preserved"] = True

                def recipe_ready(frame):
                    return (close_rgb(scene_pixel(output, frame), (120, 70, 180))
                            and box_state(frame) and recipe_inventory(frame) == before_recipe
                            and max(scene_marker_pixels(output, frame, (*ingredient_rgbs, result_rgb))) < 10)

                recipe_slot = save_checkpoint("recipe-", "Lighthouse ingredients", recipe_ready)
                recipe_digest = hashlib.sha256(recipe_slot.read_bytes()).hexdigest()
                report["recipe_checkpoint_inventory"] = recipe_inventory("recipe-saved-checkpoint")
                ingredient_ids = [item["item_id"] for item in recipe["ingredients"]]

                def combine_recipe(frame, indices, label):
                    for point in ((408, 506), *(authored_item_center(
                            output, frame, ingredient_rgbs[index], inventory=True) for index in indices)):
                        _click(*point)
                        time.sleep(0.3)
                    _run(["xdotool", "mousemove", "10", "10"])

                    def combined(f):
                        counts = recipe_inventory(f)
                        return (close_rgb(scene_pixel(output, f), (120, 70, 180))
                                and box_state(f) and all(count < 10 for count in counts[:2])
                                and counts[2] >= 40 and counts[3:] == [pixels, note_pixels]
                                and max(scene_marker_pixels(output, f, (*ingredient_rgbs, result_rgb))) < 10)

                    await_frame(label, combined)
                    inventory = recipe_inventory(label)
                    slots = inventory_slot_marker_pixels(output, label, result_rgb)
                    if (sum(slots) != inventory[2] or max(slots) < 40
                            or sum(count >= 10 for count in slots) != 1):
                        raise RuntimeError(f"Recipe did not produce exactly one visible result icon: {slots}")
                    return {"order": [ingredient_ids[index] for index in indices],
                            "inventory": inventory, "result_slot_pixels": slots}

                forward = combine_recipe("recipe-saved-checkpoint", (0, 1), "recipe-forward")
                if hashlib.sha256(recipe_slot.read_bytes()).hexdigest() != recipe_digest:
                    raise RuntimeError("Recipe changed its saved checkpoint")
                reload_checkpoint(recipe_slot)
                await_frame("recipe-loaded", recipe_ready, timeout=75)
                report["recipe_loaded_inventory"] = recipe_inventory("recipe-loaded")
                reverse = combine_recipe("recipe-loaded", (1, 0), "repaired-fuse")
                if reverse["inventory"] != forward["inventory"]:
                    raise RuntimeError("Recipe click orders produced different inventory")
                if hashlib.sha256(recipe_slot.read_bytes()).hexdigest() != recipe_digest:
                    raise RuntimeError("Recipe reload changed its saved checkpoint")
                # Keep the original checkpoint in its native slot, and save
                # the repaired state into a new slot later in the same game.
                report["recipe_checkpoint_slot"] = str(recipe_slot.relative_to(output))
                report["recipe_checkpoint_sha256"] = recipe_digest
                report["recipe_replays"] = [forward, reverse]
                report["recipe_combined"] = True
                result_pixels = reverse["inventory"][2]
                if workshop_inventory_observer is not None:
                    report["workshop_inventory_observation"]["consumed"] = workshop_inventory_observer(
                        output, process, "consumed")
                def harbor_with_inventory(frame, *, repaired_fuse_present):
                    if not close_rgb(scene_pixel(output, frame), (70, 130, 190)):
                        return False
                    closed, opened = door_state_pixels(output, frame)
                    if closed >= 10 or opened < 40:
                        return False
                    counts = recipe_inventory(frame)
                    return (max(counts[:2]) < 10
                            and (counts[2] == result_pixels if repaired_fuse_present
                                 else counts[2] < 10)
                            and counts[3:] == [pixels, note_pixels])

                def prepower_harbor(frame):
                    return harbor_with_inventory(frame, repaired_fuse_present=True)

                def restored_harbor(frame):
                    return harbor_with_inventory(frame, repaired_fuse_present=False)

                if bound_actor_rgb is None:
                    raise RuntimeError("Lighthouse NPC requires authored actor evidence")

                transition_harbor_reference = None
                if workshop_room_transition:
                    from PIL import Image
                    with Image.open(output / "scummvm-opened.png") as original:
                        transition_harbor_reference = original.convert("RGB")

                def return_dialogue_ready(frame, harbor_ready):
                    if not harbor_ready(frame) or _lighthouse_dialogue_actor_center(
                            output, frame, bound_actor_rgb, bound_actor_region) is None:
                        return False
                    if transition_harbor_reference is None:
                        return True
                    from .scumm_room_transition_observation import harbor_dialogue_backdrop_settled
                    with Image.open(output / f"scummvm-{frame}.png") as screenshot:
                        return harbor_dialogue_backdrop_settled(screenshot.convert("RGB"),
                                                               transition_harbor_reference)

                _walk_click(*return_click)
                await_frame("harbor-return", lambda f: return_dialogue_ready(f, prepower_harbor))
                report["returned_with_repaired_fuse"] = True
                report["returned_with_open_door_and_key"] = True
                report["optional_note_preserved"] = True
                if bound_actor_rgb is not None:
                    count, _ = _actor_body_measure(output, "harbor-return", bound_actor_rgb, bound_actor_region)
                    report["bound_actor_pixels_after_return"] = count
                    report["legacy_npc_pixels_after_return"] = lighthouse_legacy_marker_pixels(
                        output / "scummvm-harbor-return.png", harbor)
                    if count < 1200 or report["legacy_npc_pixels_after_return"] >= 10:
                        raise RuntimeError("Native NPC binding was not preserved on return")

                # Compare the same NPC from the same arrival position before
                # and after light. Translation-normalize the new glyph mask
                # so a moved but identical caption cannot count as success.
                def caption_shape(frame, baseline):
                    ink = harbor_ink(frame) - baseline
                    if not ink:
                        return set()
                    left = min(x for x, _ in ink)
                    top = min(y for _, y in ink)
                    return {(x - left, y - top) for x, y in ink}

                def start_return_dialogue(frame):
                    center = _lighthouse_dialogue_actor_center(
                        output, frame, bound_actor_rgb, bound_actor_region)
                    if center is None:
                        raise RuntimeError("NPC not visible for return dialogue")
                    baseline = harbor_ink(frame)
                    _click(330, 560)
                    time.sleep(0.25)
                    _click(*center)
                    return baseline

                baseline = start_return_dialogue("harbor-return")
                await_frame("harbor-before-light-caption", lambda f:
                            len(caption_shape(f, baseline)) >= 40 and prepower_harbor(f))
                original_caption = caption_shape("harbor-before-light-caption", baseline)
                report["native_prelight_inventory"] = {
                    "original-caption": recipe_inventory("harbor-before-light-caption"),
                }
                await_frame("harbor-before-light-dismissed", lambda f:
                            len(caption_shape(f, baseline)) < 10 and prepower_harbor(f))
                report["native_prelight_inventory"]["original-dismissed"] = recipe_inventory(
                    "harbor-before-light-dismissed")
                report["prelight_dialogue_finished"] = True
                harbor_door = open_door_center(output, "harbor-before-light-dismissed")
                if harbor_observer is not None:
                    report["harbor_action_observation"] = harbor_observer(output, process, harbor_door)
                    if lighthouse_return_checkpoint_only:
                        if linked_digests(game_directory) != report["native_linked_before_sha256"]:
                            raise RuntimeError("Lighthouse linked resources changed during the return probe")
                        report["return_checkpoint_observed"] = True
                        return report
                _walk_click(*harbor_door)
                def power_checkpoint_pixels(frame):
                    # Scene-only counts: the consumed ingredients/result must
                    # not reappear in the Workshop, even outside inventory.
                    return scene_marker_pixels(output, frame, (*ingredient_rgbs, result_rgb)) + [
                        _bound_actor_measure(output, frame, rgb, box_region)[0]
                        for rgb in (closed_rgb, powered_rgb)]

                def power_before(frame):
                    if not close_rgb(scene_pixel(output, frame), (120, 70, 180)):
                        return False
                    counts = recipe_inventory(frame)
                    if max(counts[:2]) >= 10 or counts[2:] != [result_pixels, pixels, note_pixels]:
                        return False
                    world = power_checkpoint_pixels(frame)
                    return max(world[:3]) < 10 and world[3] >= 40 and world[4] < 10

                await_frame("workshop-revisit", power_before)
                report["power_before_inventory"] = recipe_inventory("workshop-revisit")
                report["power_before_workshop_pixels"] = power_checkpoint_pixels("workshop-revisit")
                for point in ((408, 506),
                              authored_item_center(output, "workshop-revisit", result_rgb, inventory=True),
                              box_click):
                    _click(*point)
                    time.sleep(0.3)

                def power_restored(frame):
                    if not close_rgb(scene_pixel(output, frame), (120, 70, 180)):
                        return False
                    counts = recipe_inventory(frame)
                    if max(counts[:3]) >= 10 or counts[3:] != [pixels, note_pixels]:
                        return False
                    world = power_checkpoint_pixels(frame)
                    return max(world[:4]) < 10 and world[4] >= 40

                await_frame("power-restored", power_restored)
                report["power_restored_inventory"] = recipe_inventory("power-restored")
                report["power_restored_workshop_pixels"] = power_checkpoint_pixels("power-restored")
                report["fuse_consumed_power_restored"] = True
                _walk_click(*return_click)
                await_frame("harbor-powered-return", restored_harbor)
                _walk_click(*open_door_center(output, "harbor-powered-return"))
                await_frame("power-persisted", power_restored)
                report["power_persisted_inventory"] = recipe_inventory("power-persisted")
                report["power_persisted_workshop_pixels"] = power_checkpoint_pixels("power-persisted")
                report["power_state_persisted"] = True

                # LH05: save the repaired, still-unlit state with the same native menu.
                slot = save_checkpoint("", "Lighthouse repaired", power_restored)
                if slot == recipe_slot or hashlib.sha256(recipe_slot.read_bytes()).hexdigest() != recipe_digest:
                    raise RuntimeError("Repair checkpoint overwrote the recipe checkpoint")
                report["native_save_created"] = True
                report["native_save_slot"] = str(slot.relative_to(output))
                saved_digest = hashlib.sha256(slot.read_bytes()).hexdigest()
                report["native_saved_inventory"] = recipe_inventory("saved-checkpoint")
                report["native_saved_workshop_pixels"] = power_checkpoint_pixels("saved-checkpoint")

                def finish_game(prefix):
                    _walk_click(*return_click)
                    ready = prefix + "-harbor-success-ready"
                    await_frame(ready, lambda f: return_dialogue_ready(f, restored_harbor))
                    report.setdefault("native_ending_inventory", {})[prefix + "-ready"] = recipe_inventory(ready)
                    baseline = start_return_dialogue(ready)
                    label = prefix + "-harbor-success-caption"

                    def success_caption(frame):
                        ink = caption_shape(frame, baseline)
                        return (40 <= len(ink) < len(original_caption) * 0.85
                                and len(ink ^ original_caption) >= 40
                                and restored_harbor(frame))

                    await_frame(label, success_caption)
                    report["native_ending_inventory"][prefix + "-caption"] = recipe_inventory(label)
                    caption = caption_shape(label, baseline)
                    # No host quit/terminate/key action: the authored native
                    # shutdown must end the process after the visible line.
                    try:
                        exit_code = process.wait(timeout=30)
                    except subprocess.TimeoutExpired as error:
                        raise RuntimeError(f"{prefix}: game did not complete after success dialogue") from error
                    report[prefix + "_native_ending_exit_code"] = exit_code
                    if exit_code != 0:
                        raise RuntimeError(f"{prefix}: native game completion exited with {exit_code}")
                    return caption

                visit_lantern("with-power")
                await_frame("lamp-before-switch", lamp_state)
                record_lamp("lamp-before-switch")
                push_switch()
                await_frame("lamp-lit", lambda f: lamp_state(f, lit=True))
                record_lamp("lamp-lit")
                report["light_enabled_with_power"] = True
                return_to_workshop("with-power", power_restored)
                visit_lantern("light-revisit")
                await_frame("lamp-persisted", lambda f: lamp_state(f, lit=True))
                record_lamp("lamp-persisted")
                report["light_state_persisted"] = True

                # Complete the uninterrupted path first, then load the older
                # checkpoint in a fresh stock interpreter and finish again.
                return_to_workshop("light-revisit", power_restored)
                uninterrupted_caption = finish_game("uninterrupted")
                report["uninterrupted_native_game_ended"] = True
                if hashlib.sha256(slot.read_bytes()).hexdigest() != saved_digest:
                    raise RuntimeError("Native save slot changed after saving the checkpoint")
                process = subprocess.Popen([*args, f"--save-slot={int(slot.suffix[2:])}", "tentacle"],
                                           stdout=log, stderr=subprocess.STDOUT, env=environment)
                await_frame("loaded-workshop", power_restored, timeout=75)
                report["native_loaded_inventory"] = recipe_inventory("loaded-workshop")
                report["native_loaded_workshop_pixels"] = power_checkpoint_pixels("loaded-workshop")
                report["native_saved_room_power_inventory_restored"] = True
                _walk_click(*return_click)

                await_frame("loaded-harbor", lambda f: return_dialogue_ready(f, restored_harbor))
                report["loaded_open_door_restored"] = True
                # A loaded pre-light checkpoint must still give the original
                # nonterminal dialogue, without reissuing the one-time key.
                baseline = start_return_dialogue("loaded-harbor")
                await_frame("loaded-prelight-caption", lambda f:
                            len(caption_shape(f, baseline)) >= 40 and restored_harbor(f))
                loaded_prelight = caption_shape("loaded-prelight-caption", baseline)
                report["native_prelight_inventory"]["loaded-caption"] = recipe_inventory("loaded-prelight-caption")
                prelight_overlap = len(original_caption & loaded_prelight) / len(
                    original_caption | loaded_prelight)
                if prelight_overlap < 0.85:
                    raise RuntimeError("Reloaded pre-light dialogue differs from original")
                report["native_loaded_prelight_caption_overlap"] = prelight_overlap
                await_frame("loaded-prelight-dismissed", lambda f:
                            len(caption_shape(f, baseline)) < 10 and restored_harbor(f))
                report["native_loaded_dialogue_inventory"] = recipe_inventory("loaded-prelight-dismissed")
                _walk_click(*open_door_center(output, "loaded-prelight-dismissed"))
                await_frame("loaded-workshop-revisit", power_restored)
                visit_lantern("loaded")
                await_frame("loaded-lamp-unlit", lamp_state)
                record_lamp("loaded-lamp-unlit")
                report["loaded_light_rolled_back"] = True
                push_switch()
                await_frame("loaded-lamp-lit", lambda f: lamp_state(f, lit=True))
                record_lamp("loaded-lamp-lit")
                report["loaded_light_switch_usable"] = True
                return_to_workshop("loaded", power_restored)
                loaded_caption = finish_game("loaded")
                # A translation-normalized pixel mask of the same spoken text
                # must match closely on both paths; do not infer equality from
                # successful process exit alone.
                overlap = len(uninterrupted_caption & loaded_caption) / len(
                    uninterrupted_caption | loaded_caption)
                report["native_ending_caption_overlap"] = overlap
                if overlap < 0.85:
                    raise RuntimeError("Reloaded game did not produce the same success caption")
                if hashlib.sha256(slot.read_bytes()).hexdigest() != saved_digest:
                    raise RuntimeError("Native save slot changed during reload/replay")
                if hashlib.sha256(recipe_slot.read_bytes()).hexdigest() != recipe_digest:
                    raise RuntimeError("Recipe checkpoint changed during the complete game replay")
                # Fade runs start from the exact save produced above, leaving
                # the completed original puzzle and both endings unchanged.
                from .scumm_project import ScreenFadeStep

                fade_authored = any(
                    (seq.room, seq.hotspot_id, seq.verb) == ("LanternRoom", "LightSwitch", "Pull")
                    and any(isinstance(step, ScreenFadeStep) for step in seq.steps)
                    for seq in exported.interaction_sequences)
                if fade_authored:
                    lantern = next(room for room in exported.rooms if room.name == "LanternRoom")
                    fade_results = {}
                    for mode in ("normal", "escape"):
                        prefix = f"lantern-fade-{mode}"
                        process = subprocess.Popen([*args, f"--save-slot={int(slot.suffix[2:])}", "tentacle"],
                                                   stdout=log, stderr=subprocess.STDOUT, env=environment)
                        try:
                            await_frame(prefix + "-workshop", power_restored, timeout=75)
                            visit_lantern(prefix)
                            await_frame(prefix + "-lamp", lamp_state)
                            fade_results[mode] = _observe_lantern_fade(
                                output, prefix, (192 + 2 * switch.x + switch.width,
                                                 184 + 2 * switch.y + switch.height),
                                skip=mode == "escape", fill_rgb=lantern.palette[0])
                        finally:
                            if process.poll() is None:
                                process.terminate()
                                process.wait(timeout=10)
                    if hashlib.sha256(slot.read_bytes()).hexdigest() != saved_digest:
                        raise RuntimeError("Lamp fade play changed the existing checkpoint")
                    report["native_lantern_fade"] = fade_results
                report["native_save_sha256"] = saved_digest
                report["different_npc_caption_after_light"] = True
                report["npc_caption_ink_before"] = len(original_caption)
                report["npc_caption_ink_after"] = len(loaded_caption)
                # Retain the component counts, not only the derived overlap.
                def caption_comparison(first, second):
                    return [len(first), len(second), len(first & second)]

                report["native_caption_comparisons"] = {
                    "prelight_reload": caption_comparison(original_caption, loaded_prelight),
                    "uninterrupted_ending": caption_comparison(original_caption, uninterrupted_caption),
                    "loaded_ending": caption_comparison(original_caption, loaded_caption),
                    "ending_reload": caption_comparison(uninterrupted_caption, loaded_caption),
                }
                report["native_ending_exit_code"] = report["loaded_native_ending_exit_code"]
                report["native_game_ended"] = True
                report["native_loaded_continued_to_end"] = True
                report["free_passages_and_return"] = True
                report["native_project_after_sha256"] = hashlib.sha256(
                    (game_directory / "project.json").read_bytes()).hexdigest()
                if report["native_project_after_sha256"] != report["native_project_before_sha256"]:
                    raise RuntimeError("Lighthouse measurement project changed during native gameplay")
                report["native_linked_after_sha256"] = linked_digests(game_directory)
                if report["native_linked_after_sha256"] != report["native_linked_before_sha256"]:
                    raise RuntimeError("Lighthouse linked resources changed during native gameplay")
                report["room_route"] = ["Harbor", "Workshop", "MachineRoom", "LanternRoom", "MachineRoom",
                                        "Workshop", "Harbor", "Workshop", "Harbor", "Workshop",
                                        "MachineRoom", "LanternRoom", "MachineRoom", "Workshop",
                                        "MachineRoom", "LanternRoom", "MachineRoom", "Workshop", "Harbor",
                                        "Workshop", "Harbor", "Workshop",
                                        "MachineRoom", "LanternRoom", "MachineRoom", "Workshop", "Harbor"]
                report["passed"] = True
                return report
            if linear_multispeaker:
                # Each of two consecutive actorSay lines paints different
                # black glyphs above the correctly placed native speakers.
                from PIL import Image

                def line_ink() -> set[tuple[int, int]]:
                    return _speech_ink(output / "scummvm-linear.png")

                def gesture_ink(color=(220, 80, 80)) -> int:
                    with Image.open(output / "scummvm-linear.png") as frame:
                        rgb = frame.convert("RGB")
                        # The native fixture intentionally separates the
                        # Witness actor from the clicked object and Ego.
                        return sum(close_rgb(rgb.getpixel((col, row)), color, 25)
                                   for row in range(330, 430) for col in range(680, 810))

                def speaker_ink() -> int:
                    with Image.open(output / "scummvm-linear.png") as frame:
                        rgb = frame.convert("RGB")
                        return sum(close_rgb(rgb.getpixel((col, row)), (50, 220, 220), 12)
                                   for row in range(330, 430) for col in range(680, 810))

                first = None
                second = None
                colored = 0
                baseline_red = report.get("gesture_initial_pixels", 0)
                speaker_visible = 0
                first_pose_red = 0
                second_pose_green = 0
                baseline_green = report.get("second_pose_initial_pixels", 0)
                for _ in range(85):
                    if process.poll() is not None:
                        raise RuntimeError("ScummVM exited during linear NPC dialogue")
                    _capture(output, "linear")
                    ink = line_ink()
                    visible_red = gesture_ink() if gesture else 0
                    if gesture:
                        speaker_visible = max(speaker_visible, speaker_ink())
                        if two_poses:
                            # Text glyph changes are independent of the
                            # COST pose interval; measure the color directly.
                            first_pose_red = max(first_pose_red, visible_red)
                            if first_pose_red >= baseline_red + 16:
                                visible_green = gesture_ink((35, 225, 35))
                                if visible_green > second_pose_green:
                                    second_pose_green = visible_green
                                    _capture(output, "second-pose-frame")
                        if visible_red > colored:
                            colored = visible_red
                            _capture(output, "gesture-frame")
                    if first is None and len(ink) >= 100:
                        first = ink
                        _capture(output, "linear-first")
                    elif first is not None and second is None and len(ink) >= 100 and len(
                            first.symmetric_difference(ink)) > 150:
                        second = ink
                        _capture(output, "linear-second")
                    # For two lines of the SAME actor, the native text strip
                    # may reuse glyph positions. The second COST color is the
                    # independent signal; legacy multi-actor text detection
                    # remains unchanged.
                    if (two_poses and first_pose_red >= baseline_red + 16
                            and second_pose_green >= baseline_green + 16):
                        break
                    if not two_poses and second is not None and (not gesture or
                                                colored >= baseline_red + 16):
                        break
                    time.sleep(0.25)
                report.update({"first_speaker_pixels": len(first or ()),
                               "second_speaker_pixels": len(second or ()),
                               "gesture_frame_pixels": colored,
                               "gesture_baseline_pixels": baseline_red,
                               "speaker_costume_pixels": speaker_visible,
                               "two_pose_first_red_pixels": first_pose_red,
                               "two_pose_second_green_pixels": second_pose_green,
                               "answer_pixels_visible": 0,
                               "passed": bool((first or two_poses) and (second or two_poses) and (not gesture or
                                               (speaker_visible >= 16 and
                                                colored >= baseline_red + 16
                                                and (not two_poses or
                                                     (first_pose_red >= baseline_red + 16
                                                      and second_pose_green >= baseline_green + 16)))))})
                if not report["passed"]:
                    raise RuntimeError(f"Native two-speaker text or authored Costume gesture was not visible: {report}")
                if gesture:
                    # Wait until the last spoken message has actually left
                    # the screen; only then may the authored standing reset
                    # have executed. Sample across several animation ticks.
                    finished = False
                    for _ in range(55):
                        if process.poll() is not None:
                            raise RuntimeError("ScummVM exited before gesture reset")
                        _capture(output, "linear")
                        if len(line_ink()) < 20:
                            finished = True
                            break
                        time.sleep(0.25)
                    after = []
                    after_green = []
                    if finished:
                        time.sleep(0.4)
                        # Native actorSay can complete its final talk-stop
                        # animation a few ticks after the text disappears.
                        # Require six consecutive standing samples, not an
                        # instantaneous switch on the first sample.
                        stable = 0
                        for _ in range(35):
                            _capture(output, "linear")
                            current = gesture_ink()
                            after.append(current)
                            green = gesture_ink((35, 225, 35)) if two_poses else 0
                            if two_poses:
                                after_green.append(green)
                            stable = stable + 1 if (current == baseline_red
                                and len(line_ink()) < 20
                                and (not two_poses or green == baseline_green)) else 0
                            if stable >= 6:
                                break
                            time.sleep(0.3)
                        _capture(output, "gesture-stand")
                    # The stationary NPC contains twelve pixels close to the
                    # gesture palette color. Zero is therefore not a valid
                    # standing baseline. Compare against the recorded peak,
                    # and require the post-dialogue samples to be stable.
                    excess = colored - max(after) if after else 0
                    report.update({"gesture_message_finished": finished,
                                   "gesture_after_pixels": after,
                                   "gesture_peak_excess_pixels": excess,
                                   "second_pose_after_pixels": after_green,
                                   "gesture_reset_verified": finished and stable >= 6
                                   and detect_gesture_return(colored, after[-6:])
                                   and (not two_poses or (len(after_green) >= 6
                                        and after_green[-6:] == [baseline_green] * 6))})
                    report["passed"] = report["passed"] and report["gesture_reset_verified"]
                    if not report["passed"]:
                        raise RuntimeError(f"Native Costume did not return to standing pose: {report}")
                return report
            if voice:
                # The native cursor/actor walk to the NPC must complete first.
                time.sleep(3.6)
                _capture(output, "spoken")
            root_y = 120  # same safe entry row in flat and nested menus
            for _ in range(35):
                if process.poll() is not None:
                    raise RuntimeError("ScummVM quit during dialogue")
                _capture(output, "options")
                menu_counts = _answer_row_counts(output, "options", root_y)
                if _answer_row_visible(menu_counts):
                    break
                time.sleep(0.35)
            displayed = sum(border for border, _ in menu_counts)
            report["answer_pixels_visible"] = displayed
            report["answer_slot_pixels"] = menu_counts
            if not _answer_row_visible(menu_counts):
                raise RuntimeError(f"Talk to did not reveal both answer objects: {report}")
            # The two identical-colored answer sprites must not be treated as
            # one ImageMagick bounding box: its center can lie in the gap.
            # Click the actual safe root answer row, not the speech caption.
            answer_x = 192 + 240 * 2 + 16
            answer_y = 184 + root_y * 2 + 16
            _click(330, 560)  # Re-select Talk to; SCUMM may reset the verb.
            _click(answer_x, answer_y)
            if multispeaker:
                # In stock ScummVM, actorSay uses the Actor's black speech
                # color, unlike the player's magenta answer caption. The
                # tested Actor position places its text in this clear strip
                # inside the room, where neither an answer object nor the
                # inherited verb GUI can produce black pixels.
                text_pixels = 0
                for _ in range(60):
                    if process.poll() is not None:
                        raise RuntimeError("ScummVM exited while the native Actor was speaking")
                    _capture(output, "speaker")
                    text_pixels = len(_speech_ink(output / "scummvm-speaker.png"))
                    if text_pixels >= 100:
                        break
                    time.sleep(0.25)
                report["speaker_text_pixels"] = text_pixels
                if text_pixels < 100:
                    raise RuntimeError("No distinct black native Actor speech after answer caption")
            if nested:
                nested_visible = False
                for _ in range(35):
                    _capture(output, "nested")
                    if (sum(border for border, _ in _answer_row_counts(output, "nested", 120)) < 10
                            and _answer_row_visible(_answer_row_counts(output, "nested", 100))):
                        nested_visible = True
                        break
                    time.sleep(0.35)
                if not nested_visible:
                    raise RuntimeError("Second-level answer objects did not replace first menu")
                report["nested_stage_visible"] = True
                _click(330, 560)
                _click(answer_x, 184 + 100 * 2 + 16)  # Back to first stage
                returned = False
                for _ in range(35):
                    _capture(output, "returned")
                    if (_answer_row_visible(_answer_row_counts(output, "returned", 120))
                            and sum(border for border, _ in _answer_row_counts(output, "returned", 100)) < 10):
                        returned = True
                        break
                    time.sleep(0.35)
                if not returned:
                    raise RuntimeError("Nested conversation did not return to entry menu")
                report["returned_to_first_stage"] = True
                _click(330, 560)
                _click(192 + 264 * 2 + 16, answer_y)  # Second root answer ends conversation
            dismissed = displayed
            for _ in range(35):
                if process.poll() is not None:
                    raise RuntimeError("ScummVM quit during answer selection")
                _capture(output, "dismissed")
                dismissed = _color_count(output, "dismissed", ANSWER_RGB)
                if dismissed < 10:
                    break
                time.sleep(0.35)
            report.update({"answer_click": [answer_x, answer_y],
                           "answer_pixels_dismissed": dismissed,
                           "passed": detect_answer_transition(before, displayed, dismissed)})
            if not report["passed"]:
                raise RuntimeError(f"Answer interaction was not proven: {report}")
            if voice:
                report["selected_language"] = "de"
            return report
        finally:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=3)
            if voice:
                pcm = pcm_path.read_bytes() if pcm_path.exists() else b""
                report["pcm_bytes"] = len(pcm)
                report["pcm_active_fraction"] = round(
                    sum(value not in (0, 128) for value in pcm) / len(pcm), 4) if pcm else 0.0
                report["voice_audible"] = report["pcm_bytes"] >= 8192 and report["pcm_active_fraction"] > 0.05
                if not report["voice_audible"]:
                    report["passed"] = False
            (output / "dialogue-report.json").write_text(json.dumps(report, indent=2) + "\n",
                                                           encoding="utf-8")


def main() -> int:
    if len(sys.argv) in (4, 5) and sys.argv[1] in (
            "--professor", "--professor-cafe-first", "--professor-notebook",
            "--professor-pf06-archive", "--professor-pf06-photo"):
        report = run(Path(sys.argv[2]), Path(sys.argv[3]), professor=True,
                     professor_cafe_first=sys.argv[1] in ("--professor-cafe-first", "--professor-pf06-photo"),
                     professor_added_route=sys.argv[1].startswith("--professor-pf06-"),
                     professor_notebook=sys.argv[1] == "--professor-notebook",
                     professor_project_path=Path(sys.argv[4]) if len(sys.argv) == 5 else None,
                     bound_actor_rgb=(195, 40, 45), bound_actor_region=(192, 184, 832, 472))
        print(json.dumps(report, sort_keys=True))
        return 0 if report["passed"] else 1
    if len(sys.argv) == 4 and sys.argv[1] == "--reward":
        report = run(Path(sys.argv[2]), Path(sys.argv[3]), reward_rgb=(255, 220, 75),
                     bound_actor_rgb=(195, 40, 45), bound_actor_region=(192, 184, 832, 472))
        print(json.dumps(report, sort_keys=True))
        return 0 if report["passed"] else 1
    voice = len(sys.argv) == 4 and sys.argv[1] == "--voice"
    nested = len(sys.argv) == 4 and sys.argv[1] == "--nested"
    multispeaker = len(sys.argv) == 4 and sys.argv[1] == "--multispeaker"
    linear_multispeaker = len(sys.argv) == 4 and sys.argv[1] == "--linear-multispeaker"
    gesture = len(sys.argv) == 4 and sys.argv[1] == "--gesture"
    two_poses = len(sys.argv) == 4 and sys.argv[1] == "--two-poses"
    if (len(sys.argv) != 3 and not voice and not nested and not multispeaker and not linear_multispeaker and not gesture and not two_poses):
        print("Usage: python -m adventure_studio.scumm_dialogue_probe [--voice|--nested|--multispeaker|--linear-multispeaker|--gesture|--two-poses] GAME_DIR OUTPUT_DIR")
        return 2
    report = run(Path(sys.argv[2] if voice or nested or multispeaker or linear_multispeaker or gesture or two_poses else sys.argv[1]),
                 Path(sys.argv[3] if voice or nested or multispeaker or linear_multispeaker or gesture or two_poses else sys.argv[2]),
                 voice=voice, nested=nested, multispeaker=multispeaker,
                 linear_multispeaker=linear_multispeaker or gesture or two_poses,
                 gesture=gesture or two_poses, two_poses=two_poses)
    print(json.dumps(report, sort_keys=True))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

