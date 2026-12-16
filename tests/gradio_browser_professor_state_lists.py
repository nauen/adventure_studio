"""Author a list-backed optional Professor hint, then reopen and export it."""
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import compose_story_project
from examples.build_professor import EXAMPLE, author_project

LABEL = "Archivcodes"
HINT = "ARCHIVCODE ZWEI"
CHOICE = "Werteliste: Archivcodes · Platz "


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    source = output / "professor-original.studio.json"
    with TemporaryDirectory() as work:
        source.write_text(author_project(EXAMPLE.read_text(), Path(work)), encoding="utf-8")
    initial_story, initial_native = parse_studio_project(source.read_text())
    saved = output / "professor-list.studio.json"
    archive = output / "adventure.zip"

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = None

        def control(id):
            return page.locator(f"#{id} input, #{id} textarea").first

        def choose(id, label):
            dom = page.locator(f"#{id}")
            box = dom.get_by_role("combobox")
            expect(box).to_be_visible(timeout=60000)
            if box.input_value() != label:
                box.click(no_wait_after=True)
                option = dom.get_by_role("option", name=label, exact=True)
                expect(option).to_be_visible(timeout=30000)
                option.click(no_wait_after=True)
            expect(box).to_have_value(label, timeout=30000)

        def field(id, value):
            box = control(id)
            expect(box).to_be_visible(timeout=30000)
            box.fill(value)
            box.press("Tab")
            expect(box).to_have_value(value)

        def load(path, width=1440):
            nonlocal page
            if page is not None:
                page.context.close()
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(30000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            expect(control("story-change-report")).to_have_value("Gemeinsames Studio-Projekt geladen", timeout=60000)
            caption = "Native Interaktionsabläufe"
            tab = page.get_by_role("tab", name=caption, exact=True)
            more = page.get_by_role("button", name="More tabs", exact=True)
            expect(tab.or_(more).first).to_be_visible(timeout=60000)
            if tab.is_visible():
                tab.click(no_wait_after=True)
            else:
                more.click(no_wait_after=True)
                page.get_by_role("button", name=caption, exact=True).click(no_wait_after=True)
            expect(tab).to_have_attribute("aria-selected", "true")
            expect(control("native-project-report")).to_have_value(
                re.compile("Story, Actors, Costumes und Interaktionen gemeinsam geladen"))
            workspace = "#native-room-workspace"
            if page.locator(f"{workspace} button.label-wrap.open").count():
                page.locator(f"{workspace} button.label-wrap.open").click()
            choose("native-room", "Office")
            choose("native-hotspot", "Photo")

        def button(id):
            page.locator(f"#{id}").click(no_wait_after=True)

        def download(button_id, box, path):
            button(button_id)
            link = page.locator(f"#{box} a[download]").first
            expect(link).to_be_visible(timeout=240000)
            with page.expect_download() as downloaded:
                link.click(no_wait_after=True)
            downloaded.value.save_as(str(path))

        def rows(n):
            # Gradio's tbody is a hidden single sizing row, not the visible grid.
            grid = page.locator("#state-list-values")
            for index in range(n):
                expect(grid.get_by_test_id(f"cell-{index}-0")).to_be_visible(timeout=30000)
            expect(grid.get_by_test_id(f"cell-{n}-0")).not_to_be_visible()

        try:
            load(source)
            field("state-list-name", LABEL)
            rows(1)
            for size in (2, 3):
                button("state-list-add")
                rows(size)
            button("state-list-save")
            expect(control("state-list-report")).to_have_value("Werteliste gespeichert.")
            expect(control("state-list-select")).to_have_value(LABEL)
            choose("native-action-verb", "Pull")
            choose("native-action-kind", "Spielvariable setzen")
            choose("native-action-target", CHOICE + "2")
            field("native-action-amount", "7")
            button("native-action-add")
            expect(control("native-action-steps")).to_have_value(re.compile("Archivcodes · Platz 2 = 7"))
            choose("native-action-verb", "LookAt")
            choose("native-action-kind", "Raummeldung anzeigen")
            field("native-notice-text", HINT)
            field("native-notice-x", "120")
            field("native-notice-y", "54")
            button("native-action-add")
            expect(control("native-action-steps")).to_have_value(re.compile(HINT))
            expect(control("native-condition-selection")).to_have_value("Office / Photo / LookAt")
            choose("native-condition-object", CHOICE + "2")
            field("native-condition-state", "7")
            choose("native-second-target", CHOICE + "1")
            field("native-second-value", "0")
            choose("native-condition-row-target", CHOICE + "3")
            field("native-condition-row-value", "0")
            button("native-condition-row-apply")
            expect(control("native-condition-row")).to_have_value("3. UND " + CHOICE + "3 == 0")
            button("native-condition-save")
            expect(control("native-condition-sequence")).to_have_value(re.compile("Archivcodes · Platz 3 == 0"))
            download("studio-project-save", "studio-project-download", saved)
            story, stored = parse_studio_project(saved.read_text())
            baseline, edited = map(parse_document, (initial_native, stored))
            assert story == initial_story
            definition, = edited.state_lists
            assert definition.label == LABEL and definition.values == (0, 0, 0)
            assert all(item in edited.interaction_sequences for item in baseline.interaction_sequences)
            assert edited == replace(baseline, interaction_sequences=edited.interaction_sequences,
                                     state_lists=(definition,))
            authored = [item for item in edited.interaction_sequences if item not in baseline.interaction_sequences]
            write, read = authored
            ref = f"cell:{definition.id}:"
            assert (write.room, write.hotspot_id, write.verb) == ("Office", "Photo", "Pull")
            assert (write.steps[0].name, write.steps[0].value) == (ref + "2", 7)
            assert (read.room, read.hotspot_id, read.verb) == ("Office", "Photo", "LookAt")
            assert (read.condition_variable, read.condition_state) == (ref + "2", 7)
            assert read.condition_tail == (("and", "var:" + ref + "1", "==", 0), ("and", "var:" + ref + "3", "==", 0))
            assert read.steps[0].text == HINT
            load(saved, 390)
            choose("state-list-select", LABEL)
            rows(3)
            choose("native-condition-sequence",
                   "Office / Photo / LookAt [wenn (Archivcodes · Platz 2 == 7 UND Archivcodes · Platz 1 == 0) UND Archivcodes · Platz 3 == 0]")
            expect(control("native-condition-object")).to_have_value(CHOICE + "2")
            expect(control("native-condition-state")).to_have_value("7")
            expect(control("native-second-target")).to_have_value(CHOICE + "1")
            choose("native-condition-row", "3. UND " + CHOICE + "3 == 0")
            expect(control("native-condition-row-target")).to_have_value(CHOICE + "3")
            download("native-game-export-button", "native-game-export-file", archive)
            with ZipFile(archive) as linked:
                assert parse_document(linked.read("project.json").decode()) == parse_document(compose_story_project(story, stored))
                hashes = {name: sha256(linked.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
            (output / "browser-state-lists.json").write_text(json.dumps({
                "passed": True, "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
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
