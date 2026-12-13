"""Author and re-open a named bit condition in Station 7 background cues."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from adventure_studio.scumm_cue_condition import BRANCH_CUE_KIND, CONTINUE_CUE_KIND, BranchCue, ContinueCueIf
from adventure_studio.scumm_project import DelayStep, SetGameVariableStep, parse_document, puzzle_flag_reference
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step
from station_live_cue_condition_fixture import CUE, NEEDED, PANEL, REACHED, ROOM
from station_live_cue_branches_runtime import seed_branch_observers

MARK = "Siegel geprüft"
LOCK = "Wartung gesperrt"
YES = f"2 · Dann: Spielmarke {MARK} gesetzt"
NO = f"2 · Sonst: Spielmarke {MARK} gesetzt"


def seed_flags():
    story, raw = seed_branch_observers()
    for verb, label, name in (("Open", "Spielmarke setzen", MARK),
                               ("Close", "Spielmarke zurücksetzen", MARK),
                               ("Open", "Spielmarke zurücksetzen", LOCK)):
        raw = append_sequence_step(raw, ROOM, PANEL, verb, label, None, None, name, None)
    return story, raw


def verify(raw):
    [cue] = [row for row in parse_document(raw).room_cues if (row.room, row.label) == (ROOM, CUE)]
    assert cue.steps == (DelayStep(3), BranchCue(puzzle_flag_reference(MARK), "==", 1,
                        (SetGameVariableStep(NEEDED, 3), DelayStep(3)),
                        (SetGameVariableStep(NEEDED, 4), DelayStep(3))),
                        ContinueCueIf(puzzle_flag_reference(LOCK), "==", 0),
                        SetGameVariableStep(REACHED, 1))


def browser(output):
    from playwright.sync_api import expect, sync_playwright
    from check_v6_live_action_bar import download_game
    from gradio_browser_v6_costume_preload import download, open_project, select

    output.mkdir(parents=True, exist_ok=True)
    story, raw = seed_flags()
    baseline, saved, desktop, mobile = (
        output / name for name in ("seed.studio.json", "cue-puzzle-flags.studio.json",
                                  "desktop.zip", "adventure.zip")
    )
    baseline.write_text(canonical_studio_project(story, raw))
    with sync_playwright() as pw:
        app = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, entry, archive in ((1440, baseline, desktop), (430, saved, mobile)):
            page = app.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, entry, width == 430)
                select(page, "native-room", ROOM)
                select(page, "room-cue-select", CUE)
                picker = page.locator("#room-cue-step [role=combobox]")
                kind = page.locator("#room-cue-action [role=combobox]")
                status = page.locator("#room-cue-status textarea")
                value = page.locator("#room-cue-value input")
                target = page.locator("#room-cue-target [role=combobox]")
                switcher = page.locator("#room-cue-branch [role=combobox]")

                def pick_step(number):
                    picker.click()
                    page.locator("#room-cue-step").get_by_role(
                        "option", name=re.compile(rf"^{number}\. ")).click()

                def select_flag(text):
                    target.click()
                    target.fill(text)
                    target.press("ArrowDown")
                    page.locator("#room-cue-target").get_by_role("option", name=text, exact=True).click()
                    expect(target).to_have_value(text)

                def add():
                    page.locator("#room-cue-add").click()

                if width == 1440:
                    expect(switcher).to_be_hidden()
                    pick_step(2)
                    expect(kind).to_have_value("Spielvariable setzen")
                    select(page, "room-cue-action", BRANCH_CUE_KIND)
                    expect(page.locator("#room-cue-target")).to_contain_text("Wert oder Spielmarke prüfen")
                    select_flag(f"{MARK}: gesetzt")
                    for control in ("value", "source", "comparison"):
                        expect(page.locator(f"#room-cue-{control}")).to_be_hidden()
                    page.locator("#room-cue-replace").click()
                    expect(switcher).to_have_value("Hauptablauf")
                    expect(status).to_have_value("Aktionen gespeichert: 3 Schritte.")
                for arm, number in ((YES, 3), (NO, 4)):
                    select(page, "room-cue-branch", arm)
                    if width == 1440:
                        select(page, "room-cue-action", "Spielvariable setzen")
                        expect(page.locator("#room-cue-value")).to_contain_text("Neuer Wert")
                        value.fill(str(number))
                        value.press("Tab")
                        select(page, "room-cue-target", NEEDED)
                        expect(target).to_have_value(NEEDED)
                        add()
                        expect(status).to_have_value("Aktionen gespeichert: 1 Schritt.")
                        select(page, "room-cue-action", "Warten")
                        expect(page.locator("#room-cue-value")).to_contain_text("Sekunden")
                        value.fill("3")
                        value.press("Tab")
                        add()
                        expect(status).to_have_value("Aktionen gespeichert: 2 Schritte.")
                    pick_step(1)
                    expect(kind).to_have_value("Spielvariable setzen")
                    expect(value).to_have_value(str(number))
                    pick_step(2)
                    expect(kind).to_have_value("Warten")
                    expect(value).to_have_value("3")
                select(page, "room-cue-branch", "Hauptablauf")
                if width == 1440:
                    pick_step(3)
                    expect(kind).to_have_value("Spielvariable setzen")
                    expect(target).to_have_value(REACHED)
                    select(page, "room-cue-action", CONTINUE_CUE_KIND)
                    expect(page.locator("#room-cue-target")).to_contain_text("Wert oder Spielmarke prüfen")
                    select_flag(f"{LOCK}: nicht gesetzt")
                    expect(page.locator("#room-cue-value")).to_be_hidden()
                    page.locator("#room-cue-replace").click()
                    expect(status).to_have_value("Aktionen gespeichert: 3 Schritte.")
                pick_step(3)
                expect(kind).to_have_value(CONTINUE_CUE_KIND)
                expect(target).to_have_value(f"{LOCK}: nicht gesetzt")
                expect(page.locator("#room-cue-source")).to_be_hidden()
                if width == 1440:
                    select(page, "room-cue-action", "Spielvariable setzen")
                    expect(page.locator("#room-cue-value")).to_contain_text("Neuer Wert")
                    select(page, "room-cue-target", REACHED)
                    value.fill("1")
                    value.press("Tab")
                    add()
                    expect(status).to_have_value("Aktionen gespeichert: 4 Schritte.")
                pick_step(4)
                expect(kind).to_have_value("Spielvariable setzen")
                expect(target).to_have_value(REACHED)
                if width == 1440:
                    download(page, "studio-project-save", "studio-project-download", saved)
                    saved_story, saved_raw = parse_studio_project(saved.read_text())
                    assert saved_story == story
                    verify(saved_raw)
                download_game(page, archive)
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                raise
            finally:
                page.context.close()
        app.close()

    assert desktop.read_bytes() == mobile.read_bytes()
    with ZipFile(mobile) as bundle:
        verify(bundle.read("project.json").decode())
        hashes = {path: sha256(bundle.read(path)).hexdigest()
                  for path in ("project.json", "tentacle.000", "tentacle.001")}
    (output / "browser-cue-puzzle-flags.json").write_text(json.dumps({
        "reopen_width": 430, "linked_sha256": hashes, "archive_sha256": sha256(mobile.read_bytes()).hexdigest(),
        "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


if __name__ == "__main__":
    browser(Path(sys.argv[1]))
