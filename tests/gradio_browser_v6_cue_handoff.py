"""Bind a terminal background handoff in the normal Station 7 authoring UI."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    CAPTURE_CUE_VALUE_KIND, ROOM_CUE_STOP, append_sequence_step, edit_room_cue_action, save_room_cue,
)
from gradio_browser_station_cue_capture import CUE_TITLE, PANEL, ROOM, fixture
from gradio_browser_v6_costume_preload import download, open_project, select

TARGET = "Auswertung"
LINKED = "tentacle.000", "tentacle.001", "project.json"


def seed():
    story, raw, source = fixture()
    raw, target = save_room_cue(raw, ROOM, None, TARGET)
    raw = edit_room_cue_action(raw, ROOM, target, "steps", "append", kind=CAPTURE_CUE_VALUE_KIND,
                               source="var:ProbeInput", target_id="var:ProbeResult")
    raw = append_sequence_step(raw, ROOM, PANEL, "LookAt", ROOM_CUE_STOP, None, None, source, None)
    return story, raw, source, target


def run(output, author_only=False):
    output.mkdir(parents=True, exist_ok=True)
    story, raw, source, target = seed()
    expected, _ = save_room_cue(raw, ROOM, source, CUE_TITLE, handoff_to=target)
    seed_path, saved, desktop, mobile = (
        output / name for name in ("seed.studio.json", "handoff.studio.json", "desktop.zip", "adventure.zip")
    )
    seed_path.write_text(canonical_studio_project(story, raw))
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
                select(page, "room-cue-select", CUE_TITLE)
                field = page.locator("#room-cue-handoff [role=combobox]")
                if width == 1440:
                    expect(field).to_have_value("Ablauf endet hier")
                    select(page, "room-cue-handoff", TARGET)
                    page.locator("#room-cue-save").click()
                    expect(page.locator("#room-cue-status :is(input,textarea)")).to_have_value(
                        "Hintergrundablauf gespeichert.")
                    download(page, "studio-project-save", "studio-project-download", saved)
                    current_story, actual = parse_studio_project(saved.read_text())
                    assert current_story == story and parse_document(actual) == parse_document(expected)
                expect(field).to_have_value(TARGET)
                bounds = field.bounding_box()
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
    (output / "browser-cue-handoff.json").write_text(json.dumps({
        "passed": True, "reopen_width": 430, "linked_sha256": files,
        "archive_sha256": sha256(mobile.read_bytes()).hexdigest(),
        "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]), author_only="--author-only" in sys.argv[2:])
