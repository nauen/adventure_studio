"""Verify editor round-trip, linked v6 wait operands and real minute timing."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
from zipfile import ZipFile

from adventure_studio.scumm_binary import _descendants, parse_chunks
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, compose_story_project, replace_sequence_step
from queued_game_actions_scenario import LINKED
from station_live_state_notice_scenario import PANEL, POSITION, ROOM, seed

WAITS = {"Pull": (0, 60), "Open": (1, 32768), "Close": (1, 36000)}
MESSAGE = "Minute elapsed"
VIEW = (388, 277, 829, 342)


def fixture():
    story, raw = seed()
    for verb in ("Open", "Close"):
        raw = append_sequence_step(raw, ROOM, PANEL, verb, "Warten", None, None, None, 1)
    raw = append_sequence_step(raw, ROOM, PANEL, "Pull", "Raummeldung anzeigen",
                               None, None, None, None, *POSITION, subtitle=MESSAGE)
    expected = raw
    for verb, (index, seconds) in WAITS.items():
        expected = replace_sequence_step(expected, f"{ROOM}|{PANEL}|{verb}", index,
                                         "Warten", None, None, None, seconds)
    return story, raw, expected


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def browser(output):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import download, open_project, select

    output.mkdir(parents=True, exist_ok=True)
    story, raw, expected = fixture()
    seed_path, saved = (output / name for name in ("seed.studio.json", "waits.studio.json"))
    seed_path.write_text(canonical_studio_project(story, raw))
    with sync_playwright() as pw:
        app = pw.chromium.launch(channel="chrome", headless=True,
                                 executable_path=os.environ.get("TEST_CHROME_PATH"),
                                 args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, source, name in ((1440, seed_path, "desktop.zip"), (430, saved, "adventure.zip")):
            page = app.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, source, width == 430)
                select(page, "native-hotspot", PANEL)
                for verb, (_, seconds) in WAITS.items():
                    action = f"{ROOM} / {PANEL} / {verb}"
                    select(page, "native-condition-sequence", action + " [sonst/immer]")
                    expect(page.locator("#native-condition-selection textarea")).to_have_value(action)
                    wait = page.locator("#native-action-step-pick")
                    wait.get_by_role("combobox").click()
                    label = f"Warten: {1 if width == 1440 else seconds} s"
                    wait.get_by_role("option", name=re.compile(re.escape(label))).click()
                    amount = page.locator("#native-action-amount input")
                    if width == 1440:
                        amount.fill(str(seconds))
                        page.locator("#native-action-replace").click()
                    else:
                        expect(amount).to_have_value(str(seconds))
                    expect(page.locator("#native-action-steps textarea")).to_have_value(
                        re.compile(rf"Warten: {seconds} s"))
                if width == 1440:
                    download(page, "studio-project-save", "studio-project-download", saved)
                    actual_story, actual = parse_studio_project(saved.read_text())
                    assert actual_story == story and parse_document(actual) == parse_document(expected)
                download(page, "native-game-export-button", "native-game-export-file", output / name)
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                raise
            finally:
                page.context.close()
        app.close()

    archive = output / "adventure.zip"
    assert sha(archive) == sha(output / "desktop.zip")
    with ZipFile(archive) as linked:
        assert parse_document(linked.read("project.json").decode()) == parse_document(compose_story_project(story, expected))
        files = {path: hashlib.sha256(linked.read(path)).hexdigest() for path in LINKED}
    (output / "browser-waits.json").write_text(json.dumps({
        "reopen_width": 430, "linked_sha256": files, "archive_sha256": sha(archive), "saved_sha256": sha(saved),
    }, indent=2) + "\n")


def verify_linked_operands(data):
    decoded = bytes(byte ^ 0x69 for byte in data)
    # Pinned ScummC: argument pushes, then 0xB2 (minutes) / 0xB1 (seconds).
    # All three witnesses must occur together on the same object's VERB block.
    signatures = {
        "60_seconds": "00 01 b2",
        "36000_seconds": "01 58 02 b2",
        "32768_seconds": "02 04 02 04 15 00 00 14 01 e8 03 16 00 20 14 01 e8 03 16 01 00 03 14 b1",
    }
    for chunk in _descendants(parse_chunks(decoded)):
        if chunk.tag == "VERB":
            code = decoded[chunk.offset + 8:chunk.end]
            if all(bytes.fromhex(value) in code for value in signatures.values()):
                assert b"\x01\x00\x80\xb1" not in code, "Found a narrowing pushWord for the long wait"
                return signatures
    raise AssertionError("The compiled object verb block lacks the exact three v6 wait operands")


def observe_minute(output, process):
    from PIL import ImageChops, ImageGrab
    from adventure_studio.scumm_station_probe import PANELS, _click
    from replay_station_cue_capture import VERBS

    def region():
        assert process.poll() is None, "ScummVM stopped"
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB").crop(VIEW)

    _click(*VERBS["Pull"])
    time.sleep(.25)
    before = region()
    x, y = PANELS["status"][2]
    started = time.monotonic()
    subprocess.run(["xdotool", "mousemove", str(x), str(y), "sleep", ".15", "click", "1",
                    "mousemove", "10", "10"], check=True, timeout=5)
    while (elapsed := time.monotonic() - started) < 80:
        image = region()
        mask = ImageChops.difference(before, image).convert("L").point(lambda x: 255 if x >= 35 else 0)
        if mask.histogram()[255] > 170:
            image.save(output / "minute-marker.png")
            assert 52 <= elapsed <= 80, f"The minute marker appeared after only {elapsed:.2f}s"
            return {"minute_marker_seconds": round(elapsed, 2)}
        time.sleep(.15)
    region().save(output / "minute-marker-missing.png")
    raise AssertionError("The one-minute continuation never appeared")


def native(output):
    from adventure_studio.scumm_station_probe import run as play_station

    meta = json.loads((output / "browser-waits.json").read_text())
    archive, saved, desktop = (output / name for name in ("adventure.zip", "waits.studio.json", "desktop.zip"))
    assert sha(archive) == sha(desktop) == meta["archive_sha256"] and sha(saved) == meta["saved_sha256"]
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        for name in (*LINKED, "story.json", "game-goal.json"):
            (game / name).write_bytes(linked.read(name))
    assert {name: sha(game / name) for name in LINKED} == meta["linked_sha256"]
    operands = verify_linked_operands((game / "tentacle.001").read_bytes())
    proof = play_station(game, output / "minute", game / "project.json",
                         service_check_only=True, service_observer=observe_minute)
    assert proof["service_check_passed"]
    end = play_station(game, output / "both-endings", game / "project.json")
    assert end["passed"] and end["native_both_endings_same_visible_consequence"] and end["native_checkpoint_unchanged"]
    (output / "native-waits.json").write_text(json.dumps({
        **meta, **proof["service_observation"], "linked_operands": operands,
        "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    {"browser": browser, "native": native}[sys.argv[1]](Path(sys.argv[2]))
