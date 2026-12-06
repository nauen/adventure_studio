"""Use the normal Studio to author a new variable beyond the previous quota."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import game_variable_names, parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, compose_story_project, set_sequence_condition
from examples.build_station import EXAMPLE, author_project

from test_scumm_global_capacity import ROOM, PANEL, VAR, seed_128_variables

KIND = "Spielvariable setzen"
WINDOW = "Airlock / WindowPanel / Push"
WINDOW_ID = "Airlock|WindowPanel|Push|var:AirlockOpened|0"
WINDOW_BASE = WINDOW + " [wenn Variable AirlockOpened == 0]"
WINDOW_GUARD = WINDOW_BASE + f" AND var:{VAR} == 9"


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    source = output / "station-existing.studio.json"
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    source.write_text(canonical_studio_project(story, seed_128_variables(raw)), encoding="utf-8")
    initial_story, initial_native = parse_studio_project(source.read_text())
    saved = output / "station-global-capacity.studio.json"
    archive = output / "adventure.zip"

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = None

        def control(id):
            return page.locator(f"#{id} input, #{id} textarea").first

        def choose(id, label):
            dom = page.locator(f"#{id}")
            selection = dom.get_by_role("combobox")
            if selection.input_value() != label:
                selection.click()
                dom.get_by_role("option", name=label, exact=True).click()
            expect(selection).to_have_value(label, timeout=30000)

        def field(id, value):
            box = control(id)
            expect(box).to_be_visible(timeout=30000)
            box.fill(value)
            box.press("Tab")
            expect(box).to_have_value(value)

        def load(path):
            nonlocal page
            if page is not None:
                page.context.close()
            page = browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
            page.set_default_timeout(30000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            expect(control("story-change-report")).to_have_value("Gemeinsames Studio-Projekt geladen", timeout=60000)
            tab = page.get_by_role("tab", name="Native Interaktionsabläufe")
            tab.click()
            expect(tab).to_have_attribute("aria-selected", "true")
            expect(control("native-project-report")).to_have_value(
                re.compile("Story, Actors, Costumes und Interaktionen gemeinsam geladen"))
            workspace = "#native-room-workspace"
            if page.locator(f"{workspace} button.label-wrap.open").count():
                page.locator(f"{workspace} button.label-wrap.open").click()
            expect(page.locator(f"{workspace} [data-testid='accordion-content']").first).to_be_hidden()
            choose("native-room", ROOM)
            choose("native-hotspot", PANEL)

        def download(button, box, path):
            page.locator(f"#{button}").click()
            link = page.locator(f"#{box} a[download]").first
            expect(link).to_be_visible(timeout=240000)
            with page.expect_download() as downloaded:
                link.click()
            downloaded.value.save_as(str(path))

        try:
            load(source)
            choose("native-action-verb", "Open")
            choose("native-action-kind", KIND)
            target = page.locator("#native-action-target").get_by_role("combobox")
            target.fill(f"var:{VAR}")
            target.press("Enter")
            expect(target).to_have_value(f"var:{VAR}")
            field("native-action-amount", "9")
            page.locator("#native-action-add").click()
            expect(control("native-action-steps")).to_have_value(re.compile(f"Spielvariable {VAR} = 9"))
            choose("native-condition-sequence", WINDOW_BASE)
            expect(control("native-condition-selection")).to_have_value(WINDOW)
            # Search the long variable list; its off-screen entries are virtualized.
            second = page.locator("#native-second-target").get_by_role("combobox")
            second.click()
            second.press_sequentially(VAR)
            page.locator("#native-second-target").get_by_role(
                "option", name=f"Variable: {VAR}", exact=True).click()
            expect(second).to_have_value(f"Variable: {VAR}")
            field("native-second-value", "9")
            page.locator("#native-condition-save").click()
            expect(control("native-condition-sequence")).to_have_value(WINDOW_GUARD)
            expected = append_sequence_step(initial_native, ROOM, PANEL, "Open", KIND,
                                            None, None, f"var:{VAR}", 9)
            expected = set_sequence_condition(expected, WINDOW_ID, "var:AirlockOpened", 0,
                                              "==", f"var:{VAR}", 9)
            download("studio-project-save", "studio-project-download", saved)
            story, stored = parse_studio_project(saved.read_text())
            assert story == initial_story and parse_document(stored) == parse_document(expected)
            assert len(game_variable_names(parse_document(stored))) == 129
            load(saved)
            choose("native-condition-sequence", WINDOW_GUARD)
            expect(control("native-second-target")).to_have_value(f"Variable: {VAR}")
            expect(control("native-second-value")).to_have_value("9")
            download("native-game-export-button", "native-game-export-file", archive)
            with ZipFile(archive) as linked:
                assert parse_document(linked.read("project.json").decode()) == parse_document(
                    compose_story_project(story, expected))
                hashes = {name: sha256(linked.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
            (output / "browser-global-capacity.json").write_text(json.dumps({
                "passed": True, "author_variables": 129, "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
                "archive_sha256": sha256(archive.read_bytes()).hexdigest(), "linked_sha256": hashes,
            }, indent=2) + "\n")
        except Exception:
            if page is not None:
                page.screenshot(path=str(output / "chrome-at-failure.png"), timeout=10000)
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    run(Path(sys.argv[1]))
