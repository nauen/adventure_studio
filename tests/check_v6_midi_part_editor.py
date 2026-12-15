"""Ordinary Studio authoring and reopening of MIDI channel actions."""
from dataclasses import replace
from pathlib import Path
import re
from struct import pack
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright
from adventure_studio.scumm_music_parts import MUSIC_PART_ACTIONS, MusicPartStep, part_label
from adventure_studio.scumm_project import MusicAsset, canonical_json, parse_document
from adventure_studio.studio_midi_tracks import _write_vlq
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step
from examples.build_station import EXAMPLE, author_project
from gradio_browser_v6_costume_preload import download, open_project
from station_music_bus_stop_scenario import ROOM, PANEL

TRACK = "TwoPartTheme"
ACTIONS = (("Close","level",39), ("LookAt","off",None), ("Push","level",100), ("Push","on",None))

def score():
    data = bytearray(b"\x00\xff\x51\x03\x07\xa1\x20")
    data.extend((0, 0xC0, 80, 0, 0xC1, 80))
    for unused in range(90):
        data.extend((0, 0x90, 65, 100, 0, 0x91, 79, 100))
        data.extend(_write_vlq(360))
        data.extend((0x80, 65, 0, 0, 0x81, 79, 0))
    data.extend(b"\x00\xff\x2f\x00")
    return b"MThd" + pack(">IHHH", 6, 0, 1, 480) + b"MTrk" + pack(">I", len(data)) + data

def seed():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    doc = parse_document(raw)
    raw = canonical_json(replace(doc, music_assets=(*doc.music_assets, MusicAsset(TRACK, score()))))
    raw = append_sequence_step(raw, ROOM, PANEL, "Open", "Musik starten", None, None, TRACK, None)
    for verb, rgb in (("Open","42afea"), ("Close","2ec99e"), ("LookAt","f0d23d"), ("Push","9d64ba")):
        raw = append_sequence_step(raw, ROOM, PANEL, verb, "Raumfarbe setzen", None, None, None, 9, subtitle="#" + rgb)
    return story, raw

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
           for step in seq.steps if isinstance(step, MusicPartStep)]
    expected = [(verb, MusicPartStep(TRACK, 0, op, level)) for verb, op, level in ACTIONS]
    assert sorted(got, key=lambda x: x[0]) == sorted(expected, key=lambda x: x[0]), got

def run(output):
    output.mkdir(parents=True, exist_ok=True)
    seed_file, saved, desktop, mobile = (output / name for name in
                                         ("seed.studio.json", "parts.studio.json", "desktop.zip", "mobile.zip"))
    story, raw = seed()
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
                    for verb, operation, level in ACTIONS:
                        kind = MUSIC_PART_ACTIONS[operation]
                        choose(page, "native-hotspot", PANEL)
                        choose(page, "native-action-verb", verb)
                        choose(page, "native-action-kind", kind)
                        choose(page, "native-action-target", part_label(TRACK, 0))
                        if level is not None:
                            page.locator("#native-action-amount input").fill(str(level))
                        page.locator("#native-action-add").click()
                        expect(report).to_have_value(re.compile(re.escape(f"{kind}: {part_label(TRACK, 0)}")))
                    download(page, "studio-project-save", "studio-project-download", saved)
                    stored_story, native = parse_studio_project(saved.read_text())
                    assert stored_story == story
                    prove(native)
                else:
                    choose(page, "native-condition-sequence", f"{ROOM} / {PANEL} / Close [sonst/immer]")
                    expect(report).to_have_value(re.compile(re.escape(f"{part_label(TRACK, 0)} · 39 %")))
                    choose(page, "native-condition-sequence", f"{ROOM} / {PANEL} / Push [sonst/immer]")
                    expect(report).to_have_value(re.compile(re.escape(MUSIC_PART_ACTIONS["on"])))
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
