"""Phase-4 acceptance draft: use the real prompt, review, save and export controls."""
import json
from hashlib import sha256
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.story_document import parse_story_document
from adventure_studio.studio_sequences import compose_story_project
from test_professor_ai_review_path import (
    CHOICE, EXAMPLE, MODEL_TEXT, NODE, REQUEST, REVIEWED_TEXT, author_project, operations,
)


def serve():
    """Only substitute the external response; no Studio or browser shortcut."""
    from unittest.mock import patch
    from adventure_studio.studio_gradio import main

    def fake_provider(_system, payload):
        request = json.loads(payload)["request"]
        if request == REQUEST:
            return operations()
        if request == "Entferne das Foto.":
            return json.dumps({"operations": [
                {"op": "delete", "kind": "placement", "id": "Photo"},
                {"op": "delete", "kind": "item", "id": "Photo"},
            ]})
        raise AssertionError(f"Unplanned coverage request: {request!r}")

    with patch("adventure_studio.ai_provider.generate_openai_operations", fake_provider):
        main()


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    source = output / "professor-original.studio.json"
    with TemporaryDirectory() as work:
        source.write_text(author_project(EXAMPLE.read_text(), Path(work)), encoding="utf-8")
    initial_story, initial_native = parse_studio_project(source.read_text())
    with sync_playwright() as pw:
        expect.set_options(timeout=60000)
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
        for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
            page.route(f"https://{host}/**", lambda route: route.abort())

        def open_project(path):
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            expect(page.locator("#story-change-report textarea")).to_have_value("Gemeinsames Studio-Projekt geladen")

        def download(button, box, name):
            selector = f"#{box} a[download]"
            link = page.locator(selector).first
            previous = link.get_attribute("href") if link.count() else None
            page.locator(f"#{button}").click()
            page.wait_for_function(
                "([selector, old]) => { const link = document.querySelector(selector); "
                "return link && link.getAttribute('href') !== old; }",
                arg=[selector, previous], timeout=240000)
            expect(link).to_be_visible()
            with page.expect_download() as downloaded:
                link.click()
            path = output / name
            downloaded.value.save_as(str(path))
            return path

        def propose(text):
            page.get_by_role("tab", name="KI-Story-Regie", exact=True).click()
            page.get_by_role("textbox", name="Was soll sich in der Story ändern?").fill(text)
            page.get_by_role("button", name="Mit KI Vorschlag erstellen", exact=True).click()

        def combination(path):
            story, native = parse_studio_project(path.read_text())
            return story, parse_document(compose_story_project(story, native))

        original = (initial_story, parse_document(compose_story_project(initial_story, initial_native)))
        confirm = page.get_by_role("button", name="Geprüfte Änderung jetzt übernehmen", exact=True)
        report = page.locator("#story-change-report textarea")
        try:
            open_project(source)
            propose(REQUEST)
            expect(report).to_have_value(re.compile(r"KI-VORSCHAU"))
            for phrase in ("Assistentin", "Notizbuch", "Wie komme ich ins Labor?", MODEL_TEXT):
                expect(report).to_have_value(re.compile(re.escape(phrase)))
            uncommitted = download("studio-project-save", "studio-project-download", "professor-preview.studio.json")
            assert combination(uncommitted) == original

            reject = page.get_by_role("button", name="Vorschlag verwerfen", exact=True)
            reject.click()
            expect(report).to_have_value(re.compile(r"Vorschlag verworfen"))
            expect(confirm).to_be_disabled()
            propose(REQUEST)
            expect(report).to_have_value(re.compile(r"KI-VORSCHAU"))
            line = page.get_by_role("textbox", name="Text dieser vorgeschlagenen Zeile")
            expect(line).to_have_value(MODEL_TEXT)
            line.fill(REVIEWED_TEXT)
            page.get_by_role("button", name="Geänderte Zeile erneut prüfen", exact=True).click()
            expect(report).to_have_value(re.compile(re.escape(REVIEWED_TEXT)))
            revised_preview = download("studio-project-save", "studio-project-download", "professor-revised-preview.studio.json")
            assert combination(revised_preview) == original
            confirm.click()
            expect(report).to_have_value(re.compile(r"^ÜBERNOMMEN:"))
            saved = download("studio-project-save", "studio-project-download", "professor-ai.studio.json")
            reviewed_story, reviewed = combination(saved)
            reviewed_model = parse_story_document(reviewed_story)
            assert next(item for item in reviewed_model.dialogue_choices if item.id == CHOICE).requires_inventory == ("Notebook",)
            assert next(item for item in reviewed_model.dialogue_nodes if item.id == NODE).text == REVIEWED_TEXT
            assert reviewed.actors == original[1].actors and reviewed.costumes == original[1].costumes

            open_project(saved)
            native = page.get_by_role("tab", name="Native Interaktionsabläufe", exact=True)
            native.click()
            expect(native).to_have_attribute("aria-selected", "true")
            archive = download("native-game-export-button", "native-game-export-file", "adventure.zip")
            with ZipFile(archive) as linked:
                assert parse_document(linked.read("project.json").decode()) == reviewed
                hashes = {name: sha256(linked.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}

            # A story-only candidate can look solvable but breaks the native
            # Witness alternative. It must not be presented as ready to apply.
            open_project(saved)
            propose("Entferne das Foto.")
            expect(report).to_have_value(re.compile(r"Vorschlag nicht übernehmbar:[\s\S]*(?:Foto|Photo)"))
            expect(confirm).to_be_disabled()
            unchanged = download("studio-project-save", "studio-project-download", "professor-rejected.studio.json")
            assert combination(unchanged) == (reviewed_story, reviewed)
            (output / "browser-professor-ai-review.json").write_text(json.dumps({
                "passed": True, "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
                "archive_sha256": sha256(archive.read_bytes()).hexdigest(), "linked_sha256": hashes,
            }, indent=2) + "\n")
        except Exception:
            try:
                (output / "review-screen-report.txt").write_text(report.input_value(timeout=3000), encoding="utf-8")
                page.screenshot(path=str(output / "review-screen.png"), timeout=6000)
            except Exception:
                pass
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    if sys.argv[1] == "--serve":
        serve()
    else:
        run(Path(sys.argv[1]))
