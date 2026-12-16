"""Place an existing foreign prop in the normal editor; save/reopen and export."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, compose_story_project
from test_reusable_room_prop import KIND, ROOM, TARGET, station

PANEL = "StatusPanel"
OPEN_MARK = "#55cd96"
CAPTION = f"{ROOM} / {PANEL} / Open [sonst/immer]"
STEPS = f"1. Raumfarbe: Platz 9 → {OPEN_MARK}\n2. Objekt {TARGET}: zu (112, 80) setzen (Bildzustand 1)"

def run(output, *, export_native=True):
    output.mkdir(parents=True, exist_ok=True)
    story, raw = station()
    raw = append_sequence_step(raw, ROOM, PANEL, "Open", "Raumfarbe setzen",
                               None, None, None, 9, subtitle=OPEN_MARK)
    before = output / "station-existing.studio.json"
    before.write_text(canonical_studio_project(story, raw))
    expected = append_sequence_step(raw, ROOM, PANEL, "Open", KIND,
                                    None, None, TARGET, None, 112, 80)
    saved, export = output / "station-prop.studio.json", output / "adventure.zip"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, args=["--no-sandbox"],
                                    **({"executable_path": chrome} if (chrome := os.environ.get("TEST_CHROMIUM"))
                                       else {"channel": "chrome"}))
        page = None

        def field(id):
            return page.locator(f"#{id} :is(input,textarea)").first

        def fill(id, value):
            box = field(id)
            expect(box).to_be_visible(timeout=60000)
            box.fill(value)
            box.press("Tab")
            expect(box).to_have_value(value)

        def choice(id, name):
            print(f"{id}: {name}", flush=True)
            scope = page.locator("#" + id)
            box = scope.get_by_role("combobox")
            expect(box).to_be_visible(timeout=60000)
            if box.input_value() != name:
                box.click()
                scope.get_by_role("option", name=name, exact=True).click()
            expect(box).to_have_value(name, timeout=60000)

        def open_tab(name):
            tab = page.get_by_role("tab", name=name, exact=True)
            more = page.get_by_role("button", name="More tabs", exact=True)
            expect(tab.or_(more).first).to_be_visible(timeout=60000)
            if tab.is_visible():
                tab.click()
            else:
                more.click()
                page.get_by_role("button", name=name, exact=True).click()
            expect(tab).to_have_attribute("aria-selected", "true")

        def load(path, width):
            nonlocal page
            if page is not None:
                page.context.close()
            page = browser.new_page(viewport={"width": width, "height": 840}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            expect(field("story-change-report")).to_have_value("Gemeinsames Studio-Projekt geladen", timeout=60000)

        def download(button, holder, path):
            page.locator("#" + button).click()
            link = page.locator(f"#{holder} a[download]").first
            expect(link).to_be_visible(timeout=240000)
            with page.expect_download() as downloaded:
                link.click()
            downloaded.value.save_as(str(path))

        try:
            load(before, 1440)
            open_tab("Native Interaktionsabläufe")
            choice("native-room", ROOM)
            choice("native-hotspot", PANEL)
            choice("native-action-verb", "Open")
            choice("native-action-kind", KIND)
            choice("native-action-target", "Control: Prueflampe")
            fill("native-action-x", "112")
            fill("native-action-y", "80")
            expect(field("native-action-movement-selection")).to_have_value(f"{ROOM}: {KIND}: {TARGET}")
            expect(page.locator("#native-action-movement-preview img").first).to_be_visible()
            page.locator("#native-action-add").click()
            expect(field("native-action-steps")).to_have_value(STEPS, timeout=60000)
            download("studio-project-save", "studio-project-download", saved)
            actual_story, actual = parse_studio_project(saved.read_text())
            assert actual_story == story and parse_document(actual) == parse_document(expected)
            load(saved, 430)
            open_tab("Native Interaktionsabläufe")
            choice("native-room", ROOM)
            choice("native-hotspot", PANEL)
            choice("native-condition-sequence", CAPTION)
            expect(field("native-action-steps")).to_have_value(STEPS, timeout=60000)
            if export_native:
                download("native-game-export-button", "native-game-export-file", export)
        except Exception:
            if page is not None:
                page.screenshot(path=str(output / "chrome-at-failure.png"), timeout=10000)
            raise
        finally:
            browser.close()
    report = {"passed": True, "mobile_fresh_reopen": True, "target": TARGET,
              "saved_sha256": sha256(saved.read_bytes()).hexdigest()}
    if export_native:
        with ZipFile(export) as native:
            assert parse_document(native.read("project.json").decode()) == parse_document(compose_story_project(story, expected))
            report["linked_sha256"] = {name: sha256(native.read(name)).hexdigest()
                                       for name in ("tentacle.000", "tentacle.001")}
        report["archive_sha256"] = sha256(export.read_bytes()).hexdigest()
    (output / "browser-room-prop.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]), export_native="--browser-only" not in sys.argv[2:])
