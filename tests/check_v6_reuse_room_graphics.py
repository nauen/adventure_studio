"""Recover a real room's backdrop and depth masks and reuse them through Studio."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from PIL import Image

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project

SOURCE = "dd5e9494daeec048e6e28fe17f6360286461da1b8a646894425546afdb92eda4"
BUTTON, FILE = "native-export-room-graphics-save", "native-export-room-graphics-file"


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def browser(output):
    from playwright.sync_api import expect, sync_playwright
    from check_v6_live_action_bar import download_game
    from gradio_browser_v6_costume_preload import download, open_project, select

    source, project = output / "base.zip", output / "base.studio.json"
    assert sha(source) == SOURCE
    with ZipFile(source) as bundle:
        original = next(r for r in parse_document(bundle.read("project.json").decode()).rooms if r.name == "Service")
    story, raw = parse_studio_project(project.read_text())
    saved = output / "restored.studio.json"
    with sync_playwright() as pw:
        app = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, start in ((1440, project), (430, saved)):
            page = app.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, start, width == 430)
                page.locator("#native-export-inspect-source input[type=file]").set_input_files(str(source))
                page.locator("#native-export-inspect").click()
                expect(page.locator("#native-export-inspect-status textarea")).to_have_value(re.compile("base.zip: 5 Räume"))
                expect(page.locator(f"#{BUTTON}")).to_be_disabled()
                select(page, "native-export-inspect-room", "Raum 4")
                graphics = output / f"graphics-{width}.zip"
                download(page, BUTTON, FILE, graphics)
                ordinary = output / f"backdrop-{width}.png"
                download(page, "native-export-room-image-save", "native-export-room-image-file", ordinary)
                with ZipFile(graphics) as bundle:
                    assert bundle.namelist() == ["hintergrund.png", "ZP01.png"]
                    backdrop, mask = bundle.read("hintergrund.png"), bundle.read("ZP01.png")
                assert backdrop == ordinary.read_bytes()
                with Image.open(BytesIO(backdrop)) as image:
                    assert image.mode == "P" and image.tobytes() == original.pixels
                with Image.open(BytesIO(mask)) as image:
                    assert image.tobytes() == bytes(255 * pix for pix in original.zplanes[0].pixels)
                select(page, "native-export-inspect-room", "Raum 5")
                expect(page.locator(f"#{FILE} a[download]")).to_have_count(0)
                other = output / f"airlock-{width}.zip"
                download(page, BUTTON, FILE, other)
                with ZipFile(other) as bundle:
                    assert bundle.namelist() == ["hintergrund.png"]
                if width == 1440:
                    select(page, "native-room", "Service")
                    editor = page.locator("#native-indexed-background-file")
                    if not editor.is_visible():
                        page.locator("#native-indexed-background button").first.press("Enter")
                    expect(editor).to_be_visible()
                    editor.locator("input[type=file]").set_input_files(str(ordinary))
                    page.locator("#native-indexed-background-preview").click()
                    apply = page.locator("#native-indexed-background-apply")
                    expect(apply).to_be_enabled()
                    apply.click()
                    expect(page.locator("#native-project-report :is(textarea,input)").first).to_have_value(
                        "Indizierter Raumhintergrund für Service gespeichert.")
                    mask_file = output / "ZP01.png"
                    mask_file.write_bytes(mask)
                    page.locator("#native-zplane-file input[type=file]").set_input_files(str(mask_file))
                    page.locator("#native-zplane-add").click()
                    expect(page.locator("#native-project-report :is(textarea,input)").first).to_have_value(
                        re.compile(r"Z-Ebene 1 für Service gespeichert"))
                    download(page, "studio-project-save", "studio-project-download", saved)
                    saved_story, saved_raw = parse_studio_project(saved.read_text())
                    assert saved_story == story
                    before, after = parse_document(raw), parse_document(saved_raw)
                    room = next(r for r in after.rooms if r.name == "Service")
                    assert room.pixels == original.pixels and room.zplanes == original.zplanes
                    assert tuple(r for r in after.rooms if r.name != "Service") == tuple(
                        r for r in before.rooms if r.name != "Service")
                download_game(page, output / f"game-{width}.zip")
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                (output / f"chrome-{width}-aria.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.context.close()
        app.close()

    assert sha(output / "graphics-430.zip") == sha(output / "graphics-1440.zip")
    assert sha(output / "game-430.zip") == sha(output / "game-1440.zip")
    assert sha(output / "airlock-430.zip") == sha(output / "airlock-1440.zip")
    (output / "browser-room-graphics.json").write_text(json.dumps({
        "source_sha256": SOURCE, "export_sha256": sha(output / "game-430.zip"),
        "graphics_sha256": sha(output / "graphics-430.zip"),
        "occlusion_pixels": original.zplanes[0].pixels.count(1),
    }, indent=2) + "\n")


def native(output):
    from adventure_studio.scumm_export_inspection import inspect_export
    from adventure_studio.scumm_room_graphics import room_graphics_archive
    from adventure_studio.scumm_station_probe import run as station
    from check_v6_named_native_inspection import extract

    evidence = json.loads((output / "browser-room-graphics.json").read_text())
    archive, original = output / "game-430.zip", output / "base.zip"
    assert sha(archive) == sha(output / "game-1440.zip") == evidence["export_sha256"]
    assert sha(original) == SOURCE
    assert room_graphics_archive(inspect_export(archive), 4) == (output / "graphics-430.zip").read_bytes()
    with ZipFile(original) as before, ZipFile(archive) as after:
        identical = all(before.read(name) == after.read(name)
                        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "story.json"))
    if not identical:
        game = extract(archive, output / "game")
        result = station(game, output / "native", game / "project.json")
        assert result["passed"] and result["native_both_endings_same_visible_consequence"]
        assert result["native_checkpoint_unchanged"]
    (output / "native-room-graphics.json").write_text(json.dumps({
        **evidence, "linked_graphics_identical": True, "native_game_files_unchanged": identical,
        "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    {"browser": browser, "native": native}[sys.argv[1]](Path(sys.argv[2]))
