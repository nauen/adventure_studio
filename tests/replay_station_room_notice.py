"""Observe the alternate and default positions of a speakerless message in stock v6."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import ImageChops, ImageGrab

from adventure_studio.scumm_station_probe import ACTORS, PANELS, close_rgb, run as play_station
from replay_station_authored_animation_marker import click
from native_text_ink import glyph_ink

VERBS = {"Pull": (399, 552), "Close": (232, 565)}
# 2x viewport at (192,184). The alternate printAt(120,76) starts at (432,336).
ALTERNATE = (428, 329, 658, 370)
DEFAULT_TEXT = (192, 184, 832, 261)
# Check only the authored NPC bodies. Ego crosses the larger native
# search regions on the way to the panel, even when no NPC changes pose.
NPC = {"technician": (236, 296, 270, 344), "robot": (748, 391, 788, 444)}


def observe(output, process):
    def screenshot():
        assert process.poll() is None, "ScummVM exited while checking a room message"
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def changed(first, second, area):
        diff = ImageChops.difference(first.crop(area), second.crop(area))
        colors = diff.convert("L").histogram()
        return sum(colors[20:])

    def actors(frame):
        return {name: sum(close_rgb(pixel, data[0], 10) for pixel in frame.crop(NPC[name]).getdata())
                for name, data in ACTORS.items()}

    def caption(verb, wanted, other):
        click(VERBS[verb])
        time.sleep(.20)
        click(PANELS["status"][2])
        subprocess.run(["xdotool", "mousemove", "10", "10"], check=True, timeout=5)
        for _ in range(90):
            frame = screenshot()
            if changed(baseline, frame, wanted) >= 55:
                frame.save(output / f"{verb.lower()}-notice.png")
                assert changed(baseline, frame, other) < 20, "Unexpected caption in the other region"
                visible = actors(frame)
                assert visible == original_actors, f"Normal actor color footprints changed: {visible}"
                assert all(ImageChops.difference(baseline.crop(zone), frame.crop(zone)).getbbox() is None
                           for zone in NPC.values()), "An NPC sprite changed while the room displayed text"
                return changed(baseline, frame, wanted)
            time.sleep(.10)
        frame.save(output / f"{verb.lower()}-notice-missing.png")
        raise AssertionError(f"{verb} did not put visible text in {wanted}")

    subprocess.run(["xdotool", "mousemove", "10", "10"], check=True, timeout=5)
    time.sleep(.3)
    baseline = screenshot()
    baseline.save(output / "notice-baseline.png")
    original_actors = actors(baseline)
    assert min(original_actors.values()) >= 600
    shifted = caption("Pull", ALTERNATE, DEFAULT_TEXT)
    for _ in range(90):
        if changed(baseline, screenshot(), ALTERNATE) < 20:
            break
        time.sleep(.10)
    else:
        raise AssertionError("The first notice did not clear by itself")
    default = caption("Close", DEFAULT_TEXT, ALTERNATE)
    return {"alternate_caption_pixels": shifted, "default_caption_pixels": default,
            "actor_color_counts_preserved": original_actors}


def observe_bounded(output, process):
    # Both notices occupy the same authored (120,76) anchor and contain
    # identical words; the only distinction is Pull's right edge.
    region = (424, 330, 739, 423)
    def frame():
        assert process.poll() is None
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
    def move_away():
        subprocess.run(["xdotool", "mousemove", "10", "10"], check=True, timeout=5)

    move_away()
    time.sleep(.30)
    initial = frame()
    initial.save(output / "notice-baseline.png")
    def collect(verb):
        click(VERBS[verb])
        time.sleep(.20)
        click(PANELS["status"][2])
        move_away()
        largest = {"pixels": 0}
        for _ in range(90):
            image = frame()
            ink = glyph_ink(initial, image, region)
            if ink["pixels"] > largest["pixels"]:
                image.save(output / f"{verb.lower()}-notice.png")
                largest = ink
            if largest["pixels"] >= 100 and ink["pixels"] < 25:
                return largest
            time.sleep(.10)
        raise AssertionError((verb, largest, "Notice did not appear and clear"))

    bounded = collect("Pull")
    normal = collect("Close")
    edge = 192 + 2 * 194
    assert len(bounded["line_starts"]) > len(normal["line_starts"]), (bounded, normal)
    assert bounded["right"] <= edge + 4 and normal["right"] > edge + 12, (bounded, normal)
    return {"bounded_ink": bounded, "normal_ink": normal, "screen_right_edge": edge}


def run(archive, output, saved=None, browser=None, *, bounded=False):
    output.mkdir(parents=True, exist_ok=True)
    game = output / "game"
    game.mkdir()
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    if saved is not None:
        from adventure_studio.scumm_project import parse_document
        from adventure_studio.studio_project import parse_studio_project
        from adventure_studio.studio_sequences import compose_story_project
        story, native = parse_studio_project(saved.read_text(encoding="utf-8"))
        assert parse_document(compose_story_project(story, native)) == parse_document(
            (game / "project.json").read_text(encoding="utf-8"))
    linked_hashes = {name: sha256((game / name).read_bytes()).hexdigest()
                     for name in ("tentacle.000", "tentacle.001")}
    archive_hash = sha256(archive.read_bytes()).hexdigest()
    saved_hash = sha256(saved.read_bytes()).hexdigest() if saved is not None else None
    if browser is not None:
        report = json.loads(browser.read_text(encoding="utf-8"))
        assert saved is not None and report["passed"] and report["saved_sha256"] == saved_hash
        assert report["archive_sha256"] == archive_hash and report["linked_sha256"] == linked_hashes
        if bounded:
            assert report["mobile_export_identical"] and report["right_edge"] == 194
            assert sha256((archive.parent / "adventure-desktop.zip").read_bytes()).hexdigest() == archive_hash
    route = play_station(game, output / "notice", game / "project.json",
                         service_check_only=True, service_observer=observe_bounded if bounded else observe)
    assert route["service_check_passed"]
    ends = play_station(game, output / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"]
    assert ends["native_checkpoint_unchanged"]
    (output / "native-room-notice.json").write_text(json.dumps({
        "passed": True, "source_only": saved is None,
        "editor_workflow": "chrome-authoring" if browser else "model-only" if saved else "source-probe",
        **({"saved_sha256": saved_hash} if saved is not None else {}),
        **route["service_observation"],
        "both_endings_passed": True, "checkpoint_unchanged": True,
        "archive_sha256": archive_hash, "linked_sha256": linked_hashes,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(*map(Path, (arg for arg in sys.argv[1:] if arg != "--bounded")), bounded="--bounded" in sys.argv[1:])
