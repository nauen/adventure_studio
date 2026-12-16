"""An existing visible action needs an authored position change during play."""
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

from playwright.sync_api import expect, sync_playwright
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, save_custom_verb
from examples.build_station import EXAMPLE, author_project
from check_v6_expanded_language_catalog_browser import download, open_project, pick_option, pointer
from adventure_studio.scumm_custom_verbs import ActionBarPositionStep
from adventure_studio.scumm_project import parse_document

ROOM, PANEL, ACTION = "Service", "StatusPanel", "Scannen"
MOVE, RESTORE = "Spielaktion sichtbar versetzen", "Spielaktion auf Startposition zurücksetzen"


def fixture(folder):
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    raw, verb = save_custom_verb(raw, None, ACTION, 10, 192, ord("z"))
    raw = append_sequence_step(raw, ROOM, PANEL, verb, "Raummeldung anzeigen",
                               None, None, None, None, 120, 54, subtitle="SCAN COMMAND ACTIVE")
    file = folder / "station-before-moving-action.studio.json"
    file.write_text(canonical_studio_project(story, raw), encoding="utf-8")
    return file, verb


def run(folder):
    folder.mkdir(parents=True, exist_ok=True)
    source, target = fixture(folder)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = open_project(browser, source)
        try:
            for control, label in (("native-room", ROOM), ("native-hotspot", PANEL), ("native-action-verb", "Pull")):
                field = page.locator(f"#{control} input")
                if field.input_value() != label:
                    pick_option(page, control, label)
                expect(field).to_have_value(label, timeout=30000)
            def choose(control, label):
                field = page.locator(f"#{control} input")
                if field.input_value() != label:
                    pick_option(page, control, label)
                expect(field).to_have_value(label, timeout=30000)

            def move_fields():
                return [page.locator(f"#native-action-{axis} input") for axis in ("x", "y")]

            def select(trigger):
                choose("native-condition-sequence", f"{ROOM} / {PANEL} / {trigger} [sonst/immer]")
                expect(page.locator("#native-condition-selection textarea, #native-condition-selection input")).to_have_value(
                    f"{ROOM} / {PANEL} / {trigger}")

            for trigger, kind in (("Pull", MOVE), ("Close", RESTORE)):
                choose("native-action-verb", trigger)
                choose("native-action-kind", kind)
                choose("native-action-target", ACTION)
                for field, value in zip(move_fields(), ("100", "192")):
                    if kind == MOVE:
                        expect(field).to_be_visible()
                        field.fill(value)
                        field.press("Tab")
                        expect(field).to_have_value(value)
                    else:
                        expect(field).to_be_hidden()
                pointer(page, "#native-action-add")
                select(trigger)
                expect(page.locator("#native-action-steps textarea, #native-action-steps input")).to_have_value(
                    re.compile(kind + ": " + ACTION))
            saved = folder / "station-action-moved.studio.json"
            download(page, "studio-project-save", "studio-project-download", saved)
            story, saved_native = parse_studio_project(saved.read_text())
            original_story, original_native = parse_studio_project(source.read_text())
            initial, final = parse_document(original_native), parse_document(saved_native)
            assert story == original_story and initial.custom_verbs == final.custom_verbs
            actual = {seq.verb: tuple(step for step in seq.steps if isinstance(step, ActionBarPositionStep))
                      for seq in final.interaction_sequences if (seq.room, seq.hotspot_id) == (ROOM, PANEL)}
            assert actual["Pull"] == (ActionBarPositionStep("move", target, 100, 192),)
            assert actual["Close"] == (ActionBarPositionStep("restore_position", target),)
            page.close()
            page = open_project(browser, saved, 430)
            choose("native-room", ROOM)
            choose("native-hotspot", PANEL)
            for trigger, kind in (("Pull", MOVE), ("Close", RESTORE)):
                select(trigger)
                expect(page.locator("#native-action-kind input")).to_have_value(kind)
                expect(page.locator("#native-action-target input")).to_have_value(ACTION)
                if kind == MOVE:
                    for field, value in zip(move_fields(), ("100", "192")):
                        expect(field).to_have_value(value)
            reopened = folder / "station-action-mobile.studio.json"
            download(page, "studio-project-save", "studio-project-download", reopened)
            assert reopened.read_bytes() == saved.read_bytes()
            print("Station 7 action move and restore survived a byte-identical desktop/mobile project roundtrip.", flush=True)
        except Exception:
            page.screenshot(path=str(folder / "chrome-at-failure.png"), timeout=10000)
            (folder / "controls.txt").write_text(page.locator("#native-action-kind").aria_snapshot())
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    run(Path(sys.argv[1]))
