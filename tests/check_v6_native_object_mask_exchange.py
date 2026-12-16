"""Normal Studio native-mask preview to open-object image, including a fresh phone save."""
from dataclasses import replace
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import os
import re
import sys
from zipfile import ZipFile

from PIL import Image
from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_assets import destination_fixture, scrolling_fixture
from adventure_studio.scumm_binary import parse_chunks
from adventure_studio.scumm_project import GameDocument, canonical_json, parse_document
from gradio_browser_v6_costume_preload import download, select
from test_studio_zplane_exchange import one_pixel_mask


def open_image_mask(data):
    root, = parse_chunks(data)
    image, = (i for block in root.find("LFLF") for room in block.find("ROOM")
              for obj in room.find("OBIM") for i in obj.find("IM02") if i.find("ZP01"))
    mask, = image.find("ZP01")
    return data[mask.offset:mask.end]


def native_fixture(path):
    # The pinned #258 artifact contains the original linked clear/masked
    # games, their separate Studio projects, and the stock screenshot.
    verified = {
        "secondmasked/tentacle.001": "a670bc085a8176fdc9173e1b94bdd67017edd85e4ac8d161d35a6887e1b1c02b",
        "secondclear-project.json": "4b9b2bd69a2f6a46917aed432e77e3dbe821d584415ce50b3d6aa98edc62ebdf",
        "secondmasked-project.json": "ec2880ee58bf75618b1cae0e54ec9142497d038fb23b834346257ad23fc0459e",
    }
    with ZipFile(path) as evidence:
        content = {name: evidence.read(name) for name in verified}
    assert all(sha256(content[name]).hexdigest() == digest for name, digest in verified.items())
    raw = content["secondclear-project.json"].decode()
    wanted = parse_document(content["secondmasked-project.json"].decode())
    data = bytes(byte ^ 0x69 for byte in content["secondmasked/tentacle.001"])
    original_zp = open_image_mask(data)
    assert sha256(original_zp).hexdigest() == (
        "d8eb93af1f893a4ccba0997ea744695912d80f9ae1b5319991bd55e4b2bb4970")
    curtain = next(h for r in wanted.rooms if r.name == "Harbor" for h in r.hotspots if h.id == "Curtain")
    return raw, "Curtain", original_zp, curtain.open_object_zplane_pixels


def model_fixture():
    room = scrolling_fixture()
    door = next(item for item in room.hotspots if item.id == "Door")
    width, height = door.width, door.height
    room = replace(room, hotspots=tuple(
        replace(item, object_zplane_pixels=bytes([1]) * width * height)
        if item.id == door.id else item for item in room.hotspots))
    raw = canonical_json(GameDocument("native_object_mask_exchange", (room, destination_fixture())))
    return raw, door.id, one_pixel_mask(width, height), b"\x01" + bytes(width * height - 1)


def run(output, evidence=None, export_game=False):
    output.mkdir(parents=True, exist_ok=True)
    raw, object_id, native, target = native_fixture(evidence) if evidence else model_fixture()
    seed, source = output / "fixture.json", output / "ZP01"
    seed.write_text(raw)
    source.write_bytes(native)
    original = parse_document(raw)
    original_room = next(r for r in original.rooms if r.name == "Harbor")
    door = next(h for h in original_room.hotspots if h.id == object_id)
    width, height = door.width, door.height
    expected_room = replace(original_room, hotspots=tuple(
        replace(item, open_object_zplane_pixels=target)
        if item.id == object_id else item for item in original_room.hotspots))
    expected = replace(original, rooms=tuple(expected_room if r.name == "Harbor" else r for r in original.rooms))
    with sync_playwright() as pw:
        chrome = os.environ.get("CHROME_EXECUTABLE")
        browser = pw.chromium.launch(**({"executable_path": chrome} if chrome else {"channel": "chrome"}),
                                     headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=30000)
        desktop_save = output / "desktop-saved.json"
        desktop_game = output / "desktop-game.zip"
        phone_game = output / "phone-game.zip"

        def open_project(path, viewport):
            page = browser.new_page(viewport={"width": viewport, "height": 900}, accept_downloads=True)
            page.set_default_timeout(30000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            tab_name = "Native Interaktionsabläufe"
            native = page.get_by_role("tab", name=tab_name, exact=True)
            if viewport == 430:
                page.get_by_role("button", name="More tabs", exact=True).click()
                page.get_by_role("button", name=tab_name, exact=True).click()
            else:
                native.click()
            expect(native).to_have_attribute("aria-selected", "true")
            page.locator("#native-project-file input[type=file]").set_input_files(str(path))
            expect(status(page)).to_have_value("Natives Projekt geladen und validiert")
            return page

        def status(page):
            return page.locator("#native-project-report textarea, #native-project-report input")

        desktop = open_project(seed, 1440)
        try:
            select(desktop, "native-room", "Harbor")
            pane = desktop.locator("#native-zplane-exchange")
            pane.get_by_text("Native Z-Ebene als Bild öffnen", exact=True).click()
            pane.locator("input[type=file]").set_input_files(str(source))
            pane.get_by_role("checkbox", name="Maße des gewählten Raums verwenden").uncheck()
            for field, number in (("width", width), ("height", height)):
                control = pane.locator(f"#native-zplane-exchange-{field} input")
                expect(control).to_be_enabled()
                control.fill(str(number))
                control.press("Tab")
            pane.locator("#native-zplane-exchange-review").click()
            note = pane.locator("#native-zplane-exchange-status textarea, #native-zplane-exchange-status input")
            expect(note).to_have_value(re.compile(rf"ZP01: {width} × {height} Pixel, {target.count(1)} verdeckend"))
            expect(pane.locator("#native-zplane-exchange-adopt")).to_be_disabled()
            png_file = output / "recovered.png"
            with desktop.expect_download() as downloaded:
                pane.locator("#native-zplane-exchange-png a[download]").click()
            downloaded.value.save_as(str(png_file))
            with Image.open(BytesIO(png_file.read_bytes())) as image:
                assert image.size == (width, height)
                assert image.convert("L").tobytes() == bytes(pixel * 255 for pixel in target)
            unchanged = output / "review-only.json"
            download(desktop, "native-project-export-button", "native-project-export-file", unchanged)
            assert parse_document(unchanged.read_text()) == original
            select(desktop, "native-hotspot", door.id)
            select(desktop, "native-object-zplane-state", "Offenes Bild (2)")
            desktop.locator("#native-object-zplane-file input[type=file]").set_input_files(str(png_file))
            desktop.locator("#native-object-zplane-add").click()
            expect(status(desktop)).to_have_value(re.compile(f"Objekt-Z-Maske für {object_id}, Bildzustand 2 importiert"))
            download(desktop, "native-project-export-button", "native-project-export-file", desktop_save)
            assert parse_document(desktop_save.read_text()) == expected
            if export_game:
                download(desktop, "native-game-export-button", "native-game-export-file", desktop_game)
        finally:
            desktop.close()
        phone = open_project(desktop_save, 430)
        try:
            phone_save = output / "phone-saved.json"
            download(phone, "native-project-export-button", "native-project-export-file", phone_save)
            assert phone_save.read_bytes() == desktop_save.read_bytes()
            if evidence:
                with ZipFile(evidence) as accepted:
                    assert phone_save.read_bytes() == accepted.read("secondmasked-project.json")
            if export_game:
                download(phone, "native-game-export-button", "native-game-export-file", phone_game)
                assert phone_game.read_bytes() == desktop_game.read_bytes()
                with ZipFile(phone_game) as linked:
                    data = bytes(byte ^ 0x69 for byte in linked.read("tentacle.001"))
                from adventure_studio.scumm_zplane_decode import decode_zplane
                result = open_image_mask(data)
                assert decode_zplane(result, width, height).pixels == target
                print(f"Current linked IM02/ZP01 {sha256(result).hexdigest()} from exact Desktop/Phone export")
        finally:
            phone.close()
            browser.close()
    print("Native ZP01 pixels preserved in active IM02 only; fresh 430px save is exact")


if __name__ == "__main__":
    args = [arg for arg in sys.argv[1:] if arg != "--export-game"]
    run(Path(args[0]), Path(args[1]) if len(args) > 1 else None, "--export-game" in sys.argv)
