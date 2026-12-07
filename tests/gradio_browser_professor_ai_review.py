"""Phase-4 acceptance draft: use the real prompt, review, save and export controls."""
import json
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from PIL import Image, ImageChops
from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_preview import native_background_image
from adventure_studio.story_document import parse_story_document
from adventure_studio.studio_sequences import compose_story_project
from test_professor_ai_review_path import (
    CHOICE, EXAMPLE, MODEL_TEXT, NODE, REQUEST, REVIEWED_TEXT, author_project, operations,
)


BACKGROUND_REQUEST = REQUEST + " Verwende dabei das bereitgestellte Bürobild."


def office_image(document):
    office = next(room for room in document.rooms if room.name == "Office")
    return native_background_image(office)


def serve():
    """Only substitute the external response; no Studio or browser shortcut."""
    from unittest.mock import patch
    from adventure_studio.studio_gradio import main

    def fake_provider(_system, payload):
        contents = json.loads(payload)
        request = contents["request"]
        if request == REQUEST:
            return operations()
        if request == BACKGROUND_REQUEST:
            assert set(contents) == {"story", "request", "available_background"}
            asset = contents["available_background"]
            assert set(asset) == {"target_id", "source_id", "digest"} and asset["target_id"] == "Office"
            draft = json.loads(operations())
            draft["operations"].append({"op": "put", "kind": "asset", "entity": {
                "id": "OfficeNight", "target_kind": "scene", "asset_kind": "background", **asset,
            }})
            return json.dumps(draft)
        if request == "Entferne das Foto.":
            return json.dumps({"operations": [
                {"op": "delete", "kind": "placement", "id": "Photo"},
                {"op": "delete", "kind": "item", "id": "Photo"},
            ]})
        raise AssertionError(f"Unplanned coverage request: {request!r}")

    with patch("adventure_studio.ai_provider.generate_openai_operations", fake_provider):
        main()


def run(output, *, background=False):
    output.mkdir(parents=True, exist_ok=True)
    source = output / "professor-original.studio.json"
    with TemporaryDirectory() as work:
        source.write_text(author_project(EXAMPLE.read_text(), Path(work)), encoding="utf-8")
    initial_story, initial_native = parse_studio_project(source.read_text())
    candidates = []
    if background:
        original_image = office_image(parse_document(initial_native))
        for color in ((25, 29, 68), (72, 81, 102)):
            candidate = original_image.copy()
            candidate.paste(color, (16, 8, 48, 40))
            out = BytesIO()
            candidate.save(out, "PNG")
            candidates.append({"name": "Office.png", "mimeType": "image/png", "buffer": out.getvalue()})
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

        def propose(text, candidate=None):
            page.get_by_role("tab", name="KI-Story-Regie", exact=True).click()
            if candidate is not None:
                picker = page.locator("#ai-background-room [role=combobox]")
                picker.click()
                # Wait until this exact menu has been painted. This large
                # editor can defer the menu compositor in hosted Chrome.
                expect(picker).to_have_attribute("aria-expanded", "true")
                page.screenshot(path=str(output / "professor-office-menu.png"))
                point = page.wait_for_function("""() => {
                    const picker = document.querySelector('#ai-background-room [role=combobox]');
                    const menu = document.getElementById(picker?.getAttribute('aria-controls'));
                    const option = [...(menu?.querySelectorAll('[role=option]') ?? [])]
                        .find(node => (node.getAttribute('aria-label') || node.textContent).trim() === 'Office');
                    if (!option || !option.getClientRects().length) return false;
                    option.scrollIntoView({block: 'nearest'});
                    const rect = option.getBoundingClientRect();
                    const x = rect.x + rect.width / 2, y = rect.y + rect.height / 2;
                    return option.contains(document.elementFromPoint(x, y)) ? [x, y] : false;
                }""", timeout=14000).json_value()
                page.mouse.click(*point)
                expect(picker).to_have_value("Office")
                upload(candidate)
            page.get_by_role("textbox", name="Was soll sich in der Story ändern?").fill(text)
            page.get_by_role("button", name="Mit KI Vorschlag erstellen", exact=True).click()

        def upload(candidate):
            upload = page.locator("#ai-background-upload")
            remove = upload.get_by_role("button", name="Clear", exact=True)
            if remove.is_visible():
                remove.click()
                expect(remove).to_have_count(0)
            upload.locator("input[type=file]").set_input_files(candidate)
            expect(remove).to_be_visible(timeout=60000)
            expect(upload.get_by_role("cell", name="Office.png", exact=True)).to_be_visible()

        def combination(path):
            story, native = parse_studio_project(path.read_text())
            return story, parse_document(compose_story_project(story, native))

        original = (initial_story, parse_document(compose_story_project(initial_story, initial_native)))
        confirm = page.get_by_role("button", name="Geprüfte Änderung jetzt übernehmen", exact=True)
        report = page.locator("#story-change-report textarea")
        try:
            open_project(source)
            propose(BACKGROUND_REQUEST if background else REQUEST, candidates[0] if background else None)
            expect(report).to_have_value(re.compile(r"KI-VORSCHAU"))
            for phrase in ("Assistentin", "Notizbuch", "Wie komme ich ins Labor?", MODEL_TEXT):
                expect(report).to_have_value(re.compile(re.escape(phrase)))
            reject = page.get_by_role("button", name="Vorschlag verwerfen", exact=True)
            reject.click()
            expect(report).to_have_value(re.compile(r"Vorschlag verworfen"))
            expect(confirm).to_be_disabled()
            propose(BACKGROUND_REQUEST if background else REQUEST)
            expect(report).to_have_value(re.compile(r"KI-VORSCHAU"))
            line = page.get_by_role("textbox", name="Text dieser vorgeschlagenen Zeile")
            expect(line).to_have_value(MODEL_TEXT)
            line.fill(REVIEWED_TEXT)
            page.get_by_role("button", name="Geänderte Zeile erneut prüfen", exact=True).click()
            expect(report).to_have_value(re.compile(re.escape(REVIEWED_TEXT)))
            if not background:
                revised_preview = download("studio-project-save", "studio-project-download",
                                           "professor-revised-preview.studio.json")
                assert combination(revised_preview) == original
            if background:
                expect(page.locator("#ai-background-before img").first).to_be_visible()
                expect(page.locator("#ai-background-after img").first).to_be_visible()
                page.screenshot(path=str(output / "professor-background-before-after.png"))
                upload(candidates[1])
                expect(page.locator("#ai-background-status")).to_contain_text("nicht mehr gültig")
                confirm.click()
                expect(page.get_by_text("Das Bild stimmt nicht mit der freigegebenen Vorschau überein",
                                        exact=True)).to_be_visible()
                unchanged_background = download("studio-project-save", "studio-project-download",
                                                "professor-after-rejected-upload.studio.json")
                assert unchanged_background.read_bytes() == source.read_bytes()
                assert combination(unchanged_background) == original
                upload(candidates[0])
                expect(page.locator("#ai-background-status")).to_contain_text("angezeigte Vorschau")
            confirm.click()
            expect(report).to_have_value(re.compile(r"^ÜBERNOMMEN:"))
            saved = download("studio-project-save", "studio-project-download", "professor-ai.studio.json")
            reviewed_story, reviewed = combination(saved)
            reviewed_model = parse_story_document(reviewed_story)
            assert next(item for item in reviewed_model.dialogue_choices if item.id == CHOICE).requires_inventory == ("Notebook",)
            assert next(item for item in reviewed_model.dialogue_nodes if item.id == NODE).text == REVIEWED_TEXT
            assert reviewed.actors == original[1].actors and reviewed.costumes == original[1].costumes
            if background:
                result = office_image(reviewed)
                assert ImageChops.difference(original_image, result).getbbox() == (16, 8, 48, 40)
                assert result.getpixel((16, 8)) == (25, 29, 68)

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
                "passed": True, "reviewed_background": background,
                "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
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
        run(Path(sys.argv[1]), background="--background" in sys.argv[2:])
