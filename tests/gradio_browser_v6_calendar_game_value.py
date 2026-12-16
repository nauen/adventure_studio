"""Use the player’s local calendar month in a regular authored condition."""
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import CALENDAR_VALUE_KIND, parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import (append_sequence_step, sequence_choices,
                                               set_sequence_condition)
from examples.build_lighthouse import EXAMPLE, author_project
from gradio_browser_v6_costume_preload import download, select
from adventure_studio.studio_sequences import DRAW_SCREEN_RECTANGLE_KIND

ROOM, DOOR = "Harbor", "Door"
VALUE = "ClockMonth"
RECT_LABEL = DRAW_SCREEN_RECTANGLE_KIND
# Avoid cyan: the Lighthouse probes use it as the open-door marker.
RECT = (60, 40, 88, 56, 15)


def verify_fields(raw, month):
    sequences = [s for s in json.loads(raw)["interaction_sequences"] if
                 (s["room"], s["hotspot_id"], s["verb"]) in {(ROOM, DOOR, "Push"), (ROOM, DOOR, "LookAt")}]
    by_verb = {s["verb"]: s for s in sequences}
    assert len(sequences) == len(by_verb) == 2
    assert by_verb["Push"]["steps"] == [{"type": "sample_calendar_value", "name": VALUE, "part": "month"}]
    look = by_verb["LookAt"]
    assert (look["condition_variable"], look["condition_state"]) == (VALUE, month)
    assert len(look["steps"]) == 1 and look["steps"][0]["type"] == "draw_screen_rectangle"


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    seed, saved, archive = (output / name for name in ("seed.studio.json", "calendar.studio.json", "adventure.zip"))
    with TemporaryDirectory() as work:
        seed.write_text(author_project(EXAMPLE.read_text(), Path(work)))
    story, original = parse_studio_project(seed.read_text())
    month = datetime.now(timezone.utc).month
    preliminary = append_sequence_step(original, ROOM, DOOR, "Push", CALENDAR_VALUE_KIND,
                                       "month", None, f"var:{VALUE}", None)
    preliminary = append_sequence_step(preliminary, ROOM, DOOR, "LookAt", RECT_LABEL,
                                       None, None, None, RECT[4], *RECT[:2], rectangle_corner=RECT[2:4])
    conditional = set_sequence_condition(preliminary, f"{ROOM}|{DOOR}|LookAt", f"var:{VALUE}", month)
    new_labels = set(sequence_choices(conditional)) - set(sequence_choices(preliminary))
    (look_label, _), = new_labels
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        for width, entry in ((1440, seed), (430, saved)):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            expect.set_options(timeout=60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
                page.locator("#studio-project-file input[type=file]").set_input_files(str(entry))
                expect(page.locator("#story-change-report textarea")).to_have_value("Gemeinsames Studio-Projekt geladen")
                native = page.get_by_role("tab", name="Native Interaktionsabläufe", exact=True)
                if width == 430:
                    page.get_by_role("button", name="More tabs", exact=True).click()
                    page.get_by_role("button", name="Native Interaktionsabläufe", exact=True).click()
                else:
                    native.click()
                expect(native).to_have_attribute("aria-selected", "true")
                report = page.locator("#native-project-report :is(textarea,input)").first
                expect(report).to_have_value(re.compile("Story, Actors, Costumes und Interaktionen gemeinsam geladen"))
                select(page, "native-room", ROOM)
                select(page, "native-hotspot", DOOR)
                steps = page.locator("#native-action-steps textarea")
                if width == 1440:
                    select(page, "native-action-verb", "Push")
                    select(page, "native-action-kind", CALENDAR_VALUE_KIND)
                    select(page, "native-action-actor", "Monat")
                    target = page.locator("#native-action-target").get_by_role("combobox")
                    target.fill(f"var:{VALUE}")
                    target.press("Enter")
                    page.locator("#native-action-add").click()
                    expect(steps).to_have_value(re.compile(r"Monat der lokalen Spieluhr"))
                    select(page, "native-action-verb", "LookAt")
                    select(page, "native-action-kind", RECT_LABEL)
                    for elem, value in zip(("native-action-x", "native-action-y", "native-rectangle-x",
                                            "native-rectangle-y", "native-action-amount"), RECT):
                        field = page.locator(f"#{elem} input")
                        expect(field).to_be_visible()
                        field.fill(str(value))
                    page.locator("#native-action-add").click()
                    expect(steps).to_have_value(re.compile(re.escape(RECT_LABEL)))
                    select(page, "native-condition-sequence", f"{ROOM} / {DOOR} / LookAt [sonst/immer]")
                    select(page, "native-condition-object", f"Variable: {VALUE}")
                    page.locator("#native-condition-state input").fill(str(month))
                    page.locator("#native-condition-save").click()
                select(page, "native-condition-sequence", look_label)
                expect(page.locator("#native-condition-state input")).to_have_value(str(month))
                select(page, "native-condition-sequence", f"{ROOM} / {DOOR} / Push [sonst/immer]")
                expect(steps).to_have_value(re.compile(r"Monat der lokalen Spieluhr"))
                expect(page.locator("#native-action-actor").get_by_role("combobox")).to_have_value("Monat")
                if width == 1440:
                    download(page, "studio-project-save", "studio-project-download", saved)
                    actual_story, raw = parse_studio_project(saved.read_text())
                    assert actual_story == story and parse_document(raw).rooms == parse_document(original).rooms
                    verify_fields(raw, month)
                else:
                    download(page, "native-game-export-button", "native-game-export-file", archive)
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                raise
            finally:
                page.context.close()
        browser.close()
    with ZipFile(archive) as linked:
        verify_fields(linked.read("project.json").decode(), month)
        hashes = {name: sha256(linked.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
    (output / "browser-calendar-report.json").write_text(json.dumps({
        "passed": True, "reopen_width": 430, "month": month, "linked_sha256": hashes,
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
        "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
