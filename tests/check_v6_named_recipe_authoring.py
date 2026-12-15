"""Create and reuse a crafted result through the regular Lighthouse editor."""
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

from playwright.sync_api import expect, sync_playwright

from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_service import add_room_item, change_position
from adventure_studio.story_document import parse_story_document
from examples.build_lighthouse import EXAMPLE, author_project
from gradio_browser_v6_costume_preload import download


def choose(page, field, label):
    menu = page.locator("#" + field)
    menu.get_by_role("combobox").click()
    menu.get_by_role("option", name=re.compile(label)).click()


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    seed = output / "seed.studio.json"
    saved = output / "saved.studio.json"
    new_title, alternate_title = "Metallblech hergestellt.", "Blech auf anderem Weg."
    with TemporaryDirectory() as work:
        story, native = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    story = add_room_item(story, "Workshop", "ScrapMetal", "Metallstück", "Ein Rest Metall.", "pickup").story_json
    story = add_room_item(story, "Workshop", "SpareSolder", "Lötzinn", "Ein Stück Lötzinn.", "pickup").story_json
    # Leave the original passage at X280..296 clear; automatic placement
    # put the first test ingredient on top of that passage.
    story = change_position(story, "ScrapMetal", 153, 114).story_json
    story = change_position(story, "SpareSolder", 224, 114).story_json
    seed.write_text(canonical_studio_project(story, native))
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        for width, entry in ((1440, seed), (430, saved)):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            expect.set_options(timeout=60000)
            try:
                page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
                page.locator("#studio-project-file input[type=file]").set_input_files(str(entry))
                report = page.locator("#story-change-report textarea")
                expect(report).to_have_value("Gemeinsames Studio-Projekt geladen")
                if width == 430:
                    page.get_by_role("button", name="More tabs", exact=True).click()
                    page.get_by_role("button", name="Rätsel", exact=True).click()
                else:
                    page.get_by_role("tab", name="Rätsel", exact=True).click()

                def field(name):
                    return page.locator(f"#story-add-recipe-{name} textarea, #story-add-recipe-{name} input").first

                def accept():
                    page.locator("#story-add-recipe").click()
                    expect(report).to_have_value(re.compile("^VORSCHAU"))
                    page.get_by_role("button", name="Geprüfte Änderung jetzt übernehmen", exact=True).click()
                    expect(report).to_have_value(re.compile("^ÜBERNOMMEN"))

                if width == 1440:
                    field("title").fill(new_title)
                    choose(page, "story-add-recipe-first", "^Metallstück")
                    choose(page, "story-add-recipe-second", "^Lötzinn")
                    field("result-name").fill("Metallblech")
                    field("result-description").fill("Ein Blech.")
                    accept()
                    field("title").fill(alternate_title)
                    choose(page, "story-add-recipe-first", "^Draht")
                    choose(page, "story-add-recipe-second", "^Metallstück")
                    choose(page, "story-add-recipe-result-id", "^Metallblech")
                    expect(field("result-name")).to_be_hidden()
                    accept()
                    download(page, "studio-project-save", "studio-project-download", saved)
                choose(page, "story-recipe-select", r"^Draht.*Metallstück.*Metallblech")
                expect(page.locator("#story-recipe-result textarea")).to_have_value("Metallblech")
                expect(page.locator("#story-recipe-title textarea")).to_have_value(alternate_title)
                if width == 430:
                    page.get_by_role("button", name="More tabs", exact=True).click()
                    page.get_by_role("button", name="Native Interaktionsabläufe", exact=True).click()
                else:
                    page.get_by_role("tab", name="Native Interaktionsabläufe", exact=True).click()
                download(page, "native-game-export-button", "native-game-export-file", output / f"game-{width}.zip")
            except Exception:
                page.screenshot(path=str(output / f"failure-{width}.png"), timeout=10000)
                (output / f"failure-{width}.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.context.close()
        browser.close()
    assert (output / "game-1440.zip").read_bytes() == (output / "game-430.zip").read_bytes()
    raw, _ = parse_studio_project(saved.read_text())
    story_doc = parse_story_document(raw)
    result, = [item for item in story_doc.items if item.name == "Metallblech"]
    recipes = [r for r in story_doc.recipes if r.result_item_id == result.id]
    assert [r.ingredients for r in recipes] == [("ScrapMetal", "SpareSolder"), ("Wire", "ScrapMetal")]


if __name__ == "__main__":
    run(Path(sys.argv[1]))
