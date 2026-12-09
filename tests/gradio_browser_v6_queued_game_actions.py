"""Use the normal background editor to wait for or stop a game action."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from gradio_browser_v6_costume_preload import download, open_project, select
from queued_game_actions_scenario import LINKED, QUEUE_WAIT, QUEUE_STOP, WAIT, STOP, fixture


def run(output, author_only=False):
    output.mkdir(parents=True, exist_ok=True)
    story, raw, expected = fixture()
    seed, saved, desktop, mobile = (
        output / name for name in ("seed.studio.json", "queue.studio.json", "desktop.zip", "adventure.zip")
    )
    seed.write_text(canonical_studio_project(story, raw))
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True,
                                    executable_path=os.environ.get("TEST_CHROME_PATH"),
                                    args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, path, archive in ((1440, seed, desktop), (430, saved, mobile)):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, path, width == 430)
                for title, action, step_label in ((QUEUE_WAIT, WAIT, "2. "+WAIT), (QUEUE_STOP, STOP, "2. "+STOP)):
                    select(page, "room-cue-select", title)
                    expect(page.locator("#room-cue-name :is(input,textarea)").first).to_have_value(title)
                    expect(page.locator("#room-cue-step [role=combobox]")).to_have_value("")
                    if width == 1440:
                        select(page, "room-cue-step", "2. Warten: 1 s")
                        select(page, "room-cue-action", action)
                        expect(page.locator("#room-cue-value")).to_be_hidden()
                        page.locator("#room-cue-editor").get_by_role("button", name="Schritt ersetzen", exact=True).click()
                        expect(page.locator("#room-cue-status :is(input,textarea)")).to_have_value(
                            "Aktionen gespeichert: 3 Schritte.")
                    select(page, "room-cue-step", step_label)
                    expect(page.locator("#room-cue-action [role=combobox]")).to_have_value(action)
                if width == 1440:
                    download(page, "studio-project-save", "studio-project-download", saved)
                    actual_story, actual = parse_studio_project(saved.read_text())
                    assert actual_story == story and parse_document(actual) == parse_document(expected)
                if not author_only:
                    download(page, "native-game-export-button", "native-game-export-file", archive)
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                raise
            finally:
                page.context.close()
        browser.close()
    if author_only:
        return
    assert desktop.read_bytes() == mobile.read_bytes()
    with ZipFile(mobile) as linked:
        from adventure_studio.studio_sequences import compose_story_project
        assert parse_document(linked.read("project.json").decode()) == parse_document(
            compose_story_project(story, expected))
        files = {path: sha256(linked.read(path)).hexdigest() for path in LINKED}
    (output / "browser-queued-game-actions.json").write_text(json.dumps({
        "passed": True, "reopen_width": 430, "linked_sha256": files,
        "archive_sha256": sha256(mobile.read_bytes()).hexdigest(),
        "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]), author_only="--author-only" in sys.argv[2:])
