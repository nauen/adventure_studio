"""Author and reopen native room lighting in the established Lighthouse project."""
import hashlib
from io import BytesIO
import json
import os
from pathlib import Path
import re
from zipfile import ZipFile

from PIL import Image
from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import DelayStep, parse_document
from adventure_studio.scumm_room_palette_actions import RoomColor, RoomLight
from adventure_studio.studio_project import parse_studio_project


IDENTITY = ("Workshop", "Back2", "Pull")
EXPECTED = (RoomColor(6, 200, 30, 250), DelayStep(2), RoomLight(6, 6, 128, 64, 255),
            DelayStep(2), RoomLight(6, 6, 128, 128, 128), DelayStep(2), RoomColor(6, 120, 70, 180))
LINES = ["1. Raumfarbe: Platz 6 → #c81efa", "2. Warten: 2 s",
         "3. Raumlicht: Plätze 6–6, Faktoren 128/64/255", "4. Warten: 2 s",
         "5. Raumlicht: Plätze 6–6, Faktoren 128/128/128", "6. Warten: 2 s",
         "7. Raumfarbe: Platz 6 → #7846b4"]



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
        assert after.rooms == before.rooms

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
            amount = page.locator("#native-action-amount input")
            first = page.locator("#native-action-x input")
            last = page.locator("#native-action-y input")
            value = page.locator("#native-action-subtitle textarea")

            for i, action in enumerate(EXPECTED):
                if isinstance(action, RoomColor):
                    select("native-action-kind", "Raumfarbe setzen")
                    expect(amount).to_have_value("1")
                    amount.fill(str(action.index))
                    value.fill("#" + bytes(action.rgb).hex())
                    value.press("Tab")
                elif isinstance(action, RoomLight):
                    scalar = action.red == action.green == action.blue
                    select("native-action-kind", "Raumhelligkeit ändern" if scalar else "Raumlicht färben")
                    expect(last).to_have_value("255")
                    first.fill(str(action.first))
                    last.fill(str(action.last))
                    last.press("Tab")
                    if scalar:
                        amount.fill(str(action.red))
                    else:
                        value.fill(", ".join(map(str, action.rgb)))
                else:
                    select("native-action-kind", "Warten")
                    amount.fill(str(action.seconds))
                if i == 0:
                    page.locator("#native-light-preview").click()
                    for side, expected in (("before", (120, 70, 180)), ("after", action.rgb)):
                        image = page.locator(f"#native-light-{side} img").first
                        expect(image).to_be_visible(timeout=30000)
                        data = page.request.get(image.evaluate("(element) => element.currentSrc"))
                        assert data.ok
                        with Image.open(BytesIO(data.body())) as raster:
                            assert raster.convert("RGB").getpixel((180, 70)) == expected
                add("\n".join(LINES[:i+1]))
            select("native-condition-sequence", "Workshop / Back2 / Pull [sonst/immer]")
            page.get_by_role("checkbox", name="Mit Escape überspringbar").check()
            page.get_by_role("button", name="Skip-Einstellung speichern").click()
            expect(status).to_have_value("Escape-Überspringen gespeichert", timeout=30000)
            output = evidence / "lighthouse-room-light.studio.json"
            save_download(page.locator("#studio-project-save"), "studio-project-download", output)
            new_story, native = parse_studio_project(output.read_text(encoding="utf-8"))
            assert new_story == story
            verify(native)
            open_project(output)
            select("native-condition-sequence", "Workshop / Back2 / Pull [sonst/immer]")
            expect(steps).to_have_value("\n".join(LINES), timeout=30000)
            expect(page.get_by_role("checkbox", name="Mit Escape überspringbar")).to_be_checked(timeout=30000)
            steps.screenshot(path=str(evidence / "authored-room-light-sequence.png"))
            page.get_by_text("Spielbares SCUMM-ZIP erzeugen (experimentell)", exact=True).locator("xpath=ancestor::button[1]").press("Enter")
            page.locator("#studio-scummc-path textarea, #studio-scummc-path input").fill(str(compiler))
            linked = evidence / "adventure.zip"
            save_download(page.locator("#native-game-export-button"), "native-game-export-file", linked)
            with ZipFile(linked) as bundle:
                verify(bundle.read("project.json").decode("utf-8"))
                assert bundle.read("story.json").decode("utf-8") == story
                hashes = {name: hashlib.sha256(bundle.read(name)).hexdigest()
                          for name in ("tentacle.000", "tentacle.001")}
            (evidence / "browser-room-light.json").write_text(json.dumps(
                {"passed": True, "room": "Workshop", "slot": 6, "linked_sha256": hashes}, indent=2) + "\n",
                encoding="utf-8")
        except Exception:
            page.screenshot(path=str(evidence / "browser-room-light-failure.png"), full_page=True)
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    run(Path(os.environ["ADVENTURE_STUDIO_ROOM_LIGHT_EVIDENCE"]),
        Path(os.environ["ADVENTURE_STUDIO_ROOM_LIGHT_PROJECT"]),
        Path(os.environ["ADVENTURE_STUDIO_SCUMMC"]))
