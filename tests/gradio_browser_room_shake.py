"""Author native shake on the existing Station 7 panel, reopen and export."""
import hashlib
import json
import os
from pathlib import Path
import re
import traceback
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import DelayStep, ScreenShakeStep, parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import compose_story_project
from examples.build_station import EXAMPLE, author_project
from studio_browser_tabs import select_studio_tab


LABELS = ("Bildschirmwackeln starten", "Warten", "Bildschirmwackeln stoppen")
EXPECTED = (ScreenShakeStep("start"), DelayStep(4), ScreenShakeStep("stop"))


def run(evidence, compiler):
    evidence.mkdir(parents=True, exist_ok=True)
    original = evidence / "station-original.studio.json"
    original.write_text(author_project(EXAMPLE.read_text(encoding="utf-8"), evidence / "assets"),
                        encoding="utf-8")
    initial_story, initial_native = parse_studio_project(original.read_text(encoding="utf-8"))
    before = parse_document(initial_native)

    def verify(native):
        after = parse_document(native)
        shake, = [item for item in after.interaction_sequences
                  if (item.room, item.hotspot_id, item.verb) == ("Airlock", "EvacuationPanel", "Pull")]
        assert shake.skippable, shake
        assert shake.steps == EXPECTED, shake.steps
        assert tuple(s for s in after.interaction_sequences if s is not shake) == before.interaction_sequences

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
        status = page.locator("#native-project-report textarea, #native-project-report input")
        steps = page.locator("#native-action-steps textarea, #native-action-steps input")

        def select(control, label):
            field = page.locator(f"#{control} input")
            if field.input_value() != label:
                field.click(timeout=90000, no_wait_after=True)
                page.locator(f"#{control}").get_by_role("option", name=label, exact=True).click(
                    timeout=90000, no_wait_after=True)
            expect(field).to_have_value(label, timeout=30000)

        def load(path):
            nonlocal page, status, steps
            page.close()
            page = browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            expect(page.locator("#story-change-report textarea, #story-change-report input")).to_have_value(
                "Gemeinsames Studio-Projekt geladen", timeout=60000)
            select_studio_tab(page, "Native Interaktionsabläufe")
            status = page.locator("#native-project-report textarea, #native-project-report input")
            steps = page.locator("#native-action-steps textarea, #native-action-steps input")

        def save_download(selector, path, timeout=60000):
            link = page.locator(f"#{selector} a[download]").first
            expect(link).to_be_visible(timeout=timeout)
            with page.expect_download(timeout=60000) as artifact:
                link.click()
            artifact.value.save_as(str(path))

        try:
            load(original)
            select("native-room", "Airlock")
            select("native-hotspot", "EvacuationPanel")
            select("native-action-verb", "Pull")
            expected = []
            for label, expected_text in zip(LABELS, (LABELS[0], "Warten: 4 s", LABELS[2])):
                select("native-action-kind", label)
                if label == "Warten":
                    page.locator("#native-action-amount input").fill("4")
                page.locator("#native-action-add").click()
                expected.append(f"{len(expected) + 1}. {expected_text}")
                expect(steps).to_have_value("\n".join(expected), timeout=30000)
                expect(page.locator("#native-hotspot input")).to_have_value("EvacuationPanel")
            select("native-condition-sequence", "Airlock / EvacuationPanel / Pull [sonst/immer]")
            page.get_by_role("checkbox", name="Mit Escape überspringbar").check()
            page.get_by_role("button", name="Skip-Einstellung speichern").click()
            expect(status).to_have_value("Escape-Überspringen gespeichert", timeout=30000)
            edited = evidence / "station-shake.studio.json"
            page.locator("#studio-project-save").click()
            save_download("studio-project-download", edited)
            story, native = parse_studio_project(edited.read_text(encoding="utf-8"))
            assert story == initial_story
            verify(native)

            load(edited)
            select("native-condition-sequence", "Airlock / EvacuationPanel / Pull [sonst/immer]")
            expect(steps).to_have_value("\n".join(expected), timeout=30000)
            expect(page.get_by_role("checkbox", name="Mit Escape überspringbar")).to_be_checked()
            steps.screenshot(path=str(evidence / "authored-sequence.png"))
            page.get_by_text("Spielbares SCUMM-ZIP erzeugen (experimentell)", exact=True).click()
            compiler_path = page.locator("#studio-scummc-path textarea, #studio-scummc-path input")
            if compiler_path.input_value() != str(compiler):
                compiler_path.fill(str(compiler))
                compiler_path.press("Tab")
            page.locator("#native-game-export-button").click()
            archive_path = evidence / "adventure.zip"
            save_download("native-game-export-file", archive_path, timeout=180000)
            game = evidence / "game"
            game.mkdir()
            with ZipFile(archive_path) as archive:
                assert archive.read("story.json").decode("utf-8") == story
                assert archive.read("project.json").decode("utf-8") == compose_story_project(story, native)
                names = ("game-goal.json", "project.json", "story.json", "tentacle.000", "tentacle.001")
                for name in names:
                    (game / name).write_bytes(archive.read(name))
                hashes = {name: hashlib.sha256(archive.read(name)).hexdigest() for name in names}
            report = {"browser_shake_authored": True, "browser_reopened": True, "sha256": hashes}
            (evidence / "browser-shake.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        except Exception:
            traceback.print_exc()
            try:
                page.screenshot(path=str(evidence / "browser-failure.png"), timeout=8000)
            except Exception:
                pass
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    run(Path(os.environ["ADVENTURE_STUDIO_SHAKE_EVIDENCE"]), Path(os.environ["ADVENTURE_STUDIO_SCUMMC"]))
