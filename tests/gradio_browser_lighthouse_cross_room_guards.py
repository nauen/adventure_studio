"""Small real-Chrome proof for the selectors used inside the Lighthouse replay."""
from pathlib import Path
import os
from tempfile import TemporaryDirectory

from playwright.sync_api import expect, sync_playwright

from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import set_sequence_condition
from examples.build_lighthouse import EXAMPLE, author_project
from gradio_browser_lighthouse import select_lighthouse_guard

CHANGES = (
    (("LanternRoom", "LightSwitch", "Push", "Workshop::DoorLocalRestorePower"),
     2, 1, "Workshop: DoorLocalRestorePower"),
    (("Harbor", "HarborMaster", "TalkTo", "LanternRoom::LampCover"),
     0, 1, "LanternRoom: LampCover"),
)


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    original = output / "lighthouse-original.studio.json"
    with TemporaryDirectory() as work:
        original.write_text(author_project(EXAMPLE.read_text(), Path(work)), encoding="utf-8")
    initial_story, initial_native = parse_studio_project(original.read_text())
    expected = initial_native
    for guard, before, after, _ in CHANGES:
        expected = set_sequence_condition(expected, "|".join((*guard, str(before))), guard[-1], after)

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
        page.set_default_timeout(90000)
        report = page.locator("#native-project-report textarea, #native-project-report input")

        def load(path):
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            expect(page.locator("#story-change-report textarea")).to_have_value(
                "Gemeinsames Studio-Projekt geladen", timeout=60000)
            tab = page.get_by_role("tab", name="Native Interaktionsabläufe", exact=True)
            tab.click(no_wait_after=True)
            expect(tab).to_have_attribute("aria-selected", "true", timeout=30000)
            expect(report).to_have_value("Story, Actors, Costumes und Interaktionen gemeinsam geladen",
                                         timeout=60000)
            # Match the full LH06 rehearsal's Story sync and preceding Workshop selection.
            page.locator("#native-sync").click(no_wait_after=True)
            from re import compile
            expect(report).to_have_value(compile("Story-Räume übernommen"), timeout=60000)

        def workshop_context():
            room = page.locator("#native-room input")
            room.click(no_wait_after=True)
            page.get_by_role("option", name="Workshop", exact=True).click(no_wait_after=True)
            expect(room).to_have_value("Workshop", timeout=30000)
            hotspot = page.locator("#native-hotspot input")
            hotspot.click(no_wait_after=True)
            page.get_by_role("option", name="DoorLocalRestorePower", exact=True).click(no_wait_after=True)
            expect(hotspot).to_have_value("DoorLocalRestorePower", timeout=30000)

        try:
            load(original)
            workshop_context()
            for guard, before, after, label in CHANGES:
                select_lighthouse_guard(page, guard, before, label)
                value = page.locator("#native-condition-state input")
                value.fill(str(after))
                value.press("Tab")
                expect(value).to_have_value(str(after))
                page.locator("#native-condition-save").click(no_wait_after=True)
                expect(report).to_have_value("Interaktionsablauf geändert und validiert", timeout=30000)
                select_lighthouse_guard(page, guard, after, label)
            page.locator("#studio-project-save").click(no_wait_after=True)
            link = page.locator("#studio-project-download a[download]").first
            expect(link).to_be_visible(timeout=60000)
            with page.expect_download() as downloaded:
                link.click(no_wait_after=True)
            saved = output / "lighthouse-guards-edited.studio.json"
            downloaded.value.save_as(str(saved))
            actual_story, actual_native = parse_studio_project(saved.read_text())
            assert actual_story == initial_story and actual_native == expected
            load(saved)
            for guard, _, after, label in reversed(CHANGES):
                select_lighthouse_guard(page, guard, after, label)
            page.screenshot(path=str(output / "guards-reopened.png"), timeout=20000)
        except Exception:
            page.screenshot(path=str(output / "guard-failure.png"), timeout=20000)
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    run(Path(os.environ["ADVENTURE_STUDIO_LIGHTHOUSE_EVIDENCE"]))
