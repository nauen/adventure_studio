"""Use the existing Lighthouse note and exact palette slot in the regular editor."""

from contextlib import suppress
from dataclasses import replace
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from PIL import Image
from playwright.sync_api import Error as BrowserError, expect, sync_playwright

from adventure_studio.scumm_object_background_key import compose_object_indices
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import compose_story_project

ROOM, OBJECT, KEY = "Harbor", "HarborNote", 2
SOURCE = "ffd309a8aff9b73a2499d63ff2bc5b7b341ca87bb306904447fe73074884af37"


def run(source, output, author_only=False, resume=False):
    output.mkdir(parents=True, exist_ok=True)
    assert sha256(source.read_bytes()).hexdigest() == SOURCE
    story, raw = parse_studio_project(source.read_text())
    original = parse_document(compose_story_project(story, raw))
    room = next(r for r in original.rooms if r.name == ROOM)
    hotspot = next(h for h in room.hotspots if h.id == OBJECT)
    expected_room = replace(room, hotspots=tuple(
        replace(h, object_background_key=KEY) if h is hotspot else h for h in room.hotspots))
    expected = replace(original, rooms=tuple(expected_room if r is room else r for r in original.rooms))
    composited = compose_object_indices(room, hotspot, 1, KEY)
    changed = sum(a != b for a,b in zip(hotspot.sprite_pixels, composited))
    assert changed == 196
    expected_rgb = bytes(c for index in composited for c in room.palette[index])

    def verify(path, saved):
        st, native = parse_studio_project(path.read_text())
        assert st == story and parse_document(compose_story_project(st, native)) == saved

    with sync_playwright() as pw:
        binary = os.environ.get("CHROMIUM_PATH")
        chromium = pw.chromium.launch(headless=True, args=["--no-sandbox"],
                                      **({"executable_path":binary} if binary else {"channel":"chrome"}))

        def select(element, text):
            field = page.locator(f"#{element} input")
            if field.input_value(timeout=90000) != text:
                field.press("ArrowDown", no_wait_after=True)
                option = page.locator(f"#{element}").get_by_role("option", name=text, exact=True)
                expect(option).to_be_visible(timeout=30000)
                option.click(no_wait_after=True)
            expect(field).to_have_value(text, timeout=30000)

        def open_project(path):
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            expect(page.locator("#story-change-report textarea")).to_have_value(
                "Gemeinsames Studio-Projekt geladen", timeout=60000)
            tab = page.get_by_role("tab", name="Native Interaktionsabläufe")
            tab.press("Enter", timeout=60000, no_wait_after=True)
            expect(tab).to_have_attribute("aria-selected", "true", timeout=60000)
            expect(page.locator("#native-project-report textarea, #native-project-report input")).to_have_value(
                re.compile("Story, Actors, Costumes und Interaktionen gemeinsam geladen"),timeout=90000)
            select("native-room", ROOM)
            select("native-hotspot", OBJECT)
            pane = page.locator("#native-object-background-key")
            pane.get_by_text("Objektbild mit Raumhintergrund füllen", exact=True).click()
            return pane

        def receive(button, area, target):
            link = page.locator(f"{area} a[download]").first
            previous = link.get_attribute("href") if link.count() else None
            page.locator(button).press("Enter", no_wait_after=True)
            expect(link).to_be_visible(timeout=240000)
            if previous is not None:
                expect(link).not_to_have_attribute("href", previous, timeout=60000)
            with page.expect_download(timeout=60000) as artifact:
                link.click(no_wait_after=True)
            artifact.value.save_as(str(target))

        page = chromium.new_page(viewport={"width":1440,"height":900},accept_downloads=True)
        try:
            edited = output / "lighthouse-object-key.studio.json"
            if resume:
                # Not re-authored or repaired: continue the exact browser files
                # from the earlier successful authoring and first fresh reopen.
                assert sha256(edited.read_bytes()).hexdigest() == "8349815dc6e6282a3fc09d18af794c3789516dbb6f7bc8c8fc0b12b718ade6f5"
                verify(output / "reviewed-only.studio.json", original)
                verify(edited, expected)
                with Image.open(output / "expected-composite.png") as image:
                    assert image.convert("RGB").tobytes() == expected_rgb
            else:
                pane = open_project(source)
                report = pane.locator("#object-key-status textarea, #object-key-status input")
                expect(report).to_have_value("Kein Hintergrundschlüssel gespeichert.", timeout=30000)
                select("object-key-index", f"Platz {KEY}")
                pane.locator("#object-key-check").click()
                expect(report).to_have_value(re.compile(r"196 ersetzte Pixel.*Noch nicht gespeichert"),
                                            timeout=30000)
                preview = pane.locator("#object-key-preview img").first
                expect(preview).to_be_visible(timeout=30000)
                response = page.request.get(preview.evaluate("(image) => image.currentSrc"))
                assert response.ok
                with Image.open(BytesIO(response.body())) as image:
                    assert image.size == (hotspot.width,hotspot.height)
                    assert image.convert("RGB").tobytes() == expected_rgb
                    image.save(output / "expected-composite.png")
                untouched = output / "reviewed-only.studio.json"
                receive("#studio-project-save","#studio-project-download",untouched)
                verify(untouched, original)
                pane.locator("#object-key-save").click()
                expect(report).to_have_value(re.compile(r"(?:Gespeicherter Platz 2|Platz 2 gespeichert).*196"),
                                            timeout=60000)
                receive("#studio-project-save","#studio-project-download",edited)
                verify(edited, expected)
                page.close()
                page = chromium.new_page(viewport={"width":1440,"height":900},accept_downloads=True)
            pane = open_project(edited)
            expect(pane.locator("#object-key-index input")).to_have_value(f"Platz {KEY}", timeout=30000)
            expect(pane.locator("#object-key-status textarea, #object-key-status input")).to_have_value(
                re.compile(r"Gespeicherter Platz 2: 196 ersetzte Pixel"),timeout=60000)
            if author_only:
                return
            game = output / "adventure.zip"
            receive("#native-game-export-button","#native-game-export-file",game)
            with ZipFile(game) as bundle:
                assert parse_document(bundle.read("project.json").decode()) == expected
                assert bundle.read("story.json").decode() == story
                hashes = {name:sha256(bundle.read(name)).hexdigest() for name in ("tentacle.000","tentacle.001")}
            (output / "browser-object-key.json").write_text(json.dumps({
                "passed":True, "linked_sha256":hashes, "source_sha256":SOURCE, "continued_from_chrome_download":resume,
                "saved_sha256":sha256(edited.read_bytes()).hexdigest(),
                "state":1, "key":KEY, "room":ROOM, "object":OBJECT, "changed":changed,
            },indent=2)+"\n")
        except Exception:
            with suppress(BrowserError):
                page.screenshot(path=str(output / "object-key-browser-last.png"),timeout=5000)
            raise
        finally:
            chromium.close()


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]), "--author-only" in sys.argv[3:], "--resume" in sys.argv[3:])
