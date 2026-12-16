"""Author the native checkpoint pair through the normal editor."""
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
from test_native_scripted_checkpoint import LOAD, SAVE

ROOM, DOOR, SLOT = "Harbor", "Door", 1
ACTIONS = {"Push": SAVE, "Pull": LOAD}


def verify_fields(raw):
    for verb, label in ACTIONS.items():
        fields = sequence_step_fields(raw, f"{ROOM}|{DOOR}|{verb}", 0)
        assert fields[0] == label and fields[4] == SLOT


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    seed, saved, archive = (output / name for name in ("seed.studio.json", "checkpoint.studio.json", "adventure.zip"))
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
                for verb, label in ACTIONS.items():
                    if width == 1440:
                        select(page, "native-action-verb", verb)
                        select(page, "native-action-kind", label)
                        slot = page.locator("#native-action-amount input")
                        expect(slot).to_be_visible()
                        slot.fill(str(SLOT))
                        page.locator("#native-action-add").click()
                    select(page, "native-condition-sequence", f"{ROOM} / {DOOR} / {verb} [sonst/immer]")
                    expect(page.locator("#native-action-steps textarea")).to_have_value(re.compile(re.escape(label)))
                if width == 1440:
                    download(page, "studio-project-save", "studio-project-download", saved)
                    actual_story, raw = parse_studio_project(saved.read_text())
                    assert actual_story == story and parse_document(raw).rooms == parse_document(original).rooms
                    verify_fields(raw)
                else:
                    download(page, "native-game-export-button", "native-game-export-file", archive)
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                raise
            finally:
                page.context.close()
        browser.close()
    with ZipFile(archive) as linked:
        verify_fields(linked.read("project.json").decode())
        hashes = {name: sha256(linked.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
    (output / "browser-checkpoint-report.json").write_text(json.dumps({
        "passed": True, "reopen_width": 430, "linked_sha256": hashes,
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
        "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
