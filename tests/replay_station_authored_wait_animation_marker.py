"""Use the exact Chrome ZIP to prove bounded native marker waits."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import ImageGrab

from adventure_studio.scumm_station_probe import PANELS, close_rgb, run as play_station
from replay_station_authored_animation_marker import click
from station_animation_marker_fixture import FRAME_COLORS, NEUTRAL_COLOR
from station_wait_animation_marker_fixture import MARKER_END, TIMEOUT_END, TIMEOUT_START


def observe(output, process):
    sprite, ceiling = (640, 400), (400, 192)
    display = os.environ["DISPLAY"]

    def capture():
        if process.poll() is not None:
            raise RuntimeError("ScummVM exited during the marker wait")
        return time.monotonic(), ImageGrab.grab(xdisplay=display).convert("RGB")

    def wait(label, color, limit=12):
        start = time.monotonic()
        while time.monotonic() - start < limit:
            now, image = capture()
            if close_rgb(image.getpixel(ceiling), color, 12):
                image.save(output / f"{label}.png")
                return now, image
            time.sleep(.045)
        raise AssertionError(f"Did not observe {label}: {image.getpixel(ceiling)} wanted {color}")

    def command(verb):
        click(verb)
        click(PANELS["status"][2])

    command((232, 565))
    start, _ = wait("timeout-start", TIMEOUT_START)
    expired, _ = wait("timeout-final", TIMEOUT_END, limit=5)
    elapsed = expired - start
    assert 1.65 <= elapsed <= 3.8, f"Two-second timeout released after {elapsed:.3f}s"

    result = {"timeout_seconds": round(elapsed, 2)}
    for label, verb in (("fast", (230, 534)), ("slow", (399, 552))):
        command(verb)
        start, first = wait(label + "-started", NEUTRAL_COLOR)
        assert not close_rgb(first.getpixel(sprite), FRAME_COLORS[2], 12), "Start did not reset the prior marker"
        marker_at = effect_at = None
        while time.monotonic() - start <= 12:
            now, image = capture()
            if marker_at is None and close_rgb(image.getpixel(sprite), FRAME_COLORS[2], 12):
                marker_at = now
                image.save(output / f"{label}-marker.png")
            if effect_at is None and close_rgb(image.getpixel(ceiling), MARKER_END, 12):
                effect_at = now
                image.save(output / f"{label}-effect.png")
            if marker_at is not None and effect_at is not None:
                break
            time.sleep(.045)
        assert marker_at is not None and effect_at is not None, f"{label} marker or effect missing"
        assert -0.15 <= effect_at - marker_at <= 0.30, f"{label} effect not synchronized with second marker"
        result[label] = {"marker_seconds": round(marker_at - start, 2),
                         "effect_seconds": round(effect_at - start, 2)}
    assert result["slow"]["marker_seconds"] >= result["fast"]["marker_seconds"] + 1.0

    command((399, 552))
    restarted, _ = wait("escape-start", NEUTRAL_COLOR)
    time.sleep(.20)
    subprocess.run(["xdotool", "key", "Escape"], check=True, timeout=5)
    shortcut, _ = wait("escape-final", MARKER_END, limit=2)
    assert shortcut - restarted < 1.7, "Escape did not leave the marker wait promptly"
    result["escape_seconds"] = round(shortcut - restarted, 2)
    return result


def run(browser, output):
    output.mkdir(parents=True, exist_ok=True)
    report = json.loads((browser / "browser-marker-waits.json").read_text())
    archive, saved = browser / "adventure.zip", browser / "station-marker-waits.studio.json"
    assert report["passed"] and sha256(saved.read_bytes()).hexdigest() == report["saved_sha256"]
    assert sha256(archive.read_bytes()).hexdigest() == report["archive_sha256"]
    game = output / "game"
    game.mkdir()
    with ZipFile(archive) as links:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(links.read(name))
    assert {name: sha256((game / name).read_bytes()).hexdigest() for name in (
        "tentacle.000", "tentacle.001")} == report["linked_sha256"]

    marker = play_station(game, output / "waits", game / "project.json",
                          service_check_only=True, service_observer=observe)
    assert marker["service_check_passed"]
    ends = play_station(game, output / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"]
    assert ends["native_checkpoint_unchanged"]
    (output / "native-marker-waits.json").write_text(json.dumps({
        **report, "observed": marker["service_observation"],
        "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
