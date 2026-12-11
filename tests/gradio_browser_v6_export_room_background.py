"""Recover indexed room art from a verified package and reuse it in Studio."""
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from PIL import Image

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project
from check_v6_named_native_inspection import extract

ROOMS = ((5, "Airlock"), (4, "Service"))
NORMAL_SHA = "38e840b116bbccc83500c73d5b48ec53738fff472ce4aeb3b979ab451a3346ba"


def run(evidence, output):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import download, open_project, select

    output.mkdir(parents=True, exist_ok=True)
    package = output / "original.zip"
    start = output / "station.studio.json"
    saved, rebuilt = output / "reimported.studio.json", output / "reimported.zip"
    with ZipFile(evidence) as archive:
        package.write_bytes(archive.read("normal.zip"))
        start.write_bytes(archive.read("calculation.studio.json"))
        prior = json.loads(archive.read("native-inspection.json"))
    assert sha256(package.read_bytes()).hexdigest() == NORMAL_SHA == prior["normal_archive"]
    assert prior["both_endings_passed"] and prior["checkpoint_unchanged"]
    story, raw = parse_studio_project(start.read_text())
    original = parse_document(raw)
    rooms = {room.name: room for room in original.rooms}
    expected = None
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        downloads = {}
        for width in (1440, 430):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, start if width == 1440 else saved, width == 430)
                page.locator("#native-export-inspect-source input[type=file]").set_input_files(str(package))
                page.locator("#native-export-inspect").click()
                expect(page.locator("#native-export-inspect-status textarea")).to_have_value(re.compile(r"original.zip: 5 Räume"))
                button, widget = "native-export-room-image-save", "native-export-room-image-file"
                link = page.locator(f"#{widget} a[download]")
                for number, name in ROOMS:
                    select(page, "native-export-inspect-room", f"Raum {number}")
                    expect(link).to_have_count(0)
                    expect(page.locator(f"#{button}")).to_be_enabled()
                    png = output / f"{name}-{width}.png"
                    download(page, button, widget, png)
                    if width == 430:
                        assert png.read_bytes() == downloads[name].read_bytes()
                    else:
                        downloads[name] = png
                    with Image.open(png) as bitmap:
                        initial = rooms[name]
                        assert bitmap.mode == "P"
                        assert bitmap.size == (initial.geometry.room_width, initial.geometry.room_height)
                        assert bitmap.tobytes() == initial.pixels
                        colors = bitmap.getpalette()
                        flat = [value for color in initial.palette for value in color]
                        assert colors[:len(flat)] == flat
                        if width == 1440 and name == "Airlock":
                            expected = replace(initial, authored_background=True,
                                               palette=tuple(tuple(colors[i:i + 3]) for i in range(0, len(colors), 3)))
                select(page, "native-export-inspect-room", "Alle Räume")
                expect(link).to_have_count(0)
                expect(page.locator(f"#{button}")).to_be_disabled()
                if width == 1440:
                    select(page, "native-room", "Airlock")
                    editor = page.locator("#native-indexed-background-file")
                    if not editor.is_visible():
                        page.locator("#native-indexed-background").locator("button").first.press("Enter")
                    expect(editor).to_be_visible()
                    editor.locator("input[type=file]").set_input_files(str(downloads["Airlock"]))
                    page.locator("#native-indexed-background-preview").click()
                    apply = page.locator("#native-indexed-background-apply")
                    expect(apply).to_be_enabled()
                    apply.click()
                    expect(page.locator("#native-project-report :is(textarea,input)").first).to_have_value(
                        "Indizierter Raumhintergrund für Airlock gespeichert.")
                    download(page, "studio-project-save", "studio-project-download", saved)
                    saved_story, saved_raw = parse_studio_project(saved.read_text())
                    assert saved_story == story
                    assert expected is not None
                    assert parse_document(saved_raw) == replace(original, rooms=tuple(
                        expected if item.name == "Airlock" else item for item in original.rooms))
                else:
                    download(page, "native-game-export-button", "native-game-export-file", rebuilt)
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                (output / f"chrome-{width}-aria.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.context.close()
        browser.close()

    original_bytes, rebound = {}, {}
    for bundle, report in ((package, original_bytes), (rebuilt, rebound)):
        with ZipFile(bundle) as archive:
            for name in ("tentacle.000", "tentacle.001"):
                report[name] = sha256(archive.read(name)).hexdigest()
    if original_bytes != rebound:
        from adventure_studio.scumm_station_probe import run as station
        game = extract(rebuilt, output / "native-game")
        result = station(game, output / "native-reimported", game / "project.json")
        assert result["passed"] and result["native_both_endings_same_visible_consequence"] and result["native_checkpoint_unchanged"]
    (output / "evidence.json").write_text(json.dumps({
        "original_archive": NORMAL_SHA, "room_image_pngs": {
            name: sha256(path.read_bytes()).hexdigest() for name, path in downloads.items()},
        "exact_linked_reuse": original_bytes == rebound, "original_linked": original_bytes, "rebuilt_linked": rebound,
        "both_endings_passed": True, "checkpoint_unchanged": True, "reopen_width": 430,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
