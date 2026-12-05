"""Reopen the Station 7 timeline and edit the camera and music hold in the Studio."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import compose_story_project, sequence_choices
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
                expect(box).to_be_visible(timeout=60000)
                if box.input_value() != text:
                    box.click(no_wait_after=True)
                    # Use the visible search field to keep a long list from
                    # hiding the chosen row below the browser scroll viewport.
                    box.fill(text)
                    option = dropdown.get_by_role("option", name=text, exact=True)
                    expect(option).to_be_visible(timeout=60000)
                    option.click(timeout=60000, no_wait_after=True)
                expect(box).to_have_value(text)
            except Exception:
                print(element, dropdown.evaluate("el => el.outerHTML") if dropdown.count() else "missing wrapper",
                      flush=True)
                page.screenshot(path=str(output / f"station-{element}-failure.png"))
                raise

        def open_timeline(project, width, select_scene=True):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(120000)
            page.route("https://fonts.googleapis.com/**", lambda route: route.abort())
            page.route("https://fonts.gstatic.com/**", lambda route: route.abort())
            print(f"Opening Station 7 at {width}px", flush=True)
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(project))
            expect(page.locator("#story-change-report textarea")).to_have_value("Gemeinsames Studio-Projekt geladen")
            name = "Native Interaktionsabläufe"
            tab = page.get_by_role("tab", name=name, exact=True)
            more = page.get_by_role("button", name="More tabs", exact=True)
            try:
                # The stock Gradio nav collapses later tabs on narrow screens.
                expect(tab.or_(more).first).to_be_visible(timeout=60000)
                if tab.is_visible():
                    tab.click(timeout=60000, no_wait_after=True)
                else:
                    more.click(timeout=60000, no_wait_after=True)
                    page.get_by_role("button", name=name, exact=True).click(timeout=60000, no_wait_after=True)
                expect(tab).to_have_attribute("aria-selected", "true", timeout=60000)
            except Exception:
                print(page.get_by_role("tablist").all_text_contents(), flush=True)
                page.screenshot(path=str(output / f"station-navigation-{width}-failure.png"),
                                timeout=20000, animations="disabled")
                raise
            if select_scene:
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

        def download(page, button, wrapper, path):
            page.locator("#" + button).click(timeout=90000, no_wait_after=True)
            link = page.locator(f"#{wrapper} a[download]").first
            expect(link).to_be_visible(timeout=240000)
            with page.expect_download(timeout=60000) as downloaded:
                link.click(timeout=90000, no_wait_after=True)
            downloaded.value.save_as(str(path))

        def download_project(page, path):
            download(page, "studio-project-save", "studio-project-download", path)


        def export(page, project, name):
            page.get_by_text("Spielbares SCUMM-ZIP erzeugen (experimentell)", exact=True).click(no_wait_after=True)
            page.locator("#studio-scummc-path textarea, #studio-scummc-path input").fill(compiler)
            linked = output / name
            download(page, "native-game-export-button", "native-game-export-file", linked)
            story, raw = parse_studio_project(project.read_text())
            with ZipFile(linked) as bundle:
                assert bundle.read("story.json").decode() == story
                assert parse_document(bundle.read("project.json").decode()) == parse_document(compose_story_project(story, raw))
                return {name: sha256(bundle.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}

        compiler = os.environ.get("ADVENTURE_STUDIO_SCUMMC")
        saved = output / "station-timeline.studio.json"
        resume = os.environ.get("ADVENTURE_STUDIO_TIMELINE_RESUME")
        if resume:
            # The prior real Chrome run finished desktop authoring; only its
            # mobile navigation failed. Reuse those immutable studio bytes on
            # the same production tree without waiving reopen or export.
            previous = Path(resume)
            source_hash = "ec2a4fc58c0f6060767ab9d50bbe36940818000611a1db201fcbb8baf85b999c"
            saved_hash = "31a81b86a3787def9f1522e3ba356f14a54650252efdaee0e21db56f23540412"
            artifact_source = (previous / source.name).read_bytes()
            data = (previous / saved.name).read_bytes()
            assert sha256(artifact_source).hexdigest() == sha256(source.read_bytes()).hexdigest() == source_hash
            assert sha256(data).hexdigest() == saved_hash
            saved.write_bytes(data)
            compare_projects(source, saved, saved)
        else:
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
        if compiler:
            hashes = export(page, reopened, "adventure.zip")
            page.close()
            page, _ = open_timeline(source, 1440, select_scene=False)
            control_hashes = export(page, source, "control.zip")
            assert hashes != control_hashes, "The edited camera and hold compiled to the unchanged game"
            (output / "browser-station-timeline.json").write_text(json.dumps({
                "passed": True, "reopened_sha256": sha256(reopened.read_bytes()).hexdigest(),
                "linked_sha256": hashes, "control_sha256": control_hashes,
            }, indent=2) + "\n")
        browser.close()


if __name__ == "__main__":
    run(Path(sys.argv[1]))
