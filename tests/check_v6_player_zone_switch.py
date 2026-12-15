"""Normal Studio authoring and a stock-VM check of controlled-character zone crossings."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import subprocess
import time

from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_room_notice import ROOM_NOTICE_KIND, RoomNoticeStep
from adventure_studio.scumm_zone_trigger import WalkZoneTrigger
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step
from station_assigned_walkbox_fixture_contract import prepare
from examples.build_station import EXAMPLE, author_project
from tempfile import TemporaryDirectory

ROOM, PANEL = "Service", "StatusPanel"
CASES = (
    ("Beim Betreten links prüfen", "enter", "Wenn eine Figur eine Laufzone betritt", "WARTUNGSZONE BETRETEN"),
    ("Beim Verlassen links prüfen", "leave", "Wenn eine Figur eine Laufzone verlässt", "WARTUNGSZONE VERLASSEN"),
)


def seed():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    raw = prepare(raw)
    # Merely placing a costume does not prove a native assigned walkbox.
    # Establish the NPC's right-hand assignment before changing control.
    raw = append_sequence_step(raw, ROOM, PANEL, "Open", "Actor laufen lassen",
                               "SpeakerRobot", None, None, None, 252, 135)
    raw = append_sequence_step(raw, ROOM, PANEL, "Close", "Spielfigur wechseln",
                               "SpeakerRobot", None, None, None)
    return story, raw


def verify(raw):
    doc = parse_document(raw)
    for title, edge, _, message in CASES:
        cue, = (item for item in doc.room_cues if item.label == title and item.room == ROOM)
        assert cue.zone_trigger == WalkZoneTrigger(edge, 1)
        assert cue.steps == (RoomNoticeStep(message),)


def browser(output, *, export=True):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import download, open_project, select

    output.mkdir(parents=True, exist_ok=True)
    story, raw = seed()
    source, saved, desktop, mobile = (
        output / name for name in ("seed.studio.json", "saved.studio.json", "desktop.studio.json", "mobile.studio.json"))
    source.write_text(canonical_studio_project(story, raw))
    with sync_playwright() as pw:
        chrome = os.environ.get("STUDIO_TEST_CHROMIUM")
        launcher = {"executable_path": chrome} if chrome else {"channel": "chrome"}
        app = pw.chromium.launch(**launcher, headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, entry, result in ((1440, source, saved), (1440, saved, desktop), (430, saved, mobile)):
            page = app.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, entry, width == 430)
                for title, _, trigger, message in CASES:
                    report = page.locator("#room-cue-status textarea")
                    radio = page.locator("#room-cue-trigger").get_by_role("radio", name=trigger, exact=True)
                    if entry == source:
                        page.locator("#room-cue-editor").get_by_role("button", name="Neuer Ablauf", exact=True).click()
                        expect(page.locator("#room-cue-select [role=combobox]")).to_have_value("")
                        expect(page.locator("#room-cue-step [role=combobox]")).to_have_value("")
                        page.locator("#room-cue-name textarea").fill(title)
                        radio.check()
                        select(page, "room-cue-zone", "ServiceLeft")
                        page.locator("#room-cue-save").click()
                        expect(report).to_have_value("Hintergrundablauf gespeichert.")
                        select(page, "room-cue-action", ROOM_NOTICE_KIND)
                        page.locator("#room-cue-color textarea, #room-cue-color input").fill(message)
                        page.locator("#room-cue-add").click()
                        expect(report).to_have_value("Aktionen gespeichert: 1 Schritt.")
                    else:
                        select(page, "room-cue-select", title)
                    expect(radio).to_be_checked()
                    expect(page.locator("#room-cue-zone [role=combobox]")).to_have_value("ServiceLeft")
                    expect(page.locator("#room-cue-zone-actor [role=combobox]")).to_have_value("Aktuelle Spielfigur")
                    select(page, "room-cue-step", f"1. Raummeldung: {message}")
                    expect(page.locator("#room-cue-color textarea, #room-cue-color input")).to_have_value(message)
                download(page, "studio-project-save", "studio-project-download", result)
                _, raw = parse_studio_project(result.read_text())
                verify(raw)
                if export and entry != source:
                    download(page, "native-game-export-button", "native-game-export-file", output / f"{width}.zip")
            except Exception:
                page.screenshot(path=str(output / f"failure-{width}.png"), timeout=10000)
                (output / f"failure-{width}.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.context.close()
        app.close()
    assert saved.read_bytes() == desktop.read_bytes() == mobile.read_bytes()


def native(output):
    from PIL import ImageChops, ImageGrab
    from adventure_studio.scumm_dialogue_probe import _walk_click
    from adventure_studio.scumm_station_probe import ACTORS, PANELS, _click, _measure, run as play_station
    from check_v6_named_native_inspection import extract
    from replay_station_cue_capture import VERBS
    from replay_station_room_notice import DEFAULT_TEXT

    # The native upper-left border marker changes with the active player.
    # Measure only the actual single-line notice area, not that marker.
    notice_area = (224, *DEFAULT_TEXT[1:])

    archive = output / "430.zip"
    assert archive.read_bytes() == (output / "1440.zip").read_bytes()
    game = extract(archive, output / "linked")
    project = game / "project.json"
    verify(project.read_text())

    def witness(folder, process):
        def frame():
            assert process.poll() is None
            return ImageGrab.grab().convert("RGB")

        def wait(predicate, label):
            limit = time.monotonic() + 16
            while time.monotonic() < limit:
                shot = frame()
                if predicate(shot):
                    shot.save(folder / (label + ".png"))
                    return shot
                time.sleep(.075)
            frame().save(folder / ("unreached-" + label + ".png"))
            raise AssertionError(f"Native check did not reach {label}")

        def act(verb):
            _click(*VERBS[verb])
            time.sleep(.32)
            _click(*PANELS["status"][2])
            park()

        def park():
            subprocess.run(["xdotool", "mousemove", "10", "10"], check=True, timeout=5)

        park()
        time.sleep(.35)
        baseline = frame().crop(notice_area)

        def ink(shot):
            return sum(ImageChops.difference(baseline, shot.crop(notice_area)).convert("L").histogram()[25:])

        def silent(label, seconds):
            deadline = time.monotonic() + seconds
            while time.monotonic() < deadline:
                shot = frame()
                if (pixels := ink(shot)) >= 45:
                    shot.save(folder / (label + "-unexpected.png"))
                    raise AssertionError((label, pixels))
                time.sleep(.065)
            frame().save(folder / (label + ".png"))

        color, region, _, _ = ACTORS["robot"]

        def demand_position(label, x):
            def arrived(shot):
                count, center = _measure(shot, region, color)
                return count > 500 and center is not None and abs(center - x) < 6
            wait(arrived, label)

        act("Open")
        demand_position("position-before-switch", 252)
        silent("npc-movement-does-not-trigger-player-zone", 1.0)
        act("Close")
        silent("switch-without-motion-does-not-trigger", 2.5)
        demand_position("position-after-switch", 252)

        def crossing(label, x):
            _walk_click(192 + 2 * x, 184 + 2 * 133)
            park()
            shot = wait(lambda picture: ink(picture) >= 75, label)
            demand_position(label + "-position", x)
            wait(lambda picture: ink(picture) < 20, label + "-cleared")
            silent(label + "-remains-clear", .75)
            return shot.crop(notice_area)

        entered = crossing("left-zone-entry", 56)
        exited = crossing("left-zone-departure", 288)
        returned = crossing("left-zone-reentry", 56)

        def changed(a, b):
            return sum(ImageChops.difference(a, b).convert("L").histogram()[25:])

        assert changed(entered, exited) > 40 and changed(entered, returned) < 20
        return {"crossings": ["enter", "leave", "enter"], "silent_player_switch": True}

    result = play_station(game, output / "observed", project, service_check_only=True,
                          service_observer=witness, engine_debug=1)
    ref = play_station(game, output / "reference", project)
    assert result["service_check_passed"]
    assert ref["passed"] and ref["native_both_endings_same_visible_consequence"] and ref["native_checkpoint_unchanged"]
    (output / "native-zone-trigger.json").write_text(json.dumps({
        **result["service_observation"], "both_endings_passed": True, "checkpoint_unchanged": True,
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


if __name__ == "__main__":
    mode, folder, *options = sys.argv[1:]
    if mode == "browser":
        browser(Path(folder), export="--no-export" not in options)
    else:
        native(Path(folder))
