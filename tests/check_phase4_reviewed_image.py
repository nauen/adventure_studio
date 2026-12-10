"""Pending E2E contract: approve a local picture through the normal Studio tab."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from unittest.mock import patch
from zipfile import ZipFile

from adventure_studio.scumm_project import parse_document
from adventure_studio.story_document import parse_story_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import compose_story_project
from phase4_reviewed_image_fixture import assert_native_picture, pixels, png, provider
from test_v6_ai_review_and_play_contract import REQUEST, STORY


def assert_saved(story, native):
    assert parse_story_document(story).puzzles[0].requires == ("CopperKey",)
    harbor = next(r for r in parse_document(native).rooms if r.name == "Harbor")
    key = next(h for h in harbor.hotspots if h.id == "CopperKey")
    assert key.authored_sprite
    assert key.sprite_pixels == pixels(key.width, key.height)


def serve():
    from adventure_studio.studio_gradio import main
    with patch("adventure_studio.ai_provider.generate_openai_operations", side_effect=provider):
        main()


def browser(output):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import download

    output.mkdir(parents=True, exist_ok=True)
    source = output / "original.studio.json"
    initial = STORY.read_text()
    source.write_text(canonical_studio_project(initial, compose_story_project(initial)))
    photo = output / "local-object.png"
    photo.write_bytes(png())
    accepted = output / "accepted.studio.json"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, path in ((1440, source), (430, accepted)):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())

            def tab(label):
                button = page.get_by_role("tab", name=label, exact=True)
                more = page.get_by_role("button", name="More tabs", exact=True)
                expect(button.or_(more).first).to_be_visible()
                if button.is_visible():
                    button.click()
                else:
                    more.click()
                    page.get_by_role("button", name=label, exact=True).click()
                expect(button).to_have_attribute("aria-selected", "true")

            try:
                page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
                page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
                report = page.locator("#story-change-report textarea")
                expect(report).to_have_value("Gemeinsames Studio-Projekt geladen")
                if width == 1440:
                    tab("KI-Story-Regie")
                    page.locator("#story-ai-object-image input[type=file]").set_input_files(str(photo))
                    page.get_by_role("textbox", name="Was soll sich in der Story ändern?").fill(REQUEST)
                    page.get_by_role("button", name="Mit KI Vorschlag erstellen", exact=True).click()
                    expect(report).to_have_value(re.compile(r"KI-VORSCHAU[\s\S]*CopperKey"))
                    picture_change = page.locator("#story-ai-selection").get_by_role(
                        "checkbox", name=re.compile(r"Objektbild: Kupferschluessel"))
                    expect(picture_change).to_be_checked()
                    picture_change.uncheck()
                    page.locator("#story-change-confirm").click()
                    expect(page.get_by_text(
                        "Die Auswahl wurde geändert. Bitte vor der Übernahme erneut prüfen.", exact=True)).to_be_visible()
                    page.locator("#story-ai-recheck").click()
                    expect(report).to_have_value(re.compile(r"AUSWAHL NEU GEPRÜFT"))
                    expect(report).not_to_have_value(re.compile(r"AUSWAHL NEU GEPRÜFT[\s\S]*Objektbild"))
                    picture_change.check()
                    page.locator("#story-ai-recheck").click()
                    expect(report).to_have_value(re.compile(r"AUSWAHL NEU GEPRÜFT[\s\S]*Objektbild"))
                    page.locator("#story-change-confirm").click()
                    expect(report).to_have_value(re.compile(r"ÜBERNOMMEN:[\s\S]*CopperKey"))
                    download(page, "studio-project-save", "studio-project-download", accepted)
                    assert_saved(*parse_studio_project(accepted.read_text()))
                tab("Native Interaktionsabläufe")
                download(page, "native-game-export-button", "native-game-export-file", output / f"game-{width}.zip")
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                raise
            finally:
                page.context.close()
        browser.close()
    game = output / "game-1440.zip"
    assert game.read_bytes() == (output / "game-430.zip").read_bytes()
    with ZipFile(game) as content:
        assert_saved(content.read("story.json").decode(), content.read("project.json").decode())
    (output / "browser-review-and-play.json").write_text(json.dumps({
        "passed": True, "provider_mode": "fixture",
        "accepted_archive_sha256": sha256(game.read_bytes()).hexdigest(),
        "saved_sha256": sha256(accepted.read_bytes()).hexdigest(),
        "mobile_export_identical": True, "unchecked_image_required_recheck": True,
    }, indent=2) + "\n")


def native(authored, output):
    from replay_v6_ai_review_and_play import verify

    verify(authored, output)
    assert_native_picture(output)
    proof = json.loads((output / "native-review-and-play.json").read_text())
    (output / "native-reviewed-image.json").write_text(json.dumps({
        **proof, "selected_image_seen_on_ground": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    if sys.argv[1] == "serve":
        serve()
    elif sys.argv[1] == "native":
        native(*map(Path, sys.argv[2:4]))
    else:
        browser(Path(sys.argv[1]))
