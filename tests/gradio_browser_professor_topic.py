"""Author a separate gated Professor topic through the ordinary dialogue editor."""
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
from examples.build_professor import EXAMPLE, author_project

TITLE = "Wie komme ich ins Labor?"
REPLY = "Vergleichen Sie die Nummer auf Seite drei mit der Archivkarte."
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

        def combination(path):
            story, native = parse_studio_project(path.read_text())
            return story, parse_document(compose_story_project(story, native))

        original = (initial_story, parse_document(compose_story_project(initial_story, initial_native)))
        confirm = page.get_by_role("button", name="Geprüfte Änderung jetzt übernehmen", exact=True)
        report = page.locator("#story-change-report textarea")
        try:
            open_project(source)
            page.get_by_role("tab", name="Dialogzeilen", exact=True).click()
            picker = page.locator("#story-dialogue-line-select")
            line = picker.get_by_role("combobox")
            greeting = "Assistant: Was kann ich fuer Sie tun?"
            if line.input_value() != greeting:
                line.click()
                picker.get_by_role("option", name=greeting, exact=True).click()
            expect(line).to_have_value(greeting)
            title_box = page.locator("#story-dialogue-topic-title input, #story-dialogue-topic-title textarea")
            opening_box = page.locator("#story-dialogue-topic-opening input, #story-dialogue-topic-opening textarea")
            provisional = "Laboreinlass"
            title_box.fill(provisional)
            page.locator("#story-dialogue-topic-opening input, #story-dialogue-topic-opening textarea").fill(REPLY)
            items = page.locator("#story-dialogue-topic-items")
            items.get_by_role("combobox").click()
            items.get_by_role("option", name="Notizbuch", exact=True).click()
            page.locator("#story-dialogue-topic-add").click()
            expect(report).to_have_value(re.compile(r"^VORSCHAU[\s\S]*Laboreinlass[\s\S]*Notebook"))
            preview = download("studio-project-save", "studio-project-download", "professor-preview.studio.json")
            assert combination(preview) == original
            confirm.click()
            expect(report).to_have_value(re.compile(r"^ÜBERNOMMEN:"))
            line.click()
            picker.get_by_role("option", name=f"Assistant: {REPLY[:48]}", exact=True).click()
            expect(title_box).to_have_value(provisional)
            expect(opening_box).to_have_value(REPLY)
            title_box.fill(TITLE)
            page.locator("#story-dialogue-topic-add").click()
            expect(report).to_have_value(re.compile(r"^VORSCHAU"))
            confirm.click()
            expect(report).to_have_value(re.compile(r"^ÜBERNOMMEN:"))
            # A second actor already has a linear greeting and a guarded
            # native alternative. Add a topic without throwing either away.
            line.click()
            picker.get_by_role("option", name="Archivist: Hier ist die Archivkarte.", exact=True).click()
            expect(title_box).to_have_value("")
            title_box.fill("Archivnotiz")
            opening_box.fill("Die Initialen stehen auf der Karte.")
            items.get_by_role("combobox").click()
            items.get_by_role("option", name="Archivkarte", exact=True).click()
            page.locator("#story-dialogue-topic-add").click()
            expect(report).to_have_value(re.compile(r"^VORSCHAU"))
            confirm.click()
            expect(report).to_have_value(re.compile(r"^ÜBERNOMMEN:"))
            saved = download("studio-project-save", "studio-project-download", "professor-topic.studio.json")
            reviewed_story, reviewed = combination(saved)
            reviewed_model = parse_story_document(reviewed_story)
            old_model = parse_story_document(initial_story)
            assert reviewed_model.dialogue_choices == old_model.dialogue_choices
            assert reviewed_model.dialogue_nodes[:-2] == old_model.dialogue_nodes
            topic, archivist_topic = reviewed_model.dialogues[-2:]
            assert archivist_topic.topic_title == "Archivnotiz"
            assert archivist_topic.requires_inventory == ("ArchiveCard",)
            assert topic.id != old_model.dialogues[0].id and topic.topic_title == TITLE
            assert topic.requires_inventory == ("Notebook",)
            assert reviewed_model.dialogue_nodes[-2].text == REPLY
            assert reviewed_model.dialogue_nodes[-1].text == "Die Initialen stehen auf der Karte."
            assert reviewed.actors == original[1].actors and reviewed.costumes == original[1].costumes

            open_project(saved)
            page.get_by_role("tab", name="Dialogzeilen", exact=True).click()
            line.click()
            picker.get_by_role("option", name=f"Assistant: {REPLY[:48]}", exact=True).click()
            expect(page.get_by_role("textbox", name="Sprechtext", exact=True)).to_have_value(REPLY)
            expect(title_box).to_have_value(TITLE)
            native = page.get_by_role("tab", name="Native Interaktionsabläufe", exact=True)
            native.click()
            expect(native).to_have_attribute("aria-selected", "true")
            archive = download("native-game-export-button", "native-game-export-file", "adventure.zip")
            with ZipFile(archive) as linked:
                assert parse_document(linked.read("project.json").decode()) == reviewed
                hashes = {name: sha256(linked.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}

            (output / "browser-professor-topic.json").write_text(json.dumps({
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
    run(Path(sys.argv[1]))
