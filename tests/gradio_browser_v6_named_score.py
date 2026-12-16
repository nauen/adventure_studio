"""Save/reopen normal Studio actions selecting a MIDI score and its beat."""
from hashlib import sha256
import json
from pathlib import Path
import re
from struct import pack
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.music_demo import _vlq
from adventure_studio.scumm_music_loop import MUSIC_JUMP_KIND, MUSIC_RESUME_KIND, MUSIC_WAIT_KIND
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (append_sequence_step, append_selected_sequence_step,
                                               compose_story_project, import_room_music,
                                               set_sequence_skippable)
from examples.build_station import EXAMPLE, author_project
from gradio_browser_v6_costume_preload import download, open_project, select
from station_named_music_pcm import THEME, midi_track
from station_named_score_observer import (STATUS_OPEN, LAYER_READY, WAITING, FINISHED, STOPPED,
                                          JUMP_CUE, SCAN_CUE)

ROOM, MAIN, LAYER = "Service", "FirstScore", "RescuePulse"
CASES = (
    ("StatusPanel", "Pull", MUSIC_WAIT_KIND, 7),
    ("AlarmPanel", "LookAt", MUSIC_JUMP_KIND, 13),
    ("StatusPanel", "LookAt", MUSIC_RESUME_KIND, 10),
)


def pulse_score():
    """Two distinct witnesses: scan a held note, jump before a later note."""
    events = bytearray(b"\x00\xff\x51\x03\x07\xa1\x20\x00\xc2\x50")

    def event(delta, tag, note, velocity):
        events.extend(_vlq(delta))
        events.extend((tag, note, velocity))

    event(0, 0x92, 79, 100)
    event(3840, 0x82, 79, 0)
    event(240, 0x92, 83, 100)
    event(1680, 0x82, 83, 0)
    event(240, 0x92, 86, 100)
    event(5520, 0x82, 86, 0)
    events.extend(b"\x00\xff\x2f\x00")
    return b"MThd" + pack(">IHHH", 6, 0, 1, 480) + b"MTrk" + pack(">I", len(events)) + events


def fixture(directory):
    story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), directory))
    for music_id, notes in ((MAIN, midi_track(THEME, 0)), (LAYER, pulse_score())):
        path = directory / (music_id + ".mid")
        path.write_bytes(notes)
        raw = import_room_music(raw, ROOM, music_id, path, assign=False)

    def add(panel, verb, kind, target=None, number=None, text=None):
        nonlocal raw
        raw = append_sequence_step(raw, ROOM, panel, verb, kind, None, None, target, number, subtitle=text)

    for panel, verb, state, target, tint in (
        ("StatusPanel", "Open", "start", MAIN, STATUS_OPEN),
        ("StatusPanel", "Close", "start", LAYER, LAYER_READY),
        ("AlarmPanel", "Open", "start", LAYER, LAYER_READY),
        ("AlarmPanel", "Close", "stop", LAYER, STOPPED),
    ):
        add(panel, verb, f"Musik {'starten' if state == 'start' else 'stoppen'}", target)
        add(panel, verb, "Raumfarbe setzen", number=9, text=tint)
    for (panel, verb, _, _), tint in zip(CASES, (WAITING, JUMP_CUE, SCAN_CUE), strict=True):
        add(panel, verb, "Raumfarbe setzen", number=9, text=tint)
    return story, raw


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    seed, saved, archive = (output / name for name in ("seed.studio.json", "saved.studio.json", "adventure.zip"))
    with TemporaryDirectory() as work:
        story, raw = fixture(Path(work))
    seed.write_text(canonical_studio_project(story, raw))
    expected = raw
    for panel, verb, kind, beat in CASES:
        expected = append_selected_sequence_step(expected, f"{ROOM}|{panel}|{verb}", kind,
                                                 None, None, LAYER, beat)
    key = f"{ROOM}|StatusPanel|Pull"
    expected = append_selected_sequence_step(expected, key, "Raumfarbe setzen", None, None, None, 9,
                                             subtitle=FINISHED)
    expected = set_sequence_skippable(expected, key, True)

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = None
        try:
            for width, source in ((1440, seed), (430, saved)):
                if page is not None:
                    page.context.close()
                page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
                page.set_default_timeout(60000)
                expect.set_options(timeout=60000)
                for host in ("fonts.googleapis.com","fonts.gstatic.com"):
                    page.route(f"https://{host}/**", lambda route: route.abort())
                open_project(page, source, width == 430)

                def choose(panel, verb):
                    select(page, "native-hotspot", panel)
                    select(page, "native-condition-sequence", f"{ROOM} / {panel} / {verb} [sonst/immer]")
                    expect(page.locator("#native-action-step-selection :is(textarea,input)").first).to_have_value(
                        re.compile(rf"^{ROOM} / {panel} / {verb} / Schritt [1-9][0-9]*$"))

                def amount(value):
                    field = page.locator("#native-action-amount input")
                    field.fill(str(value))
                    field.press("Tab")
                    expect(field).to_have_value(str(value))

                def add():
                    page.locator("#native-action-add-selected").click()

                def summary(pattern):
                    expect(page.locator("#native-action-steps textarea")).to_have_value(pattern)

                for panel, verb, kind, beat in CASES:
                    choose(panel, verb)
                    pattern = re.compile(re.escape(f"{kind} {beat}: {LAYER}"))
                    if width == 1440:
                        select(page, "native-action-kind", kind)
                        expect(page.locator("#native-action-target").get_by_role("combobox")).to_have_accessible_name("Musikstück")
                        select(page, "native-action-target", f"Musikstück: {LAYER}")
                        amount(beat)
                        add()
                        summary(pattern)
                    else:
                        picker = page.locator("#native-action-step-pick")
                        box = picker.get_by_role("combobox")
                        if not pattern.search(box.input_value()):
                            box.click()
                            picker.get_by_role("option", name=pattern).click()
                        expect(page.locator("#native-action-target [role=combobox]")).to_have_value(f"Musikstück: {LAYER}")
                        expect(page.locator("#native-action-amount input")).to_have_value(str(beat))
                choose("StatusPanel", "Pull")
                skip = page.get_by_role("checkbox", name="Mit Escape überspringbar", exact=True)
                if width == 1440:
                    select(page, "native-action-kind", "Raumfarbe setzen")
                    amount(9)
                    text = page.locator("#native-action-subtitle :is(textarea,input)").first
                    text.fill(FINISHED)
                    text.press("Tab")
                    add()
                    summary(re.compile(re.escape(FINISHED)))
                    skip.check()
                    page.get_by_role("button", name="Skip-Einstellung speichern", exact=True).click()
                    expect(page.locator("#native-project-report :is(textarea,input)").first).to_have_value(
                        "Escape-Überspringen gespeichert")
                    download(page, "studio-project-save", "studio-project-download", saved)
                    actual_story, actual = parse_studio_project(saved.read_text())
                    assert actual_story == story and parse_document(actual) == parse_document(expected)
                else:
                    expect(skip).to_be_checked()
                    download(page, "native-game-export-button", "native-game-export-file", archive)
        except Exception:
            if page is not None:
                page.screenshot(path=str(output / "chrome-failure.png"), timeout=10000)
            raise
        finally:
            browser.close()
    with ZipFile(archive) as linked:
        assert parse_document(linked.read("project.json").decode()) == parse_document(compose_story_project(story, expected))
        files = {name: sha256(linked.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
    (output / "chrome-named-score.json").write_text(json.dumps({
        "passed": True, "fresh_reopen_width": 430, "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(), "linked_sha256": files,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
