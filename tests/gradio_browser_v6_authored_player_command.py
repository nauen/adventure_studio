"""Author a real player action in the normal Studio background editor."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_queued_game_actions import AUTHORED_PLAYER_COMMAND_KIND, AUTHORED_PLAYER_VERBS
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import compose_story_project, edit_room_cue_action
from gradio_browser_v6_costume_preload import download, open_project, select
from queued_game_actions_scenario import LINKED
from station_authored_player_command_scenario import CUE_TITLE, PLAYER_VERB, ROOM, TARGET, seed


def run(output, author_only=False):
    output.mkdir(parents=True, exist_ok=True)
    story, raw, cue = seed()
    document = parse_document(raw)
    room = next(item for item in document.rooms if item.name == ROOM)
    target = next(item for item in room.hotspots if item.id == TARGET)
    target_label = f"{target.label} ({TARGET})"
    verb_label = AUTHORED_PLAYER_VERBS[PLAYER_VERB]
    step_label = f"3. {verb_label}: {TARGET} (Spieleraktion)"
    expected = edit_room_cue_action(raw, ROOM, cue, "steps", "append", kind=AUTHORED_PLAYER_COMMAND_KIND,
                                    source=PLAYER_VERB, target_id=TARGET)
    original, saved, desktop, mobile = (
        output / name for name in ("seed.studio.json", "command.studio.json", "desktop.zip", "adventure.zip")
    )
    original.write_text(canonical_studio_project(story, raw))
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True,
                                    executable_path=os.environ.get("TEST_CHROME_PATH"),
                                    args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, project, archive in ((1440, original, desktop), (430, saved, mobile)):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, project, width == 430)
                select(page, "room-cue-select", CUE_TITLE)
                expect(page.locator("#room-cue-name :is(input,textarea)").first).to_have_value(CUE_TITLE)
                if width == 1440:
                    select(page, "room-cue-action", AUTHORED_PLAYER_COMMAND_KIND)
                    select(page, "room-cue-target", target_label)
                    select(page, "room-cue-source", verb_label)
                    page.locator("#room-cue-add").click()
                    expect(page.locator("#room-cue-status :is(input,textarea)")).to_have_value(
                        "Aktionen gespeichert: 3 Schritte.")
                select(page, "room-cue-step", step_label)
                for element, value in (("action", AUTHORED_PLAYER_COMMAND_KIND), ("source", verb_label),
                                       ("target", target_label)):
                    control = page.locator(f"#room-cue-{element} [role=combobox]")
                    expect(control).to_have_value(value)
                    assert control.evaluate("(el) => {const r=el.getBoundingClientRect(); "
                                            "return r.width >= 44 && r.right <= innerWidth && r.left >= 0;}")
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
        assert parse_document(linked.read("project.json").decode()) == parse_document(compose_story_project(story, expected))
        files = {path: sha256(linked.read(path)).hexdigest() for path in LINKED}
    (output / "browser-authored-player-command.json").write_text(json.dumps({
        "passed": True, "reopen_width": 430, "linked_sha256": files,
        "archive_sha256": sha256(mobile.read_bytes()).hexdigest(),
        "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]), author_only="--author-only" in sys.argv[2:])
