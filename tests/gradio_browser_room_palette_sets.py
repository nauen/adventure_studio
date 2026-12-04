"""Create and switch between Workshop palettes from the real Studio."""
import hashlib
from io import BytesIO
from dataclasses import replace
from struct import unpack_from
import json
import os
from pathlib import Path
import re
from zipfile import ZipFile

from PIL import Image
from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import DelayStep, parse_document
from adventure_studio.scumm_room_palette_sets import RoomPaletteSet, RoomPaletteSwitch
from adventure_studio.studio_project import parse_studio_project


IDENTITY = ("Workshop", "Back2", "Pull")
VARIANTS = (RoomPaletteSet("Nacht", ((6, (12, 34, 56)),)),
            RoomPaletteSet("Morgen", ((6, (65, 43, 21)),)))
EXPECTED = (RoomPaletteSwitch("Nacht"), DelayStep(2), RoomPaletteSwitch("Morgen"),
            DelayStep(2), RoomPaletteSwitch(None))
LINES = ["1. Raumpalette: Nacht", "2. Warten: 2 s", "3. Raumpalette: Morgen",
         "4. Warten: 2 s", "5. Raumpalette: Grundpalette"]


def check_pals(linked, base_color):
    raw = bytes(byte ^ 0x69 for byte in linked)
    expected_size = 804 + 2 * 780
    header = b"PALS" + expected_size.to_bytes(4, "big") + b"WRAP"
    start = raw.index(header)
    assert raw.find(header, start + 1) == -1
    section = raw[start:start + expected_size]
    offsets = unpack_from("<3I", section, 24)
    assert offsets == (20, 796, 1572)
    cursor = tuple(24 + value for value in offsets)
    assert all(section[pos-8:pos-4] == b"APAL" for pos in cursor)
    colors = tuple(tuple(section[pos+18:pos+21]) for pos in cursor)
    assert colors == (base_color, *(variant.changes[0][1] for variant in VARIANTS))
    return colors


def run(evidence: Path, source: Path, compiler: Path):
    evidence.mkdir(parents=True, exist_ok=True)
    story, old = parse_studio_project(source.read_text(encoding="utf-8"))
    before = parse_document(old)
    assert not any((s.room, s.hotspot_id, s.verb) == IDENTITY for s in before.interaction_sequences)

    def verify(native):
        after = parse_document(native)
        selected, = [s for s in after.interaction_sequences if (s.room, s.hotspot_id, s.verb) == IDENTITY]
        assert selected.skippable and selected.steps == EXPECTED
        assert tuple(s for s in after.interaction_sequences if s is not selected) == before.interaction_sequences
        assert after.rooms == tuple(replace(r, palette_sets=VARIANTS) if r.name == "Workshop" else r
                                    for r in before.rooms)

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
        status = page.locator("#native-project-report textarea, #native-project-report input")
        steps = page.locator("#native-action-steps textarea, #native-action-steps input")

        def select(control, label):
            field = page.locator(f"#{control} input")
            if field.input_value() != label:
                field.press("ArrowDown")
                option = page.locator(f"#{control}").get_by_role("option", name=label, exact=True)
                expect(option).to_be_visible(timeout=30000)
                option.click()
            expect(field).to_have_value(label, timeout=30000)

        def open_project(path):
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            page.get_by_role("tab", name="Native Interaktionsabläufe").click()
            expect(status).to_have_value(re.compile("Story, Actors, Costumes und Interaktionen gemeinsam geladen"),
                                         timeout=60000)

        def add(text):
            page.locator("#native-action-add").click()
            expect(steps).to_have_value(text, timeout=30000)

        def save_download(button, selector, target):
            button.click()
            link = page.locator(f"#{selector} a[download]").first
            expect(link).to_be_visible(timeout=180000)
            with page.expect_download(timeout=60000) as artifact:
                link.click()
            artifact.value.save_as(str(target))

        try:
            open_project(source)
            select("native-room", "Workshop")
            select("native-hotspot", "Back2")
            select("native-action-verb", "Pull")
            palette_status = page.locator("#native-palette-set-status textarea, #native-palette-set-status input")
            page.locator("#native-room-palette-sets button").first.press("Enter")
            for variant in VARIANTS:
                select("native-palette-set-selected", "Neuer Palettensatz")
                name = page.locator("#native-palette-set-name textarea, #native-palette-set-name input")
                expect(name).to_have_value("Palettensatz")
                name.fill(variant.name)
                colors = page.locator("#native-palette-set-edits textarea")
                colors.fill("6=#" + bytes(variant.changes[0][1]).hex())
                colors.press("Tab")
                page.locator("#native-palette-set-preview").click()
                expect(palette_status).to_have_value(re.compile(variant.name + ": 1 Farbplatz"))
                image = page.locator("#native-palette-set-result img").first
                expect(image).to_be_visible(timeout=30000)
                data = page.request.get(image.evaluate("(element) => element.currentSrc"))
                assert data.ok
                with Image.open(BytesIO(data.body())) as raster:
                    assert raster.convert("RGB").getpixel((180, 70)) == variant.changes[0][1]
                page.locator("#native-palette-set-save").press("Enter")
                expect(palette_status).to_have_value(f"Palettensatz {variant.name} gespeichert.", timeout=30000)

            for i, action in enumerate(EXPECTED):
                if isinstance(action, RoomPaletteSwitch):
                    select("native-action-kind", "Raumpalette wechseln")
                    select("native-action-target", f"Palette: {action.name}" if action.name else "Grundpalette")
                else:
                    select("native-action-kind", "Warten")
                    page.locator("#native-action-amount input").fill(str(action.seconds))
                add("\n".join(LINES[:i+1]))
            select("native-condition-sequence", "Workshop / Back2 / Pull [sonst/immer]")
            page.get_by_role("checkbox", name="Mit Escape überspringbar").check()
            page.get_by_role("button", name="Skip-Einstellung speichern").click()
            expect(status).to_have_value("Escape-Überspringen gespeichert", timeout=30000)
            output = evidence / "lighthouse-room-palette-sets.studio.json"
            save_download(page.locator("#studio-project-save"), "studio-project-download", output)
            new_story, native = parse_studio_project(output.read_text(encoding="utf-8"))
            assert new_story == story
            verify(native)
            open_project(output)
            select("native-room", "Workshop")
            select("native-condition-sequence", "Workshop / Back2 / Pull [sonst/immer]")
            expect(steps).to_have_value("\n".join(LINES), timeout=30000)
            expect(page.get_by_role("checkbox", name="Mit Escape überspringbar")).to_be_checked(timeout=30000)
            page.locator("#native-room-palette-sets button").first.press("Enter")
            select("native-palette-set-selected", "Morgen")
            expect(page.locator("#native-palette-set-edits textarea")).to_have_value("6=#412B15")
            steps.screenshot(path=str(evidence / "authored-room-palette-sets-sequence.png"))
            page.get_by_text("Spielbares SCUMM-ZIP erzeugen (experimentell)", exact=True).locator("xpath=ancestor::button[1]").press("Enter")
            page.locator("#studio-scummc-path textarea, #studio-scummc-path input").fill(str(compiler))
            linked = evidence / "adventure.zip"
            save_download(page.locator("#native-game-export-button"), "native-game-export-file", linked)
            with ZipFile(linked) as bundle:
                verify(bundle.read("project.json").decode("utf-8"))
                assert bundle.read("story.json").decode("utf-8") == story
                workshop = next(r for r in before.rooms if r.name == "Workshop")
                slots = check_pals(bundle.read("tentacle.001"), workshop.palette[6])
                hashes = {name: hashlib.sha256(bundle.read(name)).hexdigest()
                          for name in ("tentacle.000", "tentacle.001")}
            (evidence / "browser-room-palette-sets.json").write_text(json.dumps(
                {"passed": True, "room": "Workshop", "slot": 6, "palette_colors": slots, "linked_sha256": hashes}, indent=2) + "\n",
                encoding="utf-8")
        except Exception:
            page.screenshot(path=str(evidence / "browser-room-palette-sets-failure.png"), full_page=True)
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    run(Path(os.environ["ADVENTURE_STUDIO_ROOM_PALETTE_SETS_EVIDENCE"]),
        Path(os.environ["ADVENTURE_STUDIO_ROOM_PALETTE_SETS_PROJECT"]),
        Path(os.environ["ADVENTURE_STUDIO_SCUMMC"]))
