"""Author the live comparison and ordered choice through the ordinary Studio UI."""
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import SelectGameValueStep, parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import sequence_choices
from gradio_browser_v6_costume_preload import download, select
from professor_live_archive_fixture import ACTION_LABEL, MEMBER_LABELS, make_fixture


SAVED = "professor-live-archive.studio.json"
MEMBER_TEXT = "\n".join(("83", *MEMBER_LABELS))
LINKED = ("project.json", "tentacle.000", "tentacle.001")


def check_game(document, list_id):
    values = (83, "var:LiveCode", f"var:cellvar:{list_id}:RegisterSlot")
    match, = (seq for seq in document.interaction_sequences if
              (seq.room, seq.hotspot_id, seq.verb) == ("Office", "Notebook", "LookAt"))
    assert (match.condition_variable, match.condition_operator, match.condition_state) == ("TestCode", "one_of", values)
    selection, = (seq for seq in document.interaction_sequences if
                  (seq.room, seq.hotspot_id, seq.verb) == ("Office", "Notebook", "Push"))
    assert selection.steps[-1] == SelectGameValueStep("ChosenCode", "SelectionIndex", values, "var:LiveFallback")
    return match, selection


def run(output, from_desktop=None):
    output.mkdir(parents=True, exist_ok=True)
    mobile = from_desktop is not None
    original = output / "professor-original.studio.json"
    initial, list_id = make_fixture()
    if not mobile:
        original.write_text(initial)
    saved, game = output / SAVED, output / "adventure.zip"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = None

        def control(item):
            return page.locator(f"#{item} input, #{item} textarea").first

        def load(path):
            nonlocal page
            if page is not None:
                page.context.close()
            page = browser.new_page(viewport={"width": 390 if mobile else 1440, "height": 900}, accept_downloads=True)
            page.set_default_timeout(45000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            expect(control("story-change-report")).to_have_value("Gemeinsames Studio-Projekt geladen", timeout=60000)
            name = "Native Interaktionsabläufe"
            tab = page.get_by_role("tab", name=name, exact=True)
            more = page.get_by_role("button", name="More tabs", exact=True)
            expect(tab.or_(more).first).to_be_visible(timeout=60000)
            if tab.is_visible():
                tab.click()
            else:
                more.click()
                page.get_by_role("button", name=name, exact=True).click()
            expect(tab).to_have_attribute("aria-selected", "true")
            expect(control("native-project-report")).to_have_value(re.compile("Interaktionen gemeinsam geladen"))
            select(page, "native-room", "Office")

        def open_sequence(label):
            select(page, "native-condition-sequence", label)
            field = page.locator("#native-condition-sequence").get_by_role("combobox")
            field.focus()
            field.press("Tab")
            summary = " / ".join(label.split(" / ")[:2]) + " / " + label.split(" / ")[2].split(" [")[0]
            expect(control("native-condition-selection")).to_have_value(summary, timeout=30000)
            expect(control("native-action-step-selection")).to_have_value(f"{summary} / Schritt 1", timeout=30000)

        def add_from_picker(picker, field):
            text = control(field)
            text.fill("83")
            text.press("Tab")
            dropdown = page.locator(f"#{picker}")
            expected = "83"
            for label in MEMBER_LABELS:
                dropdown.get_by_role("combobox").click()
                dropdown.get_by_role("option", name=label, exact=True).click()
                expected += "\n" + label
                expect(text).to_have_value(expected, timeout=30000)

        def author():
            open_sequence("Office / Notebook / LookAt [sonst/immer]")
            select(page, "native-condition-object", "Variable: TestCode")
            select(page, "native-condition-operator", "ist einer von")
            add_from_picker("native-condition-rhs", "native-condition-members")
            page.locator("#native-condition-save").click()
            expect(control("native-condition-sequence")).to_have_value(re.compile("83, Variable LiveCode"), timeout=30000)
            open_sequence("Office / Notebook / Push [sonst/immer]")
            select(page, "native-action-kind", ACTION_LABEL)
            expect(control("native-action-actor")).to_have_accessible_name("Auswahlwert (Platznummer)")
            expect(control("native-action-subtitle")).to_have_accessible_name("Auswahlliste (eine Zeile pro Platz)")
            select(page, "native-action-actor", "Variable: SelectionIndex")
            select(page, "native-action-target", "Variable: ChosenCode")
            add_from_picker("native-choice-member", "native-action-subtitle")
            select(page, "native-choice-fallback", "Variable: LiveFallback")
            expect(control("native-action-amount")).to_have_value("")
            page.locator("#native-action-add-selected").click()
            expect(control("native-action-step-selection")).to_have_value("Office / Notebook / Push / Schritt 2", timeout=30000)

        def check_loaded(path):
            content = parse_studio_project(path.read_text())[1]
            labels = [label for label, _ in sequence_choices(content)]
            open_sequence("Office / Notebook / Open [sonst/immer]")
            open_sequence(next(label for label in labels if label.startswith("Office / Notebook / LookAt [wenn")))
            expect(control("native-condition-members")).to_have_value(MEMBER_TEXT)
            expect(control("native-condition-rhs")).to_have_accessible_name("Spielwert zur Liste hinzufügen")
            open_sequence("Office / Notebook / Push [sonst/immer]")
            select(page, "native-action-step-pick", f"2. {ACTION_LABEL}: SelectionIndex → ChosenCode")
            expect(control("native-action-step-selection")).to_have_value("Office / Notebook / Push / Schritt 2", timeout=30000)
            expect(control("native-action-subtitle")).to_have_value(MEMBER_TEXT)
            expect(control("native-choice-fallback")).to_have_value("Variable: LiveFallback")
            expect(control("native-action-amount")).to_have_value("")
            if mobile:
                assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1")
            check_game(parse_document(content), list_id)

        try:
            if mobile:
                load(from_desktop / SAVED)
                check_loaded(from_desktop / SAVED)
                download(page, "studio-project-save", "studio-project-download", saved)
            else:
                load(original)
                author()
                download(page, "studio-project-save", "studio-project-download", saved)
                source_story, source_raw = parse_studio_project(initial)
                saved_story, saved_raw = parse_studio_project(saved.read_text())
                original_document, new = map(parse_document, (source_raw, saved_raw))
                assert source_story == saved_story
                assert replace(new, interaction_sequences=original_document.interaction_sequences) == original_document
                load(saved)
                check_loaded(saved)
            download(page, "native-game-export-button", "native-game-export-file", game)
            if mobile:
                for file in (saved, game):
                    assert file.read_bytes() == (from_desktop / file.name).read_bytes()
            with ZipFile(game) as linked:
                check_game(parse_document(linked.read("project.json").decode()), list_id)
                hashes = {name: sha256(linked.read(name)).hexdigest() for name in LINKED}
            (output / "browser-professor-live-archive.json").write_text(json.dumps({
                "project_sha256": sha256(saved.read_bytes()).hexdigest(),
                "archive_sha256": sha256(game.read_bytes()).hexdigest(), "linked_sha256": hashes,
            }, indent=2) + "\n")
        except Exception:
            if page is not None:
                page.screenshot(path=str(output / "browser-failure.png"), timeout=10000)
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]) if len(sys.argv) > 2 else None)
