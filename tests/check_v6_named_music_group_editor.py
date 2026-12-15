"""Normal Studio authoring and reopening for named v6 MIDI groups."""
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_music_groups import (
    ASSIGN_MUSIC_GROUP, SET_MUSIC_GROUP_CAPACITY, SET_MUSIC_GROUP_LEVEL,
    AssignMusicGroupStep, SetMusicGroupCapacityStep, SetMusicGroupLevelStep,
)
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from gradio_browser_v6_costume_preload import download, open_project
from station_music_bus_stop_scenario import PANEL, PLAYER_A, PLAYER_B, ROOM, seed


def choose(page, name, label):
    widget = page.locator("#" + name)
    field = widget.get_by_role("combobox")
    expect(field).to_be_visible()
    if field.input_value() != label:
        field.click()
        option = widget.get_by_role("option", name=label, exact=True)
        if name == "native-action-kind" and not option.is_visible():
            # The long action picker virtualizes results; the short group and
            # music pickers show all their options and may still be updating.
            field.press("Control+a")
            field.press_sequentially(label, delay=8)
        expect(option).to_be_visible()
        option.click()
    expect(field).to_have_value(label)


def prove(document):
    slots = {group.label: group.slot for group in document.music_groups}
    assert set(slots) == {"Grundthema", "Alarmmusik"}
    authored = {item.verb: item.steps for item in document.interaction_sequences
                if item.room == ROOM and item.hotspot_id == PANEL}
    assert authored["Open"][-2:] == (AssignMusicGroupStep(slots["Grundthema"], PLAYER_A),
                                    AssignMusicGroupStep(slots["Alarmmusik"], PLAYER_B))
    assert authored["Close"][-1] == SetMusicGroupLevelStep(slots["Grundthema"], 0)
    assert authored["LookAt"][-1] == SetMusicGroupLevelStep(slots["Grundthema"], 100)
    assert authored["Push"][-2:] == (SetMusicGroupCapacityStep(slots["Grundthema"], 1),
                                    AssignMusicGroupStep(slots["Grundthema"], PLAYER_B))


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    seed_file, saved, desktop, mobile = (
        output / name for name in ("seed.studio.json", "groups.studio.json", "desktop.zip", "mobile.zip"))
    story, raw = seed()
    seed_file.write_text(canonical_studio_project(story, raw))
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, entry, archive in ((1440, seed_file, desktop), (430, saved, mobile)):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            try:
                open_project(page, entry, width == 430)
                report = page.locator("#native-action-steps textarea")
                if width == 1440:
                    for label in ("Grundthema", "Alarmmusik"):
                        page.locator("#native-music-group-name textarea").fill(label)
                        page.locator("#native-music-group-add").click()
                        expect(page.locator("#native-project-report textarea")).to_have_value("Musikgruppe angelegt.")
                    for verb, kind, group, value in (
                        ("Open", ASSIGN_MUSIC_GROUP, "Grundthema", PLAYER_A),
                        ("Open", ASSIGN_MUSIC_GROUP, "Alarmmusik", PLAYER_B),
                        ("Close", SET_MUSIC_GROUP_LEVEL, "Grundthema", 0),
                        ("LookAt", SET_MUSIC_GROUP_LEVEL, "Grundthema", 100),
                        ("Push", SET_MUSIC_GROUP_CAPACITY, "Grundthema", 1),
                        ("Push", ASSIGN_MUSIC_GROUP, "Grundthema", PLAYER_B),
                    ):
                        choose(page, "native-hotspot", PANEL)
                        choose(page, "native-action-verb", verb)
                        choose(page, "native-action-kind", kind)
                        choose(page, "native-action-target", group)
                        if kind == ASSIGN_MUSIC_GROUP:
                            choose(page, "native-action-music-track", value)
                        else:
                            page.locator("#native-action-amount input").fill(str(value))
                        page.locator("#native-action-add").click()
                        expect(report).to_have_value(re.compile(re.escape(f"{kind}: {value}")))
                    download(page, "studio-project-save", "studio-project-download", saved)
                    stored_story, native = parse_studio_project(saved.read_text())
                    assert stored_story == story
                    prove(parse_document(native))
                else:
                    choose(page, "native-condition-sequence", f"{ROOM} / {PANEL} / Close [sonst/immer]")
                    expect(report).to_have_value(re.compile(re.escape(f"{SET_MUSIC_GROUP_LEVEL}: 0 %")))
                    choose(page, "native-condition-sequence", f"{ROOM} / {PANEL} / Push [sonst/immer]")
                    expect(report).to_have_value(re.compile(re.escape(f"{SET_MUSIC_GROUP_CAPACITY}: 1")))
                    choose(page, "native-action-kind", ASSIGN_MUSIC_GROUP)
                    choose(page, "native-action-target", "Alarmmusik")
                download(page, "native-game-export-button", "native-game-export-file", archive)
            except Exception:
                page.screenshot(path=str(output / f"failure-{width}.png"), timeout=10000)
                (output / f"failure-{width}.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.close()
        browser.close()
    assert desktop.read_bytes() == mobile.read_bytes()
    with ZipFile(mobile) as bundle:
        prove(parse_document(bundle.read("project.json").decode()))


if __name__ == "__main__":
    run(Path(sys.argv[1]))
