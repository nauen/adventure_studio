"""Author a dynamic list slot through normal action and condition forms."""
from dataclasses import replace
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
from adventure_studio.studio_sequences import (
    append_sequence_step, compose_story_project, save_state_list, set_sequence_condition,
)
from examples.build_professor import EXAMPLE, author_project

LABEL = "Archivfächer"
CHOICE = "Werteliste: Archivfächer · Platz aus Archivfach"
HINT = "FACH GEPRUEFT"
WITNESS = "RANDWERTE STIMMEN"
COPY_VALUE = os.environ.get("ADVENTURE_STUDIO_COPY_GAME_VALUE") == "1"
COMPARE_VALUE = os.environ.get("ADVENTURE_STUDIO_COMPARE_GAME_VALUES") == "1"
VALUES = (101, 11, 7, 23, -103) if COPY_VALUE or COMPARE_VALUE else (101, 0, 7, 0, -103)
REMEMBERED = "Variable: Gemerkt"
ENTRY = "Variable: Eingabe"
MATCH, MISMATCH = "CODE STIMMT", "CODE STIMMT NICHT"


def source_project():
    # Normal author service builds the three selectable controls and one
    # independent witness for both changed slots plus untouched neighbours.
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    raw, key = save_state_list(raw, None, LABEL, VALUES)
    for verb, value in (("Push", 2), ("Open", 4), ("Close", 0)):
        raw = append_sequence_step(raw, "Office", "Photo", verb, "Spielvariable setzen",
                                   None, None, "var:Archivfach", value)
    if COMPARE_VALUE:
        for verb, value in (("Push", 11), ("Pull", 23)):
            raw = append_sequence_step(raw, "Office", "Photo", verb, "Spielvariable setzen",
                                       None, None, "var:Eingabe", value)
        return canonical_studio_project(story, raw)
    raw = append_sequence_step(raw, "Office", "Notebook", "LookAt", "Raummeldung anzeigen",
                               None, None, None, None, 120, 81, subtitle=WITNESS)
    if COPY_VALUE:
        raw = set_sequence_condition(raw, "Office|Notebook|LookAt", "var:Gemerkt", 23)
        raw = append_sequence_step(raw, "Office", "Photo", "LookAt", "Raummeldung anzeigen",
                                   None, None, None, None, 120, 54, subtitle=HINT)
        raw = set_sequence_condition(raw, "Office|Photo|LookAt", "var:Gemerkt", 11)
        return canonical_studio_project(story, raw)
    ref = lambda slot: f"var:cell:{key}:{slot}"
    raw = set_sequence_condition(raw, "Office|Notebook|LookAt", ref(2), 11,
                                 second_target=ref(4), second_value=11,
                                 additional_conditions=tuple(
                                     ("and", ref(slot), "==", VALUES[slot - 1]) for slot in (1, 3, 5)))
    return canonical_studio_project(story, raw)


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    source = output / "professor-original.studio.json"
    source.write_text(source_project(), encoding="utf-8")
    initial_story, initial_native = parse_studio_project(source.read_text())
    saved = output / "professor-dynamic.studio.json"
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
            choose("native-action-verb", "LookAt" if COMPARE_VALUE else "Pull")
            if COMPARE_VALUE:
                choose("native-action-kind", "Raummeldung anzeigen")
                field("native-notice-text", MATCH)
                field("native-notice-x", "120")
                field("native-notice-y", "54")
                button("native-action-add")
                expect(control("native-action-steps")).to_have_value(re.compile(MATCH), timeout=30000)
                choose("native-condition-object", ENTRY)
                choose("native-condition-rhs", CHOICE)
                expect(control("native-condition-state")).not_to_be_visible()
                button("native-condition-save")
                expect(control("native-condition-sequence")).to_have_value(
                    re.compile(r"Eingabe == Archivfächer · Platz aus Archivfach"), timeout=30000)
                choose("native-condition-operator", "!=")
                button("native-variant-add")
                expect(control("native-condition-sequence")).to_have_value(
                    re.compile(r"Eingabe != Archivfächer · Platz aus Archivfach"), timeout=30000)
                expect(control("native-action-step-selection")).to_have_value("Office / Photo / LookAt / Schritt 1", timeout=30000)
                field("native-notice-text", MISMATCH)
                field("native-notice-y", "81")
                button("native-action-replace")
                expect(control("native-action-steps")).to_have_value(re.compile(MISMATCH), timeout=30000)
            elif COPY_VALUE:
                choose("native-action-kind", "Wert übernehmen")
                expect(control("native-action-actor")).to_have_accessible_name("Wert übernehmen aus")
                choose("native-action-actor", CHOICE)
                choose("native-action-target", REMEMBERED)
                button("native-action-add")
                expect(control("native-action-steps")).to_have_value(re.compile("Wert aus Archivfächer · Platz aus Archivfach übernehmen"))
            else:
                choose("native-action-kind", "Spielvariable setzen")
                choose("native-action-target", CHOICE)
                field("native-action-amount", "11")
                button("native-action-add")
                expect(control("native-action-steps")).to_have_value(re.compile("Archivfächer · Platz aus Archivfach = 11"))
                choose("native-action-verb", "LookAt")
                choose("native-action-kind", "Raummeldung anzeigen")
                field("native-notice-text", HINT)
                field("native-notice-x", "120")
                field("native-notice-y", "54")
                button("native-action-add")
                expect(control("native-action-steps")).to_have_value(re.compile(HINT))
                choose("native-condition-object", CHOICE)
                choose("native-condition-operator", "!=")
                field("native-condition-state", "0")
                button("native-condition-save")
                expect(control("native-condition-sequence")).to_have_value(re.compile("Platz aus Archivfach != 0"))
            download("studio-project-save", "studio-project-download", saved)
            story, stored = parse_studio_project(saved.read_text())
            baseline, edited = map(parse_document, (initial_native, stored))
            assert story == initial_story
            definition, = edited.state_lists
            assert definition.values == VALUES
            assert all(item in edited.interaction_sequences for item in baseline.interaction_sequences)
            authored = [item for item in edited.interaction_sequences if item not in baseline.interaction_sequences]
            assert edited == replace(baseline, interaction_sequences=edited.interaction_sequences)
            key = f"cellvar:{definition.id}:Archivfach"
            if COMPARE_VALUE:
                assert len(authored) == 2
                assert all((item.room, item.hotspot_id, item.verb) == ("Office", "Photo", "LookAt")
                           and item.condition_variable == "Eingabe" and item.condition_state == "var:" + key
                           for item in authored)
                assert {item.condition_operator: (item.steps[0].text, item.steps[0].y) for item in authored} == {
                    "==": (MATCH, 54), "!=": (MISMATCH, 81)}
            else:
                write = authored[0]
                assert (write.room, write.hotspot_id, write.verb) == ("Office", "Photo", "Pull")
            if COPY_VALUE:
                assert len(authored) == 1
                assert (write.steps[0].name, write.steps[0].value) == ("Gemerkt", key)
            elif not COMPARE_VALUE:
                _, read = authored
                assert (write.steps[0].name, write.steps[0].value) == (key, 11)
                assert (read.room, read.hotspot_id, read.verb) == ("Office", "Photo", "LookAt")
                assert (read.condition_variable, read.condition_operator, read.condition_state) == (key, "!=", 0)
            load(saved, 390)
            if COPY_VALUE:
                # Open a different ordinary step first. This distinguishes
                # a real dropdown selection from a preselected option.
                choose("native-condition-sequence", "Office / Photo / Push [sonst/immer]")
                expect(control("native-action-steps")).to_have_value("1. Spielvariable Archivfach = 2", timeout=30000)
                expect(control("native-action-kind")).to_have_value("Spielvariable setzen")
            if COMPARE_VALUE:
                for op, text in (("==", MATCH), ("!=", MISMATCH)):
                    choose("native-condition-sequence", f"Office / Photo / LookAt [wenn Variable Eingabe {op} Archivfächer · Platz aus Archivfach]")
                    expect(control("native-action-steps")).to_have_value(re.compile(rf"{text}$"), timeout=30000)
                    expect(control("native-condition-object")).to_have_value(ENTRY)
                    expect(control("native-condition-rhs")).to_have_value(CHOICE)
                    expect(control("native-condition-operator")).to_have_value(op)
                    expect(control("native-condition-state")).not_to_be_visible()
            else:
                choose("native-condition-sequence", "Office / Photo / Pull [sonst/immer]")
            if COPY_VALUE:
                expect(control("native-action-steps")).to_have_value(
                    "1. Spielvariable Gemerkt: Wert aus Archivfächer · Platz aus Archivfach übernehmen", timeout=30000)
                expect(control("native-action-kind")).to_have_value("Wert übernehmen")
                expect(control("native-action-actor")).to_have_accessible_name("Wert übernehmen aus")
                expect(control("native-action-actor")).to_have_value(CHOICE)
                expect(control("native-action-target")).to_have_value(REMEMBERED)
                expect(control("native-action-amount")).not_to_be_visible()
            elif not COMPARE_VALUE:
                expect(control("native-action-target")).to_have_value(CHOICE)
                expect(control("native-action-amount")).to_have_value("11")
                choose("native-condition-sequence",
                       "Office / Photo / LookAt [wenn Archivfächer · Platz aus Archivfach != 0]")
                expect(control("native-condition-object")).to_have_value(CHOICE)
                expect(control("native-condition-operator")).to_have_value("!=")
            download("native-game-export-button", "native-game-export-file", archive)
            with ZipFile(archive) as linked:
                assert parse_document(linked.read("project.json").decode()) == parse_document(compose_story_project(story, stored))
                hashes = {name: sha256(linked.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
            (output / "browser-dynamic-list.json").write_text(json.dumps({
                "passed": True, **({"mode": "compare"} if COMPARE_VALUE else {"mode": "copy"} if COPY_VALUE else {}), "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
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
