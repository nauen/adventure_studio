"""Save and reopen a real music-synchronous lighting cue at two tempos."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import (
    append_sequence_step, compose_story_project, import_room_music,
    set_sequence_skippable,
)
from examples.build_station import EXAMPLE, author_project
from test_station_imuse_position_fixture import original_position_phrase

WAIT = "Auf Musikschlag warten"
COLOR = "Raumfarbe setzen"
INDEX, ARMED, TINT = 10, "#aa5522", "#2b9ba0"
ROUTE = ("Control", "Tool", "Pull")
CONDITION = "Control / Tool / Pull [sonst/immer]"
STEPS = f"1. Raumfarbe: Platz {INDEX} → {ARMED}\n2. {WAIT} 15\n3. Raumfarbe: Platz {INDEX} → {TINT}"


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    source = output / "station-existing.studio.json"
    with TemporaryDirectory() as work:
        source.write_text(author_project(EXAMPLE.read_text(), Path(work)))
    story, raw = parse_studio_project(source.read_text())
    with sync_playwright() as pw:
        exe = os.environ.get("ADVENTURE_STUDIO_TEST_CHROME")
        browser = pw.chromium.launch(headless=True, args=["--no-sandbox"],
                                     **({"executable_path": exe} if exe else {"channel": "chrome"}))
        expect.set_options(timeout=120000)
        page = browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
        page.set_default_timeout(120000)
        for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
            page.route(f"https://{host}/**", lambda route: route.abort())
        report = page.locator("#native-project-report textarea, #native-project-report input")
        steps = page.locator("#native-action-steps textarea")
        amount = page.locator("#native-action-amount input")

        def load(path):
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            expect(page.locator("#story-change-report textarea")).to_have_value("Gemeinsames Studio-Projekt geladen")
            tab = page.get_by_role("tab", name="Native Interaktionsabläufe", exact=True)
            tab.click(no_wait_after=True)
            expect(tab).to_have_attribute("aria-selected", "true")
            expect(report).to_have_value(re.compile("Story, Actors, Costumes und Interaktionen gemeinsam geladen"))

        def select(control, label):
            root = page.locator("#" + control)
            box = root.locator("input").first
            if box.input_value() != label:
                box.click(no_wait_after=True)
                root.get_by_role("option", name=label, exact=True).click(no_wait_after=True)
            expect(box).to_have_value(label)

        def click(control):
            page.locator("#" + control).click(no_wait_after=True)

        def number(value):
            amount.fill(str(value))
            amount.press("Tab")
            expect(amount).to_have_value(str(value))

        def download(button, wrapper, file):
            click(button)
            link = page.locator(f"#{wrapper} a[download]").first
            expect(link).to_be_visible(timeout=240000)
            with page.expect_download(timeout=60000) as artifact:
                link.click(no_wait_after=True)
            artifact.value.save_as(str(file))

        def color(rgb):
            select("native-action-kind", COLOR)
            field = page.locator("#native-action-subtitle textarea, #native-action-subtitle input")
            # The action selector applies the palette defaults asynchronously.
            expect(amount).to_have_value("1")
            expect(field).to_have_value("#ffffff")
            amount.fill(str(INDEX))
            field.fill(rgb)
            field.press("Tab")
            expect(field).to_have_value(rgb)
            expect(amount).to_have_value(str(INDEX))
            click("native-action-add")

        parent, expected_raw = source, raw
        for label, tempo in (("fast", 500000), ("slow", 700000)):
            data = original_position_phrase()
            assert data.count(b"\xff\x51\x03\x07\xa1\x20") == 1
            directory = output / label
            directory.mkdir(exist_ok=True)
            midi = directory / "music.mid"
            midi.write_bytes(data.replace(b"\xff\x51\x03\x07\xa1\x20", b"\xff\x51\x03" + tempo.to_bytes(3, "big")))
            music = "ControlSync" + label.title()
            expected_raw = import_room_music(expected_raw, "Control", music, str(midi))
            if label == "fast":
                expected_raw = append_sequence_step(expected_raw, *ROUTE, COLOR, None, None, None, INDEX, subtitle=ARMED)
                expected_raw = append_sequence_step(expected_raw, *ROUTE, WAIT, None, None, None, 15)
                expected_raw = append_sequence_step(expected_raw, *ROUTE, COLOR, None, None, None, INDEX, subtitle=TINT)
                expected_raw = set_sequence_skippable(expected_raw, "|".join(ROUTE), True)
            expected = parse_document(compose_story_project(story, expected_raw))
            load(parent)
            select("native-room", "Control")
            page.get_by_role("textbox", name="Musik-ID").fill(music)
            page.locator("#native-music-file input[type=file]").set_input_files(str(midi))
            page.get_by_role("button", name="MIDI dem Raum zuweisen").click(no_wait_after=True)
            expect(report).to_have_value(re.compile(f"MIDI {music} für Control gespeichert"))

            if label == "fast":
                select("native-hotspot", "Tool")
                select("native-action-verb", "Pull")
                color(ARMED)
                expect(steps).to_have_value(STEPS.split("\n")[0])
                select("native-action-kind", WAIT)
                expect(page.get_by_text("Zielschlag der Musik", exact=True)).to_be_visible()
                number(15)
                click("native-action-add")
                expect(steps).to_have_value("\n".join(STEPS.split("\n")[:2]))
                color(TINT)
                expect(steps).to_have_value(STEPS)
                select("native-condition-sequence", CONDITION)
                page.get_by_role("checkbox", name="Mit Escape überspringbar").check()
                page.get_by_role("button", name="Skip-Einstellung speichern").click(no_wait_after=True)
                expect(report).to_have_value("Escape-Überspringen gespeichert")

            saved = directory / "station-music-sync.studio.json"
            download("studio-project-save", "studio-project-download", saved)
            new_story, new_native = parse_studio_project(saved.read_text())
            assert new_story == story and parse_document(compose_story_project(new_story, new_native)) == expected
            parent = saved
            load(saved)
            select("native-condition-sequence", CONDITION)
            expect(steps).to_have_value(STEPS)
            step = page.get_by_role("combobox", name="Schritt auswählen", exact=True)
            step.click(no_wait_after=True)
            page.get_by_role("option", name=f"2. {WAIT} 15", exact=True).click(no_wait_after=True)
            expect(page.locator("#native-action-step-selection textarea, #native-action-step-selection input")).to_have_value(
                "Control / Tool / Pull / Schritt 2")
            expect(amount).to_have_value("15")
            expect(page.get_by_role("checkbox", name="Mit Escape überspringbar")).to_be_checked()
            page.get_by_text("Spielbares SCUMM-ZIP erzeugen (experimentell)", exact=True).click(no_wait_after=True)
            page.locator("#studio-scummc-path textarea, #studio-scummc-path input").fill(os.environ["ADVENTURE_STUDIO_SCUMMC"])
            linked = directory / "adventure.zip"
            download("native-game-export-button", "native-game-export-file", linked)
            with ZipFile(linked) as bundle:
                assert bundle.read("story.json").decode() == story
                assert parse_document(bundle.read("project.json").decode()) == expected
                hashes = {name: sha256(bundle.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
            (directory / "browser-sync.json").write_text(json.dumps({"passed": True, "tempo": tempo,
                      "saved_sha256": sha256(saved.read_bytes()).hexdigest(), "linked_sha256": hashes}, indent=2) + "\n")

        browser.close()


if __name__ == "__main__":
    run(Path(sys.argv[1]))
