"""LH01–LH05: export the actual edited combined project in Chrome.

The linked game downloaded from Gradio is the sole input of the subsequent
stock ScummVM replay. No CLI re-export or generated substitute is permitted.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import traceback
from math import floor, ceil
from pathlib import Path
from zipfile import ZipFile

from PIL import Image, ImageDraw

from adventure_studio.reference_acceptance import run_context
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import (author_exit_position, author_room_scale_curve, author_room_walkbox,
    author_hotspot_position, import_room_background, author_room_walkbox_zplane,
    compose_story_project, new_room_zplane_draft,
    paint_room_zplane_draft, commit_room_zplane_draft, author_room_camera_plan, append_sequence_step,
    append_selected_sequence_step, set_sequence_skippable)
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_actors import move_actor
from adventure_studio.studio_service import change_inventory_recipe


def screen_image_point(rect, natural_size, point):
    """Invert Gradio 6.32's centered scale-down and Math.round selection.

    Source: gradio-app/gradio tag gradio@6.32.0, js/image/shared/utils.ts.
    Choose an actual integer CSS mouse coordinate that maps back to the
    requested native pixel. Never silently substitute a neighboring pixel.
    """
    left, top, width, height = rect
    nw, nh = natural_size
    x, y = point
    if not (0 <= x < nw and 0 <= y < nh):
        raise ValueError(f"Requested pixel outside image: {point}")
    scale = min(width / nw, height / nh, 1)
    if scale <= 0:
        raise ValueError("Image has no visible extent")

    def inverse(origin, pixel):
        target = origin + pixel * scale
        for candidate in (floor(target), ceil(target)):
            if floor((candidate - origin) / scale + 0.5) == pixel:
                return candidate
        raise ValueError(f"Image pixel {point} is not reachable at scale {scale}")

    return (inverse(left + (width - nw * scale) / 2, x),
            inverse(top + (height - nh * scale) / 2, y))


def visible_preview(page, element_id):
    """Bring the Gradio image block into view before waiting for its lazy image."""
    from playwright.sync_api import expect

    block = page.locator(f"#{element_id}")
    block.scroll_into_view_if_needed(timeout=30000)
    image = block.locator("img").first
    expect(image).to_be_visible(timeout=30000)
    return image


def await_walkbox_selection(page, room, index):
    """Wait for the actual loaded geometry, not an already-empty old field."""
    from playwright.sync_api import expect
    expect(page.locator("#native-walkbox-selection textarea, #native-walkbox-selection input")).to_have_value(
        f"{room}: Walkbox {index}", timeout=30000)


def click_image_pixel(page, image, x, y):
    """Use a real browser mouse click with the rendered image's current geometry."""
    image.scroll_into_view_if_needed()
    geometry = image.evaluate("""img => {
        const r = img.getBoundingClientRect();
        return [r.left, r.top, r.width, r.height, img.naturalWidth, img.naturalHeight];
    }""")
    px, py = screen_image_point(geometry[:4], geometry[4:], (x, y))
    # Keep the pointer relative to the image. Chrome may still move the
    # scrolled view when lazy previews above it finish rendering. Locator
    # click waits for the image to be stable and to receive the actual click.
    image.click(position={"x": px - geometry[0], "y": py - geometry[1]})


def select_lighthouse_guard(page, guard, value, target_label):
    """Wait for both the selected option and its loaded cross-room guard."""
    from playwright.sync_api import expect

    label = "{} / {} / {} [wenn {}={}]".format(*guard, value)
    field = page.locator("#native-condition-sequence input")
    if field.input_value() != label:
        field.click(timeout=90000, no_wait_after=True)
        field.fill(label)
        page.get_by_role("option", name=label, exact=True).click(timeout=90000, no_wait_after=True)
    expect(field).to_have_value(label, timeout=30000)
    expect(page.locator("#native-condition-object input")).to_have_value(target_label, timeout=30000)
    expect(page.locator("#native-condition-state input")).to_have_value(str(value), timeout=30000)


def run(fixture: Path, evidence: Path, scummc: Path) -> None:
    evidence.mkdir(parents=True, exist_ok=True)
    # This stage precedes the outer linked-resource record. Invalidate both
    # canonical success reports even if fixture loading or Chrome startup fails.
    for name in ("browser-report.json", "reference-report.json"):
        (evidence / name).unlink(missing_ok=True)
    original_story, original_native = parse_studio_project(fixture.read_text(encoding="utf-8"))
    original_native = compose_story_project(original_story, original_native)
    expected_story = change_inventory_recipe(original_story, "RepairFuse",
        "Sicherung erfolgreich repariert.", "BrokenFuse", "Wire").story_json
    recipe_native = compose_story_project(expected_story, original_native)
    expected_native = author_exit_position(recipe_native, "Harbor", "Door", 240, 100,
                                           arrival_position=(104, 120))
    expected_native = move_actor(expected_native, "SpeakerHarborMaster", "Harbor", 168, 130, "W")
    expected_native = author_room_camera_plan(expected_native, "Harbor", 68, 100, "set:160;follow_ego", True)
    expected_native = append_sequence_step(expected_native, "Harbor", "HarborNote", "Push",
                                           "Actor laufen lassen", "SpeakerHarborMaster", None, None, None, 144, 130)
    expected_native = append_selected_sequence_step(expected_native, "Harbor|HarborNote|Push",
                                                    "Auf Actor warten", "SpeakerHarborMaster", None, None, None)
    expected_native = author_room_scale_curve(expected_native, "LanternRoom", 1, 80, 70, 255, 150, "1")
    expected_native = author_room_walkbox(expected_native, "Workshop", 1,
                                          "40,80; 296,80; 296,145; 40,145")
    workshop_before = next(r for r in parse_document(original_native).rooms if r.name == "Workshop")
    workshop_art = Image.frombytes("P", (320, 200), workshop_before.pixels)
    workshop_art.putpalette([channel for rgb in workshop_before.palette for channel in rgb])
    workshop_art = workshop_art.convert("RGB")
    layout_marker = (39, 197, 173)
    ImageDraw.Draw(workshop_art).rectangle((48, 77, 64, 96), fill=layout_marker)
    workshop_image = evidence / "workshop-authored-background.png"
    workshop_art.save(workshop_image)
    expected_native = import_room_background(expected_native, "Workshop", str(workshop_image))
    expected_native = author_hotspot_position(expected_native, "Workshop", "DoorLocalRestorePower", 48, 100)
    machine = next(r for r in parse_document(original_native).rooms if r.name == "MachineRoom")
    assert not machine.zplanes and machine.walkboxes[0].mask == 0
    brush_centers = ((183, 55), (184, 55), (183, 111), (184, 111))
    draft = new_room_zplane_draft(expected_native, "MachineRoom", 1)
    for center in brush_centers:
        draft = paint_room_zplane_draft(expected_native, draft, center, 31, True)
    expected_mask = bytes(int(152 <= x <= 215 and 24 <= y <= 142)
                          for y in range(200) for x in range(320))
    assert draft[3] == expected_mask
    expected_native = commit_room_zplane_draft(expected_native, draft)
    expected_native = author_room_walkbox_zplane(expected_native, "MachineRoom", 1, 1)
    expected_native = append_sequence_step(expected_native, "Harbor", "HarborNote", "Pull",
        "Actor-Raumtransfer mit Z-Clipping", "SpeakerHarborMaster", None, "MachineRoom", 1, 200, 120)
    fade_identity = "LanternRoom|LightSwitch|Pull"
    for label, amount in (("Bild ausblenden", 129), ("Warten", 4)):
        expected_native = append_sequence_step(expected_native, "LanternRoom", "LightSwitch", "Pull",
            label, None, None, None, amount)
    expected_native = append_sequence_step(expected_native, "LanternRoom", "LightSwitch", "Pull",
        "Objekt versetzen", None, None, "LampCover", None, 208, 112)
    expected_native = append_selected_sequence_step(expected_native, fade_identity,
        "Bild einblenden", None, None, None, 128)
    expected_native = set_sequence_skippable(expected_native, fade_identity, True)
    expected_native = append_sequence_step(expected_native, "Harbor", "HarborNote", "Close",
        "Kamera schwenken", None, None, None, None, 460, None)
    from adventure_studio.studio_sequences import author_room_box_connections
    expected_native = author_room_walkbox(expected_native, "Harbor", 2,
                                          "616,80; 639,80; 639,145; 616,145")
    expected_native = author_room_box_connections(expected_native, "Harbor", "1-2")
    from adventure_studio.studio_sequences import import_object_base_image

    lantern = next(r for r in parse_document(expected_native).rooms if r.name == "LanternRoom")
    switch = next(h for h in lantern.hotspots if h.id == "LightSwitch")
    switch_image = Image.frombytes("P", (switch.width, switch.height), switch.sprite_pixels)
    switch_image.putpalette([c for rgb in lantern.palette for c in rgb])
    switch_image = switch_image.convert("RGB")
    ImageDraw.Draw(switch_image).rectangle((8, 8, 11, 11), fill=lantern.palette[1])
    switch_png = evidence / "authored-light-switch.png"
    switch_image.save(switch_png)
    expected_native = import_object_base_image(expected_native, "LanternRoom", "LightSwitch", str(switch_png))
    if expected_native == original_native:
        raise AssertionError("Browser edit must make an actual project change")
    from playwright.sync_api import expect, sync_playwright

    report = {"passed": False, "browser_run_context": run_context()}
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
        status = page.locator("#native-project-report textarea, #native-project-report input")
        link = page.locator("#studio-project-download a[download]").first
        calls = []
        config = page.request.get("http://127.0.0.1:7860/config").json()
        components = {component["id"]: component.get("props", {}).get("elem_id")
                      for component in config["components"]}
        observed = {
            dependency.get("id", i): dependency.get("api_name")
            for i, dependency in enumerate(config["dependencies"])
            if any((components.get(out) or "").startswith("native-placement-")
                   for out in dependency["outputs"])
        }

        def request(req):
            if "/queue/join" in req.url and req.method == "POST":
                params = req.post_data_json
                fn = params.get("fn_index")
                if fn in observed:
                    calls.append({"name": observed[fn], "number": fn,
                                  "event_data": params.get("event_data")})

        page.on("request", request)
        page.add_init_script("""() => {
            window.placementPointers = [];
            window.placementValues = [];
            let previous = null;
            function inspect() {
                const state = ["actor", "room", "x", "y"].map(key =>
                    document.querySelector("#native-placement-" + key + " input")?.value);
                const serialized = JSON.stringify(state);
                if (serialized !== previous) {
                    window.placementValues.push([performance.now(), state]);
                    previous = serialized;
                }
                requestAnimationFrame(inspect);
            }
            requestAnimationFrame(inspect);
            document.addEventListener("click", event => {
                if (!event.target.closest("#native-placement-preview")) return;
                const target = event.target;
                const r = target.getBoundingClientRect();
                window.placementPointers.push({time: performance.now(), tag: target.tagName,
                    x: event.clientX, y: event.clientY, rect: [r.left, r.top, r.width, r.height],
                    natural: [target.naturalWidth, target.naturalHeight]});
            }, true);
        }""")
        try:
            def load(path: Path):
                page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded", timeout=30000)
                page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
                page.get_by_role("tab", name="Native Interaktionsabläufe").click()
                expect(status).to_have_value(re.compile("Story, Actors, Costumes und Interaktionen gemeinsam geladen"),
                                             timeout=60000)
                page.locator("#native-sync").click(timeout=60000)
                expect(status).to_have_value(re.compile("Story-Räume übernommen"), timeout=60000)

            def save(path: Path):
                previous_href = link.get_attribute("href") if link.count() else None
                page.locator("#studio-project-save").click()
                expect(link).to_be_visible(timeout=60000)
                if previous_href:
                    expect(link).not_to_have_attribute("href", previous_href, timeout=60000)
                with page.expect_download(timeout=60000) as download:
                    link.click()
                download.value.save_as(str(path))

            load(fixture)
            page.get_by_role("tab", name="Rätsel", exact=True).click()
            recipe_title = page.locator("#story-recipe-title textarea, #story-recipe-title input")
            recipe_first = page.locator("#story-recipe-first textarea, #story-recipe-first input")
            recipe_second = page.locator("#story-recipe-second textarea, #story-recipe-second input")
            recipe_result = page.locator("#story-recipe-result textarea, #story-recipe-result input")
            expect(page.locator("#story-recipe-select input")).to_have_value("RepairFuse", timeout=30000)
            expect(recipe_first).to_have_value("Wire", timeout=30000)
            expect(recipe_second).to_have_value("BrokenFuse", timeout=30000)
            expect(recipe_result).to_have_value("RepairedFuse", timeout=30000)
            recipe_title.fill("Sicherung erfolgreich repariert.")
            recipe_first.fill("BrokenFuse")
            recipe_second.fill("Wire")
            page.locator("#story-recipe-edit").click()
            story_report = page.locator("#story-change-report textarea, #story-change-report input")
            expect(story_report).to_have_value(re.compile("VORSCHAU.*", re.S), timeout=30000)
            page.get_by_role("button", name="Geprüfte Änderung jetzt übernehmen", exact=True).click()
            expect(story_report).to_have_value(re.compile("ÜBERNOMMEN:.*recipe RepairFuse", re.S), timeout=30000)
            expect(recipe_result).to_have_value("RepairedFuse", timeout=30000)
            page.get_by_role("tab", name="Native Interaktionsabläufe").click()
            page.locator("#native-sync").click()
            expect(status).to_have_value(re.compile("Story-Räume übernommen"), timeout=60000)
            report["recipe_edited_and_synced"] = True
            # Selecting an unrelated room for interaction editing must not
            # change the existing NPC's target room or saved coordinates.
            page.locator("#native-room input").click(no_wait_after=True)
            page.get_by_role("option", name="Workshop", exact=True).click(no_wait_after=True)
            placement_actor = page.locator("#native-placement-actor input")
            placement_room = page.locator("#native-placement-room input")
            placement_x = page.locator("#native-placement-x input")
            placement_y = page.locator("#native-placement-y input")
            placement_direction = page.locator("#native-placement-direction input")
            expect(placement_actor).to_have_value("SpeakerHarborMaster", timeout=30000)
            expect(placement_room).to_have_value("Harbor", timeout=30000)
            expect(placement_x).to_have_value("160", timeout=30000)
            expect(placement_y).to_have_value("130", timeout=30000)
            expect(placement_direction).to_have_value("W", timeout=30000)
            actor_preview = page.locator("#native-placement-preview img").first
            actor_preview = visible_preview(page, "native-placement-preview")
            page.wait_for_function("""() => {
                const image = document.querySelector('#native-placement-preview img');
                return image && image.complete && image.naturalWidth === 640 && image.naturalHeight === 200;
            }""", timeout=30000)
            click_image_pixel(page, actor_preview, 168, 130)
            expect(placement_x).to_have_value("168", timeout=30000)
            expect(placement_y).to_have_value("130", timeout=30000)
            actor_preview.screenshot(path=str(evidence / "harbor-actor-visual.png"))
            report["passed"] = True
        except Exception:
            report["failure"] = traceback.format_exc()
            page.screenshot(path=str(evidence / "failure.png"), timeout=5000)
            raise
        finally:
            report["calls"] = calls
            report["pointers"] = page.evaluate("window.placementPointers")
            report["field_values"] = page.evaluate("window.placementValues")
            (evidence / "browser-report.json").write_text(json.dumps(report, indent=2))
            browser.close()


if __name__ == "__main__":
    run(Path(os.environ["ADVENTURE_STUDIO_LIGHTHOUSE_PROJECT"]),
        Path(os.environ["ADVENTURE_STUDIO_LIGHTHOUSE_EVIDENCE"]), Path("/unused"))
