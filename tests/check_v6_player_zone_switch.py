"""Normal Studio authoring and a stock-VM check of controlled-character zone crossings."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys
import time

from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_room_notice import DEBUG_CHECKPOINT_KIND
from adventure_studio.scumm_zone_trigger import WalkZoneTrigger
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_service import add_decoration, change_position
from adventure_studio.studio_sequences import append_sequence_step, set_sequence_condition
from station_assigned_walkbox_fixture_contract import prepare
from examples.build_station import EXAMPLE, author_project
from tempfile import TemporaryDirectory

ROOM, PANEL = "Service", "StatusPanel"
VAR = "ZoneCount"
GAUGE = "ZoneGauge"
GAUGE_CLICK = (432, 280)
CASES = (
    ("Beim Betreten links prüfen", "enter", "Wenn eine Figur eine Laufzone betritt", 1),
    ("Beim Verlassen links prüfen", "leave", "Wenn eine Figur eine Laufzone verlässt", 10),
)


def seed():
    story = add_decoration(EXAMPLE.read_text(), ROOM, GAUGE, "Zonenanzeige", "Prüfanzeige der Laufzonen.").story_json
    story = change_position(story, GAUGE, 112, 40).story_json
    with TemporaryDirectory() as work:
        _, raw = parse_studio_project(author_project(story, Path(work)))
    raw = prepare(raw)
    # Merely placing a costume does not prove a native assigned walkbox.
    # Establish the NPC's right-hand assignment before changing control.
    raw = append_sequence_step(raw, ROOM, PANEL, "Open", "Actor laufen lassen",
                               "SpeakerRobot", None, None, None, 252, 135)
    raw = append_sequence_step(raw, ROOM, PANEL, "Close", "Spielfigur wechseln",
                               "SpeakerRobot", None, None, None)
    for value in (0, 1, 10, 11, 12, 21, 22):
        raw = append_sequence_step(raw, ROOM, GAUGE, "Pull", DEBUG_CHECKPOINT_KIND, None, None,
                                   None, None, subtitle=f"AS_ZONE_READ_{value}")
        raw = set_sequence_condition(raw, f"{ROOM}|{GAUGE}|Pull", f"var:{VAR}", value)
    return story, raw


def verify(raw):
    doc = parse_document(raw)
    for title, edge, _, value in CASES:
        cue, = (item for item in doc.room_cues if item.label == title and item.room == ROOM)
        assert cue.zone_trigger == WalkZoneTrigger(edge, 1)
        assert len(cue.steps) == 1 and (cue.steps[0].name, cue.steps[0].value) == (VAR, value)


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
                for title, _, trigger, value in CASES:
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
                        select(page, "room-cue-action", "Spielvariable ändern")
                        select(page, "room-cue-target", VAR)
                        page.locator("#room-cue-value input").fill(str(value))
                        page.locator("#room-cue-add").click()
                        expect(report).to_have_value("Aktionen gespeichert: 1 Schritt.")
                    else:
                        select(page, "room-cue-select", title)
                    expect(radio).to_be_checked()
                    expect(page.locator("#room-cue-zone [role=combobox]")).to_have_value("ServiceLeft")
                    expect(page.locator("#room-cue-zone-actor [role=combobox]")).to_have_value("Aktuelle Spielfigur")
                    step = page.locator("#room-cue-step [role=combobox]")
                    step.click()
                    page.locator("#room-cue-step").get_by_role("option", name=re.compile(VAR)).click()
                    expect(page.locator("#room-cue-value input")).to_have_value(str(value))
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
    from PIL import ImageGrab
    from adventure_studio.scumm_dialogue_probe import _walk_click
    from adventure_studio.scumm_station_probe import ACTORS, PANELS, _click, _measure, run as play_station
    from check_v6_named_native_inspection import extract
    from replay_station_cue_capture import VERBS

    archive = output / "430.zip"
    assert archive.read_bytes() == (output / "1440.zip").read_bytes()
    game = extract(archive, output / "linked")
    project = game / "project.json"
    verify(project.read_text())

    def witness(folder, process):
        log = folder / "scummvm.log"
        readings = []

        def wait(predicate, label):
            limit = time.monotonic() + 16
            while process.poll() is None and time.monotonic() < limit:
                if predicate():
                    return
                time.sleep(.08)
            ImageGrab.grab().save(folder / ("unreached-" + label + ".png"))
            raise AssertionError(f"Native check did not reach {label}")

        def act(verb, target=PANELS["status"][2]):
            _click(*VERBS[verb])
            time.sleep(.32)
            _click(*target)

        def read(expected):
            offset = log.stat().st_size
            act("Pull", GAUGE_CLICK)
            def got_reading():
                with log.open("rb") as stream:
                    stream.seek(offset)
                    new = stream.read().decode(errors="replace")
                    actual = re.search(r"DEBUG: AS_ZONE_READ_(\d+)", new)
                    if actual and int(actual[1]) != expected:
                        ImageGrab.grab().save(folder / f"value-{expected}-actual-{actual[1]}.png")
                        raise AssertionError((expected, actual[1]))
                    return actual is not None
            wait(got_reading, f"value-{expected}")
            readings.append(expected)

        def robot_position(label, wanted_x):
            color, region, _, _ = ACTORS["robot"]
            def arrived():
                count, x = _measure(ImageGrab.grab(), region, color)
                return count > 500 and x is not None and abs(x - wanted_x) < 6
            wait(arrived, label)
            ImageGrab.grab().save(folder / (label + ".png"))

        def move(wanted_x):
            _walk_click(192 + 2 * wanted_x, 184 + 2 * 133)
            robot_position(f"controlled-robot-{wanted_x}", wanted_x)

        act("Open")
        robot_position("robot-right-before-switch", 252)
        read(0)
        act("Close")
        time.sleep(2)
        robot_position("robot-right-after-switch", 252)
        read(0)  # Switching control is not a departure from the former player's left box.
        robot_position("robot-right-after-reading", 252)
        move(56)
        read(1)
        time.sleep(1)
        read(1)
        move(288)
        read(11)
        move(56)
        read(12)
        return {"reads": readings}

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
