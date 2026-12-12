"""Acceptance preparation: the actual Studio authoring flow with a fixed provider."""
from dataclasses import replace
import json
import os
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.story_document import parse_story_document
from examples.build_lighthouse import EXAMPLE, author_project

ACCEPT = "Das Messingsiegel soll die Werkstatt statt des alten Schlüssels öffnen."
DISCARD = "Die Hafenmeisterin soll das alte Messingsiegel beschreiben."
SEAL, NAME = "BrassSeal", "Messingsiegel"
HARBOR, PUZZLE = "Harbor", "OpenWorkshop"


def fixture_provider(_system, user):
    request = json.loads(user)
    story = request["story"]["story"]
    key = next(x for x in story["items"] if x["id"] == "WorkshopKey")
    if request["request"] == DISCARD:
        return json.dumps({"operations": [{"op": "put", "kind": "item",
            "entity": {**key, "description": "Soll nicht übernommen werden."}}]})
    assert request["request"] == ACCEPT
    puzzle = next(x for x in story["puzzles"] if x["id"] == PUZZLE)
    return json.dumps({"operations": [
        {"op": "put", "kind": "item", "entity": {**key, "keep_unreferenced": True}},
        {"op": "put", "kind": "item", "entity": {"id": SEAL, "name": NAME,
          "description": "Das neue Werkstattsiegel.", "scene_id": HARBOR, "role": "pickup"}},
        {"op": "put", "kind": "placement", "entity": {"item_id": SEAL, "x": 152, "y": 100}},
        {"op": "put", "kind": "puzzle", "entity": {**puzzle, "requires": [SEAL]}}
    ]})


def run(output):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import download

    output.mkdir(parents=True, exist_ok=True)
    seed = output / "lighthouse-input.studio.json"
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    # Adding a story item rotates generated placeholder colors. Give the
    # existing recipe result its own authored art in the starting fixture:
    # its marker must remain distinct from the visible actor and all items.
    document = parse_document(raw)
    rooms = []
    for room in document.rooms:
        if room.name == "Workshop":
            # Pinned road/devil.scost maps the fallback protagonist to
            # room slots 16–47. Slot 22 visibly recolors the actor, even
            # if no authored costume declared that RGB. Keep the actual
            # recipe marker outside the entire range.
            result_slot = max(48, len(room.palette))
            palette = (*room.palette, *((0, 0, 0),) * (result_slot - len(room.palette)), (25, 40, 230))
            hotspots = tuple(replace(h, sprite_pixels=bytes([result_slot]) * (h.width * h.height),
                                     authored_sprite=True) if h.id == "RepairedFuse" else h for h in room.hotspots)
            room = replace(room, palette=palette, hotspots=hotspots)
        rooms.append(room)
    seed.write_text(canonical_studio_project(story, canonical_json(replace(document, rooms=tuple(rooms)))))
    original_story, original_game = parse_studio_project(seed.read_text())

    with sync_playwright() as pw:
        launch = ({"executable_path": os.environ["CHROME_EXECUTABLE"]} if os.environ.get("CHROME_EXECUTABLE")
                  else {"channel": "chrome"})
        browser = pw.chromium.launch(**launch, headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
        page.set_default_timeout(40000)
        expect.set_options(timeout=40000)
        try:
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(seed))
            report = page.locator("#story-change-report textarea")
            expect(report).to_have_value("Gemeinsames Studio-Projekt geladen")
            page.get_by_role("tab", name="KI-Story-Regie", exact=True).click()

            def request(text, operation):
                page.get_by_role("textbox", name="Was soll sich in der Story ändern?").fill(text)
                page.get_by_role("button", name="Mit KI Vorschlag erstellen").click()
                expect(report).to_have_value(re.compile(r"KI-VORSCHAU[\s\S]+" + operation))

            request(ACCEPT, r"puzzle OpenWorkshop")
            expect(report).to_have_value(re.compile(r"KI-VORSCHAU[\s\S]+placement BrassSeal"))
            before = output / "before-confirmation.studio.json"
            download(page, "studio-project-save", "studio-project-download", before)
            assert parse_studio_project(before.read_text()) == (original_story, original_game)
            confirm = page.get_by_role("button", name="Geprüfte Änderung jetzt übernehmen")
            confirm.click()
            expect(report).to_have_value(re.compile(r"ÜBERNOMMEN:[\s\S]+BrassSeal"))
            after = output / "accepted.studio.json"
            download(page, "studio-project-save", "studio-project-download", after)
            story, native = parse_studio_project(after.read_text())
            model = parse_story_document(story)
            assert next(p for p in model.puzzles if p.id == PUZZLE).requires == (SEAL,)
            assert next(p for p in model.placements if p.item_id == SEAL).x == 152
            room = next(r for r in parse_document(native).rooms if r.name == HARBOR)
            assert {r.item_id for r in room.use_rules if r.target_id == "Door"} == {SEAL}
            assert next(h for h in room.hotspots if h.id == "WorkshopKey").pickup
            print("KI-Vorschau ohne Änderung und anschließend übernommener Projektstand belegt.", flush=True)

            request(DISCARD, r"item WorkshopKey")
            discard = page.get_by_role("button", name=re.compile(r"Vorschlag verwerfen|Geprüfte Änderung verwerfen"))
            expect(discard).to_be_enabled(timeout=6000)
            discard.click()
            expect(report).not_to_have_value(re.compile(r"KI-VORSCHAU"))
            expect(confirm).to_be_disabled()
            # Apply an independent normal scene edit. The saved project
            # must contain exactly that edit, not any discarded changes.
            from adventure_studio.studio_service import change_position
            page.get_by_role("tab", name="Szenen", exact=True).click()
            picker = page.get_by_role("combobox", name="Sichtbares Objekt in dieser Szene")
            picker.click()
            page.get_by_role("option", name=re.compile(NAME)).click()
            x = page.get_by_role("spinbutton", name="X (Pixel)")
            y = page.get_by_role("spinbutton", name="Y (Pixel)")
            expect(x).to_have_value("152")
            expect(y).to_have_value("100")
            x.fill("96")
            page.get_by_role("button", name="Position prüfen").click()
            expect(report).to_have_value(re.compile(r"VORSCHAU[\s\S]+BrassSeal"))
            confirm.click()
            expect(report).to_have_value(re.compile(r"ÜBERNOMMEN:[\s\S]+BrassSeal"))
            edited = output / "after-discard-and-edit.studio.json"
            download(page, "studio-project-save", "studio-project-download", edited)
            edited_story, edited_game = parse_studio_project(edited.read_text())
            assert edited_story == change_position(story, SEAL, 96, 100).story_json
            room = next(r for r in parse_document(edited_game).rooms if r.name == HARBOR)
            item = next(h for h in room.hotspots if h.id == SEAL)
            assert (item.x, item.y) == (96, 100)
            assert {r.item_id for r in room.use_rules if r.target_id == "Door"} == {SEAL}
            if os.environ.get("AI_CHECK_EXPORT") == "1":
                page.get_by_role("tab", name="Native Interaktionsabläufe", exact=True).click()
                download(page, "native-game-export-button", "native-game-export-file", output / "1440.zip")
        except Exception:
            page.screenshot(path=str(output / "chrome-failure.png"), timeout=10000)
            (output / "chrome-aria.txt").write_text(page.locator("body").aria_snapshot())
            raise
        finally:
            page.context.close()
        if os.environ.get("AI_CHECK_MOBILE") == "1":
            mobile = browser.new_page(viewport={"width": 430, "height": 900}, accept_downloads=True)
            mobile.set_default_timeout(60000)
            try:
                mobile.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
                mobile.locator("#studio-project-file input[type=file]").set_input_files(str(edited))
                expect(mobile.locator("#story-change-report textarea")).to_have_value("Gemeinsames Studio-Projekt geladen")
                if os.environ.get("AI_CHECK_EXPORT") == "1":
                    native_tab = mobile.get_by_role("tab", name="Native Interaktionsabläufe", exact=True)
                    if native_tab.is_visible():
                        native_tab.click()
                    else:
                        mobile.get_by_role("button", name="More tabs", exact=True).click()
                        mobile.get_by_role("button", name="Native Interaktionsabläufe", exact=True).click()
                    expect(native_tab).to_have_attribute("aria-selected", "true")
                    download(mobile, "native-game-export-button", "native-game-export-file", output / "430.zip")
                    assert (output / "430.zip").read_bytes() == (output / "1440.zip").read_bytes()
                scenes = mobile.get_by_role("tab", name="Szenen", exact=True)
                if scenes.is_visible():
                    scenes.click()
                else:
                    mobile.get_by_role("button", name="More tabs", exact=True).click()
                    mobile.get_by_role("button", name="Szenen", exact=True).click()
                mobile.get_by_role("combobox", name="Sichtbares Objekt in dieser Szene").click()
                mobile.get_by_role("option", name=re.compile(NAME)).click()
                expect(mobile.get_by_role("spinbutton", name="X (Pixel)")).to_have_value("96")
                expect(mobile.get_by_role("spinbutton", name="Y (Pixel)")).to_have_value("100")
                saved_mobile = output / "mobile.studio.json"
                download(mobile, "studio-project-save", "studio-project-download", saved_mobile)
                assert saved_mobile.read_bytes() == edited.read_bytes()
            except Exception:
                mobile.screenshot(path=str(output / "chrome-mobile-failure.png"), timeout=10000)
                (output / "chrome-mobile-aria.txt").write_text(mobile.locator("body").aria_snapshot())
                raise
            finally:
                mobile.context.close()
        browser.close()


if __name__ == "__main__":
    run(Path(sys.argv[1]))
