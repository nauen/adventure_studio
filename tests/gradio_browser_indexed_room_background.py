"""Preserve art-directed palette slots in a real reopened Lighthouse project."""
from dataclasses import replace
from hashlib import sha256
import json
import os
from pathlib import Path
import re
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_binary import parse_chunks
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_indexed_palette import IndexedArtwork, swap_palette_slots
from adventure_studio.studio_project import parse_studio_project

ROOM = "Harbor"
SLOTS = (18, 19)
MARKER_WORLD = (100, 110)
MARKER_SLOT = 20


def harbor_palette_bytes(data, width):
    plain = bytes(byte ^ 0x69 for byte in data)
    world, = parse_chunks(plain)
    matches = []
    for location in world.find("LFLF"):
        for room in location.find("ROOM"):
            header, = room.find("RMHD")
            if int.from_bytes(plain[header.offset+8:header.offset+10], "little") == width:
                palettes, = room.find("PALS")
                wrapper, = palettes.find("WRAP")
                entries, = wrapper.find("APAL")
                matches.append(plain[entries.offset+8:entries.end])
    match, = matches
    return match


def run(lighthouse, compiler, output):
    output.mkdir(parents=True, exist_ok=True)
    story, raw = parse_studio_project(lighthouse.read_text())
    project = parse_document(raw)
    room, = [r for r in project.rooms if r.name == ROOM]
    width, height = room.geometry.room_width, room.geometry.room_height
    artwork = IndexedArtwork(width, height, room.palette, room.pixels)
    swapped = swap_palette_slots(artwork, *SLOTS)
    edited = bytearray(swapped.indices)
    x, y = MARKER_WORLD
    for row in range(y-3, y+4):
        edited[row*width+x-4:row*width+x+5] = bytes([MARKER_SLOT]) * 9
    good = replace(swapped, indices=bytes(edited))
    expected_room = replace(room, pixels=good.indices, palette=good.palette,
                            authored_background=True)
    expected = replace(project, rooms=tuple(expected_room if item is room else item
                                             for item in project.rooms))
    source = output / "harbor-exact-indexed.bmp"
    invalid = output / "harbor-protected-index.bmp"
    source.write_bytes(good.bmp())
    invalid.write_bytes(swap_palette_slots(artwork, 0, SLOTS[0]).bmp())

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
        status = page.locator("#native-project-report textarea, #native-project-report input")
        preview_status = page.locator("#native-indexed-background-status textarea, #native-indexed-background-status input")
        upload = page.locator("#native-indexed-background-file input[type=file]")
        accept = page.locator("#native-indexed-background-apply")

        def open_project(path, editor=True):
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            page.get_by_role("tab", name="Native Interaktionsabläufe").click()
            expect(status).to_have_value(re.compile("Story, Actors, Costumes und Interaktionen gemeinsam geladen"),
                                         timeout=60000)
            room_field = page.locator("#native-room input")
            if room_field.input_value() != ROOM:
                room_field.press("ArrowDown")
                page.locator("#native-room").get_by_role("option", name=ROOM, exact=True).click(no_wait_after=True)
            expect(room_field).to_have_value(ROOM, timeout=30000)
            if editor:
                open_editor()

        def open_editor():
            if not page.locator("#native-indexed-background-file").is_visible():
                page.locator("#native-indexed-background").locator("button").first.press("Enter")
            expect(page.locator("#native-indexed-background-file")).to_be_visible(timeout=30000)

        def download(button, widget, path):
            page.locator(button).click()
            link = page.locator(widget + " a[download]").first
            expect(link).to_be_visible(timeout=180000)
            with page.expect_download(timeout=60000) as artifact:
                link.click()
            artifact.value.save_as(str(path))

        try:
            open_project(lighthouse)
            upload.set_input_files(str(source))
            page.locator("#native-indexed-background-preview").click()
            expect(preview_status).to_have_value(re.compile("Geänderte RGB-Plätze: 18, 19. Noch nicht übernommen."),
                                                 timeout=30000)
            expect(accept).to_be_enabled()
            accept.click()
            expect(status).to_have_value(f"Indizierter Raumhintergrund für {ROOM} gespeichert.", timeout=30000)
            saved = output / "lighthouse-exact-indexed.studio.json"
            download("#studio-project-save", "#studio-project-download", saved)
            new_story, native = parse_studio_project(saved.read_text())
            assert new_story == story and parse_document(native) == expected
            open_project(saved, editor=False)
            page.get_by_text("Spielbares SCUMM-ZIP erzeugen (experimentell)", exact=True).click(no_wait_after=True)
            page.locator("#studio-scummc-path textarea, #studio-scummc-path input").fill(str(compiler))
            linked = output / "adventure.zip"
            download("#native-game-export-button", "#native-game-export-file", linked)
            with ZipFile(linked) as bundle:
                assert parse_document(bundle.read("project.json").decode()) == expected
                entries = harbor_palette_bytes(bundle.read("tentacle.001"), width)
                expected_bytes = bytes(value for row in good.palette for value in row)
                assert entries.startswith(expected_bytes)
                hashes = {name: sha256(bundle.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
            open_editor()
            upload.set_input_files(str(invalid))
            page.locator("#native-indexed-background-preview").click()
            expect(preview_status).to_have_value(re.compile("Kein gültiger Hintergrund: .*Objektfarben ändern: 0"),
                                                timeout=30000)
            expect(accept).to_be_disabled()
            (output / "browser-indexed-background.json").write_text(json.dumps({
                "passed": True, "room": ROOM, "native_palette_slots": list(SLOTS),
                "linked_sha256": hashes, "marker_world": MARKER_WORLD, "marker_rgb": good.palette[MARKER_SLOT],
                "sky_rgb": room.palette[0], "baseline_marker_rgb": room.palette[room.pixels[y*width+x]],
            }, indent=2) + "\n")
        except Exception:
            page.screenshot(path=str(output / "indexed-background-failure.png"), full_page=True)
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    run(Path(os.environ["ADVENTURE_STUDIO_INDEXED_BACKGROUND_PROJECT"]),
        Path(os.environ["ADVENTURE_STUDIO_SCUMMC"]),
        Path(os.environ["ADVENTURE_STUDIO_INDEXED_BACKGROUND_EVIDENCE"]))
