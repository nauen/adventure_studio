"""Author and restore fine detune in the normal Studio."""
from hashlib import sha256
import json
from pathlib import Path
from struct import pack
import re
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_music_playback import MusicPlaybackStep
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, import_room_music
from examples.build_station import EXAMPLE, author_project
from check_v6_expanded_language_catalog_browser import download, open_project, pick_option
from test_v6_fine_detune_contract import KIND, TITLE as MUSIC, ROUTE
from adventure_studio.studio_midi_tracks import _write_vlq

MODES = (("Pull", 96), ("Close", 0))
TRACK = MUSIC
REFERENCE = "StableReference"


def held_score(note):
    # GM square lead, sustained for 12 seconds.
    data = b"\x00\xff\x51\x03\x07\xa1\x20\x00\xc0\x50"
    data += bytes((0, 0x90, note, 85)) + _write_vlq(9120 if note == 69 else 11520)
    data += bytes((0x80, note, 0))
    if note == 69:
        # A late accent on its original score clock must not be delayed
        # by a hidden restart at the detune or restore input.
        data += bytes((0, 0x90, 76, 80)) + _write_vlq(1440) + bytes((0x80, 76, 0))
    data += b"\x00\xff\x2f\x00"
    return b"MThd" + pack(">IHHH", 6, 0, 1, 480) + b"MTrk" + pack(">I", len(data)) + data


def run(output):
    with TemporaryDirectory() as work:
        folder = Path(work)
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), folder))
        midi = output / "puzzle-music.mid"
        midi.write_bytes(held_score(69))
        raw = import_room_music(raw, ROUTE[0], MUSIC, str(midi), assign=False)
        raw = append_sequence_step(raw, ROUTE[0], ROUTE[1], "Open", "Musik starten",
                                   None, None, MUSIC, None)
        comparison = output / "reference.mid"
        comparison.write_bytes(held_score(60))
        raw = import_room_music(raw, ROUTE[0], REFERENCE, str(comparison), assign=False)
        raw = append_sequence_step(raw, ROUTE[0], ROUTE[1], "Open", "Musik starten",
                                   None, None, REFERENCE, None)
        fixture = output / "station-detune-seed.studio.json"
        fixture.write_text(canonical_studio_project(story, raw), encoding="utf-8")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = open_project(browser, fixture)
        config = page.request.get("http://127.0.0.1:7860/config").json()
        kind_config, = [c["props"]["choices"] for c in config["components"]
                        if c["props"].get("elem_id") == "native-action-kind"]
        assert [KIND, KIND] in kind_config, [pair for pair in kind_config if "Musik" in str(pair)]
        print("Configured native music actions:", [pair for pair in kind_config if "Musik" in str(pair)], flush=True)

        def field(id):
            return page.locator(f"#{id} :is(input,textarea)").first

        def choose(id, label, filter_input=False):
            control = field(id)
            if control.input_value() != label:
                if filter_input:
                    def candidates():
                        return page.locator("#" + id).get_by_role("option")
                    control.click()
                    expect(control).to_have_attribute("aria-expanded", "true", timeout=7000)
                    target = candidates().filter(has_text=label)
                    if target.count() == 0:
                        control.press("Control+a")
                        control.press_sequentially(label.split(" (")[0], delay=12)
                        expect(target).to_be_visible(timeout=7000)
                    target.click(timeout=10000)
                else:
                    pick_option(page, id, label)
            expect(control).to_have_value(label, timeout=30000)
        try:
            choose("native-room", ROUTE[0])
            choose("native-hotspot", ROUTE[1])
            for trigger, value in MODES:
                choose("native-action-verb", trigger)
                choose("native-action-kind", KIND, filter_input=True)
                choose("native-action-target", TRACK, filter_input=True)
                amount = field("native-action-amount")
                amount.fill(str(value))
                amount.press("Tab")
                expect(amount).to_have_value(str(value))
                button = page.locator("#native-action-add")
                expect(button).to_be_enabled()
                button.click()
                expect(field("native-condition-selection")).to_have_value(f"{ROUTE[0]} / {ROUTE[1]} / {trigger}", timeout=30000)
                expect(field("native-action-steps")).to_have_value(re.compile(rf"{KIND}: {MUSIC} · {value}"))
            saved = output / "station-detune.studio.json"
            download(page, "studio-project-save", "studio-project-download", saved)
            final_story, final_native = parse_studio_project(saved.read_text())
            final = parse_document(final_native)
            assert final_story == story
            scores = {asset.id: asset.midi for asset in final.music_assets}
            assert scores[MUSIC] == held_score(69) and scores[REFERENCE] == held_score(60)
            modes = {seq.verb: tuple(step for step in seq.steps if isinstance(step, MusicPlaybackStep))
                     for seq in final.interaction_sequences if (seq.room, seq.hotspot_id) == ROUTE[:2]}
            for trigger, value in MODES:
                assert modes[trigger] == (MusicPlaybackStep(MUSIC, "detune", value),)
            desk = output / "adventure.zip"
            download(page, "native-game-export-button", "native-game-export-file", desk, timeout=240000)
            page.close()
            page = open_project(browser, saved, 430)
            choose("native-room", ROUTE[0])
            choose("native-hotspot", ROUTE[1])
            def open_trigger(trigger):
                identity = f"{ROUTE[0]} / {ROUTE[1]} / {trigger}"
                label = identity + " [sonst/immer]"
                choose("native-action-verb", trigger)
                # Select in the document's sequence picker and wait for
                # its separate loaded-identity acknowledgment, not the
                # optimistic dropdown label after changing the room.
                loaded = field("native-condition-selection")
                if loaded.input_value() != identity:
                    choose("native-condition-sequence", label, filter_input=True)
                expect(loaded).to_have_value(identity, timeout=30000)
            open_trigger("Open")
            expect(field("native-action-steps")).to_have_value(re.compile(rf"Musik.*{MUSIC}"), timeout=30000)
            for trigger, value in MODES:
                open_trigger(trigger)
                expect(field("native-action-steps")).to_have_value(re.compile(rf"{KIND}: {MUSIC} · {value}"), timeout=30000)
                expect(field("native-action-kind")).to_have_value(KIND, timeout=30000)
                expect(field("native-action-amount")).to_have_value(str(value), timeout=30000)
            reopened = output / "station-detune-mobile.studio.json"
            download(page, "studio-project-save", "studio-project-download", reopened)
            assert reopened.read_bytes() == saved.read_bytes()
            mobile = output / "mobile.zip"
            download(page, "native-game-export-button", "native-game-export-file", mobile, timeout=240000)
            assert desk.read_bytes() == mobile.read_bytes()
            with ZipFile(desk) as exported:
                names = ("project.json", "tentacle.000", "tentacle.001")
                linked = {name: sha256(exported.read(name)).hexdigest() for name in names}
            report = {"passed": True, "reopen_width": 430, "linked_sha256": linked,
                      "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
                      "archive_sha256": sha256(desk.read_bytes()).hexdigest()}
            (output / "browser-music-detune.json").write_text(json.dumps(report) + "\n")
        except Exception:
            page.screenshot(path=str(output / "chrome-at-failure.png"), timeout=10000)
            for id in ("native-action-kind", "native-action-target", "native-condition-sequence", "native-condition-selection", "native-action-steps"):
                menu = page.locator("#" + id)
                snapshot = menu.aria_snapshot()
                print(id, snapshot[-12000:], flush=True)
                (output / (id + ".txt")).write_text(snapshot, encoding="utf-8")
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    run(Path(sys.argv[1]))
