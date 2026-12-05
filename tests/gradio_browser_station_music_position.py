"""Author and reopen two distinct music-position actions in regular Station Studio."""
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

JUMP, RESUME = "Musik zu Schlag springen", "Musik bei Schlag fortsetzen"
TARGET = ("Control", "Tool")
COLOR = "Raumfarbe setzen"
INDEX = 10  # Spot (208, 224) in the original Control painting.
ARMED, LANDED, ORIGINAL = "#aa5522", "#2b9ba0", "#415878"
ROUTES = {
    "Pull": ((JUMP, 19, None), (COLOR, INDEX, LANDED)),
    "Push": ((COLOR, INDEX, ARMED), ("Warten", 3, None), (RESUME, 19, None),
             (COLOR, INDEX, LANDED), ("Warten", 7, None), (COLOR, INDEX, ORIGINAL)),
}


def step_summary(steps):
    def text(kind, value, rgb):
        if kind == COLOR:
            return f"Raumfarbe: Platz {value} → {rgb}"
        if kind == "Warten":
            return f"Warten: {value} s"
        return f"{kind} {value}"

    return "\n".join(f"{i}. {text(*spec)}" for i, spec in enumerate(steps, 1))


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    source = output / "station-existing.studio.json"
    with TemporaryDirectory() as work:
        source.write_text(author_project(EXAMPLE.read_text(), Path(work)))
    story, raw = parse_studio_project(source.read_text())
    midi = output / "score.mid"
    midi.write_bytes(original_position_phrase())
    expected = import_room_music(raw, "Control", "ControlPosition", str(midi))
    for verb, steps in ROUTES.items():
        for kind, value, rgb in steps:
            expected = append_sequence_step(expected, *TARGET, verb, kind, None, None, None, value, subtitle=rgb)
    expected = set_sequence_skippable(expected, "|".join((*TARGET, "Push")), True)
    expected = parse_document(compose_story_project(story, expected))

    with sync_playwright() as pw:
        exe = os.environ.get("ADVENTURE_STUDIO_TEST_CHROME")
        browser = pw.chromium.launch(headless=True, args=["--no-sandbox"],
                                     **({"executable_path": exe} if exe else {"channel": "chrome"}))
        expect.set_options(timeout=120000)
        page = None

        def open_project(path):
            nonlocal page
            if page is not None:
                page.close()
            page = browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
            page.set_default_timeout(120000)
            page.route("https://fonts.googleapis.com/**", lambda route: route.abort())
            page.route("https://fonts.gstatic.com/**", lambda route: route.abort())
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            expect(page.locator("#story-change-report textarea")).to_have_value("Gemeinsames Studio-Projekt geladen")
            tab = page.get_by_role("tab", name="Native Interaktionsabläufe", exact=True)
            tab.click(timeout=90000, no_wait_after=True)
            expect(tab).to_have_attribute("aria-selected", "true")
            expect(page.locator("#native-project-report textarea, #native-project-report input")).to_have_value(
                re.compile("Story, Actors, Costumes und Interaktionen gemeinsam geladen"))

        def select(control, title):
            print(f"Selecting {control}: {title}", flush=True)
            root = page.locator("#" + control)
            box = root.locator("input").first
            if box.input_value(timeout=90000) != title:
                box.click(timeout=90000, no_wait_after=True)
                option = root.get_by_role("option", name=title, exact=True)
                expect(option).to_be_visible(timeout=90000)
                option.click(timeout=90000, no_wait_after=True)
            expect(box).to_have_value(title)

        def click(control):
            page.locator("#" + control).click(timeout=90000, no_wait_after=True)

        def number(control, value):
            box = page.locator(f"#{control} input")
            box.fill(str(value), timeout=90000)
            box.press("Tab")
            expect(box).to_have_value(str(value))

        def download(button, wrapper, file):
            click(button)
            link = page.locator(f"#{wrapper} a[download]").first
            expect(link).to_be_visible(timeout=240000)
            with page.expect_download(timeout=60000) as artifact:
                link.click(timeout=90000, no_wait_after=True)
            artifact.value.save_as(str(file))

        try:
            open_project(source)
            select("native-room", "Control")
            report = page.locator("#native-project-report textarea, #native-project-report input")
            page.get_by_role("textbox", name="Musik-ID").fill("ControlPosition")
            page.locator("#native-music-file input[type=file]").set_input_files(str(midi))
            page.get_by_role("button", name="MIDI dem Raum zuweisen").click(timeout=90000, no_wait_after=True)
            expect(report).to_have_value(re.compile("MIDI ControlPosition für Control gespeichert"))
            select("native-hotspot", "Tool")
            view = page.locator("#native-action-steps textarea")
            for verb, specs in ROUTES.items():
                select("native-action-verb", verb)
                for i, (kind, amount, rgb) in enumerate(specs, 1):
                    select("native-action-kind", kind)
                    if kind in (JUMP, RESUME):
                        expect(page.get_by_text("Zielschlag der Musik", exact=True)).to_be_visible()
                        expect(page.locator("#native-action-amount input")).to_have_value("1")
                    if kind == COLOR:
                        field = page.locator("#native-action-subtitle textarea, #native-action-subtitle input")
                        expect(field).to_have_value("#ffffff")
                        field.fill(rgb)
                        field.press("Tab")
                        expect(field).to_have_value(rgb)
                    number("native-action-amount", amount)
                    click("native-action-add")
                    expect(view).to_have_value(step_summary(specs[:i]))
            select("native-condition-sequence", "Control / Tool / Push [sonst/immer]")
            page.get_by_role("checkbox", name="Mit Escape überspringbar").check(timeout=90000)
            page.get_by_role("button", name="Skip-Einstellung speichern").click(timeout=90000, no_wait_after=True)
            expect(report).to_have_value("Escape-Überspringen gespeichert")
            saved = output / "station-music-position.studio.json"
            download("studio-project-save", "studio-project-download", saved)
            new_story, new_raw = parse_studio_project(saved.read_text())
            assert new_story == story and parse_document(compose_story_project(new_story, new_raw)) == expected

            open_project(saved)
            for verb, specs in ROUTES.items():
                select("native-condition-sequence", f"Control / Tool / {verb} [sonst/immer]")
                expect(page.locator("#native-action-steps textarea")).to_have_value(step_summary(specs))
                if verb == "Pull":
                    expect(page.locator("#native-action-kind input").first).to_have_value(JUMP)
                    expect(page.locator("#native-action-amount input")).to_have_value("19")
                else:
                    expect(page.get_by_role("checkbox", name="Mit Escape überspringbar")).to_be_checked()
            print("Reopened both authored positions", flush=True)
            page.get_by_text("Spielbares SCUMM-ZIP erzeugen (experimentell)", exact=True).click(no_wait_after=True)
            page.locator("#studio-scummc-path textarea, #studio-scummc-path input").fill(os.environ["ADVENTURE_STUDIO_SCUMMC"])
            linked = output / "adventure.zip"
            download("native-game-export-button", "native-game-export-file", linked)
            with ZipFile(linked) as bundle:
                assert bundle.read("story.json").decode() == story
                assert parse_document(bundle.read("project.json").decode()) == expected
                hashes = {name: sha256(bundle.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
            (output / "browser-music-position.json").write_text(json.dumps({
                "passed": True, "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
                "linked_sha256": hashes,
            }, indent=2) + "\n")
        except Exception:
            if page is not None:
                try:
                    page.screenshot(path=str(output / "music-position-browser-failure.png"), timeout=20000,
                                    animations="disabled")
                except Exception:
                    pass
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    run(Path(sys.argv[1]))
