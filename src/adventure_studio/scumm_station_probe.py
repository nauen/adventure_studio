"""Native ST01–ST05 gameplay: one actual combined station project, not a fixture."""
from __future__ import annotations

import hashlib
import json
import os
import shutil
from pathlib import Path
import subprocess
import sys
import tempfile
import time

from PIL import Image, ImageGrab

from .scumm_dialogue_probe import _click, _run, _walk_click, _push_terminal, actor_color_component, color_mask
from .scumm_launch import INVENTORY_REGION, authored_item_center, close_rgb

# Fixed 320x200 authored viewport (2x scale on the CI Xvfb screen).
ACTORS = {
    "technician": ((230, 120, 45), (192, 300, 832, 354), 32, 264),
    "robot": ((85, 195, 220), (192, 400, 832, 454), 288, 56),
}
PANELS = {
    "alarm": ((220, 35, 65), (272, 264, 304, 296), (288, 280)),
    "status": ((35, 185, 240), (304, 264, 336, 296), (320, 280)),
}
ITEMS = {
    "tool": ((255, 220, 75), (288, 384, 320, 416), (304, 400)),
    "relay": ((225, 80, 180), (384, 384, 416, 416), (400, 400)),
    "coolant": ((160, 230, 55), (608, 384, 640, 416), (624, 400)),
}
SOCKET_REGION = (240, 384, 272, 416)
COOLING_REGION = (672, 312, 704, 344)
WINDOW_REGION = (272, 280, 304, 312)
WINDOW_IDLE_CENTER = (274, 282, 302, 310)
HATCH_REGION = (688, 280, 720, 312)
HATCH_CLOSED_CENTER = (690, 282, 718, 310)
WINDOW_CLICK = (288, 296)
HATCH_CLICK = (704, 296)
WINDOW_SECONDS = 12
EVACUATION_REGION = (560, 280, 592, 312)
EVACUATION_CLICK = (576, 296)
LAUNCH_REGION = (752, 280, 784, 312)
LAUNCH_CLICK = (768, 296)
PILOT_REGION = (192, 380, 832, 450)
PILOT_RGB = (180, 110, 240)
SIGNAL_RGB = (250, 185, 45)


def _measure(image, region, color):
    mask = color_mask(image, region, color, 18)
    bounds = mask.getbbox()
    count = mask.histogram()[255]
    return count, (((bounds[0] + bounds[2] - 1) / 2 + region[0] - 192) / 2
                   if bounds else None)


def closed_marker_foreground_pixels(image, marker_region, center_region) -> int:
    """Count occluded closed artwork only when the mismatch joins outside Ego.

    Both authored closed Airlock markers have a green 28x28 center in a
    brown 32x32 frame on a uniform wall. A competing interior patch alone is not
    foreground evidence. Require a majority of the center and half of
    the frame to match, and every mismatch component touching the marker
    to extend into the surrounding wall with the dark Ego silhouette.
    """
    def inside(point, region):
        x, y = point
        left, top, right, bottom = region
        return left <= x < right and top <= y < bottom

    left, top, right, bottom = marker_region
    center_rgb, border_rgb, wall_rgb = (57, 222, 90), (90, 60, 32), (90, 88, 106)
    center = border = 0
    mismatches = set()
    for y in range(top - 8, bottom + 8):
        for x in range(left - 8, right + 8):
            point = (x, y)
            pixel = image.getpixel(point)
            in_center = inside(point, center_region)
            in_marker = inside(point, marker_region)
            expected = center_rgb if in_center else border_rgb if in_marker else wall_rgb
            if pixel != expected:
                mismatches.add(point)
            elif in_center:
                center += 1
            elif in_marker:
                border += 1
    if center < 512 or border < 120:
        return 0
    covered = 0
    while mismatches:
        pending = [mismatches.pop()]
        component = set(pending)
        while pending:
            x, y = pending.pop()
            for neighbor in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                if neighbor in mismatches:
                    mismatches.remove(neighbor)
                    component.add(neighbor)
                    pending.append(neighbor)
        overlap = sum(inside(point, marker_region) for point in component)
        if not overlap:
            continue
        if not any(not inside(point, marker_region) and max(image.getpixel(point)) < 32
                   for point in component):
            return 0
        covered += overlap
    return covered


def window_color_observation(image):
    """Measure area and largest contiguous patch for each authored state."""
    colors = {"idle": (WINDOW_REGION, (60, 220, 90)),
              "active": (WINDOW_REGION, (240, 160, 35)),
              "expired": (WINDOW_REGION, (235, 30, 55)),
              "hatch_closed": (HATCH_REGION, (60, 220, 90)),
              "hatch_open": (HATCH_REGION, (25, 200, 125))}
    counts = {name: _measure(image, region, rgb)[0] for name, (region, rgb) in colors.items()}
    components = {name: actor_color_component(image, region, rgb, 18)[0]
                  for name, (region, rgb) in colors.items()}
    components["idle_center"] = actor_color_component(
        image, WINDOW_IDLE_CENTER, colors["idle"][1], 18)[0]
    components["idle_foreground_pixels"] = closed_marker_foreground_pixels(
        image, WINDOW_REGION, WINDOW_IDLE_CENTER)
    components["hatch_closed_foreground_pixels"] = closed_marker_foreground_pixels(
        image, HATCH_REGION, HATCH_CLOSED_CENTER)
    return counts, components


def _measure_actor(image, region, color):
    count, center = actor_color_component(image, region, color, 18)
    return count, None if center is None else (center[0] - 192) / 2


def evacuation_camera(image: Image.Image) -> int | None:
    """Infer camera center from the actual 640-wide wall-color boundary."""
    left, right = [], []
    for column, x in enumerate(range(192, 832, 2)):
        rgb = image.getpixel((x, 224))
        if close_rgb(rgb, (90, 90, 105), 8):
            left.append(column)
        elif close_rgb(rgb, (55, 95, 135), 8):
            right.append(column)
    if len(left) + len(right) < 300:
        return None
    # Foreground pixels can interrupt either wall. Use the actual boundary
    # position, not a count that incorrectly compresses the visible viewport.
    # An occluded boundary is ambiguous and must not yield a guessed position.
    if not right:
        return 160 if left[-1] == 319 else None
    if not left:
        return 480 if right[0] == 0 else None
    if left[-1] + 1 != right[0]:
        return None
    return 480 - right[0]


def evacuation_observation(image: Image.Image) -> dict:
    camera = evacuation_camera(image)
    count, center = actor_color_component(image, PILOT_REGION, PILOT_RGB, 18)
    position = None if center is None else (center[0] - 192) / 2
    # The signal is part of the Pilot's 24x32 costume, not an arbitrary
    # yellow pixel anywhere in the room. Keep both possible facing sides
    # within the measured body neighborhood; ignore remote Ego fragments.
    signal_pixels = 0
    if center is not None:
        x = int(center[0])
        region = (max(PILOT_REGION[0], x - 48), PILOT_REGION[1],
                  min(PILOT_REGION[2], x + 49), PILOT_REGION[3])
        signal_pixels = _measure(image, region, SIGNAL_RGB)[0]
    return {
        "camera": camera,
        "pilot_pixels": count,
        "pilot_x": None if position is None or camera is None else position + camera - 160,
        "signal_pixels": signal_pixels,
        "panel_closed": _measure(image, EVACUATION_REGION, (60, 220, 90))[0],
        "panel_ready": _measure(image, EVACUATION_REGION, (45, 175, 95))[0],
        "panel_ready_component": actor_color_component(image, EVACUATION_REGION, (45, 175, 95), 18)[0],
    }


def evacuation_panel_ready(item: dict) -> bool:
    """Require a connected majority of the solid ready artwork.

    At camera 160 the authored bulkhead and Ego can cover the panel:
    the actual 32x32 ready sprite retained 548 connected pixels and a
    separate 32-pixel strip. Scattered ready-colored pixels are not proof.
    The original closed-state color must still be absent.
    """
    return item["panel_ready_component"] >= 512 and item["panel_closed"] < 10


def observation(output: Path, label: str) -> dict:
    with Image.open(output / f"scummvm-{label}.png") as source:
        image = source.convert("RGB")
        window, components = window_color_observation(image)
        return {
            "frame": label,
            "evacuation": evacuation_observation(image),
            "launch": {"closed": _measure(image, LAUNCH_REGION, (60, 220, 90))[0],
                       "launched": _measure(image, LAUNCH_REGION, (205, 55, 210))[0]},
            "room_pixel": image.getpixel((208, 224)),
            "inventory": {name: _measure(image, INVENTORY_REGION, rgb)[0]
                          for name, (rgb, _, _) in ITEMS.items()},
            "pickups": {name: _measure(image, region, rgb)[0]
                        for name, (rgb, region, _) in ITEMS.items()},
            "window": window,
            "window_components": components,
            "repair": {"closed": _measure(image, SOCKET_REGION, (60, 220, 90))[0],
                       "open": _measure(image, SOCKET_REGION, (50, 220, 220))[0],
                       "cooling_cover": _measure(image, COOLING_REGION, (60, 220, 90))[0],
                       "cooling_on": _measure(image, COOLING_REGION, (45, 205, 180))[0]},
            "actors": {name: _measure_actor(image, region, rgb) for name, (rgb, region, _, _) in ACTORS.items()},
            "panels": {name: _measure(image, region, rgb)[0] for name, (rgb, region, _) in PANELS.items()},
            "panel_covers": {name: _measure(image, region, (60, 220, 90))[0]
                             for name, (_, region, _) in PANELS.items()},
            # Foreground stripe pixels remain present in both actor lanes.
            "bulkhead": [_measure(image, (456, y, 568, y + 8), (112, 121, 132))[0]
                         for y in (316, 412)],
            "masked_ink": {name: _measure(image, (448, region[1], 576, region[3]), rgb)[0]
                           for name, (rgb, region, _, _) in ACTORS.items()},
        }


ROOM_COLORS = {"control": (65, 88, 120), "service": (80, 105, 125),
               "reactor": (55, 85, 75), "airlock": (90, 90, 105)}


def in_room(frame, room):
    return close_rgb(frame["room_pixel"], ROOM_COLORS[room], 8)


def repair_state(frame, powered=False, cooled=False):
    state = frame["repair"]
    return (in_room(frame, "reactor")
            and (state["open"] >= 40 and state["closed"] < 10 if powered
                 else state["closed"] >= 40 and state["open"] < 10)
            and (indicator_active(state["cooling_on"], state["cooling_cover"]) if cooled
                 else state["cooling_cover"] >= 40 and state["cooling_on"] < 10))


def indicator_active(active_pixels: int, cover_pixels: int) -> bool:
    # Ego and the cursor can occlude the 32x32 indicator after a click.
    # Require at least half the active artwork and absence of the old cover.
    return active_pixels >= 512 and cover_pixels < 10


def window_indicators_visible(counts: dict, phase: str, opened: bool = False,
                              components: dict | None = None) -> bool:
    """Distinguish the three timer states and the hatch despite foreground occlusion."""
    phases = ("idle", "active", "expired")
    if phase not in phases:
        raise ValueError(f"Unknown window phase: {phase}")
    # ScummVM's multicolored Ego may contain isolated pixels of a competing
    # marker's exact palette color. A marker is a contiguous rectangle, not
    # several unrelated tiny patches. Keep the original area requirements
    # for the expected state and the original <10 bound per competing patch.
    components = counts if components is None else components
    other = max(components[name] for name in phases if name != phase)
    def revealed_state(name, competing):
        # The authored active/expired/open states are solid 32x32 artwork.
        # When at least 900 contiguous pixels prove that one such state
        # fills the marker, a competing fragment below the minimum visible
        # closed marker (40 pixels) is foreground, not another state.
        return (indicator_active(counts[name], competing)
                or (components[name] >= 900 and competing < 40))

    # Idle has a green 28x28 center and a two-pixel brown border.
    # A nearly complete connected center is direct evidence of idle;
    # foreground on the border is not a competing timer state. Do not
    # infer that center from total green area elsewhere in the rectangle.
    # Keep the original conservative test for partially occluded markers
    # and observations without the spatial center measurement.
    timer = ((counts["idle"] >= 40 and other < 10)
             or components.get("idle_center", 0) > 28 * 28 - 40
             or components.get("idle_foreground_pixels", 0) > 0
             if phase == "idle" else revealed_state(phase, other))
    hatch = (revealed_state("hatch_open", components["hatch_closed"]) if opened
             else (counts["hatch_closed"] >= 40 and components["hatch_open"] < 10)
             or components.get("hatch_closed_foreground_pixels", 0) > 0)
    return timer and hatch


def panel_active(frame: dict, panel: str) -> bool:
    return indicator_active(frame["panels"][panel], frame["panel_covers"][panel])


def acknowledgement_visible(frame: dict, *, alarm_stopped: bool = False, settled: bool = True) -> bool:
    """Compare the original latch or the authored warning-stop variant."""
    if not alarm_stopped:
        if settled:
            return all(p >= 900 for p in frame["panels"].values())
        return panel_active(frame, "alarm") and panel_active(frame, "status")
    # The green cover has a one-source-pixel border inside its 32x32
    # screen box: a complete cover is 28x28, unlike the lit artwork.
    status = frame["panels"]["status"] >= 900 if settled else panel_active(frame, "status")
    return (status and frame["panels"]["alarm"] < 10
            and frame["panel_covers"]["alarm"] >= (28 * 28 if settled else 512))


def verify_motion(trace: list[dict], ack_index: int) -> dict:
    """Require observed opposite-direction movement, hidden frames and input
    completion before both independent native walks finish."""
    if not 0 <= ack_index < len(trace) or not panel_active(trace[ack_index], "status"):
        raise ValueError("Missing actual acknowledgement frame")
    result = {}
    moving_after_ack = []
    motion_intervals = []
    for name, (_, _, start, end) in ACTORS.items():
        direction = 1 if end > start else -1
        samples = [(i, f["actors"][name]) for i, f in enumerate(trace)]
        before = [i for i, (count, x) in samples if count >= 200 and
                  x is not None and 12 <= direction * (x - start) <= 95]
        after = [i for i, (count, x) in samples if count >= 200 and
                 x is not None and 12 <= direction * (end - x) <= 95]
        destinations = [i for i, (count, x) in samples if count >= 800 and
                        x is not None and abs(x - end) <= 5]
        if not before or not after or not destinations:
            raise ValueError(f"{name}: independent native path was not observed on both sides")
        hidden = [i for i, (count, _) in samples if count < 10 and
                  trace[i]["bulkhead"][0] >= 100 and trace[i]["bulkhead"][1] >= 100
                  and before[0] < i < after[-1]]
        if any(f["masked_ink"][name] >= 10 for f in trace):
            raise ValueError(f"{name}: Actor ink leaked into the opaque Z-plane")
        if not hidden or destinations[-1] <= hidden[0]:
            raise ValueError(f"{name}: no real disappear/reappear behind foreground")
        motion_intervals.append((before[0], destinations[0]))
        if destinations[0] > ack_index:
            moving_after_ack.append(name)
        result[name] = {"start_side_frames": len(before), "occluded_frames": len(hidden),
                        "far_side_frames": len(after), "destination_frames": len(destinations)}
    if max(start for start, _ in motion_intervals) >= min(end for _, end in motion_intervals):
        raise ValueError("Both native walks did not overlap in time")
    if not moving_after_ack:
        raise ValueError("Player acknowledgement did not complete during the independent walks")
    return {"native_independent_walks_and_occlusion": result,
            "native_walks_overlapped": True,
            "native_player_input_during_actor_motion": moving_after_ack}


def activity(pcm: bytes) -> float:
    return sum(value not in (0, 128) for value in pcm) / len(pcm) if pcm else 0.0


def wait_for_evacuation_quiet(capture, peak_activity, ready, prefix, baseline_peak, trace):
    """Allow a bounded synth release tail; never accept sustained audio.

    Keep the existing two-second peak measurement and silence threshold.
    Every sampled state must still be the finished evacuation state.
    Retain the actual byte ranges and peaks, even on failure.
    """
    for index in range(6):
        suffix = "" if index == 0 else f"-{index:02d}"
        before = capture(prefix + "-quiet-start" + suffix)
        if not ready(before):
            raise RuntimeError(f"{prefix}: final state changed while audio settled")
        time.sleep(2)
        after = capture(prefix + "-quiet-end" + suffix)
        peak = peak_activity(before["pcm_offset"], after["pcm_offset"])
        trace.append({"start": before["pcm_offset"], "end": after["pcm_offset"],
                      "peak": peak, "ready": ready(after)})
        if not trace[-1]["ready"]:
            raise RuntimeError(f"{prefix}: final state changed while audio settled")
        if peak <= baseline_peak + 0.02:
            return peak
    raise RuntimeError(f"{prefix}: audio did not settle: baseline {baseline_peak}, peaks {trace}")


def launch_marker_observation(image: Image.Image, glyphs: set[tuple[int, int]], shadow_rgb) -> dict:
    """Measure exposed artwork and only locally demonstrated caption coverage."""
    left, top, right, bottom = LAUNCH_REGION
    mask = color_mask(image, LAUNCH_REGION, (205, 55, 210), 18)
    launched = {(left + i % mask.width, top + i // mask.width)
                for i, pixel in enumerate(mask.getdata()) if pixel}
    covered_glyphs = {(x, y) for x, y in glyphs
                      if left <= x < right and top <= y < bottom}
    # Native 2x text has a one-logical-pixel outline. Count the room's
    # actual outline color only when it borders newly visible glyph ink.
    covered_outline = {(x, y) for y in range(top, bottom) for x in range(left, right)
                       if close_rgb(image.getpixel((x, y)), shadow_rgb, 10)
                       and any((x + dx, y + dy) in glyphs
                               for dx in range(-2, 3) for dy in range(-2, 3))}
    return {
        "closed": _measure(image, LAUNCH_REGION, (60, 220, 90))[0],
        "launched": len(launched),
        "launched_component": actor_color_component(image, LAUNCH_REGION, (205, 55, 210), 18)[0],
        "caption_covered": len((covered_glyphs | covered_outline) - launched),
    }


def launch_marker_visible(item: dict) -> bool:
    # Preserve the old 900-pixel gate; when a simultaneous caption covers
    # the marker, still require a connected majority of actual artwork.
    return (item["closed"] < 10 and
            (item["launched"] >= 900 or
             (item["launched_component"] >= 512 and
              item["launched"] + item["caption_covered"] >= 900)))


def station_speech_ink(frame: Path, airlock) -> set[tuple[int, int]]:
    from .scumm_dialogue_probe import _speech_ink

    color = airlock.palette[15] if len(airlock.palette) > 15 else (0, 0, 0)
    return _speech_ink(frame, color, bottom=400)


def station_ending_caption_ink(frame: Path, airlock, baseline: set[tuple[int, int]]) -> set[tuple[int, int]]:
    from .scumm_dialogue_probe import terminal_caption_delta

    # Native NPC initActor uses room palette index 15. Use the actual
    # exported project, not the legacy black-caption fixture's palette.
    return terminal_caption_delta(station_speech_ink(frame, airlock),
                                  baseline, (LAUNCH_REGION,))


def shake_wall_edge(image: Image.Image) -> int | None:
    """Locate a real horizontal Airlock wall seam, away from moving Actors."""
    ceiling, wall = (39, 49, 62), (90, 90, 105)
    columns = (230, 290, 370)
    return next((y for y in range(196, 241) if all(
        close_rgb(image.getpixel((x, y - 2)), ceiling, 8)
        and close_rgb(image.getpixel((x, y)), wall, 8)
        for x in columns)), None)


def measure_airlock_shake(output: Path, prefix: str, *, skip: bool) -> dict:
    """Measure native wall displacement, including clean stop or Escape."""
    def sample():
        frame = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
        return shake_wall_edge(frame), frame

    baseline, frame = sample()
    if baseline is None or any(sample()[0] != baseline for _ in range(4)):
        raise RuntimeError(f"{prefix}: stationary Airlock wall not visible")
    frame.save(output / f"scummvm-{prefix}-before.png")
    # ScummC common.scc places Pull at (100,184); the 2x viewport starts
    # at (192,184). Give the native mouse watcher time after selecting it.
    _click(399, 552)
    time.sleep(0.25)
    _click(*EVACUATION_CLICK)
    _run(["xdotool", "mousemove", "10", "10"])

    start = time.monotonic()
    shifted = {}
    escaped = None
    samples = []
    stable_since = None
    while (elapsed := time.monotonic() - start) < 14:
        edge, frame = sample()
        samples.append((round(elapsed, 3), edge))
        if edge is not None and edge != baseline:
            stable_since = None
            if edge not in shifted:
                shifted[edge] = elapsed
                frame.save(output / f"scummvm-{prefix}-shift-{edge}.png")
            if skip and escaped is None:
                _run(["xdotool", "key", "Escape"])
                escaped = time.monotonic() - start
        elif edge == baseline and shifted:
            if stable_since is None:
                stable_since = elapsed
            elif elapsed - stable_since >= 0.6:
                frame.save(output / f"scummvm-{prefix}-after.png")
                break
        else:
            stable_since = None
        time.sleep(0.035)
    (output / f"{prefix}-wall-trace.json").write_text(json.dumps(samples) + "\n", encoding="utf-8")
    if not shifted or stable_since is None or elapsed - stable_since < 0.6:
        raise RuntimeError(f"{prefix}: could not observe displacement and a stable return")
    first = min(shifted.values())
    if skip and (escaped is None or stable_since - escaped > 1.0 or escaped - first > 0.5):
        raise RuntimeError(f"{prefix}: Escape did not stop the visible shake promptly")
    if not skip and stable_since - first < 2.5:
        raise RuntimeError(f"{prefix}: did not observe the authored full-duration pulse")
    return {"baseline_y": baseline, "shifted_y": sorted(shifted), "restored_y": baseline,
            "first_motion_s": first, "escape_s": escaped, "stable_from_s": stable_since}


def run(game: Path, output: Path, project_path: Path, *, shake: bool = False,
        raw_pcm: bool = False, service_observer=None, airlock_pacing_observer=None,
        post_alarm_observer=None, opened_hatch_observer=None,
        service_check_only=False, alarm_stopped_by_ack=False,
        loaded_service_observer=None, post_alarm_check_only=False,
        park_custom_cursor=False, engine_debug=False, native_boot_param=None,
        expected_evacuation_goal: tuple[int, int] | None = None) -> dict:
    # Move the live cursor away after each playback click. Only the dedicated
    # pointer observer should deliberately leave authored artwork in a sample.
    # Preserve the input cadence and exact color thresholds for all witnesses.
    def click_for_playback(x, y):
        _click(x, y)
        if park_custom_cursor:
            _run(["xdotool", "mousemove", "10", "10"])

    def walk_for_playback(x, y):
        _walk_click(x, y)
        if park_custom_cursor:
            _run(["xdotool", "mousemove", "10", "10"])

    if service_check_only and service_observer is None:
        raise ValueError("A service-only check needs an observer")
    if post_alarm_check_only and post_alarm_observer is None:
        raise ValueError("A post-alarm-only check needs an observer")
    if not os.environ.get("DISPLAY"):
        raise RuntimeError("ST01 requires Xvfb DISPLAY")
    if any(not (game / f"tentacle.{part}").is_file() for part in ("000", "001")):
        raise ValueError("Missing linked Station 7 resources")
    manifest = json.loads((game / "game-goal.json").read_text(encoding="utf-8"))
    if (manifest.get("condition") != "end_game" or
            {(e["room_id"], e["hotspot_id"], e["verb"]) for e in manifest["endings"]}
            != {("Airlock", "LaunchPanel", "Push")}):
        raise RuntimeError("Station must declare its authored native terminal ending")
    from .scumm_project import parse_document
    document = parse_document(project_path.read_text(encoding="utf-8"))
    airlock = next(room for room in document.rooms if room.name == "Airlock")
    output.mkdir(parents=True, exist_ok=True)
    pcm_path = output / "station-alarm.raw"
    soundfonts = sorted(Path("/usr/share/sounds").rglob("*.sf2"))
    if not soundfonts:
        raise RuntimeError("ST04 requires the system General MIDI SoundFont")
    saves = Path(tempfile.mkdtemp(prefix="station-saves-", dir=output))
    args = ["scummvm", f"--path={game.resolve()}", f"--savepath={saves.resolve()}",
            f"--config={saves.resolve() / 'scummvm.ini'}", "--music-driver=fluidsynth",
            f"--soundfont={soundfonts[0]}", "--music-volume=255"]
    if engine_debug:
        # Keep the existing default, but allow a probe to observe native
        # script dispatch rather than guessing when a player's walk is done.
        debug_level = engine_debug if type(engine_debug) is int else 1
        args.append(f"-d{debug_level}")
    if native_boot_param is not None:
        if type(native_boot_param) is not int or not -32768 <= native_boot_param <= 32767:
            raise ValueError("Invalid signed SCUMM v6 boot parameter")
        args.append(f"--boot-param={native_boot_param}")
    report = {"game": "Station7", "passed": False, "music_driver": "fluidsynth"}
    trace = []
    evacuation_traces = {}

    def start(log, pcm_file, load=False):
        return subprocess.Popen([*args, *(["--save-slot=1"] if load else []), "tentacle"],
                                stdout=log, stderr=subprocess.STDOUT,
                                env={**os.environ, "SDL_AUDIODRIVER": "disk",
                                     "SDL_DISKAUDIOFILE": str(pcm_file.resolve())})

    def stop(process):
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)

    with (output / "scummvm.log").open("w", encoding="utf-8") as log:
        process = start(log, pcm_path)
        try:
            def capture(label):
                if process.poll() is not None:
                    raise RuntimeError("Station interpreter exited unexpectedly")
                # Capture the actual Xvfb screen directly, avoiding two
                # subprocesses per frame and PNG conversion overhead.
                frame = ImageGrab.grab(xdisplay=os.environ["DISPLAY"])
                if frame.size != (1024, 768):
                    raise RuntimeError(f"Unexpected Station screenshot size: {frame.size}")
                frame.save(output / f"scummvm-{label}.png", compress_level=1)
                item = observation(output, label)
                item["pcm_offset"] = pcm_path.stat().st_size if pcm_path.exists() else 0
                return item

            def wait_for(label, predicate):
                started = time.monotonic()
                deadline = started + 30
                trace = (report.setdefault("window_transition_traces", {}).setdefault(label, [])
                         if label.startswith("window-") or label.startswith("hatch-open-") else None)
                ending_index = 0
                while time.monotonic() < deadline:
                    item = capture(label)
                    if label.endswith("-launch-consequence"):
                        # Retain transient caption frames before native shutdown.
                        shutil.copyfile(output / f"scummvm-{label}.png",
                                        output / f"scummvm-{label}-trace-{ending_index:03d}.png")
                        ending_index += 1
                    if trace is not None:
                        # Keep the actual transient native pixels, not just
                        # the overwritten last (usually already expired) image.
                        path = output / f"scummvm-{label}.png"
                        sample = {**item["window"], "seconds": round(time.monotonic() - started, 3),
                                  "room_pixel": item["room_pixel"], "inventory": item["inventory"]}
                        with Image.open(path) as image:
                            region = image.convert("RGB").crop(WINDOW_REGION)
                            colors = region.getcolors(maxcolors=region.width * region.height)
                        sample["window_colors"] = sorted(colors, reverse=True)[:8]
                        name = f"scummvm-{label}-trace-{len(trace):03d}.png"
                        shutil.copyfile(path, output / name)
                        sample["image"] = name
                        trace.append(sample)
                    if predicate(item):
                        return item
                    time.sleep(0.25)
                report["last_failed_observation"] = item
                raise RuntimeError(f"Station did not reach {label}")

            wait_for("control", lambda f: close_rgb(f["room_pixel"], (65, 88, 120), 8))
            time.sleep(2)
            walk_for_playback(768, 400)
            # A real click can be missed during SDL startup. Retry only
            # while the original room is still positively identified.
            time.sleep(4)
            first_entry = capture("first-service-entry")
            if close_rgb(first_entry["room_pixel"], (65, 88, 120), 8):
                walk_for_playback(768, 400)
                report["service_entry_retried"] = True

            def service_ready(f):
                return (close_rgb(f["room_pixel"], (80, 105, 125), 8)
                        and all(count >= 800 and x is not None and abs(x - ACTORS[name][2]) <= 5
                                for name, (count, x) in f["actors"].items())
                        and all(pixels < 10 for pixels in f["panels"].values()))
            wait_for("service-ready", service_ready)
            time.sleep(2)
            if service_observer is not None:
                report["service_observation"] = service_observer(output, process)
            if service_check_only:
                # The caller runs the unmodified reference route in a fresh
                # instance, so interaction probes cannot affect its inputs.
                report["service_check_passed"] = True
                return report
            baseline_start = capture("before-alarm")["pcm_offset"]
            # Before the alarm the acknowledgement must be rejected.
            click_for_playback(392, 524)
            click_for_playback(*PANELS["status"][2])
            time.sleep(2)
            initial = capture("acknowledgement-blocked")
            if not service_ready(initial):
                raise RuntimeError("Acknowledgement changed the room before the alarm")
            baseline_end = initial["pcm_offset"]
            report["native_acknowledgement_blocked_before_alarm"] = True
            click_for_playback(392, 524)
            click_for_playback(*PANELS["alarm"][2])
            started = time.monotonic()
            ack_sent = False
            ack_index = None
            # The direct X11 capture is much faster than xwd + convert.
            # Bound by real elapsed time, not the old fixed frame count.
            while time.monotonic() - started < 20:
                index = len(trace)
                item = capture(f"alarm-{index:03d}")
                item["seconds"] = round(time.monotonic() - started, 3)
                trace.append(item)
                if panel_active(item, "alarm") and not ack_sent:
                    # No host waits for Actor completion; issue another real
                    # verb input as soon as the alarm is visibly active.
                    click_for_playback(392, 524)
                    click_for_playback(*PANELS["status"][2])
                    ack_sent = True
                if panel_active(item, "status") and ack_index is None:
                    if not ack_sent:
                        raise RuntimeError("Acknowledgement changed without player input")
                    ack_index = index
                if not close_rgb(item["room_pixel"], (80, 105, 125), 8):
                    raise RuntimeError("Alarm unexpectedly changed rooms")
                time.sleep(0.035)
                if (time.monotonic() - started >= 8 and ack_index is not None
                        and all(count >= 800 and x is not None and abs(x - ACTORS[name][3]) <= 5
                                for name, (count, x) in item["actors"].items())):
                    break
            if ack_index is None or not ack_sent:
                raise RuntimeError("Alarm or interactive acknowledgement never became visible")
            if any(not acknowledgement_visible(f, alarm_stopped=alarm_stopped_by_ack, settled=False)
                   for f in trace[ack_index:]):
                raise RuntimeError("Alarm or acknowledgement did not persist")
            report.update(verify_motion(trace, ack_index))
            # Compare actual disk-driver PCM windows, not the exported VOC.
            pcm = pcm_path.read_bytes()
            baseline = pcm[baseline_start:baseline_end]
            active = pcm[baseline_end:trace[-1]["pcm_offset"]]
            if min(len(baseline), len(active)) < 8192:
                raise RuntimeError("Native audio capture too short")
            before = activity(baseline)
            peak = max(activity(active[i:i + 8192]) for i in range(0, len(active) - 8191, 8192))
            if peak <= before + 0.1:
                raise RuntimeError("Native alarm never became audible")
            report.update(native_alarm_audible=True, native_alarm_visible=True,
                          pcm_bytes=len(pcm), baseline_activity=before, alarm_peak_activity=peak,
                          acknowledgement_frame=trace[ack_index]["frame"])
            # ST02 deliberately leave the tool in Control on the first pass:
            # the correct relay alone cannot repair the socket.
            owned = {"tool": 0, "relay": 0, "coolant": 0}
            def inventory_matches(frame):
                return all(frame["inventory"][name] == count if count
                           else frame["inventory"][name] < 10 for name, count in owned.items())

            def passage(click, room, label):
                walk_for_playback(*click)
                wait_for(label, lambda f: in_room(f, room) and inventory_matches(f))
                time.sleep(2)

            def pickup(name, room, label):
                before = capture(label + "-before")
                if not in_room(before, room) or before["pickups"][name] < 40 or not inventory_matches(before):
                    raise RuntimeError(f"Original {name} not available in {room}")
                click_for_playback(328, 506)
                click_for_playback(*ITEMS[name][2])
                after = wait_for(label, lambda f: in_room(f, room)
                                 and f["inventory"][name] >= 40 and f["pickups"][name] < 10
                                 and all(f["inventory"][other] == count if count else f["inventory"][other] < 10
                                         for other, count in owned.items() if other != name))
                owned[name] = after["inventory"][name]
                time.sleep(2)

            def blocked_airlock(label, powered=False):
                walk_for_playback(768, 400)
                deadline = time.monotonic() + 6
                while time.monotonic() < deadline:
                    current = capture(label)
                    if not repair_state(current, powered=powered) or not inventory_matches(current):
                        raise RuntimeError("Airlock passage bypassed the ordered repair")
                    time.sleep(0.25)

            def use(name, click, label):
                before = capture(label + "-before")
                if not inventory_matches(before) or not owned[name]:
                    raise RuntimeError(f"Cannot use unowned {name}")
                click_for_playback(408, 506)
                time.sleep(0.3)
                click_for_playback(*authored_item_center(output, label + "-before", ITEMS[name][0], inventory=True))
                time.sleep(0.3)
                click_for_playback(*click)

            def denied(name, click, label):
                use(name, click, label)
                deadline = time.monotonic() + 5
                while time.monotonic() < deadline:
                    current = capture(label)
                    if not repair_state(current) or not inventory_matches(current):
                        raise RuntimeError(f"{label}: denied action changed power, cooling or inventory")
                    time.sleep(0.25)

            if post_alarm_observer is not None:
                report["post_alarm_observation"] = post_alarm_observer(output, process)
            if post_alarm_check_only:
                report["post_alarm_check_passed"] = True
                return report
            pickup("relay", "service", "relay-owned")
            passage((800, 400), "reactor", "reactor")
            report["native_reactor_passage_after_alarm"] = True
            pickup("coolant", "reactor", "coolant-owned")
            blocked_airlock("airlock-no-power")
            report["native_airlock_blocked_without_power"] = True
            denied("relay", (256, 400), "relay-without-tool")
            report["native_relay_without_tool_rejected"] = True
            denied("coolant", (688, 328), "coolant-before-power")
            report["native_coolant_before_power_preserved"] = True
            passage((448, 400), "service", "service-return")
            service_return = capture("relay-origin-empty")
            if (service_return["pickups"]["relay"] >= 10 or not
                    acknowledgement_visible(service_return, alarm_stopped=alarm_stopped_by_ack)):
                raise RuntimeError("Relay duplicated or alarm acknowledgement lost on return")
            passage((240, 400), "control", "control-return")
            pickup("tool", "control", "tool-owned")
            passage((768, 400), "service", "service-with-tool")
            passage((800, 400), "reactor", "reactor-with-tool")
            denied("coolant", (256, 400), "wrong-item-at-socket")
            report["native_wrong_socket_item_rejected"] = True
            use("relay", (256, 400), "repair-power")
            owned["relay"] = 0
            wait_for("power-restored", lambda f: repair_state(f, powered=True) and inventory_matches(f))
            time.sleep(4)
            report["native_relay_consumed_and_tool_preserved"] = True
            blocked_airlock("airlock-no-cooling", powered=True)
            report["native_airlock_blocked_without_cooling"] = True
            use("coolant", (688, 328), "activate-cooling")
            owned["coolant"] = 0
            wait_for("cooling-active", lambda f: repair_state(f, powered=True, cooled=True)
                     and inventory_matches(f))
            time.sleep(4)
            report["native_coolant_consumed_after_power"] = True
            passage((448, 400), "service", "repaired-service-return")
            returned = capture("repaired-relay-origin")
            if returned["pickups"]["relay"] >= 10:
                raise RuntimeError("Consumed relay reappeared in origin")
            passage((800, 400), "reactor", "repaired-reactor-return")
            returned = capture("repair-persisted")
            if (not repair_state(returned, powered=True, cooled=True)
                    or not inventory_matches(returned) or returned["pickups"]["coolant"] >= 10):
                raise RuntimeError("Repaired power/cooling or selective inventory consumption did not persist")
            report["native_repair_cooling_and_consumption_persisted"] = True

            # ST03: both ordinary repairs authorize the free passage.
            passage((768, 400), "airlock", "airlock-ready")
            time.sleep(8)  # legacy arrival caption must finish before input

            def window_state(frame, phase, opened=False):
                return (in_room(frame, "airlock") and inventory_matches(frame)
                        and window_indicators_visible(frame["window"], phase, opened,
                                                      frame["window_components"]))

            def push(click):
                _push_terminal(*click)

            def stable_window(label, phase, seconds=4, opened=False):
                until = time.monotonic() + seconds
                while time.monotonic() < until:
                    frame = capture(label)
                    if not window_state(frame, phase, opened):
                        report["last_failed_observation"] = frame
                        raise RuntimeError(f"{label}: unexpected window, hatch or inventory state")
                    time.sleep(0.25)

            def launch_closed(frame):
                return frame["launch"]["closed"] >= 40 and frame["launch"]["launched"] < 10

            def checkpoint_ready(frame):
                return (window_state(frame, "idle") and launch_closed(frame)
                        and frame["evacuation"]["camera"] == 160
                        and frame["evacuation"]["panel_closed"] >= 40
                        and frame["evacuation"]["panel_ready"] < 10)

            # A real ScummVM slot before starting any timer, not a crafted
            # checkpoint or an already completed evacuation.
            wait_for("checkpoint-ready", checkpoint_ready)
            if airlock_pacing_observer is not None:
                report["airlock_pacing_observation"] = airlock_pacing_observer(output, process)
                walk_for_playback(306, 400)
                wait_for("pacing-returned", checkpoint_ready)
            from .scumm_save_load_probe import (
                open_native_global_menu, verify_global_menu_ready,
                verify_no_original_menu_behind_gmm, verify_save_menu_open,
            )
            open_native_global_menu()
            time.sleep(2)
            capture("checkpoint-save-menu")
            verify_global_menu_ready(output / "scummvm-checkpoint-save-menu.png")
            verify_no_original_menu_behind_gmm(output / "scummvm-checkpoint-save-menu.png")
            verify_save_menu_open(output / "scummvm-checkpoint-ready.png",
                                  output / "scummvm-checkpoint-save-menu.png")
            click_for_playback(512, 367)
            time.sleep(2)
            capture("checkpoint-save-picker")
            verify_save_menu_open(output / "scummvm-checkpoint-save-menu.png",
                                  output / "scummvm-checkpoint-save-picker.png")
            click_for_playback(298, 285)
            time.sleep(2)
            _run(["xdotool", "type", "--clearmodifiers", "--delay", "60",
                  "Station vor Zeitfenster"], timeout=15)
            click_for_playback(618, 414)
            slot = saves / "tentacle.s01"
            wait_for("checkpoint-saved", lambda f: slot.is_file() and slot.stat().st_size > 0
                     and checkpoint_ready(f))
            digest = hashlib.sha256(slot.read_bytes()).hexdigest()
            report["native_pre_window_checkpoint"] = str(slot.relative_to(output))
            report["native_pre_window_checkpoint_sha256"] = digest
            push(LAUNCH_CLICK)
            stable_window("launch-before-window-denied", "idle")
            if not checkpoint_ready(capture("launch-before-window-unchanged")):
                raise RuntimeError("Launch changed before opening the hatch")
            report["native_launch_blocked_before_window"] = True
            push(EVACUATION_CLICK)
            stable_window("evacuation-before-hatch-denied", "idle")
            before = capture("evacuation-before-hatch")
            if before["evacuation"]["panel_ready"] >= 10 or before["evacuation"]["camera"] != 160:
                raise RuntimeError("Evacuation started before opening the hatch")
            report["native_evacuation_requires_open_hatch"] = True
            push(HATCH_CLICK)
            stable_window("hatch-before-window-denied", "idle")
            report["native_hatch_blocked_before_window"] = True

            # Allow the first actual native timer to expire. Re-clicking the
            # start panel must not extend an already active window.
            push(WINDOW_CLICK)
            wait_for("window-active-first", lambda f: window_state(f, "active"))
            first_visible = time.monotonic()
            time.sleep(4)
            push(WINDOW_CLICK)
            wait_for("window-expired-first", lambda f: window_state(f, "expired"))
            elapsed = time.monotonic() - first_visible
            if not WINDOW_SECONDS - 2 <= elapsed <= WINDOW_SECONDS + 2.5:
                raise RuntimeError(f"Native timer elapsed {elapsed:.3f}s; repeated start may have reset it")
            report["native_window_elapsed_seconds"] = round(elapsed, 3)
            report["native_window_did_not_restart_while_active"] = True
            push(HATCH_CLICK)
            stable_window("hatch-after-timeout-denied", "expired")
            report["native_late_hatch_denied_and_alarm_visible"] = True

            # Abandon a second attempt by leaving during its active window.
            # The next room entry must expire the abandoned state.
            push(WINDOW_CLICK)
            wait_for("window-active-abandon", lambda f: window_state(f, "active"))
            passage((448, 400), "reactor", "window-abandoned-reactor")
            returned = capture("window-abandoned-repair")
            if not repair_state(returned, powered=True, cooled=True):
                raise RuntimeError("Abandoned window changed the repaired machinery")
            passage((768, 400), "airlock", "window-reentry")
            wait_for("window-abandoned-expired", lambda f: window_state(f, "expired"))
            time.sleep(8)
            report["native_abandoned_window_recovered"] = True

            # Retry a third time, operate the hatch while the timer is live,
            # and observe that the still-scheduled expiry cannot undo success.
            push(WINDOW_CLICK)
            wait_for("window-active-retry", lambda f: window_state(f, "active"))
            retry_visible = time.monotonic()
            push(HATCH_CLICK)
            wait_for("hatch-open-in-time", lambda f: window_state(f, "idle", opened=True))
            elapsed = time.monotonic() - retry_visible
            if elapsed >= WINDOW_SECONDS:
                raise RuntimeError("Hatch success was not observed within the active window")
            report["native_hatch_open_seconds"] = round(elapsed, 3)
            stable_window("hatch-stays-open-past-deadline", "idle", WINDOW_SECONDS + 2, opened=True)
            push(WINDOW_CLICK)
            stable_window("window-after-success-denied", "idle", opened=True)
            report["native_retry_succeeded_and_old_expiry_cannot_overwrite"] = True
            passage((448, 400), "reactor", "opened-hatch-reactor-return")
            passage((768, 400), "airlock", "opened-hatch-airlock-return")
            if opened_hatch_observer is not None:
                passage((448, 400), "reactor", "opened-hatch-look-reactor")
                passage((448, 400), "service", "opened-hatch-look-service")
                report["opened_hatch_observation"] = opened_hatch_observer(output, process)
                passage((800, 400), "reactor", "opened-hatch-look-reactor-again")
                passage((768, 400), "airlock", "opened-hatch-look-airlock")
            wait_for("opened-hatch-persisted", lambda f: window_state(f, "idle", opened=True))
            report["native_open_hatch_persisted"] = True

            # ST04/ST05: both evacuation paths follow from the same
            # actual native pre-window checkpoint, without resource patches.
            def evacuation_ready(frame, complete=False):
                item = frame["evacuation"]
                return (window_state(frame, "idle", opened=True) and launch_closed(frame)
                        and item["camera"] == 160 and item["pilot_pixels"] >= 600
                        and item["signal_pixels"] < 10 and item["pilot_x"] is not None
                        and abs(item["pilot_x"] - (216 if complete else 104)) <= 6
                        and (evacuation_panel_ready(item)
                             if complete else item["panel_closed"] >= 40 and item["panel_ready"] < 10))

            def peak_activity(start_offset, end_offset):
                pcm = pcm_path.read_bytes()[start_offset:end_offset]
                if len(pcm) < 8192:
                    raise RuntimeError("Evacuation PCM evidence is too short")
                return max(activity(pcm[i:i+8192]) for i in range(0, len(pcm)-8191, 8192))

            def final_signature(frame):
                return {"camera": frame["evacuation"]["camera"],
                        "pilot_destination": 216, "pilot_standing_without_signal": frame["evacuation"]["signal_pixels"] < 10,
                        "evacuation_ready": True,
                        "window_idle": True, "hatch_open": True,
                        "inventory": frame["inventory"]}

            def replay_evacuation(prefix, skip):
                wait_for(prefix + "-ready", evacuation_ready)
                push(LAUNCH_CLICK)
                # The denied Push moves Ego towards the launch control;
                # the actual failure frame still showed both closed controls,
                # but Ego covered the timer's idle marker. Complete the
                # attempted interaction, then clear the foreground and
                # reapply every original readiness predicate.
                time.sleep(6)
                denied_frame = capture(prefix + "-launch-denied")
                if not launch_closed(denied_frame) or denied_frame["evacuation"]["panel_ready"] >= 40:
                    raise RuntimeError("Launch bypassed the evacuation preparation")
                walk_for_playback(306, 400)
                wait_for(prefix + "-launch-denied-cleared", evacuation_ready)
                report[prefix + "_native_launch_requires_preparation"] = True
                if shake:
                    report[prefix + "_shake"] = measure_airlock_shake(output, prefix + "-shake", skip=skip)
                    wait_for(prefix + "-shake-preserved-state", evacuation_ready)
                # The room's entry theme is finite. Wait for it to finish to
                # obtain a silent baseline before the authored audio phases.
                time.sleep(9)
                baseline_start = capture(prefix + "-baseline-start")["pcm_offset"]
                time.sleep(2)
                baseline_end = capture(prefix + "-baseline-end")["pcm_offset"]
                baseline_peak = peak_activity(baseline_start, baseline_end)
                if raw_pcm and not skip:
                    # Use Open for the new raw sample. Push remains the
                    # existing playable evacuation cutscene.
                    click_for_playback(232, 535)
                    time.sleep(0.25)
                    click_for_playback(*EVACUATION_CLICK)
                    _run(["xdotool", "mousemove", "10", "10"])
                    deadline = time.monotonic() + 16
                    peak = 0.0
                    while time.monotonic() < deadline:
                        frame = capture(prefix + "-raw-pcm")
                        peak = max(peak, peak_activity(baseline_end, frame["pcm_offset"]))
                        if peak > baseline_peak + 0.08:
                            break
                        time.sleep(0.12)
                    if peak <= baseline_peak + 0.08:
                        raise RuntimeError("The raw 8-bit PCM cue did not produce native audio.")
                    quiet_trace = []
                    settled = wait_for_evacuation_quiet(capture, peak_activity, evacuation_ready,
                                                        prefix + "-raw-pcm", baseline_peak, quiet_trace)
                    report["raw_pcm_native"] = {"baseline_peak": baseline_peak, "sample_peak": peak,
                                                "settled_peak": settled, "quiet": quiet_trace}
                    baseline_end = capture(prefix + "-after-raw-pcm")["pcm_offset"]
                push(EVACUATION_CLICK)
                samples = []
                evacuation_traces[prefix] = samples
                started = time.monotonic()
                gesture_start = None
                escape_at = None
                finished = None
                for index in range(240):
                    frame = capture(f"{prefix}-{index:03d}")
                    frame["seconds"] = round(time.monotonic() - started, 3)
                    samples.append(frame)
                    item = frame["evacuation"]
                    camera, pilot_x = item["camera"], item["pilot_x"]
                    if expected_evacuation_goal is None:
                        at_goal = camera is not None and camera >= 460 and pilot_x is not None and abs(pilot_x - 504) <= 6
                    else:
                        target_camera, target_pilot_x = expected_evacuation_goal
                        at_goal = camera == target_camera and pilot_x is not None and abs(pilot_x - target_pilot_x) <= 2
                    if at_goal and item["signal_pixels"] >= 120:
                        if gesture_start is None:
                            gesture_start = frame
                        elif skip and escape_at is None and (
                                frame["seconds"] - gesture_start["seconds"] >= 1.5):
                            # Skip a demonstrably active native cutscene, not
                            # a pre-cutscene click or an already completed action.
                            _run(["xdotool", "key", "Escape"])
                            escape_at = frame["seconds"]
                    if evacuation_ready(frame, complete=True):
                        finished = frame
                        break
                    if time.monotonic() - started > 65:
                        break
                    time.sleep(0.06)
                if finished is None or gesture_start is None or skip != (escape_at is not None):
                    raise RuntimeError(f"{prefix}: missing gesture, Escape or completed cutscene")
                camera_samples = [f["evacuation"]["camera"] for f in samples
                                  if f["evacuation"]["camera"] is not None]
                moving_samples = [f for f in samples
                                  if f["evacuation"]["pilot_x"] is not None
                                  and 180 < f["evacuation"]["pilot_x"] < 440
                                  and 175 < f["evacuation"]["camera"] < 460
                                  and f["evacuation"]["pilot_pixels"] >= 500]
                reached_camera = (max(camera_samples, default=0) >= 470 if expected_evacuation_goal is None
                                  else expected_evacuation_goal[0] in camera_samples)
                if len(moving_samples) < 2 or not reached_camera:
                    raise RuntimeError(f"{prefix}: no measured camera follow and right-hand bay")
                signal_end = next((f for f in reversed(samples)
                                   if f["seconds"] <= gesture_start["seconds"] - 2), None)
                if signal_end is None:
                    raise RuntimeError(f"{prefix}: no separate pre-MIDI signal interval")
                signal_peak = peak_activity(baseline_end, signal_end["pcm_offset"])
                # After the gesture begins, the VOC has been stopped and the
                # separate MIDI phase is active. Take only that observed span.
                music_end = next((f for f in samples
                                  if f["seconds"] >= gesture_start["seconds"] + 1.2), None)
                if music_end is None:
                    raise RuntimeError(f"{prefix}: no independent MIDI interval")
                music_peak = peak_activity(gesture_start["pcm_offset"], music_end["pcm_offset"])
                if signal_peak <= baseline_peak + 0.02 or music_peak <= baseline_peak + 0.02:
                    raise RuntimeError(f"{prefix}: VOC or separate MIDI phase not audible")
                time.sleep(2)
                quiet_trace = report.setdefault("evacuation_audio_settle_traces", {}).setdefault(prefix, [])
                after_peak = wait_for_evacuation_quiet(
                    capture, peak_activity, lambda f: evacuation_ready(f, complete=True),
                    prefix, baseline_peak, quiet_trace)
                push(EVACUATION_CLICK)
                time.sleep(2)
                denied = capture(prefix + "-repeat-denied")
                if not evacuation_ready(denied, complete=True):
                    raise RuntimeError(f"{prefix}: completed evacuation ran again")
                # Verify the required persistent repair state after returning,
                # not just the final cutscene image.
                passage((448, 400), "reactor", prefix + "-reactor-return")
                if not repair_state(capture(prefix + "-repair-intact"), powered=True, cooled=True):
                    raise RuntimeError("Evacuation changed the repaired machinery")
                passage((448, 400), "service", prefix + "-service-return")
                if not acknowledgement_visible(capture(prefix + "-alarm-intact"),
                                               alarm_stopped=alarm_stopped_by_ack):
                    raise RuntimeError("Evacuation lost the acknowledged alarm state")
                passage((800, 400), "reactor", prefix + "-reactor-again")
                passage((768, 400), "airlock", prefix + "-airlock-return")
                persisted = wait_for(prefix + "-evacuation-persisted",
                                     lambda f: evacuation_ready(f, complete=True))
                return {"escape_sent": skip, "escape_seconds": escape_at,
                        "completion_seconds": finished["seconds"],
                        "completion_after_gesture_seconds": round(finished["seconds"] - gesture_start["seconds"], 3),
                        "camera_max": max(camera_samples), "moving_camera_frames": len(moving_samples),
                        "gesture_observed": True,
                        "measured_final_pilot_x": persisted["evacuation"]["pilot_x"],
                        "signal_peak": signal_peak,
                        "music_peak": music_peak, "baseline_peak": baseline_peak, "final_peak": after_peak,
                        "state": final_signature(persisted)}

            def finish_game(prefix):
                time.sleep(8)
                ready = prefix + "-launch-ready"
                wait_for(ready, lambda f: evacuation_ready(f, complete=True))
                baseline = station_speech_ink(output / f"scummvm-{ready}.png", airlock)
                push(LAUNCH_CLICK)
                caption = prefix + "-launch-consequence"
                caption_path = output / f"scummvm-{caption}.png"

                def consequence_visible(frame):
                    if not (window_state(frame, "idle", opened=True)
                            and evacuation_panel_ready(frame["evacuation"])):
                        return False
                    points = station_speech_ink(caption_path, airlock) - baseline
                    with Image.open(caption_path) as source:
                        marker = launch_marker_observation(source.convert("RGB"), points, airlock.palette[0])
                    report[prefix + "_native_ending_launch_marker"] = marker
                    return (launch_marker_visible(marker)
                            and len(station_ending_caption_ink(caption_path, airlock, baseline)) >= 40)

                wait_for(caption, consequence_visible)
                points = station_ending_caption_ink(caption_path, airlock, baseline)
                left, top = min(x for x, _ in points), min(y for _, y in points)
                try:
                    code = process.wait(timeout=30)
                except subprocess.TimeoutExpired as error:
                    raise RuntimeError("Station did not reach its authored native ending") from error
                if code != 0:
                    raise RuntimeError(f"Native ending exited with {code}")
                report[prefix + "_native_ending_exit_code"] = code
                report[prefix + "_native_ending_caption_pixels"] = len(points)
                return {(x - left, y - top) for x, y in points}

            normal = replay_evacuation("evacuation-normal", False)
            report["evacuation_normal"] = normal
            first_caption = finish_game("normal")
            if hashlib.sha256(slot.read_bytes()).hexdigest() != digest:
                raise RuntimeError("Normal ending changed the saved checkpoint")
            pcm_path = output / "station-evacuation-skipped.raw"
            process = start(log, pcm_path, load=True)
            wait_for("loaded-pre-window", checkpoint_ready)
            time.sleep(8)
            push(LAUNCH_CLICK)
            stable_window("loaded-launch-before-window-denied", "idle")
            if not checkpoint_ready(capture("loaded-checkpoint-unchanged")):
                raise RuntimeError("Loaded checkpoint wrongly authorized launch")
            # Verify actual saved inventory and both repaired machines and
            # acknowledged alarm at their original room locations.
            passage((448, 400), "reactor", "loaded-reactor")
            loaded_reactor = capture("loaded-repair-intact")
            if (not repair_state(loaded_reactor, powered=True, cooled=True)
                    or not inventory_matches(loaded_reactor) or loaded_reactor["pickups"]["coolant"] >= 10):
                raise RuntimeError("Load lost repaired power/cooling or coolant ownership")
            passage((448, 400), "service", "loaded-service")
            loaded_service = capture("loaded-alarm-intact")
            if (not acknowledgement_visible(loaded_service, alarm_stopped=alarm_stopped_by_ack)
                    or loaded_service["pickups"]["relay"] >= 10 or not inventory_matches(loaded_service)):
                raise RuntimeError("Load lost alarm acknowledgement or duplicated relay")
            passage((240, 400), "control", "loaded-control")
            loaded_control = capture("loaded-tool-origin")
            if not inventory_matches(loaded_control) or loaded_control["pickups"]["tool"] >= 10:
                raise RuntimeError("Load lost the tool or duplicated it in Control")
            passage((768, 400), "service", "loaded-service-return")
            if loaded_service_observer is not None:
                report["loaded_service_observation"] = loaded_service_observer(output, process)
            passage((800, 400), "reactor", "loaded-reactor-return")
            passage((768, 400), "airlock", "loaded-airlock-return")
            wait_for("loaded-window-still-idle", checkpoint_ready)
            time.sleep(8)
            report["native_loaded_alarm_inventory_power_cooling"] = True

            # Timeout and successful retry must both work after loading the
            # untouched pre-window slot, not only in an uninterrupted session.
            push(WINDOW_CLICK)
            wait_for("loaded-window-active", lambda f: window_state(f, "active"))
            wait_for("loaded-window-expired", lambda f: window_state(f, "expired"))
            push(HATCH_CLICK)
            stable_window("loaded-late-hatch-denied", "expired")
            push(WINDOW_CLICK)
            wait_for("loaded-window-active-retry", lambda f: window_state(f, "active"))
            push(HATCH_CLICK)
            wait_for("loaded-hatch-open", lambda f: window_state(f, "idle", opened=True))
            stable_window("loaded-hatch-persists", "idle", WINDOW_SECONDS + 2, opened=True)
            report["native_loaded_timeout_and_retry_succeeded"] = True
            skipped = replay_evacuation("evacuation-skipped", True)
            report["evacuation_skipped"] = skipped
            second_caption = finish_game("loaded")
            if len(first_caption & second_caption) / len(first_caption | second_caption) < 0.85:
                raise RuntimeError("Normal and loaded endings displayed different consequence captions")
            report["native_both_endings_same_visible_consequence"] = True
            report["native_checkpoint_unchanged"] = hashlib.sha256(slot.read_bytes()).hexdigest() == digest
            if normal["state"] != skipped["state"] or hashlib.sha256(slot.read_bytes()).hexdigest() != digest:
                raise RuntimeError("Escape produced a different necessary state or changed the checkpoint")
            if normal["completion_after_gesture_seconds"] - skipped["completion_after_gesture_seconds"] < 2:
                raise RuntimeError("Escape was sent but did not measurably shorten the cutscene")
            report["native_evacuation_normal_and_escape_same_state"] = True
            report["native_both_paths_reached_ending_from_pre_window_checkpoint"] = True
            report["passed"] = True
            return report
        finally:
            (output / "station-report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
            (output / "station-trace.json").write_text(json.dumps(trace, indent=2) + "\n", encoding="utf-8")
            (output / "station-evacuation-traces.json").write_text(
                json.dumps(evacuation_traces, indent=2) + "\n", encoding="utf-8")
            stop(process)


def main():
    if len(sys.argv) not in (4, 5) or (len(sys.argv) == 5 and sys.argv[4] != "--shake"):
        raise SystemExit("Usage: python -m adventure_studio.scumm_station_probe GAME OUTPUT PROJECT_JSON [--shake]")
    run(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), shake=len(sys.argv) == 5)


if __name__ == "__main__":
    main()
