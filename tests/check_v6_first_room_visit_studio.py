"""Author a one-time welcome with existing Studio actions, no project edits."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from adventure_studio.scumm_cue_condition import CONTINUE_CUE_KIND, ContinueCueIf
from adventure_studio.scumm_project import SetGameVariableStep, parse_document
from adventure_studio.scumm_room_notice import ROOM_NOTICE_KIND, RoomNoticeStep
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import edit_room_cue_action, save_room_cue
from examples.build_station import EXAMPLE, author_project

ROOM, NAME, FLAG, NOTICE = "Service", "Erste Ankunft", "ServiceBesucht", "FIRST ARRIVAL"
LINKED = "tentacle.000", "tentacle.001"


def verify(raw):
    [cue] = [row for row in parse_document(raw).room_cues if (row.room, row.label) == (ROOM, NAME)]
    assert cue.start_on_entry
    assert cue.steps == (ContinueCueIf(FLAG, "==", 0), SetGameVariableStep(FLAG, 1, relative=True),
                         RoomNoticeStep(NOTICE)), cue.steps


def browser(output, author_only=False):
    from playwright.sync_api import expect, sync_playwright
    from check_v6_live_action_bar import download_game
    from gradio_browser_v6_costume_preload import download, open_project, select

    output.mkdir(parents=True, exist_ok=True)
    seed, saved, desktop, mobile = (
        output / name for name in ("station.studio.json", "first-arrival.studio.json", "desktop.zip", "adventure.zip")
    )
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    # A dormant editor cue declares a shared variable, the same way a
    # story with existing actions does. It never writes during this replay.
    raw, dormant = save_room_cue(raw, ROOM, None, "Vorbereitung des Spielwerts")
    raw = edit_room_cue_action(raw, ROOM, dormant, "steps", "append",
                               kind="Spielvariable setzen", target_id="var:" + FLAG, amount=0)
    seed.write_text(canonical_studio_project(story, raw))
    def choose_kind(page, label):
        wrapper = page.locator("#room-cue-action")
        field = wrapper.get_by_role("combobox")
        field.click()
        field.press("Control+a")
        field.press_sequentially(label)
        wrapper.get_by_role("option", name=label, exact=True).click()
        expect(field).to_have_value(label)

    with sync_playwright() as pw:
        local = os.environ.get("STUDIO_TEST_CHROMIUM")
        launch = {"executable_path": local} if local else {"channel": "chrome"}
        app = pw.chromium.launch(**launch, headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=30000 if author_only else 60000)
        for width, entry, archive in ((1440, seed, desktop), (430, saved, mobile)):
            page = app.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(30000 if author_only else 60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, entry, width == 430)
                editor = page.locator("#room-cue-editor")
                status = page.locator("#room-cue-status textarea")
                if width == 1440:
                    editor.get_by_role("button", name="Neuer Ablauf", exact=True).click()
                    page.locator("#room-cue-name textarea").fill(NAME)
                    page.locator("#room-cue-trigger").get_by_role("radio", name="Beim Betreten").check()
                    page.locator("#room-cue-save").click()
                    expect(status).to_have_value("Hintergrundablauf gespeichert.")
                    expect(page.locator("#room-cue-select [role=combobox]")).to_have_value(NAME)

                    choose_kind(page, CONTINUE_CUE_KIND)
                    field = page.locator("#room-cue-target [role=combobox]")
                    expect(field).to_have_accessible_name("Wert prüfen")
                    select(page, "room-cue-target", FLAG)
                    expect(page.locator("#room-cue-value input")).to_have_value("0")
                    page.locator("#room-cue-add").click()
                    expect(status).to_have_value("Aktionen gespeichert: 1 Schritt.")

                    choose_kind(page, "Spielvariable ändern")
                    expect(field).to_have_accessible_name("Spielwert wählen oder Namen eingeben")
                    select(page, "room-cue-target", FLAG)
                    value = page.locator("#room-cue-value input")
                    value.fill("1")
                    value.press("Tab")
                    page.locator("#room-cue-add").click()
                    expect(status).to_have_value("Aktionen gespeichert: 2 Schritte.")

                    choose_kind(page, ROOM_NOTICE_KIND)
                    text = editor.get_by_role("textbox", name="Meldungstext")
                    expect(text).to_be_visible()
                    expect(page.locator("#room-cue-action [role=combobox]")).to_have_value(ROOM_NOTICE_KIND)
                    text.fill(NOTICE)
                    page.locator("#room-cue-add").click()
                    expect(status).to_have_value("Aktionen gespeichert: 3 Schritte.")
                    download(page, "studio-project-save", "studio-project-download", saved)
                    saved_story, saved_raw = parse_studio_project(saved.read_text())
                    assert saved_story == story
                    verify(saved_raw)
                else:
                    select(page, "room-cue-select", NAME)
                    expect(page.locator("#room-cue-trigger").get_by_role("radio", name="Beim Betreten")).to_be_checked()
                    page.locator("#room-cue-step [role=combobox]").click()
                    page.locator("#room-cue-step").get_by_role("option", name=re.compile(r"^1\.")).click()
                    expect(page.locator("#room-cue-action [role=combobox]")).to_have_value(CONTINUE_CUE_KIND)
                    expect(page.locator("#room-cue-target [role=combobox]")).to_have_value(FLAG)
                    expect(page.locator("#room-cue-value input")).to_have_value("0")
                if not author_only:
                    download_game(page, archive)
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                (output / f"chrome-{width}-aria.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.context.close()
        app.close()

    if author_only:
        return
    assert desktop.read_bytes() == mobile.read_bytes()
    with ZipFile(mobile) as bundle:
        verify(bundle.read("project.json").decode())
        hashes = {path: sha256(bundle.read(path)).hexdigest() for path in LINKED}
    (output / "browser-first-room-visit.json").write_text(json.dumps({
        "reopen_width": 430, "linked_sha256": hashes, "archive_sha256": sha256(mobile.read_bytes()).hexdigest(),
        "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


if __name__ == "__main__":
    browser(Path(sys.argv[1]), author_only="--author-only" in sys.argv[2:])
