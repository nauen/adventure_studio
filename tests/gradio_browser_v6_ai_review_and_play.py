"""Normal Studio review and export with a deterministic offline provider."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from unittest.mock import patch
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import parse_document
from adventure_studio.story_document import parse_story_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import compose_story_project
from gradio_browser_v6_costume_preload import download
from test_v6_ai_review_and_play_contract import STORY, REQUEST, response

INVALID = "Für diese unvollständige Änderung keinen Vorschlag übernehmen."

FOG = "Nicht gewünschter Nebel am Hafen."

def offline_provider(system, user):
    if json.loads(user)["request"] == INVALID:
        return '{"operations":[]}'
    payload = json.loads(user)
    data = json.loads(response(system, user))
    scene = payload["story"]["story"]["scenes"][0]
    data["operations"].append({"op": "put", "kind": "scene",
                               "entity": {**scene, "description": FOG}})
    return json.dumps(data)


def serve():
    from adventure_studio.studio_gradio import main
    with patch("adventure_studio.ai_provider.generate_openai_operations", side_effect=offline_provider):
        main()


def check_project(path, required):
    story, _ = parse_studio_project(path.read_text())
    actual = parse_story_document(story)
    assert actual.puzzles[0].requires == (required,)
    assert all(scene.description != FOG for scene in actual.scenes)
    if required == "CopperKey":
        assert {obj.id for obj in actual.items} == {"Key", "CopperKey"}
        assert any(p.item_id == "CopperKey" and (p.x, p.y) == (205,106) for p in actual.placements)


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    source = output / "original.studio.json"
    initial = STORY.read_text()
    source.write_text(canonical_studio_project(initial, compose_story_project(initial)), encoding="utf-8")
    discarded = output / "discarded.studio.json"
    invalid = output / "invalid.studio.json"
    saved = output / "accepted.studio.json"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, path in ((1440, source), (430, saved)):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())

            def tab(name):
                pane = page.get_by_role("tab", name=name, exact=True)
                more = page.get_by_role("button", name="More tabs", exact=True)
                expect(pane.or_(more).first).to_be_visible(timeout=60000)
                if pane.is_visible():
                    pane.click()
                else:
                    more.click()
                    page.get_by_role("button", name=name, exact=True).click()
                expect(pane).to_have_attribute("aria-selected", "true")

            def propose(text, status):
                page.get_by_role("textbox", name="Was soll sich in der Story ändern?").fill(text)
                page.get_by_role("button", name="Mit KI Vorschlag erstellen", exact=True).click()
                expect(report).to_have_value(re.compile(status))

            def save(path, required):
                download(page, "studio-project-save", "studio-project-download", path)
                check_project(path, required)

            try:
                page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
                page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
                report = page.locator("#story-change-report textarea")
                expect(report).to_have_value("Gemeinsames Studio-Projekt geladen")
                if width == 1440:
                    tab("KI-Story-Regie")
                    propose(REQUEST, r"KI-VORSCHAU[\s\S]*Benötigt: Key → CopperKey[\s\S]*205, 106")
                    page.locator("#story-change-discard").click()
                    expect(report).to_have_value(re.compile("Vorschlag verworfen"))
                    save(discarded, "Key")

                    # An unchanged project has the same Gradio download URL.
                    # Open a fresh editor to observe a separate save after rejection.
                    page.reload(wait_until="domcontentloaded")
                    page.locator("#studio-project-file input[type=file]").set_input_files(str(source))
                    expect(report).to_have_value("Gemeinsames Studio-Projekt geladen")
                    tab("KI-Story-Regie")
                    propose(REQUEST, r"KI-VORSCHAU[\s\S]*Benötigt: Key → CopperKey")
                    propose(INVALID, r"Kein gültiger Vorschlag")
                    # An invalid follow-up must not leave the previous proposal armed.
                    page.locator("#story-change-confirm").click()
                    expect(page.get_by_text("Bitte zuerst eine Änderung prüfen", exact=True)).to_be_visible()
                    save(invalid, "Key")

                    propose(REQUEST, r"KI-VORSCHAU[\s\S]*Benötigt: Key → CopperKey")
                    choices = page.locator("#story-ai-selection")
                    fog = choices.get_by_role("checkbox", name=re.compile(r"Szene: Hafenhaus"))
                    expect(fog).to_be_checked()
                    expect(report).to_have_value(re.compile(FOG))
                    fog.uncheck()
                    page.locator("#story-change-confirm").click()
                    expect(page.get_by_text(
                        "Die Auswahl wurde geändert. Bitte vor der Übernahme erneut prüfen.", exact=True)).to_be_visible()
                    page.locator("#story-ai-recheck").click()
                    expect(report).to_have_value(re.compile(r"AUSWAHL NEU GEPRÜFT[\s\S]*CopperKey"))
                    expect(report).not_to_have_value(re.compile(FOG))
                    page.locator("#story-change-confirm").click()
                    expect(report).to_have_value(re.compile(r"ÜBERNOMMEN:[\s\S]*CopperKey"))
                    save(saved, "CopperKey")
                tab("Native Interaktionsabläufe")
                download(page, "native-game-export-button", "native-game-export-file", output / f"game-{width}.zip")
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                raise
            finally:
                page.context.close()
        browser.close()

    archive = output / "game-430.zip"
    assert archive.read_bytes() == (output / "game-1440.zip").read_bytes()
    with ZipFile(archive) as linked:
        story = parse_story_document(linked.read("story.json").decode())
        assert story.puzzles[0].requires == ("CopperKey",)
        doc = parse_document(linked.read("project.json").decode())
        harbor = next(r for r in doc.rooms if r.name == "Harbor")
        use_names = {rule.item_id for rule in harbor.use_rules}
        assert "CopperKey" in use_names and "Key" not in use_names
        assert {item.id for item in harbor.hotspots if item.pickup} == {"Key", "CopperKey"}
    (output / "browser-review-and-play.json").write_text(json.dumps({
        "passed": True, "provider_mode": "fixture",
        "accepted_archive_sha256": sha256(archive.read_bytes()).hexdigest(),
        "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
        "mobile_export_identical": True, "unchecked_scene_change_absent": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    if sys.argv[1] == "serve":
        serve()
    else:
        run(Path(sys.argv[1]))
