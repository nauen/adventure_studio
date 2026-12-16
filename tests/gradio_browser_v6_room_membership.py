"""Author the live object-membership test through the ordinary condition form."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import sequence_choices
from gradio_browser_v6_costume_preload import download, open_project, select
from station_room_membership_scenario import membership_fixture, ROOM, PANEL, QUERY, TARGET

LINKED = "tentacle.000", "tentacle.001", "project.json"
CHOICE = "Control: Prueflampe: im aktuellen Raum geladen"


def run(output, author_only=False):
    output.mkdir(parents=True, exist_ok=True)
    story, raw, expected = membership_fixture()
    seed_path, saved, desktop, mobile = (
        output / name for name in ("seed.studio.json", "room-membership.studio.json", "desktop.zip", "adventure.zip")
    )
    seed_path.write_text(canonical_studio_project(story, raw))
    caption = next(label for label, identity in sequence_choices(expected)
                   if label.startswith(f"{ROOM} / {PANEL} / {QUERY}")
                   and identity.endswith(":loaded|1"))
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True,
                                    executable_path=os.environ.get("TEST_CHROME_PATH"),
                                    args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, path, archive in ((1440, seed_path, desktop), (430, saved, mobile)):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, path, width == 430)
                select(page, "native-hotspot", PANEL)
                selector = page.locator("#native-condition-object [role=combobox]")
                if width == 1440:
                    select(page, "native-condition-sequence", f"{ROOM} / {PANEL} / {QUERY} [sonst/immer]")
                    expect(page.locator("#native-condition-selection :is(input,textarea)")).to_have_value(
                        f"{ROOM} / {PANEL} / {QUERY}")
                    selector.click()
                    selector.fill(CHOICE)
                    selector.press("ArrowDown")
                    page.get_by_role("option", name=CHOICE, exact=True).click()
                    expect(selector).to_have_value(CHOICE)
                    page.locator("#native-condition-save").click()
                    expect(page.locator("#native-project-report :is(input,textarea)").first).to_have_value(
                        "Interaktionsablauf geändert und validiert")
                    download(page, "studio-project-save", "studio-project-download", saved)
                    current_story, actual = parse_studio_project(saved.read_text())
                    assert current_story == story and parse_document(actual) == parse_document(expected)
                select(page, "native-condition-sequence", caption)
                expect(selector).to_have_value(CHOICE)
                expect(page.locator("#native-condition-state input")).not_to_be_visible()
                bounds = selector.bounding_box()
                assert bounds and 0 <= bounds["x"] and bounds["x"] + bounds["width"] <= width + 1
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
    (output / "browser-room-membership.json").write_text(json.dumps({
        "passed": True, "reopen_width": 430, "linked_sha256": files,
        "archive_sha256": sha256(mobile.read_bytes()).hexdigest(),
        "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]), author_only="--author-only" in sys.argv[2:])
