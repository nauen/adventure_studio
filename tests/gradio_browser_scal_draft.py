"""Preserve an unsaved Lantern Room scale curve across an unrelated art edit."""
import json
import os
from pathlib import Path
import re

from PIL import Image, ImageDraw
from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import compose_story_project
from gradio_browser_lighthouse import click_image_pixel, visible_preview


def run(fixture: Path, evidence: Path):
    evidence.mkdir(parents=True, exist_ok=True)
    story, native = parse_studio_project(fixture.read_text(encoding="utf-8"))
    before = parse_document(compose_story_project(story, native))
    lantern = next(r for r in before.rooms if r.name == "LanternRoom")
    switch = next(h for h in lantern.hotspots if h.id == "LightSwitch")
    art = Image.frombytes("P", (switch.width, switch.height), switch.sprite_pixels)
    art.putpalette([c for rgb in lantern.palette for c in rgb])
    art = art.convert("RGB")
    ImageDraw.Draw(art).rectangle((8, 8, 11, 11), fill=lantern.palette[1])
    image_file = evidence / "switch.png"
    art.save(image_file)

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
        status = page.locator("#native-project-report textarea")
        note = page.locator("#native-scal-preview-note textarea")
        def log_request(request):
            if "/queue/join" in request.url:
                sent = request.post_data_json or {}
                print("QUEUE", sent.get("fn_index"), sent.get("session_hash"), flush=True)
        page.on("request", log_request)
        y2 = page.locator("#native-scal-y2 input")

        def select(control, label):
            field = page.locator(f"#{control} input")
            if field.input_value() != label:
                field.press("ArrowDown", no_wait_after=True)
                option = page.locator(f"#{control}").get_by_role("option", name=label, exact=True)
                option.click(no_wait_after=True)
            expect(field).to_have_value(label, timeout=30000)

        def click_scale(x, y):
            current = visible_preview(page, "native-scal-preview")
            page.wait_for_function(
                '() => { const i = document.querySelector("#native-scal-preview img"); '
                'return i && i.complete && i.naturalWidth === 320 && i.naturalHeight === 200; }',
                timeout=30000)
            click_image_pixel(page, current, x, y)
            return current

        def open_room(file, anchor, *, same_tab=False):
            if not same_tab:
                page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(file))
            expect(page.locator("#story-change-report textarea")).to_have_value(
                "Gemeinsames Studio-Projekt geladen", timeout=60000)
            tab = page.get_by_role("tab", name="Native Interaktionsabläufe")
            if tab.get_attribute("aria-selected") != "true":
                tab.press("Enter", no_wait_after=True)
            expect(tab).to_have_attribute("aria-selected", "true", timeout=30000)
            expect(status).to_have_value(re.compile("Story, Actors, Costumes und Interaktionen gemeinsam geladen"),
                                         timeout=60000)
            expect(page.locator("#native-room input")).to_have_value(before.rooms[0].name, timeout=30000)
            select("native-room", "LanternRoom")
            expect(page.locator("#native-scal-boxes textarea")).to_have_value("1", timeout=30000)
            expect(y2).to_have_value(str(anchor), timeout=30000)

        try:
            open_room(fixture, 155)
            select("native-scal-pick-mode", "Y unten")
            click_scale(160, 150)
            expect(y2).to_have_value("150", timeout=30000)

            # Updating an unrelated resource must refresh the visible room but not
            # replace its uncommitted perspective changes with saved values.
            select("native-hotspot", "LightSwitch")
            with page.expect_file_chooser() as chooser:
                page.locator("#native-object-base-file").click(no_wait_after=True)
            chooser.value.set_files(str(image_file))
            page.locator("#native-object-base-add").press("Enter", no_wait_after=True)
            expect(status).to_have_value(re.compile("IM01 für LightSwitch gespeichert"), timeout=30000)

            select("native-scal-pick-mode", "Figurengröße prüfen")
            preview = click_scale(160, 110)
            expect(note).to_have_value(re.compile(r"Box 1, X160/Y110: 167/255.*31 Pixel"), timeout=30000)
            sample = note.input_value()
            (evidence / "browser-scal-draft.json").write_text(json.dumps({
                "draft_after_art_edit": sample, "passed": False,
            }, indent=2) + "\n")
            expect(y2).to_have_value("150")
            preview.screenshot(path=str(evidence / "lantern-draft.png"))

            page.locator("#native-scal-add").press("Enter", no_wait_after=True)
            expect(status).to_have_value(re.compile("SCAL-Kurve 1 für LanternRoom gespeichert"), timeout=30000)
            page.locator("#studio-project-save").press("Enter", no_wait_after=True)
            link = page.locator("#studio-project-download a[download]").first
            expect(link).to_be_visible(timeout=60000)
            with page.expect_download() as downloaded:
                link.click(no_wait_after=True)
            saved = evidence / "lighthouse-edited.studio.json"
            downloaded.value.save_as(str(saved))
            reopened_story, reopened_native = parse_studio_project(saved.read_text(encoding="utf-8"))
            assert reopened_story == story
            after = parse_document(compose_story_project(reopened_story, reopened_native))
            room = next(r for r in after.rooms if r.name == lantern.name)
            assert room.scale_curves[0].y2 == 150
            assert room.walkboxes == lantern.walkboxes and room.scale_slots == lantern.scale_slots
            assert room.hotspots != lantern.hotspots
            assert tuple(r for r in after.rooms if r.name != room.name) == tuple(
                r for r in before.rooms if r.name != room.name)
            assert after.interaction_sequences == before.interaction_sequences and after.actors == before.actors
            open_room(saved, 150)
            click_scale(160, 110)
            expect(note).to_have_value(re.compile(r"Box 1, X160/Y110: 167/255.*31 Pixel"), timeout=30000)
            select("native-scal-pick-mode", "Y unten")
            click_scale(160, 151)
            expect(y2).to_have_value("151", timeout=30000)
            reloaded = evidence / "lighthouse-reload.studio.json"
            reloaded.write_bytes(saved.read_bytes())
            open_room(reloaded, 150, same_tab=True)
            (evidence / "browser-scal-draft.json").write_text(json.dumps({
                "passed": True, "sample": sample, "saved_y2": 150,
            }, indent=2) + "\n")
        except Exception:
            page.screenshot(path=str(evidence / "failure.png"))
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    run(Path(os.environ["ADVENTURE_STUDIO_LIGHTHOUSE_PROJECT"]),
        Path(os.environ["ADVENTURE_STUDIO_SCAL_EVIDENCE"]))
