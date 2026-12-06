"""Author the foreground change and reset in the normal interaction editor."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project
from station_actor_draw_order_fixture import ACTOR, KIND, PANEL, ROOM, TARGETS, expected_native, input_project


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    source = output / "station-existing.studio.json"
    source.write_text(input_project(), encoding="utf-8")
    initial_story, initial_native = parse_studio_project(source.read_text())
    saved = output / "station-actor-order.studio.json"
    archive = output / "adventure.zip"

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = None

        def field(id):
            return page.locator(f"#{id} input, #{id} textarea").first

        def load(path):
            nonlocal page
            if page is not None:
                page.context.close()
            page = browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            expect(field("story-change-report")).to_have_value("Gemeinsames Studio-Projekt geladen", timeout=60000)
            tab = page.get_by_role("tab", name="Native Interaktionsabläufe")
            tab.click(timeout=60000)
            expect(tab).to_have_attribute("aria-selected", "true", timeout=30000)
            choose("native-room", ROOM)
            expect(field("native-condition-selection")).to_have_value("Service / AlarmPanel / Push", timeout=30000)

        def choose(id, label):
            control = page.locator(f"#{id} [role=combobox]")
            if control.input_value() != label:
                control.press("ArrowDown")
                page.locator(f"#{id}").get_by_role("option", name=label, exact=True).click(timeout=30000)
            expect(control).to_have_value(label, timeout=30000)

        def download(button, box, path):
            page.locator(f"#{button}").press("Enter")
            link = page.locator(f"#{box} a[download]").first
            expect(link).to_be_visible(timeout=240000)
            with page.expect_download() as downloaded:
                link.click()
            downloaded.value.save_as(str(path))

        def assert_step(layer):
            expect(field("native-action-steps")).to_have_value(
                re.compile(rf"Zeichenreihenfolge.*{ACTOR}.*\b{layer}\b"), timeout=30000)

        try:
            load(source)
            for verb, layer in TARGETS.items():
                choose("native-hotspot", PANEL)
                choose("native-action-verb", verb)
                choose("native-action-kind", KIND)
                choose("native-action-actor", ACTOR)
                amount = field("native-action-amount")
                expect(amount).to_have_accessible_name(re.compile("Zeichenreihenfolge"))
                amount.fill(str(layer))
                amount.press("Tab")
                page.locator("#native-action-add").press("Enter")
                expect(field("native-condition-selection")).to_have_value(f"{ROOM} / {PANEL} / {verb}", timeout=30000)
                assert_step(layer)
            download("studio-project-save", "studio-project-download", saved)
            story, raw = parse_studio_project(saved.read_text())
            expected = parse_document(expected_native(initial_native))
            assert story == initial_story and parse_document(raw) == expected

            load(saved)
            for verb, layer in TARGETS.items():
                choose("native-condition-sequence", f"{ROOM} / {PANEL} / {verb} [sonst/immer]")
                expect(field("native-condition-selection")).to_have_value(f"{ROOM} / {PANEL} / {verb}", timeout=30000)
                assert_step(layer)
            download("native-game-export-button", "native-game-export-file", archive)
            with ZipFile(archive) as linked:
                assert parse_document(linked.read("project.json").decode()) == expected
                hashes = {name: sha256(linked.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
            (output / "browser-actor-order.json").write_text(json.dumps({
                "passed": True, "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
                "archive_sha256": sha256(archive.read_bytes()).hexdigest(), "linked_sha256": hashes,
            }, indent=2) + "\n")
        finally:
            browser.close()


if __name__ == "__main__":
    run(Path(sys.argv[1]))
