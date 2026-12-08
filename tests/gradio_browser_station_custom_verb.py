"""Create and bind an extra player verb in the normal Studio, then export."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, compose_story_project, save_custom_verb
from examples.build_station import EXAMPLE, author_project

LABEL = "Scannen"
ROOM, PANEL = "Service", "StatusPanel"
LEGACY, SCAN = "#30faf0", "#8ab243"
CAPTION = f"{ROOM} / {PANEL} / {LABEL} [sonst/immer]"


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    raw = append_sequence_step(raw, ROOM, PANEL, "Close", "Raumfarbe setzen",
                               None, None, None, 9, subtitle=LEGACY)
    before = output / "station-existing.studio.json"
    before.write_text(canonical_studio_project(story, raw), encoding="utf-8")
    expected, verb = save_custom_verb(raw, None, LABEL, 10, 192, ord("z"))
    expected = append_sequence_step(expected, ROOM, PANEL, verb, "Raumfarbe setzen",
                                    None, None, None, 9, subtitle=SCAN)
    saved, export = output / "station-custom-verb.studio.json", output / "adventure.zip"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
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
            open_tab("Projektübersicht")
            fill("studio-custom-verb-label", LABEL)
            fill("studio-custom-verb-key", "z")
            expect(field("studio-custom-verb-x")).to_have_value("10")
            expect(field("studio-custom-verb-y")).to_have_value("192")
            expect(page.locator("#studio-custom-verb-preview svg")).to_contain_text(LABEL)
            page.locator("#studio-custom-verb-save").click()
            expect(field("studio-custom-verb-status")).to_have_value("Spielaktion gespeichert: Scannen.",
                                                                    timeout=60000)
            open_tab("Native Interaktionsabläufe")
            choice("native-room", ROOM)
            choice("native-hotspot", PANEL)
            choice("native-action-verb", LABEL)
            choice("native-action-kind", "Raumfarbe setzen")
            fill("native-action-amount", "9")
            fill("native-action-subtitle", SCAN)
            page.locator("#native-action-add").click()
            expect(field("native-action-steps")).to_have_value(f"1. Raumfarbe: Platz 9 → {SCAN}", timeout=60000)
            choice("native-condition-sequence", CAPTION)
            expect(field("native-condition-selection")).to_have_value(f"{ROOM} / {PANEL} / {LABEL}", timeout=60000)
            download("studio-project-save", "studio-project-download", saved)
            actual_story, actual = parse_studio_project(saved.read_text(encoding="utf-8"))
            assert actual_story == story and parse_document(actual) == parse_document(expected)
            load(saved, 430)
            open_tab("Projektübersicht")
            choice("studio-custom-verb-select", LABEL)
            expect(field("studio-custom-verb-label")).to_have_value(LABEL, timeout=60000)
            expect(field("studio-custom-verb-key")).to_have_value("z")
            expect(field("studio-custom-verb-x")).to_have_value("10")
            expect(field("studio-custom-verb-y")).to_have_value("192")
            open_tab("Native Interaktionsabläufe")
            choice("native-room", ROOM)
            choice("native-hotspot", PANEL)
            choice("native-condition-sequence", CAPTION)
            expect(field("native-action-steps")).to_have_value(f"1. Raumfarbe: Platz 9 → {SCAN}", timeout=60000)
            download("native-game-export-button", "native-game-export-file", export)
        except Exception:
            if page is not None:
                page.screenshot(path=str(output / "chrome-at-failure.png"), timeout=10000)
            raise
        finally:
            browser.close()
    with ZipFile(export) as native:
        assert parse_document(native.read("project.json").decode()) == parse_document(compose_story_project(story, expected))
        files = {name: sha256(native.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
    (output / "browser-custom-verb.json").write_text(json.dumps({
        "passed": True, "mobile_fresh_reopen": True, "label": LABEL,
        "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
        "archive_sha256": sha256(export.read_bytes()).hexdigest(), "linked_sha256": files,
    }, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
