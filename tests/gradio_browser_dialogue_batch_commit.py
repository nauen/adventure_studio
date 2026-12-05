"""The staged PNG import must show the newly saved revision, not old readiness."""
from pathlib import Path
import os
import re

from PIL import Image
from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_sequences import dialogue_animation_lines
from gradio_browser_dialogue import select_option


def run(fixture: Path, evidence: Path):
    evidence.mkdir(parents=True, exist_ok=True)
    raw = fixture.read_text(encoding="utf-8")
    line = next(label for label, _ in dialogue_animation_lines(raw) if label.startswith("SpeakerWitness"))
    paths = [evidence / "Commit-First.png", evidence / "Commit-Second.png"]
    for path, rgb in zip(paths, ((220, 110, 30), (40, 190, 110))):
        Image.new("RGBA", (8, 8), (*rgb, 255)).save(path)

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
        page.set_default_timeout(90000)
        try:
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.get_by_role("tab", name="Native Interaktionsabläufe").click(no_wait_after=True)
            page.locator("#native-project-file input[type=file]").set_input_files(str(fixture))
            report = page.locator("#native-project-report textarea, #native-project-report input")
            expect(report).to_have_value("Natives Projekt geladen und validiert", timeout=60000)
            select_option(page, "native-dialogue-line", line)
            select_option(page, "native-dialogue-direction", "Nord")
            page.get_by_text("PNG-Datei direkt für diese Dialogzeile importieren", exact=True).click(
                no_wait_after=True)
            select_option(page, "native-dialogue-png-target", "Abschlussfolge")
            page.locator("#native-dialogue-png-batch-files input[type=file]").set_input_files(
                [str(path) for path in paths])
            ready = page.locator("#native-dialogue-png-batch-readiness")
            commit = page.locator("#native-dialogue-png-batch-import")
            expect(ready).to_contain_text("Importbereit: 2 PNG-Frame(s)", timeout=60000)
            expect(commit).to_be_enabled()
            commit.click(no_wait_after=True)
            expect(report).to_have_value(re.compile(r"PNG-Stapel gespeichert: .*Abschlussframes · N"),
                                         timeout=60000)
            stale_readiness = None
            try:
                expect(ready).to_contain_text("Import blockiert:", timeout=20000)
                expect(ready).to_contain_text("Frame-ID existiert bereits")
                expect(commit).to_be_disabled()
            except AssertionError as error:
                stale_readiness = error
            # Download the exact saved document to distinguish false readiness
            # from an import that did not actually commit.
            page.locator("#native-project-export-button").click(no_wait_after=True)
            link = page.locator("#native-project-export-file a[download]").first
            expect(link).to_be_visible(timeout=60000)
            with page.expect_download() as downloaded:
                link.click(no_wait_after=True)
            project = evidence / "saved-native-project.json"
            downloaded.value.save_as(str(project))
            document = parse_document(project.read_text(encoding="utf-8"))
            actor = next(a for a in document.actors if a.id == "SpeakerWitness")
            costume = next(c for c in document.costumes if c.name == actor.costume)
            assert all(sum(f.id == name for f in costume.frames) == 1
                       for name in ("Commit_First", "Commit_Second"))
            if stale_readiness is not None:
                raise stale_readiness
            expect(ready).to_contain_text("Import blockiert:")
            expect(commit).to_be_disabled()
            expect(page.locator("#native-dialogue-png-batch-gallery")).to_contain_text("⚠️")
        except Exception:
            page.screenshot(path=str(evidence / "batch-commit.png"), timeout=20000,
                            animations="disabled")
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    run(Path(os.environ["ADVENTURE_STUDIO_BROWSER_PROJECT"]),
        Path(os.environ["ADVENTURE_STUDIO_BROWSER_EVIDENCE"]))
