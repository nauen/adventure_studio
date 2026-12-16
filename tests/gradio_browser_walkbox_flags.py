"""Regular Chrome room editor: edit the selected saved Lighthouse walkbox."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import author_room_box_connections, author_room_walkbox
from examples.build_lighthouse import EXAMPLE, author_project
from gradio_browser_lighthouse import await_walkbox_selection


WORKSHOP = "Workshop"
LABELS = ("X-Spiegelung", "Y-Spiegelung", "Nur Spieler / Skalierung ignorieren",
          "Gesperrt (Originalbit)", "Unsichtbar")
FLAG_READY = dict(zip(LABELS, (
    "auf der X-Achse", "auf der Y-Achse", "spielabhängiger Bedeutung",
    "blockiert hier keinen Laufweg", "als Zielbereich übersprungen",
)))


def run(evidence: Path, compiler: Path) -> None:
    evidence.mkdir(parents=True, exist_ok=True)
    (evidence / "browser-walkbox-flags.json").unlink(missing_ok=True)
    story, raw = parse_studio_project(
        author_project(EXAMPLE.read_text(encoding="utf-8"), evidence / "assets"))
    # Keep the existing main corridor and add a clickable side strip. Each
    # native viewport ends at world Y143 where the verb menu begins.
    raw = author_room_walkbox(raw, WORKSHOP, 1, "40,80; 296,80; 296,145; 40,145")
    raw = author_room_walkbox(raw, WORKSHOP, 2, "0,80; 40,80; 40,145; 0,145")
    raw = author_room_box_connections(raw, WORKSHOP, "1-2")
    source = evidence / "lighthouse-flags-baseline.studio.json"
    source.write_text(canonical_studio_project(story, raw), encoding="utf-8")

    original = parse_document(raw)
    original_room = next(r for r in original.rooms if r.name == WORKSHOP)
    assert original_room.walkboxes[1].flags == 0

    def validate(native):
        edited = parse_document(native)
        room = next(r for r in edited.rooms if r.name == WORKSHOP)
        from dataclasses import replace
        expected = replace(original_room, walkboxes=(original_room.walkboxes[0],
                           replace(original_room.walkboxes[1], flags=0xC8)))
        assert room == expected, room
        assert tuple(r for r in edited.rooms if r.name != WORKSHOP) == tuple(
            r for r in original.rooms if r.name != WORKSHOP)

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
        status = page.locator("#native-project-report textarea, #native-project-report input")
        index = page.locator("#native-walkbox-index input")
        flag_choice = page.locator("#native-walkbox-flag input")
        enabled = page.locator("#native-walkbox-flag-state input")
        save_flags = page.locator("#native-walkbox-flag-save")

        def select_flag(label):
            if flag_choice.input_value() != label:
                flag_choice.click()
                page.locator("#native-walkbox-flag").get_by_role("option", name=label, exact=True).click()
            expect(flag_choice).to_have_value(label, timeout=30000)
            # The dropdown label changes before the loaded flag selection.
            # Wait for the matching help returned with the actual checkbox.
            expect(page.locator("#native-walkbox-flag-info")).to_contain_text(
                FLAG_READY[label], timeout=30000)

        def select_box(number):
            index.fill(str(number))
            await_walkbox_selection(page, WORKSHOP, number)

        def open_workshop(path):
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            page.get_by_role("tab", name="Native Interaktionsabläufe").click()
            expect(status).to_have_value(re.compile("Story, Actors, Costumes und Interaktionen gemeinsam geladen"),
                                         timeout=60000)
            room = page.locator("#native-room input")
            if room.input_value() != WORKSHOP:
                room.click()
                page.locator("#native-room").get_by_role("option", name=WORKSHOP, exact=True).click()
            expect(room).to_have_value(WORKSHOP, timeout=30000)
            select_box(2)

        def save_download(selector, path):
            link = page.locator(f"#{selector} a[download]").first
            expect(link).to_be_visible(timeout=180000)
            with page.expect_download(timeout=60000) as artifact:
                link.click()
            artifact.value.save_as(str(path))

        def set_flag(label, active):
            select_flag(label)
            enabled.set_checked(active)
            save_flags.click()
            expect(status).to_have_value(re.compile(
                rf"Walkbox 2.*{re.escape(label)}.*gespeichert"), timeout=30000)

        try:
            open_workshop(source)
            for label in LABELS:
                select_flag(label)
                expect(enabled).not_to_be_checked(timeout=30000)
                if label == "Gesperrt (Originalbit)":
                    expect(page.locator("#native-walkbox-flag-info")).to_contain_text(
                        "blockiert hier keinen Laufweg", timeout=30000)
                set_flag(label, True)
                expect(enabled).to_be_checked(timeout=30000)
            # Clear two selected settings without changing X mirror, the original flag, or invisibility.
            for label in ("Y-Spiegelung", "Nur Spieler / Skalierung ignorieren"):
                set_flag(label, False)
            select_flag("Gesperrt (Originalbit)")
            expect(enabled).to_be_checked(timeout=30000)
            # Both box selections must display their own saved state rather than
            # retaining the last draft selection from whichever box was visible.
            select_box(1)
            expect(enabled).not_to_be_checked(timeout=30000)
            select_box(2)
            expect(enabled).to_be_checked(timeout=30000)

            saved = evidence / "lighthouse-flags-edited.studio.json"
            page.locator("#studio-project-save").click()
            save_download("studio-project-download", saved)
            new_story, native = parse_studio_project(saved.read_text(encoding="utf-8"))
            assert new_story == story
            validate(native)
            open_workshop(saved)
            for label in LABELS:
                select_flag(label)
                if label in ("Gesperrt (Originalbit)", "X-Spiegelung", "Unsichtbar"):
                    expect(enabled).to_be_checked(timeout=30000)
                else:
                    expect(enabled).not_to_be_checked(timeout=30000)
            page.get_by_text("Spielbares SCUMM-ZIP erzeugen (experimentell)", exact=True).click()
            page.locator("#studio-scummc-path textarea, #studio-scummc-path input").fill(str(compiler))
            page.locator("#native-game-export-button").click()
            archive = evidence / "adventure.zip"
            save_download("native-game-export-file", archive)
            with ZipFile(archive) as bundle:
                assert bundle.read("story.json").decode("utf-8") == story
                validate(bundle.read("project.json").decode("utf-8"))
                hashes = {name: hashlib.sha256(bundle.read(name)).hexdigest()
                          for name in ("tentacle.000", "tentacle.001")}
            (evidence / "browser-walkbox-flags.json").write_text(json.dumps(
                {"passed": True, "room": WORKSHOP, "index": 2, "flags": 0xC8,
                 "linked_sha256": hashes}, indent=2) + "\n", encoding="utf-8")
        except Exception:
            page.screenshot(path=str(evidence / "browser-walkbox-flags-failure.png"), full_page=True)
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    run(Path(os.environ["ADVENTURE_STUDIO_WALKBOX_FLAGS_EVIDENCE"]),
        Path(os.environ["ADVENTURE_STUDIO_SCUMMC"]))
