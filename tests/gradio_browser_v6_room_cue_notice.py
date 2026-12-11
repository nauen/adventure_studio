"""Author the actual text in the existing background-cue editor."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from adventure_studio.scumm_project import DelayStep, parse_document
from adventure_studio.scumm_room_notice import ROOM_NOTICE_KIND, RoomNoticeStep
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    ROOM_CUE_START, ROOM_CUE_STOP, append_sequence_step, edit_room_cue_action, save_room_cue,
)
from examples.build_station import EXAMPLE, author_project

ROOM, NAME, WARNING = "Service", "Wartungshinweis", "Hauptleitung noch nicht bereit."


def seed():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    raw, cue = save_room_cue(raw, ROOM, None, NAME)
    raw = edit_room_cue_action(raw, ROOM, cue, "steps", "append", kind="Warten", amount=3)
    raw = append_sequence_step(raw, ROOM, "StatusPanel", "Open", ROOM_CUE_START, None, None, cue, None)
    raw = append_sequence_step(raw, ROOM, "StatusPanel", "Close", ROOM_CUE_STOP, None, None, cue, None)
    return story, raw


def run(output):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import download, open_project, select

    output.mkdir(parents=True, exist_ok=True)
    source, saved = (output / name for name in ("source.studio.json", "saved.studio.json"))
    story, raw = seed()
    source.write_text(canonical_studio_project(story, raw))
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, entry in ((1440, source), (430, saved)):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, entry, width == 430)
                select(page, "room-cue-select", NAME)
                text = page.locator("#room-cue-color textarea, #room-cue-color input")
                if width == 1440:
                    select(page, "room-cue-action", ROOM_NOTICE_KIND)
                    text.fill(WARNING)
                    page.locator("#room-cue-add").click()
                    expect(page.locator("#room-cue-status textarea, #room-cue-status input")).to_have_value(
                        "Aktionen gespeichert: 2 Schritte.")
                    download(page, "studio-project-save", "studio-project-download", saved)
                    stored_story, stored_raw = parse_studio_project(saved.read_text())
                    assert stored_story == story
                    cue, = parse_document(stored_raw).room_cues
                    assert cue.steps == (DelayStep(3), RoomNoticeStep(WARNING))
                    assert not cue.on_cancel
                else:
                    select(page, "room-cue-step", f"2. Raummeldung: {WARNING}")
                    expect(text).to_have_value(WARNING)
                download(page, "native-game-export-button", "native-game-export-file", output / f"{width}.zip")
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                (output / f"chrome-{width}-aria.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.context.close()
        browser.close()
    assert (output / "1440.zip").read_bytes() == (output / "430.zip").read_bytes()


if __name__ == "__main__":
    run(Path(sys.argv[1]))
