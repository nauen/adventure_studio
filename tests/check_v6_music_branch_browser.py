"""Reach the normal Station 7 interaction editor with a real hooked score."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from playwright.sync_api import expect, sync_playwright

from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import import_room_music
from examples.build_station import EXAMPLE, author_project
from check_v6_expanded_language_catalog_browser import open_project, pick_option
from test_v6_music_branch_contract import KIND, MUSIC, ROUTE, puzzle_midi


def run(output):
    with TemporaryDirectory() as work:
        folder = Path(work)
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), folder))
        midi = output / "puzzle-music.mid"
        midi.write_bytes(puzzle_midi())
        raw = import_room_music(raw, ROUTE[0], MUSIC, str(midi), assign=False)
        fixture = output / "station-music-hook.studio.json"
        fixture.write_text(canonical_studio_project(story, raw), encoding="utf-8")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = open_project(browser, fixture)
        try:
            for control, label in zip(("native-room", "native-hotspot", "native-action-verb"), ROUTE):
                field = page.locator(f"#{control} input")
                if field.input_value() != label:
                    pick_option(page, control, label)
                expect(field).to_have_value(label, timeout=30000)
            menu = page.locator("#native-action-kind")
            menu.get_by_role("combobox").click()
            (output / "action-menu.txt").write_text(menu.aria_snapshot(), encoding="utf-8")
            expect(menu.get_by_role("option", name=KIND, exact=True)).to_be_visible(timeout=5000)
        except Exception:
            page.screenshot(path=str(output / "chrome-at-failure.png"), timeout=10000)
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    run(Path(sys.argv[1]))
