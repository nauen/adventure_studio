"""Save two holds through the ordinary Lighthouse camera-card controls."""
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
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import author_room_camera_plan, compose_story_project
from examples.build_lighthouse import EXAMPLE, author_project

SHORT, LONG = 120, 660


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    source = output / "lighthouse-base.studio.json"
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    short_cues = f"set:480;hold:{SHORT};set:160;follow_ego"
    raw = author_room_camera_plan(raw, "Harbor", 60, 100, short_cues, True)
    source.write_text(canonical_studio_project(story, raw), encoding="utf-8")
    expected = author_room_camera_plan(raw, "Harbor", 60, 100, short_cues.replace(str(SHORT), str(LONG)), True)
    expect.set_options(timeout=60000)

    with sync_playwright() as playwright:
        exe = os.environ.get("ADVENTURE_STUDIO_TEST_CHROME")
        browser = playwright.chromium.launch(headless=True, args=["--no-sandbox"],
                                            **({"executable_path": exe} if exe else {"channel": "chrome"}))
        page = None

        def field(id):
            return page.locator(f"#{id} input, #{id} textarea").first

        def choose(id, label):
            wrapper = page.locator("#" + id)
            box = wrapper.get_by_role("combobox")
            expect(box).to_be_visible()
            if box.input_value() != label:
                box.click()
                wrapper.get_by_role("option", name=label, exact=True).click()
            expect(box).to_have_value(label)

        def open_project(path, width=1440):
            nonlocal page
            if page is not None:
                page.context.close()
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            expect(field("story-change-report")).to_have_value("Gemeinsames Studio-Projekt geladen")
            title = "Native Interaktionsabläufe"
            tab = page.get_by_role("tab", name=title, exact=True)
            more = page.get_by_role("button", name="More tabs", exact=True)
            expect(tab.or_(more).first).to_be_visible()
            if not tab.is_visible():
                more.click()
                page.get_by_role("button", name=title, exact=True).click()
            else:
                tab.click()
            expect(tab).to_have_attribute("aria-selected", "true")
            expect(field("native-project-report")).to_have_value(re.compile("Interaktionen gemeinsam geladen"))
            workspace = page.locator("#native-room-workspace button.label-wrap.open")
            if workspace.count():
                workspace.click()
            choose("native-room", "Harbor")

        def download(button, wrapper, file):
            page.locator("#" + button).click()
            link = page.locator(f"#{wrapper} a[download]").first
            expect(link).to_be_visible(timeout=240000)
            with page.expect_download() as downloaded:
                link.click()
            downloaded.value.save_as(str(file))

        def export(name, saved, wanted):
            result = output / (name + ".zip")
            download("native-game-export-button", "native-game-export-file", result)
            with ZipFile(result) as content:
                assert parse_document(content.read("project.json").decode()) == parse_document(compose_story_project(story, wanted))
                linked = {file: sha256(content.read(file)).hexdigest() for file in ("tentacle.000", "tentacle.001")}
            return {"archive_sha256": sha256(result.read_bytes()).hexdigest(),
                    "saved_sha256": sha256(saved.read_bytes()).hexdigest(), "linked_sha256": linked}

        try:
            open_project(source)
            expect(field("native-camera-cues")).to_have_value(short_cues)
            baseline = export("short", source, raw)
            choose("native-camera-cue-index", f"2. hold:{SHORT}")
            expect(field("native-camera-cue-value")).to_have_value(str(SHORT))
            field("native-camera-cue-value").fill(str(LONG))
            field("native-camera-cue-value").press("Tab")
            page.locator("#native-camera-cue-replace").click()
            expect(field("native-camera-cues")).to_have_value(short_cues.replace(str(SHORT), str(LONG)))
            page.get_by_role("button", name="Native Kamerafolge übernehmen", exact=True).click()
            saved = output / "lighthouse-long.studio.json"
            download("studio-project-save", "studio-project-download", saved)
            new_story, new_native = parse_studio_project(saved.read_text())
            assert new_story == story and parse_document(new_native) == parse_document(expected)
            open_project(saved, 390)
            expect(field("native-camera-cues")).to_have_value(short_cues.replace(str(SHORT), str(LONG)))
            choose("native-camera-cue-index", f"2. hold:{LONG}")
            expect(field("native-camera-cue-value")).to_have_value(str(LONG))
            long = export("long", saved, new_native)
            (output / "browser-room-camera-hold.json").write_text(json.dumps({
                "passed": True, "short": baseline, "long": long,
            }, indent=2) + "\n")
        except Exception:
            if page:
                page.screenshot(path=str(output / "chrome-at-failure.png"), timeout=10000)
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    run(Path(sys.argv[1]))
