"""Exercise the actual Studio review, project save/reopen, and game download."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.studio_project import parse_studio_project
from adventure_studio.story_document import build_story_document, canonical_story_json, parse_story_document
from gradio_browser_v6_costume_preload import download
from studio_browser_tabs import select_studio_tab
from test_studio_ai_review import SAMPLE, payload


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    seed = output / "start.story.json"
    seed.write_text(SAMPLE, encoding="utf-8")
    initial = canonical_story_json(parse_story_document(SAMPLE))
    before = output / "preview-only.studio.json"
    after = output / "reviewed.studio.json"
    exported = output / "adventure.zip"
    expect.set_options(timeout=60000)

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
        page.set_default_timeout(60000)
        page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
        page.locator("#studio-story-file input[type=file]").set_input_files(str(seed))
        expect(page.locator("#story-change-report textarea")).to_have_value(re.compile("Story erfolgreich geladen"))
        select_studio_tab(page, "KI-Story-Regie")
        result = page.locator("#story-ai-result textarea")
        try:
            page.get_by_text("Für andere KI-Anbieter: JSON-Operationen importieren", exact=True).click()
            page.get_by_role("textbox", name="Deklarative Operations-JSON").fill(json.dumps(payload()))
            page.get_by_role("button", name="JSON-Vorschlag deterministisch prüfen").click()
            expect(result).to_have_value(re.compile("Noch nichts übernommen"))
            download(page, "studio-project-save", "studio-project-download", before)
            assert parse_studio_project(before.read_text())[0] == initial

            grid = page.locator("#story-ai-selection")
            for label in ("item · Key", "item · Badge", "puzzle · OpenCellar",
                          "puzzle · OpenArchive", "placement · Badge"):
                grid.get_by_role("checkbox", name=f"Anlegen/Ändern: {label}", exact=True).check()
            expect(grid.get_by_role("checkbox", name=re.compile("scene · Archive"))).not_to_be_checked()
            page.get_by_text("Ein vorgeschlagenes Feld bearbeiten", exact=True).click()
            from gradio_browser_v6_costume_preload import select
            select(page, "story-ai-entry", "Anlegen/Ändern: placement · Badge")
            select(page, "story-ai-field", "x")
            # Keep the new pickup within the authored wide Harbor camera view.
            editor = page.locator("#story-ai-value textarea, #story-ai-value input")
            expect(editor).to_have_value("374")
            editor.fill("386")
            editor.press("Tab")
            expect(editor).to_have_value("386")
            page.get_by_role("button", name="Feldwert im Entwurf ändern").click()
            expect(result).to_have_value(re.compile("Entwurf geändert"))
            page.get_by_role("button", name="Auswahl prüfen", exact=True).click()
            expect(result).to_have_value(re.compile(r"NOCH NICHT ÜBERNOMMEN[\s\S]*x: — → 386"))
            page.get_by_role("button", name="Geprüfte Auswahl übernehmen").click()
            expect(result).to_have_value("Auswahl übernommen.")
            download(page, "studio-project-save", "studio-project-download", after)
        except Exception:
            page.screenshot(path=str(output / "review-failure.png"), timeout=8000)
            raise
        finally:
            page.context.close()

        page = browser.new_page(viewport={"width": 430, "height": 900}, accept_downloads=True)
        page.set_default_timeout(60000)
        try:
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(after))
            expect(page.locator("#story-change-report textarea")).to_have_value("Gemeinsames Studio-Projekt geladen")
            page.get_by_text("Spielbares SCUMM-ZIP erzeugen (experimentell)", exact=True).click()
            download(page, "studio-story-game-export", "studio-story-game-download", exported)
        except Exception:
            page.screenshot(path=str(output / "export-failure.png"), timeout=8000)
            raise
        finally:
            page.context.close()
        browser.close()

    game = output / "game"
    game.mkdir()
    with ZipFile(exported) as bundle:
        linked_story = bundle.read("story.json").decode()
        names = ("tentacle.000", "tentacle.001")
        for name in names:
            (game / name).write_bytes(bundle.read(name))
    assert linked_story == parse_studio_project(after.read_text())[0]
    story = json.loads(linked_story)["story"]
    original = json.loads(initial)["story"]
    assert story["scenes"] == original["scenes"]
    items, puzzles = ({record["id"]: record for record in story[key]} for key in ("items", "puzzles"))
    assert [items[name]["scene_id"] for name in ("Badge", "Key")] == ["Harbor", "Cellar"]
    assert [puzzles[name]["requires"] for name in ("OpenCellar", "OpenArchive")] == [["Badge"], ["Key"]]
    badge = next(p for p in story["placements"] if p["item_id"] == "Badge")
    assert [badge["x"], badge["y"]] == [386, 108]
    # The replay metadata is generated from the exact Story inside the archive.
    # No second link/build and no modification to the browser's executable files.
    staging = output / "replay-metadata"
    build_story_document(linked_story, staging)
    [goal] = staging.rglob("game-goal.json")
    (game / goal.name).write_bytes(goal.read_bytes())
    assert [step["item_id"] for step in json.loads(goal.read_text())["fixture_route"]] == ["Badge", "Key"]
    (output / "browser-review.json").write_text(json.dumps({
        "passed": True, "selected_route": ["Badge", "Key"],
        "badge_xy": [386, 108],
        "linked_sha256": {name: sha256((game / name).read_bytes()).hexdigest() for name in names},
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
