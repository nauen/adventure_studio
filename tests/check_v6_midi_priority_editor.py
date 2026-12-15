"""Ordinary Studio authoring and reopening of music priority."""
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright
from adventure_studio.scumm_music_playback import MUSIC_PLAYBACK_ACTIONS, MusicPlaybackStep
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from gradio_browser_v6_costume_preload import download, open_project
from station_music_bus_stop_scenario import ROOM, PANEL

from replay_v6_midi_priority_editor import fixture, TRACKS

ACTIONS = ((TRACKS[0], 200), (TRACKS[1], 16))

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

def prove(raw):
    doc = parse_document(raw)
    got = [(seq.verb, step) for seq in doc.interaction_sequences if (seq.room, seq.hotspot_id) == (ROOM, PANEL)
           for step in seq.steps if isinstance(step, MusicPlaybackStep)]
    expected = [("Open", MusicPlaybackStep(track, "priority", value)) for track, value in ACTIONS]
    assert sorted(got, key=lambda x: x[0]) == sorted(expected, key=lambda x: x[0]), got

def run(output):
    output.mkdir(parents=True, exist_ok=True)
    seed_file, saved, desktop, mobile = (output / name for name in
                                         ("seed.studio.json", "priority.studio.json", "desktop.zip", "mobile.zip"))
    with TemporaryDirectory() as work:
        story, raw = fixture(Path(work))
    seed_file.write_text(canonical_studio_project(story, raw))
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, entry, archive in ((1440, seed_file, desktop), (430, saved, mobile)):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            report = page.locator("#native-action-steps textarea")
            try:
                open_project(page, entry, width == 430)
                if width == 1440:
                    for track, level in ACTIONS:
                        kind = MUSIC_PLAYBACK_ACTIONS["priority"]
                        choose(page, "native-hotspot", PANEL)
                        choose(page, "native-action-verb", "Open")
                        choose(page, "native-action-kind", kind)
                        choose(page, "native-action-target", track)
                        if level is not None:
                            page.locator("#native-action-amount input").fill(str(level))
                        page.locator("#native-action-add").click()
                        expect(report).to_have_value(re.compile(re.escape(f"{kind}: {track} · {level}")))
                    download(page, "studio-project-save", "studio-project-download", saved)
                    stored_story, native = parse_studio_project(saved.read_text())
                    assert stored_story == story
                    prove(native)
                else:
                    choose(page, "native-condition-sequence", f"{ROOM} / {PANEL} / Open [sonst/immer]")
                    for track, level in ACTIONS:
                        expect(report).to_have_value(re.compile(re.escape(f"{track} · {level}")))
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
        prove(bundle.read("project.json").decode())

if __name__ == "__main__":
    run(Path(sys.argv[1]))
