"""Reopen the default ScummC walkboxes of a real Studio game in the visual editor."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from adventure_studio.scumm_boxedit_io import read_boxedit
from adventure_studio.scumm_export_inspection import inspect_export
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_walkbox_exchange import apply_room_walkbox_exchange, preview_room_walkbox_exchange

SOURCE = "dd5e9494daeec048e6e28fe17f6360286461da1b8a646894425546afdb92eda4"
ROOM, NUMBER = "Airlock", 5
FILE, BUTTON = "native-export-room-box-file", "native-export-room-box-save"


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def segments(archive):
    return {r.tag: r.data for r in inspect_export(archive)
            if r.room == NUMBER and r.in_room and r.tag in ("BOXD", "BOXM", "SCAL")}


def browser(output):
    from playwright.sync_api import expect, sync_playwright
    from check_v6_live_action_bar import download_game
    from gradio_browser_v6_costume_preload import download, open_project, select

    source, project = output / "base.zip", output / "base.studio.json"
    assert sha(source) == SOURCE
    original = segments(source)
    assert original["SCAL"][8:] == bytes(20)
    story, raw = parse_studio_project(project.read_text())
    saved = output / "reimported.studio.json"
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
                select(page, "native-export-inspect-room", f"Raum {NUMBER}")
                box = output / f"{width}.box"
                download(page, BUTTON, FILE, box)
                data = box.read_bytes()
                assert data.startswith(original["BOXD"] + original["BOXM"])
                assert read_boxedit(data).scale_bytes == bytes(32)
                if width == 1440:
                    select(page, "native-room", ROOM)
                    panel = page.get_by_text("Laufzonen-Dateien austauschen", exact=True)
                    upload = page.locator("#native-box-exchange-file")
                    if not upload.is_visible():
                        panel.click()
                    expect(upload).to_be_visible()
                    upload.locator('input[type="file"]').set_input_files(str(box))
                    page.locator("#native-box-exchange-preview").click()
                    apply = page.locator("#native-box-exchange-apply")
                    expect(apply).to_be_enabled()
                    apply.click()
                    expect(page.locator("#native-project-report :is(textarea,input)").first).to_have_value(
                        re.compile(f"Laufzonen-Daten für {ROOM} im Projekt übernommen"))
                    download(page, "studio-project-save", "studio-project-download", saved)
                    preview = preview_room_walkbox_exchange(raw, ROOM, data)
                    expected = apply_room_walkbox_exchange(raw, ROOM, preview)
                    assert parse_studio_project(saved.read_text()) == (story, expected)
                download_game(page, output / f"game-{width}.zip")
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                (output / f"chrome-{width}-aria.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.context.close()
        app.close()

    assert sha(output / "430.box") == sha(output / "1440.box")
    assert sha(output / "game-430.zip") == sha(output / "game-1440.zip")
    rebuilt = segments(output / "game-430.zip")
    assert rebuilt["BOXD"] == original["BOXD"] and rebuilt["BOXM"] == original["BOXM"]
    assert rebuilt["SCAL"][8:] == bytes(32)
    (output / "browser-default-boxes.json").write_text(json.dumps({
        "source_sha256": SOURCE, "export_sha256": sha(output / "game-430.zip"),
        "walkboxes_sha256": sha(output / "430.box"), "boxd_unchanged": True, "boxm_unchanged": True,
        "empty_scale_bytes": [20, 32], "saved_sha256": sha(saved),
    }, indent=2) + "\n")


def native(output):
    from adventure_studio.scumm_station_probe import run as station
    from check_v6_named_native_inspection import extract

    evidence = json.loads((output / "browser-default-boxes.json").read_text())
    archive = output / "game-430.zip"
    assert sha(archive) == sha(output / "game-1440.zip") == evidence["export_sha256"]
    game = extract(archive, output / "game")
    trace = station(game, output / "native", game / "project.json")
    assert trace["passed"] and trace["native_both_endings_same_visible_consequence"] and trace["native_checkpoint_unchanged"]
    (output / "native-default-boxes.json").write_text(json.dumps({
        **evidence, "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    {"browser": browser, "native": native}[sys.argv[1]](Path(sys.argv[2]))
