"""Choose two points on the normal room image and preserve them when reopening."""
from contextlib import suppress
from dataclasses import replace
from hashlib import sha256
import re
from pathlib import Path
import sys

from playwright.sync_api import expect, sync_playwright
from adventure_studio.scumm_assets import ObjectImageState
from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.studio_object_initial_image import selected_room_object
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from gradio_browser_v6_costume_preload import download, open_project, select
from replay_v6_object_image_walk_point import ROOM, PANEL
from adventure_studio.scumm_export_inspection import inspect_export
from adventure_studio.studio_linked_object import read_linked_object


def verify(path):
    story, raw = parse_studio_project(path.read_text())
    room, = (r for r in parse_document(raw).rooms if r.name == ROOM)
    obj, = (o for o in room.hotspots if o.id == PANEL)
    assert obj.image_walk_points == ((1, -64, 60), (4, 84, 60)), obj.image_walk_points


def run(output, reference):
    output.mkdir(parents=True, exist_ok=True)
    seed, saved, mobile = (output / name for name in ("seed.studio.json", "saved.studio.json", "mobile.studio.json"))
    donor = reference / "1440.zip"
    assert sha256(donor.read_bytes()).hexdigest() == "fde248397bd06da469d121d789cf08dcf972ee4d8c003b3036128ae67cd8908d"
    story, raw = parse_studio_project((reference / "seed.studio.json").read_text())
    document, room, target = selected_room_object(raw, ROOM, PANEL)
    placeholder = target
    for number, _ in target.image_states():
        placeholder = placeholder.with_image_state(number, ObjectImageState(bytes(target.width * target.height)))
    revised = replace(room, hotspots=tuple(placeholder if item is target else item for item in room.hotspots))
    raw = canonical_json(replace(document, rooms=tuple(revised if item is room else item for item in document.rooms)))
    seed.write_text(canonical_studio_project(story, raw))
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, entry, stored in ((1440, seed, saved), (430, saved, mobile)):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                print(f"{width} px: Projekt öffnen", flush=True)
                open_project(page, entry, width == 430)
                print(f"{width} px: Raumobjekt wählen", flush=True)
                select(page, "native-hotspot", PANEL)
                report = page.locator("#native-object-walk-point textarea, #native-object-walk-point input")
                print(f"{width} px: Gespeicherten Anfangspunkt prüfen", flush=True)
                expect(report).to_have_value("Bild 1: 112, 40" if width == 1440 else "Bild 1: 48, 100")
                if width == 1440:
                    page.get_by_text("Objektbildfolge aus einem Spielpaket übernehmen", exact=True).click()
                    source = page.locator("#linked-object-archive")
                    source.locator("input[type=file]").set_input_files(str(donor))
                    expect(source.get_by_text(donor.name, exact=False).first).to_be_visible()
                    page.locator("#linked-object-load").click()
                    picker = page.locator("#linked-object-source")
                    picker.get_by_role("combobox").click()
                    picker.get_by_role("option", name=re.compile(r"^Wegmarke · Raum 4 · 31$")).click()
                    page.locator("#linked-object-preview").click()
                    expect(page.locator("#linked-object-note")).to_contain_text("4 Objektbilder")
                    expect(page.locator("#linked-object-apply")).to_be_enabled()
                    page.locator("#linked-object-apply").click()
                    expect(page.locator("#linked-object-note")).to_contain_text("Geprüfte Objektbildfolge übernommen")
                for state, x in ((1, 48), (4, 196)):
                    print(f"{width} px: Objektbild wählen", flush=True)
                    select(page, "native-object-walk-image", f"Bild {state}")
                    print(f"{width} px: Anlaufpunkt auslesen", flush=True)
                    expect(report).to_have_value(f"Bild {state}: {x}, 100")
                print(f"{width} px: Studio-Projekt speichern", flush=True)
                download(page, "studio-project-save", "studio-project-download", stored)
                verify(stored)
                print(f"{width} px: Spiel exportieren", flush=True)
                download(page, "native-game-export-button", "native-game-export-file", output / f"{width}.zip")
            except Exception:
                with suppress(Exception):
                    (output / f"failure-{width}.txt").write_text(page.locator("body").aria_snapshot(timeout=3000))
                with suppress(Exception):
                    page.screenshot(path=str(output / f"failure-{width}.png"), timeout=5000)
                raise
            finally:
                page.close()
        browser.close()
    assert saved.read_bytes() == mobile.read_bytes()
    assert (output / "1440.zip").read_bytes() == (output / "430.zip").read_bytes()
    key = "room-4/room/OBIM-7"
    def appearance(archive):
        frames = read_linked_object(inspect_export(archive), key).frames
        return [(image.tobytes(), masks, point) for image, masks, point in frames]
    assert appearance(donor) == appearance(output / "430.zip")


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
