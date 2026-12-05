"""Author the duck/restore cue via normal controls, reopen, and link its exact game."""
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
from adventure_studio.scumm_voc_fixture import original_voc_effect
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import (
    append_sequence_step, compose_story_project, import_room_music,
    import_room_sound, set_sequence_skippable,
)
from examples.build_station import EXAMPLE, author_project
from station_imuse_fixture import original_music_level_phrase

TITLE = "Musiklautstärke ändern"
TARGET = ("Control", "Tool", "Pull")
STEPS = ((TITLE, 30, 2.75, "Musiklautstärke auf 30 % (2.75 s)"),
         ("Sound starten", None, None, "Sound RadioCue: starten"),
         ("Warten", 4, None, "Warten: 4 s"),
         ("Sound stoppen", None, None, "Sound RadioCue: stoppen"),
         (TITLE, 100, 1, "Musiklautstärke auf 100 % (1 s)"))


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    source = output / "station-existing.studio.json"
    with TemporaryDirectory() as work:
        source.write_text(author_project(EXAMPLE.read_text(), Path(work)))
    story, raw = parse_studio_project(source.read_text())
    midi, cue = output / "score.mid", output / "radio.voc"
    midi.write_bytes(original_music_level_phrase())
    cue.write_bytes(original_voc_effect(frequency=880, duration_ms=4200))
    expected = import_room_sound(import_room_music(raw, "Control", "ControlScore", str(midi)),
                                 "Control", "RadioCue", str(cue))
    for kind, amount, x, _ in STEPS:
        expected = append_sequence_step(expected, *TARGET, kind, None, None,
                                        "RadioCue" if kind.startswith("Sound ") else None, amount, x=x)
    expected = set_sequence_skippable(expected, "|".join(TARGET), True)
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
            page.get_by_role("textbox", name="Musik-ID").fill("ControlScore")
            page.locator("#native-music-file input[type=file]").set_input_files(str(midi))
            page.get_by_role("button", name="MIDI dem Raum zuweisen").click(timeout=90000, no_wait_after=True)
            expect(report).to_have_value(re.compile("MIDI ControlScore für Control gespeichert"))
            sound_id = page.get_by_role("textbox", name="Sound-ID", exact=True)
            expect(sound_id).to_be_editable(timeout=120000)
            sound_id.fill("RadioCue", timeout=120000)
            expect(sound_id).to_have_value("RadioCue")
            page.locator("#native-voc-file input[type=file]").set_input_files(str(cue))
            page.get_by_role("button", name="VOC dem Raum zuweisen").click(timeout=90000, no_wait_after=True)
            expect(report).to_have_value(re.compile("VOC RadioCue für Control gespeichert"))

            select("native-hotspot", "Tool")
            select("native-action-verb", "Pull")
            summary = []
            view = page.locator("#native-action-steps textarea")
            for number_index, (kind, amount, seconds, title) in enumerate(STEPS, 1):
                select("native-action-kind", kind)
                if kind == TITLE:
                    expect(page.get_by_text("Zielpegel der Musik (%)", exact=True)).to_be_visible()
                    expect(page.get_by_text("Überblendzeit in Sekunden (0 = sofort)", exact=True)).to_be_visible()
                    # Wait for the default action form, not a queued prior step.
                    expect(page.locator("#native-action-amount input")).to_have_value("50")
                if kind.startswith("Sound "):
                    select("native-action-target", "Sound: RadioCue")
                if amount is not None:
                    number("native-action-amount", amount)
                if seconds is not None:
                    number("native-action-x", seconds)
                click("native-action-add")
                summary.append(f"{number_index}. {title}")
                expect(view).to_have_value("\n".join(summary))

            variant = "Control / Tool / Pull [sonst/immer]"
            select("native-condition-sequence", variant)
            page.get_by_role("checkbox", name="Mit Escape überspringbar").check(timeout=90000)
            page.get_by_role("button", name="Skip-Einstellung speichern").click(timeout=90000, no_wait_after=True)
            expect(report).to_have_value("Escape-Überspringen gespeichert")
            saved = output / "station-music-level.studio.json"
            download("studio-project-save", "studio-project-download", saved)
            new_story, new_raw = parse_studio_project(saved.read_text())
            assert new_story == story and parse_document(compose_story_project(new_story, new_raw)) == expected

            open_project(saved)
            select("native-condition-sequence", variant)
            expect(page.locator("#native-action-steps textarea")).to_have_value("\n".join(summary))
            expect(page.locator("#native-action-kind input").first).to_have_value(TITLE)
            expect(page.locator("#native-action-amount input")).to_have_value("30")
            expect(page.locator("#native-action-x input")).to_have_value("2.75")
            expect(page.get_by_role("checkbox", name="Mit Escape überspringbar")).to_be_checked()
            print("Reopened the authored music envelope with exact duration", flush=True)
            page.get_by_text("Spielbares SCUMM-ZIP erzeugen (experimentell)", exact=True).click(no_wait_after=True)
            page.locator("#studio-scummc-path textarea, #studio-scummc-path input").fill(os.environ["ADVENTURE_STUDIO_SCUMMC"])
            linked = output / "adventure.zip"
            download("native-game-export-button", "native-game-export-file", linked)
            with ZipFile(linked) as bundle:
                assert bundle.read("story.json").decode() == story
                assert parse_document(bundle.read("project.json").decode()) == expected
                hashes = {name: sha256(bundle.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
            (output / "browser-music-level.json").write_text(json.dumps({
                "passed": True, "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
                "linked_sha256": hashes,
            }, indent=2) + "\n")
        except Exception:
            if page is not None:
                try:
                    page.screenshot(path=str(output / "music-level-browser-failure.png"), timeout=20000,
                                    animations="disabled")
                except Exception:
                    pass
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    run(Path(sys.argv[1]))
