"""Draw a palette-backed rectangle through the normal editor."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import sequence_step_fields
from examples.build_lighthouse import EXAMPLE, author_project
from gradio_browser_v6_costume_preload import download, select
from gradio_browser_v6_script_cache import choose_action
from adventure_studio.studio_sequences import DRAW_SCREEN_RECTANGLE_KIND, RESTORE_SCREEN_RECTANGLE_KIND

ROOM, DOOR = "Harbor", "Door"
LABEL = DRAW_SCREEN_RECTANGLE_KIND
# Avoid cyan: the Lighthouse probes use it as the open-door marker.
RECT = (60, 40, 88, 56, 15)


def verify_fields(raw):
    fields = sequence_step_fields(raw, f"{ROOM}|{DOOR}|Push", 0)
    assert fields[0] == LABEL and (*fields[5:7], *fields[9:11], fields[4]) == RECT
    restored = sequence_step_fields(raw, f"{ROOM}|{DOOR}|Pull", 0)
    assert restored[0] == RESTORE_SCREEN_RECTANGLE_KIND
    assert (*restored[5:7], *restored[9:11], restored[4]) == (*RECT[:4], None), restored


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    seed, saved, archive = (output / name for name in ("seed.studio.json", "rectangle.studio.json", "adventure.zip"))
    with TemporaryDirectory() as work:
        seed.write_text(author_project(EXAMPLE.read_text(), Path(work)))
    story, original = parse_studio_project(seed.read_text())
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
                if width == 1440:
                    select(page, "native-action-verb", "Push")
                    choose_action(page, LABEL)
                    for elem, value in zip(("native-action-x", "native-action-y", "native-rectangle-x",
                                            "native-rectangle-y", "native-action-amount"), RECT):
                        field = page.locator(f"#{elem} input")
                        expect(field).to_be_visible()
                        field.fill(str(value))
                    page.locator("#native-action-add").click()
                select(page, "native-condition-sequence", f"{ROOM} / {DOOR} / Push [sonst/immer]")
                expect(page.locator("#native-action-steps textarea")).to_have_value(re.compile(re.escape(LABEL)))
                for elem, value in zip(("native-action-x", "native-action-y", "native-rectangle-x",
                                        "native-rectangle-y", "native-action-amount"), RECT):
                    expect(page.locator(f"#{elem} input")).to_have_value(str(value))
                if width == 1440:
                    select(page, "native-action-verb", "Pull")
                    choose_action(page, RESTORE_SCREEN_RECTANGLE_KIND)
                    expect(page.locator("#native-action-amount input")).to_be_hidden()
                    for elem, value in zip(("native-action-x", "native-action-y",
                                            "native-rectangle-x", "native-rectangle-y"), RECT[:4]):
                        field = page.locator(f"#{elem} input")
                        expect(field).to_be_visible()
                        field.fill(str(value))
                    page.locator("#native-action-add").click()
                select(page, "native-condition-sequence", f"{ROOM} / {DOOR} / Pull [sonst/immer]")
                expect(page.locator("#native-action-steps textarea")).to_have_value(re.compile(RESTORE_SCREEN_RECTANGLE_KIND))
                if width == 1440:
                    download(page, "studio-project-save", "studio-project-download", saved)
                    actual_story, raw = parse_studio_project(saved.read_text())
                    assert actual_story == story and parse_document(raw).rooms == parse_document(original).rooms
                    verify_fields(raw)
                download(page, "native-game-export-button", "native-game-export-file",
                         archive if width == 1440 else output / "adventure-mobile.zip")
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                raise
            finally:
                page.context.close()
        browser.close()
    assert archive.read_bytes() == (output / "adventure-mobile.zip").read_bytes()
    with ZipFile(archive) as linked:
        verify_fields(linked.read("project.json").decode())
        hashes = {name: sha256(linked.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
    (output / "browser-rectangle-report.json").write_text(json.dumps({
        "passed": True, "reopen_width": 430, "linked_sha256": hashes,
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
        "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
