"""An existing visible action needs an authored position change during play."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from playwright.sync_api import expect, sync_playwright
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, save_custom_verb
from examples.build_station import EXAMPLE, author_project
from check_v6_expanded_language_catalog_browser import open_project, pick_option

ROOM, PANEL, ACTION = "Service", "StatusPanel", "Scannen"
MOVE, RESTORE = "Spielaktion sichtbar versetzen", "Spielaktion auf Startposition zurücksetzen"


def fixture(folder):
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    raw, verb = save_custom_verb(raw, None, ACTION, 10, 192, ord("z"))
    raw = append_sequence_step(raw, ROOM, PANEL, verb, "Raummeldung anzeigen",
                               None, None, None, None, 120, 54, subtitle="SCAN COMMAND ACTIVE")
    file = folder / "station-before-moving-action.studio.json"
    file.write_text(canonical_studio_project(story, raw), encoding="utf-8")
    return file, verb


def run(folder):
    folder.mkdir(parents=True, exist_ok=True)
    source, _ = fixture(folder)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = open_project(browser, source)
        try:
            for control, label in (("native-room", ROOM), ("native-hotspot", PANEL), ("native-action-verb", "Pull")):
                field = page.locator(f"#{control} input")
                if field.input_value() != label:
                    pick_option(page, control, label)
                expect(field).to_have_value(label, timeout=30000)
            field = page.locator("#native-action-kind input")
            field.click()
            expect(page.locator("#native-action-kind").get_by_role("option", name=MOVE, exact=True)).to_be_visible(timeout=12000)
            expect(page.locator("#native-action-kind").get_by_role("option", name=RESTORE, exact=True)).to_be_visible(timeout=12000)
        except Exception:
            page.screenshot(path=str(folder / "chrome-at-failure.png"), timeout=10000)
            (folder / "controls.txt").write_text(page.locator("#native-action-kind").aria_snapshot())
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    run(Path(sys.argv[1]))
