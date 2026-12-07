"""Author and reopen a native partial list shuffle in the normal Professor UI."""
from dataclasses import replace
from hashlib import sha256
from itertools import permutations
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    append_sequence_step, compose_story_project, save_state_list, set_sequence_condition,
)
from examples.build_professor import EXAMPLE, author_project

LABEL = "Archivcodes"
KIND = "Werteliste mischen"
VALUES = (101, 2, 7, 9, -103)


def source_project():
    # The six disjoint readouts are test witnesses for the range and multiset;
    # all use the same ordinary authoring service as the existing editor.
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    raw, identifier = save_state_list(raw, None, LABEL, VALUES)
    field = lambda slot: f"var:cell:{identifier}:{slot}"
    for label, order in zip("ABCDEF", permutations(VALUES[1:4])):
        raw = append_sequence_step(raw, "Office", "Photo", "LookAt", "Raummeldung anzeigen",
                                   None, None, None, None, 120, 54, subtitle="ARCHIVCODE " + label * 8)
        raw = set_sequence_condition(raw, "Office|Photo|LookAt", field(1), VALUES[0],
                                     second_target=field(5), second_value=VALUES[4],
                                     additional_conditions=tuple(
                                         ("and", field(slot), "==", value)
                                         for slot, value in enumerate(order, start=2)))
    return canonical_studio_project(story, raw)


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    source = output / "professor-original.studio.json"
    source.write_text(source_project(), encoding="utf-8")
    initial_story, initial_native = parse_studio_project(source.read_text())
    saved = output / "professor-shuffle.studio.json"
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

        try:
            load(source)
            choose("native-action-verb", "Pull")
            choose("native-action-kind", KIND)
            choose("native-action-target", LABEL)
            expect(control("native-action-amount")).to_have_value("1")
            expect(control("native-action-x")).to_have_value("5")
            field("native-action-amount", "2")
            field("native-action-x", "4")
            button("native-action-add")
            expect(control("native-action-steps")).to_have_value(re.compile("Archivcodes: Plätze 2 bis 4 mischen"))
            download("studio-project-save", "studio-project-download", saved)
            story, stored = parse_studio_project(saved.read_text())
            baseline, edited = map(parse_document, (initial_native, stored))
            assert story == initial_story
            definition, = edited.state_lists
            assert definition.values == VALUES
            assert all(item in edited.interaction_sequences for item in baseline.interaction_sequences)
            authored, = [item for item in edited.interaction_sequences if item not in baseline.interaction_sequences]
            assert edited == replace(baseline, interaction_sequences=edited.interaction_sequences)
            assert (authored.room, authored.hotspot_id, authored.verb) == ("Office", "Photo", "Pull")
            step, = authored.steps
            assert (step.list_id, step.first, step.last) == (definition.id, 2, 4)
            load(saved, 390)
            choose("native-condition-sequence", "Office / Photo / Pull [sonst/immer]")
            expect(control("native-action-steps")).to_have_value(re.compile("Archivcodes: Plätze 2 bis 4 mischen"))
            expect(control("native-action-kind")).to_have_value(KIND)
            expect(control("native-action-target")).to_have_value(LABEL)
            expect(control("native-action-amount")).to_have_value("2")
            expect(control("native-action-x")).to_have_value("4")
            download("native-game-export-button", "native-game-export-file", archive)
            with ZipFile(archive) as linked:
                assert parse_document(linked.read("project.json").decode()) == parse_document(compose_story_project(story, stored))
                hashes = {name: sha256(linked.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
            (output / "browser-shuffle.json").write_text(json.dumps({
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
