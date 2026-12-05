"""Reopen the Station 7 timeline and edit the camera and music hold in the Studio."""
import os
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

from playwright.sync_api import expect, sync_playwright

from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import sequence_choices
from examples.build_station import EXAMPLE, author_project
from station_st06_timeline_oracle import compare_projects

IDENTITY = "Airlock|EvacuationPanel|Push|var:AirlockOpened|1|==|and|var:EvacuationReady|==|0"


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    source = output / "station-existing.studio.json"
    with TemporaryDirectory() as work:
        source.write_text(author_project(EXAMPLE.read_text(), Path(work)))
    _, raw = parse_studio_project(source.read_text())
    label = next(name for name, value in sequence_choices(raw) if value == IDENTITY)
    expect.set_options(timeout=120000)
    with sync_playwright() as pw:
        exe = os.environ.get("ADVENTURE_STUDIO_TEST_CHROME")
        browser = pw.chromium.launch(headless=True, args=["--no-sandbox"],
                                     **({"executable_path": exe} if exe else {"channel": "chrome"}))

        def select(page, element, text):
            dropdown = page.locator("#" + element)
            box = dropdown.locator("input").first
            try:
                dropdown.scroll_into_view_if_needed(timeout=15000)
                expect(box).to_be_visible(timeout=20000)
                if box.input_value() != text:
                    box.click(no_wait_after=True)
                    # Use the visible search field to keep a long list from
                    # hiding the chosen row below the browser scroll viewport.
                    box.fill(text)
                    option = dropdown.get_by_role("option", name=text, exact=True)
                    expect(option).to_be_visible(timeout=20000)
                    option.click(timeout=20000, no_wait_after=True)
                expect(box).to_have_value(text)
            except Exception:
                print(element, dropdown.evaluate("el => el.outerHTML") if dropdown.count() else "missing wrapper",
                      flush=True)
                page.screenshot(path=str(output / f"station-{element}-failure.png"))
                raise

        def open_timeline(project, width):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.route("https://fonts.googleapis.com/**", lambda route: route.abort())
            page.route("https://fonts.gstatic.com/**", lambda route: route.abort())
            print(f"Opening Station 7 at {width}px", flush=True)
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(project))
            expect(page.locator("#story-change-report textarea")).to_have_value("Gemeinsames Studio-Projekt geladen")
            page.get_by_role("tab", name="Native Interaktionsabläufe").click()
            select(page, "native-condition-sequence", label)
            print("Station evacuation sequence selected", flush=True)
            return page, page.locator("#native-scene-timeline")

        def edit(page, option, current, desired):
            print(f"Editing {option} to {desired}", flush=True)
            select(page, "native-timeline-cue", option)
            number = page.locator("#native-timeline-number input")
            expect(number).to_have_value(str(current))
            number.fill(str(desired))
            number.press("Tab")
            expect(number).to_have_value(str(desired))
            page.locator("#native-timeline-apply").click()

        page, timeline = open_timeline(source, 1440)
        try:
            expect(timeline.locator("li")).to_have_count(21)
        except AssertionError:
            print("Timeline cards:", timeline.locator("li").all_text_contents(), flush=True)
            print("Selected option:", page.locator("#native-condition-sequence input").first.input_value(), flush=True)
            print("Canonical step list:", page.locator("#native-action-steps textarea").input_value(), flush=True)
            page.screenshot(path=str(output / "station-timeline-selection.png"))
            raise
        expect(timeline.locator('li[value="8"]')).to_contain_text("Kamera zu X=480")
        expect(timeline.locator('li[value="9"]')).to_contain_text("Auf Kamera warten")
        edit(page, "8. Kamera: Kamera zu X=480", 480, 472)
        expect(timeline.locator('li[value="8"]')).to_contain_text("Kamera zu X=472")
        edit(page, "12. Wartepunkte: Warten: 6 s", 6, 9)
        expect(timeline.locator('li[value="12"]')).to_contain_text(re.compile(r"Warten:\s*9\s*s"))
        def download_project(page, path):
            page.locator("#studio-project-save").click()
            link = page.locator("#studio-project-download a[download]").first
            expect(link).to_be_visible(timeout=120000)
            with page.expect_download() as downloaded:
                link.click()
            downloaded.value.save_as(str(path))

        saved = output / "station-timeline.studio.json"
        download_project(page, saved)
        page.close()
        page, timeline = open_timeline(saved, 390)
        expect(timeline.locator("li")).to_have_count(21)
        expect(timeline.locator('li[value="8"]')).to_contain_text("Kamera zu X=472")
        expect(timeline.locator('li[value="12"]')).to_contain_text(re.compile(r"Warten:\s*9\s*s"))
        assert timeline.evaluate("e => e.scrollWidth <= e.clientWidth")
        reopened = output / "station-reopened.studio.json"
        download_project(page, reopened)
        compare_projects(source, saved, reopened)
        browser.close()


if __name__ == "__main__":
    run(Path(sys.argv[1]))
