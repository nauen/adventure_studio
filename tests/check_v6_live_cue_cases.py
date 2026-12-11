"""Author and re-open multiple cases of a live Station cue through Studio."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from adventure_studio.scumm_cue_cases import CASES_CUE_KIND, CueCase, CueCases
from adventure_studio.scumm_project import DelayStep, SetGameVariableStep, parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from station_live_cue_condition_fixture import CUE, CURRENT, NEEDED, REACHED, ROOM
from station_live_cue_cases_runtime import LEAD, seed_case_observers

ARMS = ((f"2 · Bei 1: {CURRENT}", 3), (f"2 · Bei 2: {CURRENT}", 4),
        (f"2 · Bei 3: {CURRENT}", None), (f"2 · Sonst: {CURRENT}", 5))


def verify(raw):
    [cue] = [row for row in parse_document(raw).room_cues if (row.room, row.label) == (ROOM, CUE)]
    def arm(value):
        extra = (SetGameVariableStep(CURRENT, 2),) if value == 3 else ()
        return (SetGameVariableStep(NEEDED, value), *extra, DelayStep(3))
    assert cue.steps == (DelayStep(LEAD), CueCases(CURRENT,
                        (CueCase(1, arm(3)), CueCase(2, arm(4)), CueCase(3, ())), arm(5)),
                        SetGameVariableStep(REACHED, 1))


def browser(output):
    from playwright.sync_api import expect, sync_playwright
    from check_v6_live_action_bar import download_game
    from gradio_browser_v6_costume_preload import download, open_project, select

    output.mkdir(parents=True, exist_ok=True)
    story, raw = seed_case_observers()
    baseline, saved, desktop, mobile = (
        output / name for name in ("seed.studio.json", "live-cue-cases.studio.json",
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

                def add():
                    page.locator("#room-cue-add").click()

                if width == 1440:
                    expect(switcher).to_be_hidden()
                    pick_step(2)
                    expect(kind).to_have_value("Spielvariable setzen")
                    select(page, "room-cue-action", CASES_CUE_KIND)
                    fall_values = page.get_by_role("textbox", name="Fallwerte, durch Kommas getrennt", exact=True)
                    expect(fall_values).to_be_visible()
                    fall_values.fill("1, 2, 3")
                    select(page, "room-cue-target", CURRENT)
                    page.locator("#room-cue-replace").click()
                    expect(switcher).to_have_value("Hauptablauf")
                    expect(status).to_have_value("Aktionen gespeichert: 3 Schritte.")
                for arm, number in ARMS:
                    select(page, "room-cue-branch", arm)
                    if number is None:
                        expect(picker).to_have_value("")
                        continue
                    if width == 1440:
                        select(page, "room-cue-action", "Spielvariable setzen")
                        expect(page.locator("#room-cue-value")).to_contain_text("Neuer Wert")
                        value.fill(str(number))
                        value.press("Tab")
                        select(page, "room-cue-target", NEEDED)
                        expect(target).to_have_value(NEEDED)
                        add()
                        expect(status).to_have_value("Aktionen gespeichert: 1 Schritt.")
                        if number == 3:
                            value.fill("2")
                            value.press("Tab")
                            select(page, "room-cue-target", CURRENT)
                            add()
                            expect(status).to_have_value("Aktionen gespeichert: 2 Schritte.")
                        select(page, "room-cue-action", "Warten")
                        expect(page.locator("#room-cue-value")).to_contain_text("Sekunden")
                        value.fill("3")
                        value.press("Tab")
                        add()
                        expect(status).to_have_value(
                            f"Aktionen gespeichert: {3 if number == 3 else 2} Schritte.")
                    pick_step(1)
                    expect(kind).to_have_value("Spielvariable setzen")
                    expect(value).to_have_value(str(number))
                    if number == 3:
                        pick_step(2)
                        expect(target).to_have_value(CURRENT)
                        expect(value).to_have_value("2")
                    pick_step(3 if number == 3 else 2)
                    expect(kind).to_have_value("Warten")
                    expect(value).to_have_value("3")
                select(page, "room-cue-branch", "Hauptablauf")
                pick_step(3)
                expect(kind).to_have_value("Spielvariable setzen")
                expect(page.locator("#room-cue-target [role=combobox]")).to_have_value(REACHED)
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
    (output / "browser-live-cue-cases.json").write_text(json.dumps({
        "reopen_width": 430, "linked_sha256": hashes, "archive_sha256": sha256(mobile.read_bytes()).hexdigest(),
        "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


if __name__ == "__main__":
    browser(Path(sys.argv[1]))
