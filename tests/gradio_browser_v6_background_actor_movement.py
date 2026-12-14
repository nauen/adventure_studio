"""Author the patrol steps in the existing room-cue editor, then reopen."""
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from adventure_studio.scumm_project import StopActorStep, WaitActorStep, WalkActorStep, parse_document
from adventure_studio.scumm_room_notice import ROOM_NOTICE_KIND, RoomNoticeStep
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import ROOM_CUE_START, ROOM_CUE_STOP, SOUND_EFFECT_KINDS, append_sequence_step, save_room_cue
from examples.build_station import EXAMPLE, author_project

ROOM, NAME, ROBOT, NOTICE = "Service", "Wartungsrunde", "SpeakerRobot", "Wartungsrunde fertig."


def run(output, *, export=True):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import download, open_project, select

    output.mkdir(parents=True, exist_ok=True)
    source, saved = (output / name for name in ("source.studio.json", "saved.studio.json"))
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    raw, cue = save_room_cue(raw, ROOM, None, NAME)
    for verb, kind in (("Close", ROOM_CUE_START), ("Open", ROOM_CUE_STOP)):
        raw = append_sequence_step(raw, ROOM, "StatusPanel", verb, kind, None, None, cue, None)
    source.write_text(canonical_studio_project(story, raw))
    robot = next(actor for actor in parse_document(raw).actors if actor.id == ROBOT)
    label = f"{robot.display_name or robot.id} ({robot.id})"
    with sync_playwright() as pw:
        launch = ({"executable_path": os.environ["CHROME_EXECUTABLE"]} if os.environ.get("CHROME_EXECUTABLE")
                  else {"channel": "chrome"})
        browser = pw.chromium.launch(**launch, headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, entry in ((1440, source), (430, saved)):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, entry, width == 430)
                select(page, "room-cue-select", NAME)
                root = page.locator("#room-cue-editor")
                x = root.get_by_role("spinbutton", name="Ziel X im Raum")
                y = root.get_by_role("spinbutton", name="Ziel Y im Raum")
                status = page.locator("#room-cue-status textarea, #room-cue-status input")
                if width == 1440:
                    select(page, "room-cue-action", "Actor laufen lassen")
                    select(page, "room-cue-target", label)
                    x.fill("56")
                    y.fill("137")
                    y.press("Tab")
                    page.locator("#room-cue-add").click()
                    expect(status).to_have_value("Aktionen gespeichert: 1 Schritt.")
                    select(page, "room-cue-action", "Auf Actor warten")
                    select(page, "room-cue-target", label)
                    page.locator("#room-cue-add").click()
                    expect(status).to_have_value("Aktionen gespeichert: 2 Schritte.")
                    select(page, "room-cue-action", ROOM_NOTICE_KIND)
                    page.locator("#room-cue-color textarea, #room-cue-color input").fill(NOTICE)
                    page.locator("#room-cue-add").click()
                    expect(status).to_have_value("Aktionen gespeichert: 3 Schritte.")
                    root.get_by_text("Beim Stoppen", exact=True).click()
                    expect(root.locator("#room-cue-action input")).to_have_value(SOUND_EFFECT_KINDS[0])
                    select(page, "room-cue-action", "Figur anhalten")
                    select(page, "room-cue-target", label)
                    page.locator("#room-cue-add").click()
                    expect(status).to_have_value("Aktionen gespeichert: 1 Schritt.")
                    select(page, "room-cue-step", f"1. Figur {ROBOT} anhalten")
                    expect(root.locator("#room-cue-target input")).to_have_value(label)
                    download(page, "studio-project-save", "studio-project-download", saved)
                else:
                    select(page, "room-cue-step", f"2. Auf Actor {ROBOT} warten")
                    select(page, "room-cue-step", f"1. Actor {ROBOT}: zu (56, 137) laufen lassen")
                    expect(x).to_have_value("56")
                    expect(y).to_have_value("137")
                    expect(page.locator("#room-cue-target input")).to_have_value(label)
                    bounds = x.bounding_box()
                    assert bounds and bounds["width"] >= 24 and 0 <= bounds["x"] < bounds["x"] + bounds["width"] <= width + 1
                    # Replacing from a freshly loaded editor must preserve both coordinates and the actor.
                    page.locator("#room-cue-replace").click()
                    expect(status).to_have_value("Aktionen gespeichert: 3 Schritte.")
                    download(page, "studio-project-save", "studio-project-download", output / "mobile.studio.json")
                    assert saved.read_bytes() == (output / "mobile.studio.json").read_bytes()
                if export:
                    download(page, "native-game-export-button", "native-game-export-file", output / f"{width}.zip")
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                (output / f"chrome-{width}-aria.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.context.close()
        browser.close()
    stored_story, stored_raw = parse_studio_project(saved.read_text())
    assert stored_story == story
    patrol = next(entry for entry in parse_document(stored_raw).room_cues if entry.id == cue and entry.room == ROOM)
    assert patrol.steps == (WalkActorStep(ROBOT, 56, 137), WaitActorStep(ROBOT), RoomNoticeStep(NOTICE))
    assert patrol.on_cancel == (StopActorStep(ROBOT),)
    if export:
        assert (output / "1440.zip").read_bytes() == (output / "430.zip").read_bytes()


if __name__ == "__main__":
    run(Path(sys.argv[1]), export=os.environ.get("CHECK_EDITOR_ONLY") != "1")
