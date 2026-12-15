"""Recover a real open-object image and its mask, then restore both together."""
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_export_inspection import inspect_export
from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.scumm_room_graphics import object_graphics_archive
from gradio_browser_v6_costume_preload import download, select


ROOM, OBJECT, SOURCE_KEY = "Harbor", "Curtain", "room-3/room/OBIM-7"
SOURCE_SHA = "3907f11174b8efedb62c8e982e85dda56360c44bc813d953e7a571ae30bdb5e2"


def find(document):
    room, = (r for r in document.rooms if r.name == ROOM)
    obj, = (h for h in room.hotspots if h.id == OBJECT)
    return room, obj


def run(source, output):
    output.mkdir(parents=True, exist_ok=True)
    assert sha256(source.read_bytes()).hexdigest() == SOURCE_SHA
    graphics = object_graphics_archive(inspect_export(source), SOURCE_KEY, 2)
    with ZipFile(source) as archive:
        original = parse_document(archive.read("project.json").decode())
    room, obj = find(original)
    expected = obj.image_state(2)
    assert expected.masks and expected.masks != obj.image_state(1).masks
    blank = obj.with_image_state(2, replace(expected, pixels=bytes(len(expected.pixels)), masks=()))
    changed_room = replace(room, hotspots=tuple(blank if h is obj else h for h in room.hotspots))
    draft = replace(original, rooms=tuple(changed_room if r is room else r for r in original.rooms))
    seed, saved, mobile = (output / name for name in ("seed.json", "desktop.json", "phone.json"))
    seed.write_text(canonical_json(draft))
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, start, target in ((1440, seed, saved), (430, saved, mobile)):
            with browser.new_context(viewport={"width": width, "height": 900}, accept_downloads=True) as context:
                page = context.new_page()
                page.set_default_timeout(60000)
                for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                    page.route(f"https://{host}/**", lambda route: route.abort())
                page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
                tab = "Native Interaktionsabläufe"
                if width == 430:
                    page.get_by_role("button", name="More tabs", exact=True).click()
                    page.get_by_role("button", name=tab, exact=True).click()
                else:
                    page.get_by_role("tab", name=tab, exact=True).click()
                page.locator("#native-project-file input[type=file]").set_input_files(str(start))
                report = page.locator("#native-project-report :is(textarea,input)").first
                expect(report).to_have_value("Natives Projekt geladen und validiert")
                select(page, "native-room", ROOM)
                select(page, "native-hotspot", OBJECT)
                page.locator("#native-export-inspect-source input[type=file]").set_input_files(str(source))
                page.locator("#native-export-inspect").click()
                expect(page.locator("#native-export-inspect-status textarea")).to_have_value(re.compile("Räume"))
                select(page, "native-export-inspect-room", "Raum 3")
                select(page, "native-export-inspect-kind", "OBIM")
                select(page, "native-export-inspect-entry", "Raum 3 · OBIM · Position 8")
                select(page, "native-export-object-state", "Zustand 2")
                bundle = output / f"graphics-{width}.zip"
                download(page, "native-export-object-graphics-save", "native-export-object-file", bundle)
                assert bundle.read_bytes() == graphics
                if width == 1440:
                    panel = page.locator("#native-indexed-object-image")
                    field = panel.locator("#native-indexed-object-image-file input[type=file]")
                    if not panel.locator("#native-indexed-object-image-file").is_visible():
                        panel.locator("button").first.press("Enter")
                    select(page, "native-indexed-object-image-state", "IM02")
                    field.set_input_files(str(bundle))
                    page.locator("#native-indexed-object-image-review").click()
                    note = page.locator("#native-indexed-object-image-status textarea")
                    expect(note).to_have_value(re.compile("durch 1 Masken aus dem Paket ersetzt"))
                    page.locator("#native-indexed-object-image-apply").click()
                    expect(report).to_have_value(f"Indiziertes Objektbild für {ROOM}/{OBJECT} IM02 gespeichert.")
                download(page, "native-project-export-button", "native-project-export-file", target)
                actual_document = parse_document(target.read_text())
                new_room, new_obj = find(actual_document)
                assert new_obj.image_state(2) == expected
                assert replace(new_obj, indexed_sprite_states=obj.indexed_sprite_states) == obj
                assert replace(actual_document, rooms=tuple(
                    room if item is new_room else item for item in actual_document.rooms)) == original
                assert replace(new_room, hotspots=tuple(obj if h is new_obj else h for h in new_room.hotspots)) == room
                game_export = output / f"game-{width}.zip"
                download(page, "native-game-export-button", "native-game-export-file", game_export)
                assert object_graphics_archive(inspect_export(game_export), SOURCE_KEY, 2) == graphics
        browser.close()
    assert saved.read_bytes() == mobile.read_bytes()
    assert (output / "game-1440.zip").read_bytes() == (output / "game-430.zip").read_bytes()


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
