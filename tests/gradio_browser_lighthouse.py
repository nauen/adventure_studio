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
        browser = playwright.chromium.launch(
            **({"executable_path": os.environ["STUDIO_TEST_CHROMIUM"]} if "STUDIO_TEST_CHROMIUM" in os.environ
               else {"channel": "chrome"}), headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
        page.add_init_script(r"""(() => {
            window.__studioSyncResults = Object.create(null);
            const originalFetch = window.fetch.bind(window);
            window.fetch = async (...args) => {
                const response = await originalFetch(...args);
                if (new URL(response.url, location.href).pathname.endsWith('/queue/data') && response.body) {
                    const reader = response.clone().body.getReader();
                    const decoder = new TextDecoder();
                    (async () => {
                        let buffer = "";
                        while (true) {
                            const {value, done} = await reader.read();
                            if (done) return;
                            buffer += decoder.decode(value, {stream: true});
                            let newline;
                            while ((newline = buffer.indexOf("\n")) !== -1) {
                                const line = buffer.slice(0, newline);
                                buffer = buffer.slice(newline + 1);
                                if (!line.startsWith('data:')) continue;
                                const message = JSON.parse(line.slice(5));
                                if (message.msg === 'process_completed' && message.event_id) {
                                    window.__studioSyncResults[message.event_id] = message.success;
                                }
                            }
                        }
                    })().catch(error => { if (error.name !== 'AbortError') console.error('LH06 queue observer:', error); });
                }
                return response;
            };
        })();""")
        status = page.locator("#native-project-report textarea, #native-project-report input")
        link = page.locator("#studio-project-download a[download]").first
        try:
            def sync_story():
                # This diagnostic observes the actual response; the same status text
                # is already shown after a previous sync and is not a completion signal.
                config = page.evaluate("window.gradio_config")
                button = next(c["id"] for c in config["components"]
                              if c["props"].get("elem_id") == "native-sync")
                callback = next(d["id"] for d in config["dependencies"]
                                if [button, "click"] in d["targets"])
                with page.expect_response(
                    lambda r: "/queue/join" in r.url and r.request.method == "POST"
                    and r.request.post_data_json.get("fn_index") == callback,
                    timeout=60000,
                ) as pending:
                    page.locator("#native-sync").click(timeout=60000)
                event_id = pending.value.json()["event_id"]
                page.wait_for_function(
                    "(id) => Object.hasOwn(window.__studioSyncResults, id)", arg=event_id, timeout=60000)
                assert page.evaluate("(id) => window.__studioSyncResults[id]", event_id)
                page.evaluate("() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))")
                expect(status).to_have_value(re.compile("Story-Räume übernommen"), timeout=60000)

            def load(path: Path):
                page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded", timeout=30000)
                page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
                page.get_by_role("tab", name="Native Interaktionsabläufe").click()
                expect(status).to_have_value(re.compile("Story, Actors, Costumes und Interaktionen gemeinsam geladen"),
                                             timeout=60000)
                expect(page.locator("#story-change-report textarea, #story-change-report input")).to_have_value(
                    "Gemeinsames Studio-Projekt geladen", timeout=60000)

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
            expect(page.locator("#story-recipe-select input")).to_have_value(re.compile(r"^Draht.*Defekte Sicherung.*Reparierte Sicherung"), timeout=30000)
            expect(recipe_first).to_have_value(re.compile("^Draht"), timeout=30000)
            expect(recipe_second).to_have_value(re.compile("^Defekte Sicherung"), timeout=30000)
            expect(recipe_result).to_have_value("Reparierte Sicherung", timeout=30000)
            recipe_title.fill("Sicherung erfolgreich repariert.")
            recipe_first.click()
            page.locator("#story-recipe-first").get_by_role("option", name=re.compile("^Defekte Sicherung")).click()
            recipe_second.click()
            page.locator("#story-recipe-second").get_by_role("option", name=re.compile("^Draht")).click()
            page.locator("#story-recipe-edit").click()
            story_report = page.locator("#story-change-report textarea, #story-change-report input")
            expect(story_report).to_have_value(re.compile("VORSCHAU.*", re.S), timeout=30000)
            page.get_by_role("button", name="Geprüfte Änderung jetzt übernehmen", exact=True).click()
            expect(story_report).to_have_value(re.compile("ÜBERNOMMEN:.*recipe RepairFuse", re.S), timeout=30000)
            expect(recipe_result).to_have_value("Reparierte Sicherung", timeout=30000)
            page.get_by_role("tab", name="Native Interaktionsabläufe").click()
            sync_story()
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
            # A visual position is only a draft until the explicit save.
            unsaved = evidence / "actor-draft.studio.json"
            save(unsaved)
            assert parse_studio_project(unsaved.read_text(encoding="utf-8")) == (expected_story, recipe_native)
            report["actor_visual_placement"] = [int(placement_x.input_value()), int(placement_y.input_value())]
            page.locator("#native-placement-save").click()
            expect(status).to_have_value("Actor-/Costume-Daten geändert und validiert", timeout=30000)
            expect(placement_x).to_have_value("168", timeout=30000)
            expect(placement_room).to_have_value("Harbor", timeout=30000)
            expect(placement_y).to_have_value("130", timeout=30000)
            expect(placement_direction).to_have_value("W", timeout=30000)
            expect(page.locator("#native-room input")).to_have_value("Harbor", timeout=30000)
            page.locator("#native-hotspot input").click(timeout=90000, no_wait_after=True)
            page.get_by_role("option", name="Door", exact=True).click()
            expect(page.locator("#native-exit-x input")).to_have_value("240", timeout=30000)
            expect(page.locator("#native-exit-y input")).to_have_value("100", timeout=30000)
            expect(page.locator("#native-arrival-x input")).to_have_value("60", timeout=30000)
            arrival_preview = page.locator("#native-arrival-preview img").first
            arrival_target = page.locator("#native-arrival-target textarea, #native-arrival-target input")
            expect(arrival_target).to_have_value("Workshop: Ankunft 60,100", timeout=30000)
            arrival_preview = visible_preview(page, "native-arrival-preview")
            page.wait_for_function("""() => {
                const image = document.querySelector('#native-arrival-preview img');
                return image && image.complete && image.naturalWidth === 320 && image.naturalHeight === 200;
            }""", timeout=30000)
            click_image_pixel(page, arrival_preview, 104, 120)
            expect(page.locator("#native-arrival-x input")).to_have_value("104", timeout=30000)
            expect(page.locator("#native-arrival-y input")).to_have_value("120", timeout=30000)
            report["workshop_visual_arrival"] = [int(page.locator("#native-arrival-x input").input_value()),
                                                  int(page.locator("#native-arrival-y input").input_value())]
            arrival_preview.screenshot(path=str(evidence / "workshop-arrival-visual.png"))
            page.locator("#native-exit-save").click()
            expect(status).to_have_value("Raumausgang Door für Harbor gespeichert", timeout=30000)
            def select_room(room):
                page.locator("#native-room input").click(no_wait_after=True)
                page.get_by_role("option", name=room, exact=True).click(no_wait_after=True)
                expect(page.locator("#native-room input")).to_have_value(room, timeout=30000)

            ego_preview = page.locator("#native-camera-ego-preview img").first
            ego_x = page.locator("#native-camera-ego-x input")
            ego_y = page.locator("#native-camera-ego-y input")
            cues = page.locator("#native-camera-cues textarea, #native-camera-cues input")
            stationary = page.locator("#native-camera-stationary input[type=checkbox]")
            expect(ego_x).to_have_value("60", timeout=30000)
            expect(ego_y).to_have_value("100", timeout=30000)
            expect(cues).to_have_value("follow_ego", timeout=30000)
            expect(stationary).to_be_checked(timeout=30000)
            ego_preview = visible_preview(page, "native-camera-ego-preview")
            page.wait_for_function("""() => {
                const image = document.querySelector('#native-camera-ego-preview img');
                return image && image.complete && image.naturalWidth === 640 && image.naturalHeight === 200;
            }""", timeout=30000)
            click_image_pixel(page, ego_preview, 68, 100)
            expect(ego_x).to_have_value("68", timeout=30000)
            expect(ego_y).to_have_value("100", timeout=30000)
            expect(cues).to_have_value("follow_ego", timeout=30000)
            expect(stationary).to_be_checked(timeout=30000)
            ego_preview.screenshot(path=str(evidence / "harbor-ego-start-visual.png"))
            report["harbor_visual_ego_start"] = [int(ego_x.input_value()), int(ego_y.input_value())]
            page.locator("#native-camera-cue-operation input").click()
            page.get_by_role("option", name="set", exact=True).click()
            cue_preview = page.locator("#native-camera-cue-preview img").first
            cue_preview = visible_preview(page, "native-camera-cue-preview")
            page.wait_for_function("""() => {
                const img = document.querySelector('#native-camera-cue-preview img');
                return img && img.complete && img.naturalWidth === 640 && img.naturalHeight === 200;
            }""", timeout=30000)
            click_image_pixel(page, cue_preview, 160, 100)
            expect(page.locator("#native-camera-cue-value input")).to_have_value("160", timeout=30000)
            page.locator("#native-camera-cue-append").click()
            expect(cues).to_have_value("follow_ego;set:160", timeout=30000)
            page.locator("#native-camera-cue-index input").click()
            page.get_by_role("option", name="2. set:160", exact=True).click()
            page.locator("#native-camera-cue-up").click()
            expect(cues).to_have_value("set:160;follow_ego", timeout=30000)
            cue_preview.screenshot(path=str(evidence / "harbor-camera-cue-visual.png"))
            report["visual_camera_cue_plan"] = cues.input_value()
            expect(ego_x).to_have_value("68", timeout=3000)
            expect(ego_y).to_have_value("100", timeout=3000)
            page.locator("#native-camera-add").click()
            expect(status).to_have_value(re.compile("Ego-Weltstart und native Kamerafolge übernommen"), timeout=30000)

            def assert_camera_saved(path):
                story, native = parse_studio_project(path.read_text(encoding="utf-8"))
                harbor = next(r for r in parse_document(native).rooms if r.name == "Harbor")
                assert story == expected_story
                assert (harbor.ego_start_x, harbor.ego_start_y) == (68, 100), (
                    f"{path.name}: wrong saved Harbor world start", harbor.ego_start_x, harbor.ego_start_y)
                assert [cue.operation for cue in harbor.camera_cues] == ["set", "follow_ego"]

            camera_saved = evidence / "harbor-camera-committed.studio.json"
            save(camera_saved)
            assert_camera_saved(camera_saved)

            # An optional Push on the note is independent of the existing
            # pickup/repair route. Author a native walk and wait sequence.
            page.locator("#native-hotspot input").click(timeout=90000, no_wait_after=True)
            page.get_by_role("option", name="HarborNote", exact=True).click()
            page.locator("#native-action-verb input").click()
            page.get_by_role("option", name="Push", exact=True).click()
            page.locator("#native-action-kind input").click()
            page.get_by_role("option", name="Actor laufen lassen", exact=True).click()
            expect(page.locator("#native-action-actor input")).to_have_value("SpeakerHarborMaster", timeout=30000)
            movement_preview = page.locator("#native-action-movement-preview img").first
            movement_preview = visible_preview(page, "native-action-movement-preview")
            page.wait_for_function("""() => {
                const image = document.querySelector('#native-action-movement-preview img');
                return image && image.complete && image.naturalWidth === 640 && image.naturalHeight === 200;
            }""", timeout=30000)
            click_image_pixel(page, movement_preview, 144, 130)
            move_x = page.locator("#native-action-x input")
            move_y = page.locator("#native-action-y input")
            expect(move_x).to_have_value("144", timeout=30000)
            expect(move_y).to_have_value("130", timeout=30000)
            page.wait_for_function("""() => {
                const image = document.querySelector('#native-action-movement-preview img');
                if (!image || !image.complete || image.naturalWidth !== 640) return false;
                const canvas = document.createElement('canvas');
                canvas.width = image.naturalWidth;
                canvas.height = image.naturalHeight;
                const ctx = canvas.getContext('2d');
                ctx.drawImage(image, 0, 0);
                return [...ctx.getImageData(144, 130, 1, 1).data].every(value => value === 255);
            }""", timeout=30000)
            movement_preview.screenshot(path=str(evidence / "harbor-action-movement-visual.png"))
            report["harbor_visual_walk_target"] = [int(move_x.input_value()), int(move_y.input_value())]
            page.locator("#native-action-add").click()
            expect(status).to_have_value("Interaktionsablauf geändert und validiert", timeout=30000)
            expect(page.locator("#native-action-steps textarea")).to_have_value(re.compile("144"), timeout=30000)
            page.locator("#native-action-kind input").click()
            page.get_by_role("option", name="Auf Actor warten", exact=True).click()
            page.locator("#native-action-add-selected").click()
            expect(page.locator("#native-action-steps textarea")).to_have_value(re.compile("warten", re.I), timeout=30000)

            def select_lantern():
                select_room("LanternRoom")
                expect(page.locator("#native-scal-boxes textarea, #native-scal-boxes input")).to_have_value("1", timeout=30000)

            select_lantern()
            page.locator("#native-hotspot input").click(timeout=90000, no_wait_after=True)
            page.get_by_role("option", name="LightSwitch", exact=True).click()
            with page.expect_file_chooser() as switch_chooser:
                page.locator("#native-object-base-file").click()
            switch_chooser.value.set_files(str(switch_png))
            page.locator("#native-object-base-add").click()
            expect(status).to_have_value(re.compile(r"IM01 für LightSwitch gespeichert"), timeout=30000)
            expect(page.locator("#native-scal-y2 input")).to_have_value("155", timeout=30000)
            page.locator("#native-scal-pick-mode input").click()
            page.get_by_role("option", name="Y unten", exact=True).click()
            scale_preview = page.locator("#native-scal-preview img").first
            scale_preview = visible_preview(page, "native-scal-preview")
            page.wait_for_function("""() => {
                const img = document.querySelector('#native-scal-preview img');
                return img && img.complete && img.naturalWidth === 320 && img.naturalHeight === 200;
            }""", timeout=30000)
            click_image_pixel(page, scale_preview, 160, 150)
            expect(page.locator("#native-scal-y2 input")).to_have_value("150", timeout=30000)
            page.locator("#native-scal-pick-mode input").click()
            page.get_by_role("option", name="Figurengröße prüfen", exact=True).click()
            click_image_pixel(page, scale_preview, 160, 110)
            scale_note = page.locator("#native-scal-preview-note textarea, #native-scal-preview-note input")
            expect(scale_note).to_have_value(re.compile(r"167/255.*31 Pixel"), timeout=30000)
            scale_preview.screenshot(path=str(evidence / "lantern-scal-visual.png"))
            report["visual_scal_y2"] = int(page.locator("#native-scal-y2 input").input_value())
            report["visual_scal_sample"] = scale_note.input_value()
            page.locator("#native-scal-actor input").click()
            page.get_by_role("option", name="SpeakerHarborMaster", exact=True).click()
            page.locator("#native-scal-direction input").click()
            page.get_by_role("option", name="W", exact=True).click()
            expect(scale_note).to_have_value(re.compile(r"167/255.*31 Pixel.*SpeakerHarborMaster.*W.*Pose0"), timeout=30000)
            page.wait_for_function("""() => {
                const img = document.querySelector('#native-scal-preview img');
                if (!img || !img.complete || img.naturalWidth !== 320) return false;
                const canvas = document.createElement('canvas');
                canvas.width = img.naturalWidth; canvas.height = img.naturalHeight;
                const ctx = canvas.getContext('2d'); ctx.drawImage(img, 0, 0);
                const pixels = ctx.getImageData(149, 80, 22, 32).data;
                for (let i = 0; i < pixels.length; i += 4) {
                    if (pixels[i] === 195 && pixels[i+1] === 40 && pixels[i+2] === 45) return true;
                }
                return false;
            }""", timeout=30000)
            scale_preview.screenshot(path=str(evidence / "lantern-scal-costume.png"))
            report["visual_scal_costume_sample"] = scale_note.input_value()
            # Remove geometry overlays before comparing exact palette pixels.
            geometry = page.locator("#native-scal-show-geometry input[type=checkbox]")
            expect(geometry).to_be_checked(timeout=30000)
            geometry.uncheck()
            expect(scale_note).to_have_value(re.compile(r"Geometrie ausgeblendet"), timeout=30000)
            # Compare the real authored LampCover image against state zero.
            lantern = next(r for r in parse_document(expected_native).rooms if r.name == "LanternRoom")
            cover = next(h for h in lantern.hotspots if h.id == "LampCover")
            pixel_x, pixel_y = cover.x // 8 * 8 + 4, cover.y + 2
            sprite_rgb = list(lantern.palette[cover.sprite_pixels[2 * cover.width + 4]])
            room_rgb = list(lantern.palette[lantern.pixels[pixel_y * lantern.geometry.room_width + pixel_x]])
            assert sprite_rgb != room_rgb
            page.locator("#native-scal-object input").click()
            page.get_by_role("option", name="LampCover", exact=True).click()
            expect(scale_note).to_have_value(re.compile(r"LampCover.*IM01"), timeout=30000)
            def wait_composed_pixel(rgb, x=pixel_x, y=pixel_y):
                page.wait_for_function("""({x, y, rgb}) => {
                    const img = document.querySelector('#native-scal-preview img');
                    if (!img || !img.complete || img.naturalWidth !== 320) return false;
                    const canvas = document.createElement('canvas');
                    canvas.width = img.naturalWidth; canvas.height = img.naturalHeight;
                    const ctx = canvas.getContext('2d'); ctx.drawImage(img, 0, 0);
                    const pixel = ctx.getImageData(x, y, 1, 1).data;
                    return rgb.every((value, i) => value === pixel[i]);
                }""", arg={"x": x, "y": y, "rgb": rgb}, timeout=30000)
            wait_composed_pixel(sprite_rgb)
            scale_preview.screenshot(path=str(evidence / "lantern-scal-object-im01.png"))
            page.locator("#native-scal-object-state input").click()
            page.get_by_role("option", name="0 – verborgen", exact=True).click()
            expect(scale_note).to_have_value(re.compile(r"LampCover.*verborgen"), timeout=30000)
            wait_composed_pixel(room_rgb)
            scale_preview.screenshot(path=str(evidence / "lantern-scal-object-hidden.png"))
            report["visual_scal_object_states"] = [1, 0]
            # Keep independently chosen states in a room-local preview stack.
            stack = page.locator("#native-scal-object-stack textarea, #native-scal-object-stack input")
            page.locator("#native-scal-object-stack-set").click()
            expect(stack).to_have_value("LampCover:0", timeout=30000)
            page.locator("#native-scal-object input").click()
            page.get_by_role("option", name="LightSwitch", exact=True).click()
            expect(page.locator("#native-scal-object-state input")).to_have_value("1 – IM01", timeout=30000)
            page.locator("#native-scal-object-stack-set").click()
            expect(stack).to_have_value("LampCover:0; LightSwitch:1", timeout=30000)
            expect(scale_note).to_have_value(re.compile(r"LampCover.*verborgen.*LightSwitch.*IM01"), timeout=30000)
            # LightSwitch is inside the walkbox overlay (unlike LampCover).
            # Its exact palette pixel proves that disabling geometry really
            # removes the tint from the composed object artwork.
            switch = next(h for h in lantern.hotspots if h.id == "LightSwitch")
            switch_x, switch_y = switch.x // 8 * 8 + 4, switch.y + 2
            switch_rgb = list(lantern.palette[switch.sprite_pixels[2 * switch.width + 4]])
            assert 24 < switch_x < 296 and 80 < switch_y < 145
            wait_composed_pixel(switch_rgb, switch_x, switch_y)
            wait_composed_pixel(list(lantern.palette[1]), switch.x // 8 * 8 + 9, switch.y + 9)
            report["visual_scal_clean_palette"] = True
            page.locator("#native-scal-object-stack-earlier").click()
            expect(stack).to_have_value("LightSwitch:1; LampCover:0", timeout=30000)
            page.locator("#native-scal-object input").click()
            page.get_by_role("option", name="LampCover", exact=True).click()
            expect(page.locator("#native-scal-object-state input")).to_have_value("0 – verborgen", timeout=30000)
            page.locator("#native-scal-object-state input").click()
            page.get_by_role("option", name="1 – IM01", exact=True).click()
            page.locator("#native-scal-object-stack-set").click()
            expect(stack).to_have_value("LightSwitch:1; LampCover:1", timeout=30000)
            wait_composed_pixel(sprite_rgb)
            scale_preview.screenshot(path=str(evidence / "lantern-scal-object-stack.png"))
            report["visual_scal_object_stack"] = stack.input_value()
            actor_stack = page.locator("#native-scal-actor-stack textarea, #native-scal-actor-stack input")
            page.locator("#native-scal-actor-stack-set").click()
            expect(actor_stack).to_have_value("SpeakerHarborMaster:160,110,W,0", timeout=30000)
            # Stack text arrives before its asynchronously rendered preview.
            # Wait for the composed image and matching probe note before
            # clicking, not a stale image about to be replaced.
            expect(scale_note).to_have_value(
                re.compile(r"Probeziel X160/Y110.*Actor-Komposition.*SpeakerHarborMaster.*X160/Y110"),
                timeout=30000)
            scale_preview = visible_preview(page, "native-scal-preview")
            page.wait_for_function("""() => {
                const image = document.querySelector('#native-scal-preview img');
                return image && image.complete && image.naturalWidth > 0;
            }""", timeout=30000)
            click_image_pixel(page, scale_preview, 200, 120)
            expect(scale_note).to_have_value(re.compile(r"Probeziel X200/Y120"), timeout=30000)
            page.locator("#native-scal-actor-stack-set").click()
            expect(actor_stack).to_have_value("SpeakerHarborMaster:200,120,W,0", timeout=30000)
            expect(scale_note).to_have_value(re.compile(r"SpeakerHarborMaster.*X200/Y120"), timeout=30000)
            scale_preview.screenshot(path=str(evidence / "lantern-scal-actor-stack.png"))
            report["visual_scal_actor_stack"] = actor_stack.input_value()
            page.locator("#native-scal-animation input").click()
            page.get_by_role("option", name="gesture", exact=True).click()
            page.locator("#native-scal-frame input").click()
            page.get_by_role("option", name="Pose0", exact=True).click()
            page.locator("#native-scal-actor-stack-set").click()
            expect(actor_stack).to_have_value("SpeakerHarborMaster:200,120,W,0,gesture,Pose0", timeout=30000)
            expect(scale_note).to_have_value(re.compile(r"SpeakerHarborMaster.*X200/Y120.*gesture.*Pose0"), timeout=30000)
            scale_preview.screenshot(path=str(evidence / "lantern-scal-actor-animation.png"))
            report["visual_scal_actor_animation"] = actor_stack.input_value()
            page.locator("#native-scal-animation input").click()
            page.get_by_role("option", name="stand", exact=True).click()
            page.locator("#native-scal-frame input").click()
            page.get_by_role("option", name="Erster Bildframe", exact=True).click()
            page.locator("#native-scal-actor-stack-remove").click()
            expect(actor_stack).to_have_value("", timeout=30000)
            page.locator("#native-scal-object-stack-remove").click()
            expect(stack).to_have_value("LightSwitch:1", timeout=30000)
            page.locator("#native-scal-object-stack-clear").click()
            expect(stack).to_have_value("", timeout=30000)
            geometry.check()
            expect(scale_note).to_have_value(re.compile(r"Geometrie eingeblendet"), timeout=30000)
            page.locator("#native-scal-add").click()
            expect(status).to_have_value(re.compile(r"SCAL-Kurve 1 für LanternRoom gespeichert"), timeout=30000)
            corners = page.locator("#native-walkbox-corners textarea, #native-walkbox-corners input")
            layer = page.locator("#native-zplane-box-layer input")
            select_room("MachineRoom")
            expect(page.locator("#native-zplane-box-selection textarea, #native-zplane-box-selection input")).to_have_value(
                "MachineRoom: Walkbox 1", timeout=30000)
            expect(layer).to_have_value("0", timeout=30000)
            mask_preview = page.locator("#native-zplane-preview img").first
            expect(mask_preview).not_to_be_visible(timeout=30000)
            page.locator("#native-zplane-draft-new").click()
            mask_preview = visible_preview(page, "native-zplane-preview")
            page.wait_for_function("""() => {
                const image = document.querySelector('#native-zplane-preview img');
                return image && image.complete && image.naturalWidth === 320 && image.naturalHeight === 200;
            }""", timeout=30000)
            page.locator("#native-zplane-brush-radius input").fill("31")
            page.locator("#native-zplane-brush-mode").get_by_role("radio", name="Verdecken", exact=True).check()
            for x, y in brush_centers:
                mask_preview.scroll_into_view_if_needed()
                before_src = mask_preview.get_attribute("src")
                click_image_pixel(page, mask_preview, x, y)
                expect(mask_preview).not_to_have_attribute("src", before_src, timeout=30000)
                page.wait_for_function("""() => {
                    const image = document.querySelector('#native-zplane-preview img');
                    return image && image.complete && image.naturalWidth === 320;
                }""", timeout=30000)
            mask_preview.screenshot(path=str(evidence / "machine-visual-mask.png"))
            page.locator("#native-zplane-draft-apply").click()
            expect(status).to_have_value("Z-Masken-Entwurf für MachineRoom, Ebene 1 gespeichert", timeout=30000)
            layer.fill("1")
            page.locator("#native-zplane-box-add").click()
            expect(status).to_have_value(re.compile(r"Walkbox 1 verwendet Z-Ebene 1"), timeout=30000)
            expect(page.locator("#native-scal-boxes textarea, #native-scal-boxes input")).to_have_value("1", timeout=30000)
            scale_preview = visible_preview(page, "native-scal-preview")
            page.wait_for_function("""() => {
                const img = document.querySelector('#native-scal-preview img');
                return img && img.complete && img.naturalWidth === 320 && img.naturalHeight === 200;
            }""", timeout=30000)
            click_image_pixel(page, scale_preview, 200, 120)
            expect(scale_note).to_have_value(re.compile(r"SpeakerHarborMaster.*ZP01"), timeout=30000)
            scale_preview.screenshot(path=str(evidence / "machine-scal-mask-on.png"))
            page.locator("#native-scal-zclip input").click()
            page.get_by_role("option", name="Ohne Maske (nur Vorschau)", exact=True).click()
            expect(scale_note).to_have_value(re.compile(r"SpeakerHarborMaster.*ohne Maske"), timeout=30000)
            page.wait_for_function("""() => {
                const img = document.querySelector('#native-scal-preview img');
                if (!img || !img.complete || img.naturalWidth !== 320) return false;
                const canvas = document.createElement('canvas');
                canvas.width = img.naturalWidth; canvas.height = img.naturalHeight;
                const ctx = canvas.getContext('2d'); ctx.drawImage(img, 0, 0);
                const pixels = ctx.getImageData(186, 80, 28, 41).data;
                for (let i = 0; i < pixels.length; i += 4) {
                    if (pixels[i] === 195 && pixels[i+1] === 40 && pixels[i+2] === 45) return true;
                }
                return false;
            }""", timeout=30000)
            scale_preview.screenshot(path=str(evidence / "machine-scal-mask-off.png"))
            page.locator("#native-scal-zclip input").click()
            page.get_by_role("option", name="Walkbox (0)", exact=True).click()
            expect(scale_note).to_have_value(re.compile(r"SpeakerHarborMaster.*ZP01"), timeout=30000)
            page.wait_for_function("""() => {
                const img = document.querySelector('#native-scal-preview img');
                if (!img || !img.complete || img.naturalWidth !== 320) return false;
                const canvas = document.createElement('canvas');
                canvas.width = img.naturalWidth; canvas.height = img.naturalHeight;
                const ctx = canvas.getContext('2d'); ctx.drawImage(img, 0, 0);
                const pixels = ctx.getImageData(186, 80, 28, 41).data;
                for (let i = 0; i < pixels.length; i += 4) {
                    if (pixels[i] === 195 && pixels[i+1] === 40 && pixels[i+2] === 45) return false;
                }
                return true;
            }""", timeout=30000)
            report["visual_scal_mask_comparison"] = scale_note.input_value()
            select_room("Workshop")
            expect(layer).to_have_value("0", timeout=30000)
            expect(corners).to_have_value("24,80; 296,80; 296,145; 24,145", timeout=30000)
            preview = page.locator("#native-walkbox-preview img").first
            preview = visible_preview(page, "native-walkbox-preview")
            page.wait_for_function("""() => {
                const image = document.querySelector('#native-walkbox-preview img');
                return image && image.naturalWidth === 320 && image.naturalHeight === 200;
            }""", timeout=30000)
            corner_edits = []
            for index, x, y, expected in (
                (1, 40, 80, "40,80; 296,80; 296,145; 24,145"),
                (4, 40, 145, "40,80; 296,80; 296,145; 40,145"),
            ):
                page.locator("#native-walkbox-corner input").click()
                page.get_by_role("option", name=f"Eckpunkt {index} verschieben", exact=True).click()
                click_image_pixel(page, preview, x, y)
                expect(corners).to_have_value(expected, timeout=30000)
                actual = list(map(int, corners.input_value().split("; ")[index - 1].split(",")))
                corner_edits.append([index, *actual])
            report["workshop_visual_corner_edits"] = corner_edits
            preview.screenshot(path=str(evidence / "workshop-visual-edit.png"))
            page.locator("#native-walkbox-add").click()
            expect(status).to_have_value(re.compile(r"Walkbox 1 für Workshop gespeichert"), timeout=30000)
            # Save and connect a side strip which includes the same point the
            # linked native probe will click after deletion (room X=4, Y=120).
            page.locator("#native-walkbox-index input").fill("2")
            await_walkbox_selection(page, "Workshop", 2)
            expect(corners).to_have_value("", timeout=30000)
            side_points = "0,80; 40,80; 40,145; 0,145"
            corners.fill(side_points)
            page.locator("#native-walkbox-add").click()
            expect(status).to_have_value(re.compile(r"Walkbox 2 für Workshop gespeichert"), timeout=30000)
            workshop_routes = page.locator("#native-box-routes-connections textarea, #native-box-routes-connections input")
            workshop_routes.fill("1-2")
            page.locator("#native-box-routes-add").click()
            expect(status).to_have_value(re.compile("BOXM-Wege für Workshop gespeichert"), timeout=30000)
            before_removal = evidence / "workshop-before-walkbox-removal.studio.json"
            save(before_removal)
            assert_camera_saved(before_removal)
            _, before_native = parse_studio_project(before_removal.read_text(encoding="utf-8"))
            before_workshop = next(room for room in parse_document(before_native).rooms if room.name == "Workshop")
            assert before_workshop.walkboxes[1].corners == ((0, 80), (40, 80), (40, 145), (0, 145))
            assert before_workshop.box_routes == ((0, None, None), (None, 1, 2), (None, 1, 2))
            page.locator("#native-walkbox-remove").click()
            expect(status).to_have_value("Walkbox 2 aus Workshop entfernt.", timeout=30000)
            expect(page.locator("#native-walkbox-index input")).to_have_value("1")
            expect(corners).to_have_value("40,80; 296,80; 296,145; 40,145")
            expect(workshop_routes).to_have_value("")
            report["workshop_visual_walkbox_removed"] = 2
            page.locator("#native-background-file input[type=file]").set_input_files(str(workshop_image))
            page.locator("#native-background-add").click()
            expect(status).to_have_value(re.compile("Raumhintergrund für Workshop gespeichert"), timeout=30000)
            page.locator("#native-hotspot input").click(timeout=90000, no_wait_after=True)
            page.get_by_role("option", name="DoorLocalRestorePower", exact=True).click()
            expect(page.locator("#native-exit-x input")).to_have_value("24", timeout=30000)
            workspace_context = page.locator("#native-workspace-context textarea, #native-workspace-context input")
            expect(workspace_context).to_have_value("Workshop", timeout=30000)
            workspace = visible_preview(page, "native-workspace-image")
            background_url = workspace.get_attribute("src")
            page.locator("#native-workspace-mode").get_by_role("radio", name="Hotspots").check()
            expect(workspace).not_to_have_attribute("src", background_url, timeout=30000)
            click_image_pixel(page, workspace, 48, 100)
            expect(page.locator("#native-exit-x input")).to_have_value("48", timeout=30000)
            expect(page.locator("#native-exit-y input")).to_have_value("100", timeout=30000)
            page.locator("#native-hotspot-save").click()
            expect(status).to_have_value("Hotspot DoorLocalRestorePower für Workshop gespeichert", timeout=30000)
            workspace.screenshot(path=str(evidence / "workshop-hotspots-visual.png"))
            select_room("Harbor")
            page.locator("#native-hotspot input").click(timeout=90000, no_wait_after=True)
            page.get_by_role("option", name="HarborNote", exact=True).click()
            page.locator("#native-action-verb input").click()
            page.get_by_role("option", name="Pull", exact=True).click()
            page.locator("#native-action-kind input").click()
            page.get_by_role("option", name="Actor-Raumtransfer mit Z-Clipping", exact=True).click()
            expect(page.locator("#native-action-actor input")).to_have_value("SpeakerHarborMaster", timeout=30000)
            page.locator("#native-action-target input").click()
            page.get_by_role("option", name="Raum: MachineRoom", exact=True).click()
            page.locator("#native-action-transfer-plane input").click()
            page.get_by_role("option", name="ZP01", exact=True).click()
            expect(page.locator("#native-action-amount input")).to_have_value("1", timeout=30000)
            movement_preview = visible_preview(page, "native-action-movement-preview")
            page.wait_for_function("""() => {
                const img = document.querySelector('#native-action-movement-preview img');
                return img && img.complete && img.naturalWidth === 320 && img.naturalHeight === 200;
            }""", timeout=30000)
            click_image_pixel(page, movement_preview, 200, 120)
            expect(move_x).to_have_value("200", timeout=30000)
            expect(move_y).to_have_value("120", timeout=30000)
            movement_preview.screenshot(path=str(evidence / "machine-actor-transfer-visual.png"))
            report["visual_transfer"] = ["MachineRoom", int(move_x.input_value()), int(move_y.input_value()), 1]
            page.locator("#native-action-add").click()
            expect(page.locator("#native-action-steps textarea")).to_have_value(
                re.compile(r"nach MachineRoom \(200, 120\), Z-Clipping 1"), timeout=30000)
            select_room("LanternRoom")
            page.locator("#native-hotspot input").click(timeout=90000, no_wait_after=True)
            page.get_by_role("option", name="LightSwitch", exact=True).click()
            page.locator("#native-action-verb input").click()
            page.get_by_role("option", name="Pull", exact=True).click()
            fade_steps = page.locator("#native-action-steps textarea")
            fade_help = page.locator("#native-action-fade-help")

            def add_timed_fade_step(label, amount, description, help_text=None):
                page.locator("#native-action-kind input").click()
                page.get_by_role("option", name=label, exact=True).click()
                if help_text:
                    expect(fade_help).to_contain_text(help_text, timeout=30000)
                page.locator("#native-action-amount input").fill(str(amount))
                page.locator("#native-action-add").click()
                expect(fade_steps).to_have_value(re.compile(description), timeout=30000)
                expect(page.locator("#native-hotspot input")).to_have_value("LightSwitch")

            add_timed_fade_step("Bild ausblenden", 129, r"1\. Bild ausblenden: Effekt 129", "129 = sofort in Raumfarbe 0 ausblenden")
            add_timed_fade_step("Warten", 4, r"2\. Warten: 4 s")
            page.locator("#native-action-kind input").click()
            page.get_by_role("option", name="Objekt versetzen", exact=True).click()
            page.locator("#native-action-target input").click()
            page.get_by_role("option", name="Objekt: LampCover", exact=True).click()
            movement_preview = visible_preview(page, "native-action-movement-preview")
            page.wait_for_function("""() => {
                const img = document.querySelector('#native-action-movement-preview img');
                return img && img.complete && img.naturalWidth === 320 && img.naturalHeight === 200;
            }""", timeout=30000)
            click_image_pixel(page, movement_preview, 211, 115)
            expect(move_x).to_have_value("208", timeout=30000)
            expect(move_y).to_have_value("112", timeout=30000)
            page.wait_for_function("""() => {
                const image = document.querySelector('#native-action-movement-preview img');
                if (!image || !image.complete || image.naturalWidth !== 320) return false;
                const canvas = document.createElement('canvas');
                canvas.width = image.naturalWidth;
                canvas.height = image.naturalHeight;
                const ctx = canvas.getContext('2d');
                ctx.drawImage(image, 0, 0);
                return [...ctx.getImageData(208, 112, 1, 1).data].every(value => value === 255);
            }""", timeout=30000)
            movement_preview.screenshot(path=str(evidence / "lantern-object-movement-visual.png"))
            report["visual_object_move"] = ["LanternRoom", "LampCover", int(move_x.input_value()), int(move_y.input_value())]
            page.locator("#native-action-add").click()
            expect(page.locator("#native-action-steps textarea")).to_have_value(
                re.compile(r"Objekt LampCover: zu \(208, 112\) setzen"), timeout=30000)
            add_timed_fade_step("Bild einblenden", 128, r"4\. Bild einblenden: Effekt 128", "128 = Pixelblende")

            def select_lamp_fade():
                selector = page.locator("#native-condition-sequence input")
                selector.click()
                page.locator("#native-condition-sequence").get_by_role(
                    "option", name="LanternRoom / LightSwitch / Pull [sonst/immer]", exact=True).click()
                expect(fade_steps).to_have_value(re.compile(
                    r"1\. Bild ausblenden: Effekt 129\n2\. Warten: 4 s\n"
                    r"3\. Objekt LampCover: zu \(208, 112\) setzen \(Bildzustand 1\)\n4\. Bild einblenden: Effekt 128"), timeout=30000)

            select_lamp_fade()
            fade_skip = page.get_by_role("checkbox", name="Mit Escape überspringbar")
            fade_skip.check()
            page.get_by_role("button", name="Skip-Einstellung speichern").click()
            expect(status).to_have_value("Escape-Überspringen gespeichert", timeout=30000)
            fade_steps.screenshot(path=str(evidence / "authored-fade-steps.png"))
            report["visual_fade_authored"] = True
            select_room("Harbor")
            page.locator("#native-hotspot input").click(timeout=90000, no_wait_after=True)
            page.get_by_role("option", name="HarborNote", exact=True).click()
            page.locator("#native-action-verb input").click()
            page.get_by_role("option", name="Close", exact=True).click()
            page.locator("#native-action-kind input").click()
            page.get_by_role("option", name="Kamera schwenken", exact=True).click()
            expect(page.locator("#native-action-movement-selection textarea, #native-action-movement-selection input")).to_have_value(
                "Harbor: Kamera schwenken", timeout=30000)
            movement_preview = visible_preview(page, "native-action-movement-preview")
            page.wait_for_function("""() => {
                const img = document.querySelector('#native-action-movement-preview img');
                return img && img.complete && img.naturalWidth === 640 && img.naturalHeight === 200;
            }""", timeout=30000)
            click_image_pixel(page, movement_preview, 460, 100)
            expect(move_x).to_have_value("460", timeout=30000)
            page.wait_for_function("""() => {
                const img = document.querySelector('#native-action-movement-preview img');
                if (!img || !img.complete || img.naturalWidth !== 640) return false;
                const canvas = document.createElement('canvas');
                canvas.width = img.naturalWidth;
                canvas.height = img.naturalHeight;
                const ctx = canvas.getContext('2d');
                ctx.drawImage(img, 0, 0);
                return [...ctx.getImageData(300, 30, 1, 1).data].join(',') === '80,225,255,255'
                    && [...ctx.getImageData(460, 30, 1, 1).data].every(value => value === 255);
            }""", timeout=30000)
            movement_preview.screenshot(path=str(evidence / "harbor-camera-pan-visual.png"))
            report["visual_camera_pan"] = int(move_x.input_value())
            page.locator("#native-action-add").click()
            expect(page.locator("#native-action-steps textarea")).to_have_value(
                re.compile("Kamera zu X=460"), timeout=30000)
            page.locator("#native-walkbox-index input").fill("2")
            await_walkbox_selection(page, "Harbor", 2)
            expect(corners).to_have_value("", timeout=30000)
            corners.fill("616,80; 639,80; 639,145; 616,145")
            page.locator("#native-walkbox-add").click()
            expect(status).to_have_value(re.compile(r"Walkbox 2 für Harbor gespeichert"), timeout=30000)
            route_preview = page.locator("#native-box-routes-preview img").first
            route_preview = visible_preview(page, "native-box-routes-preview")
            page.wait_for_function("""() => {
                const img = document.querySelector('#native-box-routes-preview img');
                return img && img.complete && img.naturalWidth === 640 && img.naturalHeight === 200;
            }""", timeout=30000)
            route_note = page.locator("#native-box-routes-draft-note textarea, #native-box-routes-draft-note input")
            expect(route_note).to_have_value(re.compile(r"Harbor: 2 Walkboxen; Auswahl - / -;"), timeout=30000)
            previous_src = route_preview.get_attribute("src")
            click_image_pixel(page, route_preview, 320, 110)
            expect(page.locator("#native-box-routes-first input")).to_have_value("1", timeout=30000)
            expect(route_note).to_have_value(re.compile(r"Harbor: 2 Walkboxen; Auswahl 1 / -;"), timeout=30000)
            expect(route_preview).not_to_have_attribute("src", previous_src, timeout=30000)
            page.wait_for_function("""() => {
                const img = document.querySelector('#native-box-routes-preview img');
                return img && img.complete && img.naturalWidth === 640;
            }""", timeout=30000)
            click_image_pixel(page, route_preview, 628, 110)
            expect(page.locator("#native-box-routes-second input")).to_have_value("2", timeout=30000)
            expect(route_note).to_have_value(re.compile(r"Harbor: 2 Walkboxen; Auswahl 1 / 2;"), timeout=30000)
            page.locator("#native-box-routes-link").click()
            routes = page.locator("#native-box-routes-connections textarea, #native-box-routes-connections input")
            expect(routes).to_have_value("1-2", timeout=30000)
            route_preview.screenshot(path=str(evidence / "harbor-box-links-visual.png"))
            report["visual_box_links"] = routes.input_value()
            page.locator("#native-box-routes-add").click()
            expect(status).to_have_value(re.compile("BOXM-Wege für Harbor gespeichert"), timeout=30000)
            page.locator("#native-walkbox-index input").fill("1")
            # LH03: exercise both consumption states through the existing
            # editor, then persist the consuming rule in the actual game.
            def select_power_box():
                select_room("Workshop")
                page.locator("#native-hotspot input").click(timeout=90000, no_wait_after=True)
                page.get_by_role("option", name="DoorLocalRestorePower", exact=True).click()

            handovers = page.locator("#native-use-consumptions textarea, #native-use-consumptions input")
            target = page.locator("#native-hotspot input")
            select_power_box()
            expect(handovers).to_have_value(re.compile(r"Workshop: RepairedFuse → DoorLocalRestorePower \(verbrauchen\)"), timeout=30000)
            page.locator("#native-use-keep").click()
            expect(status).to_have_value("RepairedFuse bei erfolgreichem Use mit DoorLocalRestorePower: behalten", timeout=30000)
            expect(target).to_have_value("DoorLocalRestorePower", timeout=30000)
            expect(handovers).to_have_value(re.compile(r"Workshop: RepairedFuse → DoorLocalRestorePower \(behalten\)"), timeout=30000)
            kept = evidence / "fuse-kept.studio.json"
            save(kept)
            from adventure_studio.studio_sequences import author_use_consumption
            kept_native = author_use_consumption(expected_native, "Workshop", "DoorLocalRestorePower", False)
            assert parse_studio_project(kept.read_text(encoding="utf-8")) == (expected_story, kept_native)
            load(kept)
            select_power_box()
            expect(handovers).to_have_value(re.compile(r"Workshop: RepairedFuse → DoorLocalRestorePower \(behalten\)"), timeout=30000)
            page.locator("#native-use-consume").click()
            expect(status).to_have_value("RepairedFuse bei erfolgreichem Use mit DoorLocalRestorePower: verbrauchen", timeout=30000)
            expect(target).to_have_value("DoorLocalRestorePower", timeout=30000)
            expect(handovers).to_have_value(re.compile(r"Workshop: RepairedFuse → DoorLocalRestorePower \(verbrauchen\)"), timeout=30000)
            # LH04: edit both existing cross-room conditions in Chrome.
            # The intermediate project is never linked or played.
            from adventure_studio.studio_sequences import set_sequence_condition

            sequence_field = page.locator("#native-condition-sequence input")
            condition_value = page.locator("#native-condition-state input")
            condition_target = page.locator("#native-condition-object input")

            def guard_label(room, hotspot, verb, reference, value):
                return f"{room} / {hotspot} / {verb} [wenn {reference}={value}]"

            switch_guard = ("LanternRoom", "LightSwitch", "Push", "Workshop::DoorLocalRestorePower")
            ending_guard = ("Harbor", "HarborMaster", "TalkTo", "LanternRoom::LampCover")

            def edit_guard(guard, old, new, target_label):
                select_lighthouse_guard(page, guard, old, target_label)
                condition_value.fill(str(new))
                page.locator("#native-condition-save").click()
                expect(status).to_have_value("Interaktionsablauf geändert und validiert", timeout=30000)
                expect(sequence_field).to_have_value(guard_label(*guard, new), timeout=30000)
                expect(condition_target).to_have_value(target_label, timeout=30000)
                expect(condition_value).to_have_value(str(new), timeout=30000)

            edit_guard(switch_guard, 2, 1, "Workshop: DoorLocalRestorePower")
            edit_guard(ending_guard, 0, 1, "LanternRoom: LampCover")
            intermediate = evidence / "light-guards-edited.studio.json"
            save(intermediate)
            intermediate_native = set_sequence_condition(expected_native,
                "LanternRoom|LightSwitch|Push|Workshop::DoorLocalRestorePower|2",
                "Workshop::DoorLocalRestorePower", 1)
            intermediate_native = set_sequence_condition(intermediate_native,
                "Harbor|HarborMaster|TalkTo|LanternRoom::LampCover|0", "LanternRoom::LampCover", 1)
            assert parse_studio_project(intermediate.read_text(encoding="utf-8")) == (expected_story, intermediate_native)
            load(intermediate)
            edit_guard(switch_guard, 1, 2, "Workshop: DoorLocalRestorePower")
            edit_guard(ending_guard, 1, 0, "LanternRoom: LampCover")
            edited = evidence / "edited.studio.json"
            save(edited)
            story, native = parse_studio_project(edited.read_text(encoding="utf-8"))
            assert story == expected_story and native == expected_native
            report["edited_and_saved"] = True

            load(edited)
            page.get_by_role("tab", name="Rätsel", exact=True).click()
            expect(recipe_title).to_have_value("Sicherung erfolgreich repariert.", timeout=30000)
            expect(recipe_first).to_have_value(re.compile("^Defekte Sicherung"), timeout=30000)
            expect(recipe_second).to_have_value(re.compile("^Draht"), timeout=30000)
            expect(recipe_result).to_have_value("Reparierte Sicherung", timeout=30000)
            report["recipe_edited_and_reopened"] = True
            page.get_by_role("tab", name="Native Interaktionsabläufe").click()
            expect(placement_actor).to_have_value("SpeakerHarborMaster", timeout=30000)
            expect(placement_room).to_have_value("Harbor", timeout=30000)
            expect(placement_x).to_have_value("168", timeout=30000)
            expect(placement_y).to_have_value("130", timeout=30000)
            expect(placement_direction).to_have_value("W", timeout=30000)
            actor_preview = visible_preview(page, "native-placement-preview")
            report["actor_placement_edited_and_reopened"] = True
            expect(ego_x).to_have_value("68", timeout=30000)
            expect(ego_y).to_have_value("100", timeout=30000)
            expect(cues).to_have_value("set:160;follow_ego", timeout=30000)
            expect(stationary).to_be_checked(timeout=30000)
            ego_preview = visible_preview(page, "native-camera-ego-preview")
            report["visual_camera_cue_plan_reopened"] = True
            expect(routes).to_have_value("1-2", timeout=30000)
            report["visual_box_links_reopened"] = True
            report["ego_start_edited_and_reopened"] = True
            page.locator("#native-hotspot input").click(timeout=90000, no_wait_after=True)
            page.get_by_role("option", name="Door", exact=True).click()
            expect(page.locator("#native-arrival-x input")).to_have_value("104", timeout=30000)
            expect(page.locator("#native-arrival-y input")).to_have_value("120", timeout=30000)
            expect(arrival_target).to_have_value("Workshop: Ankunft 104,120", timeout=30000)
            report["visual_arrival_edited_and_reopened"] = True
            select_lantern()
            expect(page.locator("#native-scal-y2 input")).to_have_value("150", timeout=30000)
            report["visual_scal_reopened"] = True
            select_room("Workshop")
            expect(handovers).to_have_value(re.compile(r"Workshop: RepairedFuse → DoorLocalRestorePower \(verbrauchen\)"), timeout=30000)
            report["power_consumption_edited_and_reopened"] = True
            expect(corners).to_have_value("40,80; 296,80; 296,145; 40,145", timeout=30000)
            expect(layer).to_have_value("0", timeout=30000)
            select_room("MachineRoom")
            expect(layer).to_have_value("1", timeout=30000)
            select_lighthouse_guard(page, switch_guard, 2, "Workshop: DoorLocalRestorePower")
            select_lighthouse_guard(page, ending_guard, 0, "LanternRoom: LampCover")
            report["light_guards_edited_and_reopened"] = True
            select_lamp_fade()
            expect(fade_skip).to_be_checked(timeout=30000)
            report["visual_fade_reopened"] = True
            reopened = evidence / "reopened.studio.json"
            save(reopened)
            assert parse_studio_project(reopened.read_text(encoding="utf-8")) == (story, native)
            report["reopened_and_synced"] = True
            report["perspective_edited_and_reopened"] = True
            report["walkbox_edited_and_reopened"] = True
            report["machine_visual_zplane_created_and_reopened"] = True

            page.get_by_text("Spielbares SCUMM-ZIP erzeugen (experimentell)", exact=True).click()
            page.locator("#studio-scummc-path textarea, #studio-scummc-path input").fill(str(scummc))
            page.locator("#native-game-export-button").click()
            game_link = page.locator("#native-game-export-file a[download]").first
            expect(game_link).to_be_visible(timeout=180000)
            archive_path = evidence / "adventure.zip"
            with page.expect_download(timeout=60000) as download:
                game_link.click()
            download.value.save_as(str(archive_path))
            game = evidence / "game"
            game.mkdir(exist_ok=True)
            with ZipFile(archive_path) as archive:
                required = {"README.txt", "game-goal.json", "project.json", "story.json",
                            "tentacle.000", "tentacle.001"}
                assert set(archive.namelist()) == required
                assert archive.read("story.json").decode("utf-8") == story
                assert archive.read("project.json").decode("utf-8") == expected_native
                manifest = json.loads(archive.read("game-goal.json"))
                assert (manifest["condition"], manifest["room_id"], manifest["hotspot_id"],
                        manifest["verb"]) == ("end_game", "Harbor", "HarborMaster", "TalkTo")
                for name in sorted(required):
                    payload = archive.read(name)
                    assert payload
                    (game / name).write_bytes(payload)
                report["linked_sha256"] = {
                    name: hashlib.sha256(archive.read(name)).hexdigest()
                    for name in ("tentacle.000", "tentacle.001")
                }
            document = parse_document((game / "project.json").read_text(encoding="utf-8"))
            assert document == parse_document(expected_native)
            door = next(h for r in document.rooms if r.name == "Harbor" for h in r.hotspots if h.id == "Door")
            report["workshop_arrival_x"] = door.arrival_position[0]
            harbor = next(r for r in document.rooms if r.name == "Harbor")
            assert (harbor.ego_start_x, harbor.ego_start_y) == (68, 100)
            report["harbor_ego_start"] = [harbor.ego_start_x, harbor.ego_start_y]
            from adventure_studio.scumm_assets import CameraCue
            assert harbor.camera_cues == (CameraCue("set", 160), CameraCue("follow_ego"))
            report["visual_camera_cue_plan_exported"] = True
            assert harbor.box_routes == ((0, None, None), (None, 1, 2), (None, 1, 2))
            report["visual_box_links_exported"] = True
            sequence = next(s for s in document.interaction_sequences
                            if (s.room, s.hotspot_id, s.verb) == ("Harbor", "HarborNote", "Push"))
            from adventure_studio.scumm_project import WalkActorStep, WaitActorStep
            assert sequence.steps == (WalkActorStep("SpeakerHarborMaster", 144, 130),
                                      WaitActorStep("SpeakerHarborMaster"))
            report["harbor_visual_walk_exported"] = True
            from adventure_studio.scumm_project import TransferActorZClipStep
            transfer = next(s for s in document.interaction_sequences
                            if (s.room, s.hotspot_id, s.verb) == ("Harbor", "HarborNote", "Pull"))
            assert transfer.steps == (TransferActorZClipStep("SpeakerHarborMaster", "MachineRoom", 200, 120, 1),)
            report["visual_transfer_exported"] = True
            from adventure_studio.scumm_project import DelayStep, MoveObjectStep, ScreenFadeStep
            object_move = next(s for s in document.interaction_sequences
                               if (s.room, s.hotspot_id, s.verb) == ("LanternRoom", "LightSwitch", "Pull"))
            assert object_move.skippable
            assert object_move.steps == (ScreenFadeStep("out", 129), DelayStep(4),
                                        MoveObjectStep("LampCover", 208, 112), ScreenFadeStep("in", 128))
            report["visual_object_move_exported"] = True
            report["visual_fade_exported"] = True
            from adventure_studio.scumm_project import PanCameraStep
            camera_pan = next(s for s in document.interaction_sequences
                              if (s.room, s.hotspot_id, s.verb) == ("Harbor", "HarborNote", "Close"))
            assert camera_pan.steps == (PanCameraStep(460),)
            report["visual_camera_pan_exported"] = True
            lantern = next(r for r in document.rooms if r.name == "LanternRoom")
            from adventure_studio.scumm_assets import ScaleCurve
            assert lantern.scale_curves == (ScaleCurve(1, 80, 70, 255, 150),)
            assert lantern.walkboxes[0].scale_slot == 1
            report["visual_scal_exported"] = True
            workshop = next(r for r in document.rooms if r.name == "Workshop")
            fuse_box = next(h for h in workshop.hotspots if h.id == "DoorLocalRestorePower")
            assert (fuse_box.x, fuse_box.y) == (48, 100) and fuse_box.authored_hotspot_position
            assert workshop.palette[workshop.pixels[85 * 320 + 57]] == layout_marker
            report["workspace_fuse_position_exported"] = [fuse_box.x, fuse_box.y]
            report["workspace_background_marker_exported"] = list(layout_marker)
            box, = workshop.walkboxes
            assert not workshop.box_routes
            report["workshop_boundary_x"] = min(x for x, _ in box.corners)
            machine = next(r for r in document.rooms if r.name == "MachineRoom")
            plane, = machine.zplanes
            assert plane.index == 1 and plane.pixels == expected_mask and machine.walkboxes[0].mask == 1
            report["machine_visual_zplane_sha256"] = hashlib.sha256(plane.pixels).hexdigest()
            report["native_zip_sha256"] = hashlib.sha256(archive_path.read_bytes()).hexdigest()
            report["real_browser_native_export"] = True
            page.screenshot(path=str(evidence / "exported.png"), full_page=True)
            report["passed"] = True
        except Exception:
            # Preserve the actual error even if Chrome cannot capture the large page.
            report["failure"] = traceback.format_exc()
            print(report["failure"], flush=True)
            try:
                page.screenshot(path=str(evidence / "failure.png"), timeout=5000)
            except Exception:
                report["failure_screenshot_error"] = traceback.format_exc()
            raise
        finally:
            (evidence / "browser-report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
            browser.close()


if __name__ == "__main__":
    run(Path(os.environ["ADVENTURE_STUDIO_LIGHTHOUSE_PROJECT"]),
        Path(os.environ["ADVENTURE_STUDIO_LIGHTHOUSE_EVIDENCE"]),
        Path(os.environ["ADVENTURE_STUDIO_SCUMMC"]))
