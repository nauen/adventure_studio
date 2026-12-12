"""No unsupported or obsolete AI proposal can overwrite the loaded project."""

from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import compose_story_project
from adventure_studio.studio_service import change_position
from examples.build_lighthouse import EXAMPLE, author_project
from gradio_browser_review_ai_story import DISCARD, fixture_provider as accepted_fixture

INVALID = "Bitte diesen nicht unterstützten Testvorschlag prüfen."


def fixture_provider(system, user):
    if json.loads(user)["request"] == INVALID:
        return json.dumps({"operations": [{"op": "put", "kind": "unsupported", "entity": {"id": "NoChange"}}]})
    return accepted_fixture(system, user)


def run(output):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import download

    output.mkdir(parents=True, exist_ok=True)
    source, other = (output / name for name in ("source.studio.json", "new-version.studio.json"))
    with TemporaryDirectory() as work:
        source.write_text(author_project(EXAMPLE.read_text(), Path(work)))
    original = parse_studio_project(source.read_text())
    changed_story = change_position(original[0], "HarborNote", 113, 100).story_json
    assert changed_story != original[0]
    other.write_text(canonical_studio_project(changed_story, compose_story_project(changed_story, original[1])))
    approved = parse_studio_project(other.read_text())

    with sync_playwright() as pw:
        launch = ({"executable_path": os.environ["CHROME_EXECUTABLE"]} if os.environ.get("CHROME_EXECUTABLE")
                  else {"channel": "chrome"})
        engine = pw.chromium.launch(**launch, headless=True, args=["--no-sandbox"])
        page = engine.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
        page.set_default_timeout(60000)
        expect.set_options(timeout=60000)
        for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
            page.route(f"https://{host}/**", lambda route: route.abort())
        try:
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            file = page.locator("#studio-project-file input[type=file]")
            report = page.locator("#story-change-report textarea")

            def load(path):
                file.set_input_files(str(path))
                expect(report).to_have_value("Gemeinsames Studio-Projekt geladen")

            load(source)
            page.get_by_role("tab", name="KI-Story-Regie", exact=True).click()
            request = page.get_by_role("textbox", name="Was soll sich in der Story ändern?")
            create = page.get_by_role("button", name="Mit KI Vorschlag erstellen")
            confirm = page.get_by_role("button", name="Geprüfte Änderung jetzt übernehmen")
            discard = page.get_by_role("button", name="Geprüfte Änderung verwerfen")
            request.fill(INVALID)
            create.click()
            expect(page.get_by_text("Invalid entity kind", exact=True)).to_be_visible(timeout=12000)
            expect(confirm).to_be_disabled()
            expect(discard).to_be_disabled()
            invalid_saved = output / "after-rejection.studio.json"
            download(page, "studio-project-save", "studio-project-download", invalid_saved)
            assert parse_studio_project(invalid_saved.read_text()) == original

            request.fill(DISCARD)
            create.click()
            expect(report).to_have_value(re.compile(r"KI-VORSCHAU[\s\S]+item WorkshopKey"))
            expect(confirm).to_be_enabled()
            page.locator("#studio-project-file").get_by_role("button", name="Clear", exact=True).click()
            load(other)
            expect(confirm).to_be_disabled()
            expect(discard).to_be_disabled()
            latest = output / "after-reopening.studio.json"
            download(page, "studio-project-save", "studio-project-download", latest)
            assert parse_studio_project(latest.read_text()) == approved
            (output / "rejections.json").write_text(json.dumps({
                "unsupported_proposal_never_confirmable": True,
                "fresh_file_invalidates_previous_preview": True,
                "original_sha256": sha256(invalid_saved.read_bytes()).hexdigest(),
                "new_version_sha256": sha256(latest.read_bytes()).hexdigest(),
            }, indent=2) + "\n")
        except Exception:
            page.screenshot(path=str(output / "chrome-failure.png"), timeout=10000)
            (output / "chrome-aria.txt").write_text(page.locator("body").aria_snapshot())
            raise
        finally:
            page.close()
            engine.close()


if __name__ == "__main__":
    run(Path(sys.argv[1]))
