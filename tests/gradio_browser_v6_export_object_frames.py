"""Recover and reuse two indexed states of a real SCUMM object in Studio."""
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

ROOM, OBJECT = "Airlock", "WindowPanel"
NORMAL_SHA = "12475b66ad91bb0505d1d7513dc8359d4353d5df72fdd4ad05171ecbbb8e52a8"


def linked(package):
    with ZipFile(package) as archive:
        return {name: sha256(archive.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}


def run(evidence, output):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import download, open_project, select

    output.mkdir(parents=True, exist_ok=True)
    package = output / "original.zip"
    start, saved = output / "station.studio.json", output / "reimported.studio.json"
    rebuilt = {width: output / f"reimported-{width}.zip" for width in (1440, 430)}
    with ZipFile(evidence) as archive:
        package.write_bytes(archive.read("normal.zip"))
        start.write_bytes(archive.read("station-existing.studio.json"))
        prior = json.loads(archive.read("Close/native-inspection.json"))
    assert sha256(package.read_bytes()).hexdigest() == NORMAL_SHA == prior["normal_archive"]
    assert prior["both_endings_passed"] and prior["checkpoint_unchanged"]
    story, raw = parse_studio_project(start.read_text())
    original = parse_document(raw)
    room = next(item for item in original.rooms if item.name == ROOM)
    hotspot = next(item for item in room.hotspots if item.id == OBJECT)
    images = {}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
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
                select(page, "native-export-inspect-room", "Raum 5")
                select(page, "native-export-inspect-kind", "OBIM")
                select(page, "native-export-inspect-entry", "Raum 5 · OBIM · Position 6")
                button, widget = "native-export-object-save", "native-export-object-file"
                link = page.locator(f"#{widget} a[download]")
                for index, expected in ((1, hotspot.sprite_pixels), (2, hotspot.open_sprite_pixels)):
                    select(page, "native-export-object-state", f"Zustand {index}")
                    expect(link).to_have_count(0)
                    png = output / f"object-{width}-{index}.png"
                    download(page, button, widget, png)
                    if width == 1440:
                        images[index] = png
                    else:
                        assert png.read_bytes() == images[index].read_bytes()
                    with Image.open(png) as bitmap:
                        assert bitmap.mode == "P"
                        assert bitmap.width * bitmap.height == len(expected)
                        assert bitmap.tobytes() == expected
                        palette = [v for color in room.palette for v in color]
                        assert bitmap.getpalette()[:len(palette)] == palette
                        assert "transparency" not in bitmap.info
                assert images[1].read_bytes() != images[2].read_bytes()
                select(page, "native-export-inspect-kind", "RMHD")
                expect(link).to_have_count(0)
                expect(page.locator("#native-export-object-images")).to_be_hidden()
                select(page, "native-room", ROOM)
                select(page, "native-hotspot", OBJECT)
                control = page.locator("#native-indexed-object-image-file")
                if not control.is_visible():
                    page.locator("#native-indexed-object-image").locator("button").first.press("Enter")
                expect(control).to_be_visible()
                select(page, "native-indexed-object-image-state", "IM02")
                if width == 1440:
                    control.locator("input[type=file]").set_input_files(str(images[2]))
                    expect(control.get_by_text(images[2].name, exact=True)).to_be_visible()
                    page.locator("#native-indexed-object-image-review").click()
                    apply = page.locator("#native-indexed-object-image-apply")
                    expect(apply).to_be_enabled()
                    apply.click()
                    expect(page.locator("#native-project-report :is(textarea,input)").first).to_have_value(
                        f"Indiziertes Objektbild für {ROOM}/{OBJECT} IM02 gespeichert.")
                    download(page, "studio-project-save", "studio-project-download", saved)
                    saved_story, saved_raw = parse_studio_project(saved.read_text())
                    assert saved_story == story
                    authored = replace(hotspot, indexed_sprite_states=tuple(sorted(set(hotspot.indexed_sprite_states) | {2})))
                    expected_room = replace(room, hotspots=tuple(authored if h.id == OBJECT else h for h in room.hotspots))
                    assert parse_document(saved_raw) == replace(original, rooms=tuple(
                        expected_room if item.name == ROOM else item for item in original.rooms))
                download(page, "native-game-export-button", "native-game-export-file", rebuilt[width])
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                (output / f"chrome-{width}-aria.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.context.close()
        browser.close()

    assert rebuilt[1440].read_bytes() == rebuilt[430].read_bytes()
    original_linked, rebuilt_linked = linked(package), linked(rebuilt[430])
    if original_linked != rebuilt_linked:
        from adventure_studio.scumm_station_probe import run as station
        game = extract(rebuilt[430], output / "native-game")
        result = station(game, output / "native-reimported", game / "project.json")
        assert result["passed"] and result["native_both_endings_same_visible_consequence"] and result["native_checkpoint_unchanged"]
    (output / "evidence.json").write_text(json.dumps({
        "original_archive": NORMAL_SHA, "room": ROOM, "object": OBJECT,
        "edit_exact_indices": True, "image_sha256": {i: sha256(p.read_bytes()).hexdigest() for i, p in images.items()},
        "rebuilt_sha256": sha256(rebuilt[430].read_bytes()).hexdigest(), "desktop_mobile_identical": True,
        "exact_linked_reuse": original_linked == rebuilt_linked, "original_linked": original_linked,
        "rebuilt_linked": rebuilt_linked, "both_endings_passed": True, "checkpoint_unchanged": True, "reopen_width": 430,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
