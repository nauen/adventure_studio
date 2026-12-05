"""Author the native object class puzzle in the ordinary Lighthouse Studio."""
from contextlib import suppress
import json
import os
from hashlib import sha256
from pathlib import Path
import re
import sys
from time import monotonic
from zipfile import ZipFile

from playwright.sync_api import Error as BrowserError, expect, sync_playwright

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import (append_sequence_step, compose_story_project, duplicate_sequence_variant,
                                               replace_sequence_step, set_sequence_condition)
OBJECT = "LightSwitch"
PANEL = ("LanternRoom", "Back4", "Push")
ACTION = "|".join(PANEL)
TARGET = f"native:object-class:{OBJECT}"


MARKER = 12
BRANCHES = (("unanklickbar", "untouchable", "#fa3060"), ("anklickbar", "clickable", "#30faf0"))


def run(source, evidence):
    evidence.mkdir(parents=True, exist_ok=True)
    story, raw = parse_studio_project(source.read_text())
    room, hotspot, verb = PANEL
    expect.set_options(timeout=180000)
    with sync_playwright() as pw:
        executable = os.environ.get("ADVENTURE_STUDIO_TEST_CHROME")
        browser = pw.chromium.launch(headless=True, args=["--no-sandbox"],
                                     **({"executable_path": executable} if executable else {"channel": "chrome"}))
        page = None

        def open_project(path):
            nonlocal page
            if page is not None:
                page.close()
            page = browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
            page.set_default_timeout(120000)
            page.route("https://fonts.googleapis.com/**", lambda route: route.abort())
            page.route("https://fonts.gstatic.com/**", lambda route: route.abort())
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            expect(page.locator("#story-change-report textarea")).to_have_value("Gemeinsames Studio-Projekt geladen")
            tab = page.get_by_role("tab", name="Native Interaktionsabläufe")
            tab.click()
            expect(tab).to_have_attribute("aria-selected", "true")
            expect(page.locator("#native-project-report textarea, #native-project-report input")).to_have_value(
                re.compile("Story, Actors, Costumes und Interaktionen gemeinsam geladen"))

        def select(control, label):
            print(f"Selecting {control}: {label}", flush=True)
            wrapper = page.locator("#" + control)
            box = wrapper.locator("input").first
            current = box.input_value()
            if current != label:
                box.click(no_wait_after=True)
                option = wrapper.get_by_role("option", name=label, exact=True)
                expect(option).to_be_visible()
                option.click(no_wait_after=True)
            expect(box).to_have_value(label)

        def download(button, wrapper, file):
            page.locator("#" + button).click(timeout=90000, no_wait_after=True)
            link = page.locator(f"#{wrapper} a[download]").first
            expect(link).to_be_visible(timeout=240000)
            with page.expect_download(timeout=60000) as artifact:
                link.click(timeout=90000, no_wait_after=True)
            artifact.value.save_as(str(file))

        def summary(color):
            return f"1. Raumfarbe: Platz {MARKER} → {color}"

        def select_condition(label):
            select("native-condition-sequence", f"{room} / {hotspot} / {verb} [wenn {OBJECT} ist {label}]")

        def fill(control, value):
            field = page.locator(f"#{control} input, #{control} textarea").first
            field.fill(str(value))
            field.press("Tab")

        try:
            saved = evidence / "lighthouse-object-class.studio.json"
            open_project(source)
            started = monotonic()
            select("native-room", room)
            # A CI screenshot showed Service/AlarmPanel only after the old
            # 60-second limit. Wait for the new list, never click the stale one.
            expect(page.locator("#native-hotspot input").first).to_have_value("LightSwitch")
            print(f"Lantern hotspot list ready after {monotonic() - started:.1f}s", flush=True)
            select("native-hotspot", hotspot)
            select("native-action-verb", verb)
            steps = page.locator("#native-action-steps textarea")
            target = page.locator("#native-condition-object input").first
            number = page.locator("#native-condition-state input")
            (first_label, first_dir, first_color), (second_label, second_dir, second_color) = BRANCHES
            def name(label):
                return f"Lichtschalter (LightSwitch): ist {label}"

            field = page.locator("#native-action-subtitle input, #native-action-subtitle textarea").first
            select("native-action-kind", "Raumfarbe setzen")
            expect(page.locator("#native-action-amount input")).to_have_accessible_name("Palettenplatz (0–255)")
            fill("native-action-amount", MARKER)
            fill("native-action-subtitle", first_color)
            expect(field).to_have_value(first_color)
            page.locator("#native-action-add").click(no_wait_after=True)
            expect(steps).to_have_value(summary(first_color))
            select("native-condition-sequence", f"{room} / {hotspot} / {verb} [sonst/immer]")
            expect(page.locator("#native-condition-selection input, #native-condition-selection textarea")).to_have_value(
                f"{room} / {hotspot} / {verb}")
            expect(number).to_have_value("0")
            select("native-condition-object", name(first_label))
            expect(number).to_be_hidden()
            page.locator("#native-condition-save").click(no_wait_after=True)
            select_condition(first_label)
            expect(target).to_have_value(name(first_label))
            print(f"Authored: {name(first_label)}", flush=True)

            # Use the editor's existing variant operation so the selected
            # branch, loaded step and condition are published together.
            select("native-condition-object", name(second_label))
            expect(number).to_be_hidden()
            page.locator("#native-variant-add").click(no_wait_after=True)
            select_condition(second_label)
            select_condition(first_label)
            expect(target).to_have_value(name(first_label))
            select_condition(second_label)
            expect(target).to_have_value(name(second_label))
            expect(page.locator("#native-action-step-selection input, #native-action-step-selection textarea")).to_have_value(
                f"{room} / {hotspot} / {verb} / Schritt 1")
            expect(field).to_have_value(first_color)
            fill("native-action-subtitle", second_color)
            expect(field).to_have_value(second_color)
            page.locator("#native-action-replace").click(no_wait_after=True)
            expect(steps).to_have_value(summary(second_color))
            print(f"Authored: {name(second_label)}", flush=True)

            raw = append_sequence_step(raw, *PANEL, "Raumfarbe setzen", None, None, None, MARKER, subtitle=first_color)
            raw = set_sequence_condition(raw, ACTION, f"{TARGET}:{first_dir}", 1)
            raw = duplicate_sequence_variant(raw, f"{ACTION}|{TARGET}:{first_dir}|32", f"{TARGET}:{second_dir}", 0)
            raw = replace_sequence_step(raw, f"{ACTION}|{TARGET}:{second_dir}|32", 0, "Raumfarbe setzen",
                                        None, None, None, MARKER, subtitle=second_color)
            download("studio-project-save", "studio-project-download", saved)
            new_story, new_raw = parse_studio_project(saved.read_text())
            assert new_story == story and parse_document(new_raw) == parse_document(raw)
            open_project(saved)
            steps = page.locator("#native-action-steps textarea")
            target = page.locator("#native-condition-object input").first
            number = page.locator("#native-condition-state input")
            for label, _, color in reversed(BRANCHES):
                select_condition(label)
                expect(steps).to_have_value(summary(color))
                expect(target).to_have_value(f"Lichtschalter (LightSwitch): ist {label}")
                expect(number).to_be_hidden()
                print(f"Reopened: {label}", flush=True)
            linked = evidence / "adventure.zip"
            download("native-game-export-button", "native-game-export-file", linked)
            with ZipFile(linked) as bundle:
                assert parse_document(bundle.read("project.json").decode()) == parse_document(compose_story_project(new_story, new_raw))
                hashes = {name: sha256(bundle.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
            (evidence / "browser-object-class.json").write_text(json.dumps({
                "passed": True, "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
                "linked_sha256": hashes,
            }, indent=2) + "\n")
        except Exception:
            if page is not None:
                # A screenshot failure must not mask the real assertion.
                with suppress(BrowserError):
                    page.screenshot(path=str(evidence / "browser-last.png"), timeout=20000, animations="disabled")
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
