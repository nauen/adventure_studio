"""Use the normal Studio to author a guarded description for the classic LookAt verb."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, compose_story_project, sequence_choices, set_sequence_condition
from examples.build_station import EXAMPLE, author_project

ROOM, PANEL = "Service", "StatusPanel"
VAR, TEXT = "CodeVisible", "CODE 739"
KIND = "Raummeldung anzeigen"
IDENTITY = "Service|StatusPanel|LookAt"
LOOK = "Service / StatusPanel / LookAt"


COMPOUND = ((0, "ACKNOWLEDGE ALARM", 54), (1, "ALARM ACKNOWLEDGED", 70))


ROWS = ((0, "HATCH STILL CLOSED", 54), (1, "HATCH IS OPEN", 70))
ROW_HINT = "3. UND Variable: AirlockOpened == "


def run(output, *, compound=False, condition_rows=False):
    compound = compound or condition_rows
    output.mkdir(parents=True, exist_ok=True)
    source = output / "station-existing.studio.json"
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    initial = raw if compound else append_sequence_step(
        raw, ROOM, PANEL, "Pull", "Spielvariable setzen", None, None, f"var:{VAR}", 1)
    source.write_text(canonical_studio_project(story, initial), encoding="utf-8")
    initial_story, initial_native = parse_studio_project(source.read_text())
    saved = output / "station-look-at.studio.json"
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

        def load(path, width=1440, height=900):
            nonlocal page
            if page is not None:
                page.context.close()
            page = browser.new_page(viewport={"width": width, "height": height}, accept_downloads=True)
            page.set_default_timeout(30000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            expect(control("story-change-report")).to_have_value("Gemeinsames Studio-Projekt geladen", timeout=60000)
            name = "Native Interaktionsabläufe"
            tab = page.get_by_role("tab", name=name, exact=True)
            more = page.get_by_role("button", name="More tabs", exact=True)
            # Later Gradio tabs use the regular navigation menu on mobile.
            expect(tab.or_(more).first).to_be_visible(timeout=60000)
            if tab.is_visible():
                tab.click(no_wait_after=True)
            else:
                more.click(no_wait_after=True)
                page.get_by_role("button", name=name, exact=True).click(no_wait_after=True)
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
            expected = initial_native
            checks = []
            variants = ROWS if condition_rows else COMPOUND if compound else ((None, TEXT, 54),)
            for recognized, message, y in variants:
                choose("native-action-verb", "LookAt")
                choose("native-action-kind", KIND)
                field("native-notice-text", message)
                field("native-notice-x", "120")
                field("native-notice-y", str(y))
                page.locator("#native-action-add").click()
                expect(control("native-action-steps")).to_have_value(re.compile(message))
                expect(control("native-condition-selection")).to_have_value(LOOK)
                variable = "Alarm" if compound else VAR
                choose("native-condition-object", f"Variable: {variable}")
                field("native-condition-state", "1")
                clauses = {}
                if compound:
                    acknowledged = 1 if condition_rows else recognized
                    choose("native-second-target", "Variable: AlarmAcknowledged")
                    field("native-second-value", str(acknowledged))
                    clauses = dict(second_target="var:AlarmAcknowledged", second_value=acknowledged)
                if condition_rows:
                    choose("native-condition-row-target", "Variable: AirlockOpened")
                    field("native-condition-row-value", str(1 - recognized))
                    page.locator("#native-condition-row-apply").click()
                    expect(control("native-condition-row")).to_have_value(ROW_HINT + str(1 - recognized))
                    field("native-condition-row-value", str(recognized))
                    page.locator("#native-condition-row-apply").click()
                    expect(control("native-condition-row")).to_have_value(ROW_HINT + str(recognized))
                    choose("native-condition-row", "Neue Zeile")
                    choose("native-condition-row-join", "ODER")
                    choose("native-condition-row-target", "Variable: AirlockAccessed")
                    field("native-condition-row-value", "1")
                    page.locator("#native-condition-row-apply").click()
                    expect(control("native-condition-row")).to_have_value("4. ODER Variable: AirlockAccessed == 1")
                    page.locator("#native-condition-row-remove").click()
                    expect(control("native-condition-row")).to_have_value("Neue Zeile")
                    control("native-condition-row").click()
                    expect(page.get_by_role("option", name="4. ODER Variable: AirlockAccessed == 1")).to_have_count(0)
                    page.keyboard.press("Escape")
                    clauses["additional_conditions"] = (("and", "var:AirlockOpened", "==", recognized),)
                expected = append_sequence_step(expected, ROOM, PANEL, "LookAt", KIND,
                                                None, None, None, None, 120, y, subtitle=message)
                previous = {identity for _, identity in sequence_choices(expected)}
                expected = set_sequence_condition(expected, IDENTITY, f"var:{variable}", 1, **clauses)
                label = next(name for name, identity in sequence_choices(expected) if identity not in previous)
                page.locator("#native-condition-save").click()
                expect(control("native-condition-sequence")).to_have_value(label, timeout=30000)
                checks.append((label, message, variable, recognized))
            download("studio-project-save", "studio-project-download", saved)
            story, stored = parse_studio_project(saved.read_text())
            assert story == initial_story and parse_document(stored) == parse_document(expected)
            load(saved, *([390, 844] if condition_rows else []))
            for label, message, variable, recognized in checks:
                choose("native-condition-sequence", label)
                expect(control("native-condition-object")).to_have_value(f"Variable: {variable}")
                expect(control("native-notice-text")).to_have_value(message)
                if compound:
                    expect(control("native-second-target")).to_have_value("Variable: AlarmAcknowledged")
                    expect(control("native-second-value")).to_have_value(str(1 if condition_rows else recognized))
                if condition_rows:
                    choose("native-condition-row", ROW_HINT + str(recognized))
                    expect(control("native-condition-row-target")).to_have_value("Variable: AirlockOpened")
                    expect(control("native-condition-row-join")).to_have_value("UND")
                    expect(control("native-condition-row-value")).to_have_value(str(recognized))
                    group = page.locator("#native-condition-row")
                    group.scroll_into_view_if_needed()
                    rect = group.bounding_box()
                    assert rect and rect["x"] >= 0 and rect["x"] + rect["width"] <= 391
            download("native-game-export-button", "native-game-export-file", archive)
            with ZipFile(archive) as linked:
                assert parse_document(linked.read("project.json").decode()) == parse_document(
                    compose_story_project(story, expected))
                hashes = {name: sha256(linked.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
            (output / "browser-look-at.json").write_text(json.dumps({
                "passed": True, "compound": compound, "condition_rows": condition_rows, "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
                "archive_sha256": sha256(archive.read_bytes()).hexdigest(), "linked_sha256": hashes,
            }, indent=2) + "\n")
        except Exception:
            if page is not None:
                page.screenshot(path=str(output / "chrome-at-failure.png"), timeout=10000)
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    run(Path(sys.argv[1]), compound="--compound" in sys.argv[2:],
        condition_rows="--condition-rows" in sys.argv[2:])
