"""Use ordinary Station 7 Studio forms; reopen and link the exact saved game."""
from contextlib import suppress
import json
from hashlib import sha256
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from playwright.sync_api import Error as BrowserError, expect, sync_playwright

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, set_sequence_condition
from test_native_actor_costume_change import ACTOR, ORIGINAL, DISGUISE, PANEL, PULL, ACTION


def run(source, evidence, resume=None):
    evidence.mkdir(parents=True, exist_ok=True)
    story, raw = parse_studio_project(source.read_text())
    room, hotspot, verb = PANEL
    expect.set_options(timeout=90000)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = None

        def open_project(path):
            nonlocal page
            if page is not None:
                page.close()
            page = browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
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
            wrapper = page.locator("#" + control)
            box = wrapper.locator("input").first
            if box.input_value(timeout=90000) != label:
                box.click(timeout=90000)
                option = wrapper.get_by_role("option", name=label, exact=True)
                expect(option).to_be_visible(timeout=20000)
                option.click(timeout=90000)
            expect(box).to_have_value(label)

        def download(button, wrapper, file):
            page.locator("#" + button).click(timeout=90000, no_wait_after=True)
            link = page.locator(f"#{wrapper} a[download]").first
            expect(link).to_be_visible(timeout=240000)
            with page.expect_download(timeout=60000) as artifact:
                link.click(timeout=90000, no_wait_after=True)
            artifact.value.save_as(str(file))

        def summary(costume):
            return f"1. {ACTOR}: Kostüm wechseln zu {costume}"

        def select_condition(wearing):
            select("native-condition-sequence",
                   f"{room} / {hotspot} / {verb} [wenn {ACTOR} trägt {wearing}]")

        try:
            saved = evidence / "station-runtime-costume.studio.json"
            if resume is not None:
                saved.write_bytes(resume.read_bytes())
                print(f"Reopening exact prior Chrome download: {sha256(saved.read_bytes()).hexdigest()}", flush=True)
            else:
                open_project(source)
                select("native-room", room)
                select("native-hotspot", hotspot)
                select("native-action-verb", verb)
                steps = page.locator("#native-action-steps textarea")
                costume = page.locator("#native-condition-box input").first
                state = page.locator("#native-condition-state input")
                for wearing, change_to in ((ORIGINAL, DISGUISE), (DISGUISE, ORIGINAL)):
                    select("native-action-kind", ACTION)
                    expect(page.locator("#native-action-target input").first).to_have_accessible_name("Neues Kostüm")
                    select("native-action-actor", ACTOR)
                    select("native-action-target", change_to)
                    page.locator("#native-action-add").click(no_wait_after=True)
                    expect(steps).to_have_value(summary(change_to))
                    select("native-condition-sequence", f"{room} / {hotspot} / {verb} [sonst/immer]")
                    expect(page.locator("#native-condition-selection input, #native-condition-selection textarea")).to_have_value(
                        f"{room} / {hotspot} / {verb}")
                    # The previous saved branch also displays the same room and verb.
                    # Wait for the new unconditional branch's actual draft values.
                    expect(state).to_have_value("0")
                    expect(page.locator("#native-condition-object input").first).not_to_have_value(
                        "Kostüm von Technikerin")
                    select("native-condition-object", "Kostüm von Technikerin")
                    expect(costume).to_have_accessible_name("Getragenes Kostüm")
                    select("native-condition-box", wearing)
                    state.fill("1")
                    state.press("Tab")
                    page.locator("#native-condition-save").click(no_wait_after=True)
                    select_condition(wearing)
                download("studio-project-save", "studio-project-download", saved)
            # Build the expected result in memory; never modify the Chrome download.
            for wearing, change_to in ((ORIGINAL, DISGUISE), (DISGUISE, ORIGINAL)):
                raw = append_sequence_step(raw, *PANEL, ACTION, ACTOR, None, change_to, None)
                raw = set_sequence_condition(raw, PULL, f"native:actor-costume:{ACTOR}:{wearing}", 1)
            new_story, new_raw = parse_studio_project(saved.read_text())
            assert new_story == story and parse_document(new_raw) == parse_document(raw)
            open_project(saved)
            print("Fresh browser project opened", flush=True)
            steps = page.locator("#native-action-steps textarea")
            costume = page.locator("#native-condition-box input").first
            state = page.locator("#native-condition-state input")
            for wearing, change_to in ((DISGUISE, ORIGINAL), (ORIGINAL, DISGUISE)):
                select_condition(wearing)
                expect(steps).to_have_value(summary(change_to))
                expect(costume).to_have_value(wearing)
                expect(state).to_have_value("1")
                print(f"Reopened: {wearing} -> {change_to}", flush=True)
            linked = evidence / "adventure.zip"
            print("Linking the reopened game", flush=True)
            download("native-game-export-button", "native-game-export-file", linked)
            with ZipFile(linked) as bundle:
                assert parse_document(bundle.read("project.json").decode()) == parse_document(new_raw)
                hashes = {name: sha256(bundle.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
            (evidence / "browser-runtime-costume.json").write_text(json.dumps({
                "passed": True, "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
                "linked_sha256": hashes,
            }, indent=2) + "\n")
        except Exception:
            if page is not None:
                # A screenshot failure must not mask the real assertion.
                with suppress(BrowserError):
                    page.screenshot(path=str(evidence / "browser-last.png"), timeout=5000)
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]) if len(sys.argv) > 3 else None)
