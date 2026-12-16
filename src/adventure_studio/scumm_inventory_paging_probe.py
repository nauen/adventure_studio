"""Exercise both SCUMM inventory arrows with nine real collected objects."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

from .scumm_inventory_paging_demo import INVENTORY_COLORS
from .scumm_launch import (close_rgb, colored_item_center, colored_item_pixels,
                           scene_pixel, screenshot_frame)


def paging_world_item_center(frame: Path, rgb: tuple[int, int, int]) -> tuple[int, int] | None:
    """Locate a real paging-fixture sprite, not matching pixels in Ego.

    All nine authored 16x16 objects have the same dark interior and a
    one-pixel colored perimeter, at logical y=100. Stock ScummVM displays
    them at 2x in the fixed scene viewport. Camera motion changes only x.
    """
    from PIL import Image

    with Image.open(frame) as source:
        if source.width < 832 or source.height < 472:
            raise ValueError("Screenshot does not contain the native scene viewport")
        strip = source.crop((192, 384, 832, 416)).convert("RGB")
        pixels = list(strip.getdata())
    border = [[close_rgb(pixel, rgb, 15) for pixel in pixels[y * 640:(y + 1) * 640]]
              for y in range(32)]
    center = [[close_rgb(pixel, (95, 60, 35), 15)
               for pixel in pixels[y * 640:(y + 1) * 640]] for y in range(32)]
    candidates = []
    for x in range(0, 609, 2):
        top = sum(sum(row[x:x + 32]) for row in border[:2])
        bottom = sum(sum(row[x:x + 32]) for row in border[-2:])
        if min(top, bottom) < 16:
            continue
        left = sum(sum(row[x:x + 2]) for row in border[2:-2])
        right = sum(sum(row[x + 30:x + 32]) for row in border[2:-2])
        score = top + bottom + left + right
        core = sum(sum(row[x + 8:x + 24]) for row in center[8:24])
        if min(left, right) >= 16 and score >= 120 and core >= 160:
            candidates.append((score, core, x))
    if not candidates:
        return None
    best = max((score, core) for score, core, _ in candidates)
    winners = [x for score, core, x in candidates if (score, core) == best]
    if len(winners) != 1:
        raise ValueError("Ambiguous native paging item marker")
    return 192 + winners[0] + 16, 400


def inventory_page_matches(counts, start, page_size):
    return len(counts) == len(INVENTORY_COLORS) and all(
        count >= 40 if start <= i < start + page_size else count < 10
        for i, count in enumerate(counts)
    )


def verify_inventory_paging(game: Path, output: Path, *, page_size: int = 8) -> None:
    if not os.environ.get("DISPLAY"):
        raise RuntimeError("Inventory paging probe needs a virtual X display")
    output.mkdir(parents=True, exist_ok=True)

    def capture(label: str) -> None:
        raw = output / f"scummvm-{label}.xwd"
        png = output / f"scummvm-{label}.png"
        subprocess.run(["xwd", "-root", "-silent", "-out", str(raw)],
                       check=True, timeout=10, capture_output=True)
        subprocess.run(["convert", str(raw), str(png)],
                       check=True, timeout=10, capture_output=True)

    def click(x: int, y: int) -> None:
        subprocess.run(["xdotool", "mousemove", str(x), str(y), "click", "1"],
                       check=True, timeout=5, capture_output=True)

    with (output / "scummvm.log").open("w", encoding="utf-8") as logfile:
        process = subprocess.Popen(["scummvm", f"--path={game.resolve()}", "tentacle"],
                                   stdout=logfile, stderr=subprocess.STDOUT,
                                   env={**os.environ, "SDL_AUDIODRIVER": "dummy"})
        try:
            ready_by = time.monotonic() + 25
            while time.monotonic() < ready_by:
                if process.poll() is not None:
                    raise RuntimeError("ScummVM exited before inventory probe started")
                capture("start")
                if close_rgb(scene_pixel(output, "start"), (70, 130, 190)):
                    break
                time.sleep(0.4)
            else:
                raise RuntimeError("Inventory probe room did not become visible")
            time.sleep(8)
            pickup_history = []
            for index, color in enumerate(INVENTORY_COLORS):
                rgb = tuple(color)
                click(328, 506)  # Stock PickUp verb.
                time.sleep(0.3)
                frame = f"paging-before-{index}"
                capture(frame)
                target = paging_world_item_center(screenshot_frame(output, frame), rgb)
                if target is None:
                    raise RuntimeError(f"Inventory item {index} not visible in the room")
                x, y = target
                click(x, y)
                acquired = False
                pickup_started = time.monotonic()
                retried = False
                deadline = time.monotonic() + 15
                while time.monotonic() < deadline:
                    frame = f"paging-picked-{index}"
                    capture(frame)
                    target = paging_world_item_center(screenshot_frame(output, frame), rgb)
                    # An item leaving the viewport is not a pickup. For the
                    # first eight, require its own icon; item 8 must be proven
                    # on the second page and by the native lock interaction.
                    if target is None and (index >= page_size or
                            colored_item_pixels(output, frame, rgb, inventory=True) >= 40):
                        acquired = True
                        break
                    if not retried and time.monotonic() - pickup_started >= 7:
                        retried = True
                        click(328, 506)
                        time.sleep(0.35)
                        capture(frame)
                        # The pending pickup may complete while reselecting the verb.
                        target = paging_world_item_center(screenshot_frame(output, frame), rgb)
                        if target is None and (index >= page_size or
                                colored_item_pixels(output, frame, rgb, inventory=True) >= 40):
                            acquired = True
                            break
                        if target is not None:
                            click(*target)
                    time.sleep(0.35)
                if not acquired:
                    (output / "scummvm-pickup-history.json").write_text(
                        json.dumps({"completed": pickup_history, "failed_index": index,
                                    "last_click": [x, y], "retried": retried,
                                    "remaining_pixels": colored_item_pixels(output, frame, rgb),
                                    "remaining_sprite_center": target},
                                   indent=2) + "\n", encoding="utf-8")
                    raise RuntimeError(f"Inventory item {index} was not picked up")
                pickup_history.append({"item": index, "click": [x, y], "retried": retried})
                # The SCUMM sentence thread and actor movement may still be
                # finishing even after the object has left the room image.
                time.sleep(2)
            def visible_counts(frame):
                capture(frame)
                return [colored_item_pixels(output, frame, color, inventory=True)
                        for color in INVENTORY_COLORS]

            starts = tuple(range(0, len(INVENTORY_COLORS), page_size))
            pages = []
            for page, start in enumerate(starts):
                if page:
                    click(478, 558)  # Stock inventory Down arrow, logical (135,182).
                    time.sleep(0.8)
                pages.append(visible_counts(f"paging-page-{page+1}"))
            for _ in starts[1:]:
                click(478, 514)  # Stock inventory Up arrow, logical (135,160).
                time.sleep(0.8)
            returned = visible_counts("paging-return-page")
            checks = {"picked_up": len(INVENTORY_COLORS), "page_size": page_size,
                      "page_pixels": pages, "returned_page_pixels": returned,
                      "no_missing_or_stale_icons": all(inventory_page_matches(counts, start, page_size)
                                                      for start, counts in zip(starts, pages)),
                      "complete_first_page_restored": returned == pages[0]}
            report_path = output / "scummvm-inventory-paging-report.json"
            report_path.write_text(json.dumps(checks, indent=2) + "\n", encoding="utf-8")
            if not (checks["no_missing_or_stale_icons"] and checks["complete_first_page_restored"]):
                raise RuntimeError(f"Inventory arrow paging failed: {checks}")
            # Only the ninth object can open this local lock, so the final
            # page verification also checks actual input dispatch.
            from .scumm_launch import door_center, door_pixels

            for _ in starts[1:]:
                click(478, 558)
                time.sleep(0.8)
            capture("paging-use-ninth")
            click(408, 506)
            click(*colored_item_center(output, "paging-use-ninth", INVENTORY_COLORS[8],
                                       inventory=True, fuzz_percent=4))
            click(*door_center(output, "paging-use-ninth"))
            deadline = time.monotonic() + 20
            while time.monotonic() < deadline:
                capture("paging-ninth-used")
                if (door_pixels(output, "paging-ninth-used", open_state=True) >= 40
                        and door_pixels(output, "paging-ninth-used") < 10):
                    break
                time.sleep(0.35)
            else:
                raise RuntimeError("Visible ninth inventory icon did not dispatch the ninth object")
            checks["ninth_object_used_on_native_lock"] = True
            report_path.write_text(json.dumps(checks, indent=2) + "\n", encoding="utf-8")
            print("Nine inventory objects collected; both native inventory page arrows worked")
        finally:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=3)


def main() -> int:
    if len(sys.argv) != 3:
        print("Usage: python -m adventure_studio.scumm_inventory_paging_probe GAME_DIRECTORY OUTPUT_DIRECTORY")
        return 2
    verify_inventory_paging(Path(sys.argv[1]), Path(sys.argv[2]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
