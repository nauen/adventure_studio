"""Use the Studio to author the native Station opening theme and prove its file."""
from dataclasses import replace
from hashlib import sha256
import json
import os
from pathlib import Path
import re
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_midi_tracks import edit_midi_tracks
from adventure_studio.studio_project import parse_studio_project
from studio_midi_track_fixture import station_track_source

ROOM = "Control"
THEME = "EditedOpening"


def run(source, compiler, evidence):
    evidence.mkdir(parents=True, exist_ok=True)
    source_midi = evidence / "station-music-input.mid"
    source_midi.write_bytes(station_track_source())
    expected = edit_midi_tracks(source_midi.read_bytes(), merge=(0, 1), strip=(2,), output_type=0)
    story, baseline = parse_studio_project(source.read_text())
    baseline = parse_document(baseline)
    old_room = next(room for room in baseline.rooms if room.name == ROOM)

    def verify(native):
        after = parse_document(native)
        music, = [a for a in after.music_assets if a.id == THEME]
        assert music.midi == expected
        edited = next(room for room in after.rooms if room.name == ROOM)
        assert edited == replace(old_room, music_id=THEME)
        assert replace(after, rooms=tuple(old_room if r.name == ROOM else r for r in after.rooms),
                       music_assets=tuple(a for a in after.music_assets if a.id != THEME)) == baseline

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
        status = page.locator("#native-project-report textarea, #native-project-report input")

        def open_project(path):
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            page.get_by_role("tab", name="Native Interaktionsabläufe").click()
            expect(status).to_have_value(re.compile("Story, Actors, Costumes und Interaktionen gemeinsam geladen"),
                                         timeout=60000)

        def choice(selector, label):
            root = page.locator(selector)
            root.locator("input").first.click(no_wait_after=True)
            option = root.get_by_role("option", name=label, exact=True)
            expect(option).to_be_visible(timeout=20000)
            option.click(no_wait_after=True)

        def download(button, widget, path):
            if button:
                page.locator(button).click()
            link = page.locator(widget + " a[download]").first
            expect(link).to_be_visible(timeout=180000)
            with page.expect_download(timeout=60000) as artifact:
                link.click()
            artifact.value.save_as(str(path))

        try:
            open_project(source)
            if page.locator("#native-room input").input_value() != ROOM:
                choice("#native-room", ROOM)
            page.get_by_role("textbox", name="Musik-ID").fill(THEME)
            panel = page.get_by_text("MIDI-Spuren prüfen und bearbeiten", exact=True)
            panel.click(no_wait_after=True)
            expect(page.locator("#native-midi-source")).to_be_visible(timeout=30000)
            page.locator("#native-midi-source input[type=file]").set_input_files(str(source_midi))
            expect(page.locator("#native-midi-source-status textarea, #native-midi-source-status input")
                   ).to_have_value("MIDI-Typ 1 mit 3 Spuren.", timeout=30000)
            choice("#native-midi-strip", "Spur 2")
            choice("#native-midi-merge", "Spur 0")
            choice("#native-midi-merge", "Spur 1")
            page.locator("#native-midi-type").get_by_text("Typ 0", exact=True).click()
            page.locator("#native-midi-build").click()
            expect(page.locator("#native-midi-status textarea, #native-midi-status input")
                   ).to_have_value(re.compile("MIDI-Typ 0 mit 1 Spuren erstellt"), timeout=30000)
            edited_file = evidence / "station-music-variant.mid"
            download(None, "#native-midi-download", edited_file)
            assert edited_file.read_bytes() == expected
            page.locator("#native-midi-assign").click()
            expect(status).to_have_value(re.compile("MIDI EditedOpening für Control gespeichert"), timeout=30000)
            saved = evidence / "station-midi-tracks.studio.json"
            download("#studio-project-save", "#studio-project-download", saved)
            new_story, native = parse_studio_project(saved.read_text())
            assert new_story == story
            verify(native)
            open_project(saved)
            new_story, native = parse_studio_project(saved.read_text())
            assert new_story == story
            verify(native)
            page.get_by_text("Spielbares SCUMM-ZIP erzeugen (experimentell)", exact=True).click(no_wait_after=True)
            page.locator("#studio-scummc-path textarea, #studio-scummc-path input").fill(str(compiler))
            linked = evidence / "adventure.zip"
            download("#native-game-export-button", "#native-game-export-file", linked)
            with ZipFile(linked) as bundle:
                verify(bundle.read("project.json").decode())
                assert expected in bytes(byte ^ 0x69 for byte in bundle.read("tentacle.001"))
                hashes = {name: sha256(bundle.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
            (evidence / "browser-midi-tracks.json").write_text(json.dumps({
                "passed": True, "midi_sha256": sha256(expected).hexdigest(), "linked_sha256": hashes
            }, indent=2) + "\n")
        except Exception:
            page.screenshot(path=str(evidence / "midi-tracks-failure.png"), full_page=True)
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    run(Path(os.environ["ADVENTURE_STUDIO_MIDI_PROJECT"]), Path(os.environ["ADVENTURE_STUDIO_SCUMMC"]),
        Path(os.environ["ADVENTURE_STUDIO_MIDI_EVIDENCE"]))
