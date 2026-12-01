"""Direct real-Chromium acceptance for native BOXM route authoring."""

from __future__ import annotations

import json
import os
import re
import tempfile
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_assets import destination_fixture, scrolling_fixture
from adventure_studio.scumm_project import GameDocument, canonical_json, parse_document


def main() -> None:
    evidence = Path(os.environ.get("ADVENTURE_STUDIO_BOXM_EVIDENCE",
                                  "/tmp/studio-boxm-evidence"))
    evidence.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as temporary:
        fixture = Path(temporary) / "boxm-project.json"
        fixture.write_text(
            canonical_json(GameDocument("boxm_browser",
                                        (scrolling_fixture(), destination_fixture()))),
            encoding="utf-8")
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(channel="chrome", headless=True,
                                                 args=["--no-sandbox"])
            page = browser.new_page(viewport={"width": 1440, "height": 900},
                                    accept_downloads=True)
            try:
                page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded",
                          timeout=30000)
                page.get_by_role("tab", name="Native Interaktionsabläufe").click()
                page.locator("#native-project-file input[type=file]").set_input_files(str(fixture))
                report = page.locator(
                    "#native-project-report textarea, #native-project-report input")
                expect(report).to_have_value("Natives Projekt geladen und validiert",
                                             timeout=30000)
                corners = page.locator(
                    "#native-walkbox-corners textarea, #native-walkbox-corners input")
                expect(corners).to_have_value("", timeout=30000)
                corners.fill("0,70; 110,70; 110,150; 0,150")
                page.locator("#native-walkbox-add").click()
                expect(report).to_have_value(re.compile(r"Walkbox 1.*gespeichert"),
                                             timeout=30000)
                page.locator("#native-walkbox-index input").fill("2")
                expect(corners).to_have_value("", timeout=30000)
                corners.fill("110,70; 240,70; 240,150; 110,150")
                page.locator("#native-walkbox-add").click()
                expect(report).to_have_value(re.compile(r"Walkbox 2.*gespeichert"),
                                             timeout=30000)
                route_input = page.locator(
                    "#native-box-routes-connections textarea, #native-box-routes-connections input")
                expect(route_input).to_have_value("", timeout=30000)
                route_input.fill("1-2")
                # The actual saved response and intermediate download must
                # prove the edge before appending another box.
                page.locator("#native-box-routes-add").click()
                expect(report).to_have_value(
                    re.compile(r"BOXM-Wege für Harbor gespeichert: 1-2(?:;|\\.)"),
                    timeout=30000)
                expect(route_input).to_have_value("1-2", timeout=30000)
                page.locator("#native-project-export-button").click()
                edge_link = page.locator("#native-project-export-file a[download]").first
                expect(edge_link).to_be_visible(timeout=30000)
                previous_href = edge_link.get_attribute("href")
                with page.expect_download() as edge_download:
                    edge_link.click()
                edge_file = evidence / "connected-two-boxes.json"
                edge_download.value.save_as(str(edge_file))
                connected = next(r for r in parse_document(edge_file.read_text()).rooms
                                 if r.name == "Harbor")
                assert len(connected.walkboxes) == 2
                assert connected.box_routes[1][2] == 2
                assert connected.box_routes[2][1] == 1
                # Extend a network that already has BOXM paths. The new box is
                # deliberately disconnected until its edge is explicitly added.
                page.locator("#native-walkbox-index input").fill("3")
                expect(corners).to_have_value("", timeout=30000)
                corners.fill("240,70; 639,70; 639,150; 240,150")
                page.locator("#native-walkbox-add").click()
                expect(report).to_have_value(re.compile(r"Walkbox 3.*gespeichert"),
                                             timeout=30000)
                page.locator("#native-project-export-button").click()
                interim_link = page.locator("#native-project-export-file a[download]")
                expect(interim_link.first).to_be_visible(timeout=30000)
                expect(interim_link.first).not_to_have_attribute("href", previous_href, timeout=30000)
                with page.expect_download() as interim_download:
                    interim_link.first.click()
                isolated_file = evidence / "isolated-third-box.json"
                interim_download.value.save_as(str(isolated_file))
                isolated = next(item for item in parse_document(isolated_file.read_text()).rooms
                                if item.name == "Harbor")
                assert isolated.box_routes[1][2] == 2
                assert isolated.box_routes[2][1] == 1
                assert isolated.box_routes[1][3] is None
                assert isolated.box_routes[3] == (None, None, None, 3)
                expect(route_input).to_have_value("1-2", timeout=30000)
                route_input.fill("1-2; 2-3")
                page.locator("#native-box-routes-add").click()
                expect(report).to_have_value(re.compile(r"BOXM-Wege.*gespeichert"),
                                             timeout=30000)
                page.locator("#native-project-export-button").click()
                link = page.locator("#native-project-export-file a[download]")
                expect(link.first).to_be_visible(timeout=30000)
                with page.expect_download() as downloading:
                    link.first.click()
                saved = evidence / "authored-boxm-project.json"
                downloading.value.save_as(str(saved))
                room = next(item for item in parse_document(saved.read_text()).rooms
                            if item.name == "Harbor")
                assert len(room.walkboxes) == 3
                assert room.box_routes[1][2] == 2
                assert room.box_routes[2][1] == 1
                assert room.box_routes[1][3] == 2
                assert room.box_routes[3][1] == 2
                # The triangle replaces only the connected third box.
                # Existing BOXM next hops must survive the real browser export.
                corners.fill("240,70; 639,100; 240,150")
                page.locator("#native-walkbox-add").click()
                expect(report).to_have_value(re.compile(r"Walkbox 3.*gespeichert"),
                                             timeout=30000)
                page.locator("#native-project-export-button").click()
                triangle_link = page.locator("#native-project-export-file a[download]")
                expect(triangle_link.first).to_be_visible(timeout=30000)
                with page.expect_download() as triangle_download:
                    triangle_link.first.click()
                triangle_file = evidence / "triangle-connected-project.json"
                triangle_download.value.save_as(str(triangle_file))
                triangle_room = next(item for item in
                                     parse_document(triangle_file.read_text()).rooms
                                     if item.name == "Harbor")
                assert triangle_room.walkboxes[2].corners == (
                    (240, 70), (639, 100), (240, 150), (240, 150))
                assert triangle_room.box_routes == room.box_routes
                # A detached third box cannot retain the saved edge 2-3.
                corners.fill("250,70; 639,100; 250,150")
                page.locator("#native-walkbox-add").click()
                expect(page.get_by_text(
                    "BOXM-Verbindung 2-3 verliert ihre gemeinsame Kante. Bitte zuerst diese Verbindung entfernen.",
                    exact=False).first).to_be_visible(timeout=30000)
                # R08: explicit disconnect before editing the geometry of the
                # existing network, followed by deliberate reconnection.
                # Download the changed matrix, proving that the rejected
                # geometry was not saved even when identical files are cached.
                route_input.fill("")
                page.locator("#native-box-routes-add").click()
                expect(report).to_have_value(re.compile(r"BOXM-Wege.*gespeichert"), timeout=30000)
                expect(route_input).to_have_value("", timeout=30000)
                rejected_link = page.locator("#native-project-export-file a[download]").first
                previous_href = rejected_link.get_attribute("href")
                page.locator("#native-project-export-button").click()
                expect(rejected_link).not_to_have_attribute("href", previous_href, timeout=30000)
                with page.expect_download() as rejected_download:
                    rejected_link.click()
                rejected_file = evidence / "rejected-edge-edit-project.json"
                rejected_download.value.save_as(str(rejected_file))
                after_rejection = next(r for r in parse_document(rejected_file.read_text()).rooms
                                       if r.name == "Harbor")
                assert after_rejection.walkboxes == triangle_room.walkboxes
                assert after_rejection.box_routes[2][3] is None
                for index, geometry in (
                    (1, "0,70; 220,70; 220,150; 0,150"),
                    (2, "180,110; 260,110; 260,150; 180,150"),
                    (3, "260,70; 639,70; 639,150; 260,150"),
                ):
                    page.locator("#native-walkbox-index input").fill(str(index))
                    previous = {1: "0,70; 110,70; 110,150; 0,150",
                                2: "110,70; 240,70; 240,150; 110,150",
                                3: "240,70; 639,100; 240,150"}
                    expect(corners).to_have_value(previous[index], timeout=30000)
                    corners.fill(geometry)
                    page.locator("#native-walkbox-add").click()
                    expect(report).to_have_value(
                        re.compile(rf"Walkbox {index}.*gespeichert"), timeout=30000)
                route_input.fill("1-2; 2-3")
                page.locator("#native-box-routes-add").click()
                expect(report).to_have_value(
                    re.compile(r"BOXM-Wege.*gespeichert"), timeout=30000)
                page.locator("#native-project-export-button").click()
                with page.expect_download() as concave_download:
                    page.locator("#native-project-export-file a[download]").first.click()
                concave_file = evidence / "concave-aggregate-project.json"
                concave_download.value.save_as(str(concave_file))
                concave_room = next(item for item in
                                    parse_document(concave_file.read_text()).rooms
                                    if item.name == "Harbor")
                assert len(concave_room.walkboxes) == 3
                assert concave_room.walkboxes[1].corners == (
                    (180, 110), (260, 110), (260, 150), (180, 150))
                assert concave_room.box_routes[1][3] == 2
                assert concave_room.box_routes[3][1] == 2
                # Gradio's File component switches from upload input to a
                # selected-file preview after the first load. Explicitly clear
                # it and open the upload chooser, as in gradio_browser_zplanes.
                page.locator("#native-project-file").locator("button").last.click()
                expect(page.locator("#native-project-file")).to_contain_text(
                    "Click to Upload", timeout=30000)
                with page.expect_file_chooser() as chooser:
                    page.locator("#native-project-file").click()
                chooser.value.set_files(str(concave_file))
                expect(report).to_have_value(
                    "Natives Projekt geladen und validiert", timeout=30000)
                note = page.locator("#native-box-routes-note textarea, #native-box-routes-note input")
                expect(route_input).to_have_value("1-2; 2-3", timeout=30000)
                expect(note).to_have_value("Gespeicherte BOXM-Matrix ist verlustfrei darstellbar.", timeout=30000)
                for room_name, expected_links in (("Cellar", ""), ("Harbor", "1-2; 2-3")):
                    page.locator("#native-room input").click()
                    page.get_by_role("option", name=room_name, exact=True).click()
                    expect(route_input).to_have_value(expected_links, timeout=30000)
                page.locator("#native-project-export-button").click()
                with page.expect_download() as reloaded_download:
                    page.locator("#native-project-export-file a[download]").first.click()
                reloaded_file = evidence / "concave-reloaded-project.json"
                reloaded_download.value.save_as(str(reloaded_file))
                assert next(item for item in
                            parse_document(reloaded_file.read_text()).rooms
                            if item.name == "Harbor").box_routes == concave_room.box_routes
                # Explicitly disconnect the reloaded network, then restore it
                # using the same editable direct-link form.
                route_input.fill("")
                page.locator("#native-box-routes-add").click()
                expect(report).to_have_value(re.compile(r"BOXM-Wege.*gespeichert"), timeout=30000)
                page.locator("#native-project-export-button").click()
                with page.expect_download() as disconnected_download:
                    page.locator("#native-project-export-file a[download]").first.click()
                disconnected_file = evidence / "concave-disconnected-project.json"
                disconnected_download.value.save_as(str(disconnected_file))
                disconnected = next(r for r in parse_document(disconnected_file.read_text()).rooms
                                    if r.name == "Harbor")
                assert disconnected.box_routes[1][3] is None
                assert disconnected.walkboxes == concave_room.walkboxes
                expect(route_input).to_have_value("", timeout=30000)
                route_input.fill("1-2; 2-3")
                page.locator("#native-box-routes-add").click()
                expect(report).to_have_value(re.compile(r"BOXM-Wege.*gespeichert"), timeout=30000)
                page.locator("#native-project-export-button").click()
                with page.expect_download() as restored_download:
                    page.locator("#native-project-export-file a[download]").first.click()
                restored_file = evidence / "concave-restored-project.json"
                restored_download.value.save_as(str(restored_file))
                restored = next(r for r in parse_document(restored_file.read_text()).rooms
                                if r.name == "Harbor")
                assert restored.box_routes == concave_room.box_routes
                assert restored.walkboxes == concave_room.walkboxes
                preview = page.locator("#native-walkbox-preview img").first
                expect(preview).to_be_visible(timeout=30000)
                page.wait_for_function("""() => {
                    const image = document.querySelector('#native-walkbox-preview img');
                    return image && image.naturalWidth === 640 && image.naturalHeight === 200;
                }""", timeout=30000)
                gate_door = page.locator("#native-gate-door-id input")
                gate_box = page.locator("#native-gate-box-index input")
                reversible = page.locator("#native-gate-reversible input")
                expect(gate_door).to_have_value("Door", timeout=30000)
                expect(gate_box).to_have_value("", timeout=30000)
                expect(reversible).not_to_be_checked(timeout=30000)
                gate_box.fill("2")
                reversible.check()
                page.locator("#native-gate-add").click()
                expect(report).to_have_value(re.compile(r"Tür Door wechselt.*Walkbox 2"), timeout=30000)
                page.locator("#native-project-export-button").click()
                with page.expect_download() as gate_download:
                    page.locator("#native-project-export-file a[download]").first.click()
                gate_file = evidence / "gate-project.json"
                gate_download.value.save_as(str(gate_file))
                gate_room = next(r for r in parse_document(gate_file.read_text()).rooms if r.name == "Harbor")
                assert gate_room.use_rules[0].unlock_walkbox == 2
                assert gate_room.use_rules[0].reversible_walkbox
                page.locator("#native-project-file").locator("button").last.click()
                expect(page.locator("#native-project-file")).to_contain_text("Click to Upload", timeout=30000)
                with page.expect_file_chooser() as gate_chooser:
                    page.locator("#native-project-file").click()
                gate_chooser.value.set_files(str(gate_file))
                expect(report).to_have_value("Natives Projekt geladen und validiert", timeout=30000)
                expect(gate_door).to_have_value("Door", timeout=30000)
                expect(gate_box).to_have_value("2", timeout=30000)
                expect(reversible).to_be_checked(timeout=30000)
                page.locator("#native-room input").click()
                page.get_by_role("option", name="Cellar", exact=True).click()
                expect(gate_box).to_have_value("", timeout=30000)
                expect(reversible).not_to_be_checked(timeout=30000)
                page.wait_for_function("""() => {
                    const image = document.querySelector('#native-walkbox-preview img');
                    return image && image.naturalWidth === 320 && image.naturalHeight === 200;
                }""", timeout=30000)
                page.locator("#native-room input").click()
                page.get_by_role("option", name="Harbor", exact=True).click()
                expect(gate_box).to_have_value("2", timeout=30000)
                expect(reversible).to_be_checked(timeout=30000)
                reversible.uncheck()
                page.locator("#native-gate-add").click()
                expect(report).to_have_value(re.compile(r"Tür Door öffnet.*Walkbox 2"), timeout=30000)
                page.locator("#native-project-export-button").click()
                with page.expect_download() as changed_gate:
                    page.locator("#native-project-export-file a[download]").first.click()
                changed_file = evidence / "gate-edited-project.json"
                changed_gate.value.save_as(str(changed_file))
                changed = next(r for r in parse_document(changed_file.read_text()).rooms if r.name == "Harbor")
                assert changed.use_rules[0].unlock_walkbox == 2
                assert not changed.use_rules[0].reversible_walkbox
                assert changed.walkboxes == gate_room.walkboxes
                assert changed.box_routes == gate_room.box_routes
                remove_gate = page.locator("#native-gate-remove button, button#native-gate-remove")
                expect(remove_gate).to_be_enabled(timeout=30000)
                remove_gate.click()
                expect(report).to_have_value(re.compile(r"Walkbox-Zuordnung für Tür Door entfernt"), timeout=30000)
                expect(gate_box).to_have_value("", timeout=30000)
                expect(reversible).not_to_be_checked(timeout=30000)
                expect(remove_gate).to_be_disabled(timeout=30000)
                page.locator("#native-project-export-button").click()
                with page.expect_download() as removed_gate:
                    page.locator("#native-project-export-file a[download]").first.click()
                removed_file = evidence / "gate-removed-project.json"
                removed_gate.value.save_as(str(removed_file))
                assert parse_document(removed_file.read_text()) == parse_document(restored_file.read_text())
                page.locator("#native-project-file").locator("button").last.click()
                expect(page.locator("#native-project-file")).to_contain_text("Click to Upload", timeout=30000)
                with page.expect_file_chooser() as removed_chooser:
                    page.locator("#native-project-file").click()
                removed_chooser.value.set_files(str(removed_file))
                expect(report).to_have_value("Natives Projekt geladen und validiert", timeout=30000)
                expect(gate_door).to_have_value("Door", timeout=30000)
                expect(gate_box).to_have_value("", timeout=30000)
                expect(remove_gate).to_be_disabled(timeout=30000)
                # Draw a new isolated polygon in the second room using real
                # image clicks, not programmatic authoring or textbox filling.
                page.locator("#native-room input").click()
                page.get_by_role("option", name="Cellar", exact=True).click()
                page.locator("#native-walkbox-index input").fill("1")
                expect(corners).to_have_value("", timeout=30000)
                page.wait_for_function("""() => {
                    const image = document.querySelector('#native-walkbox-preview img');
                    return image && image.naturalWidth === 320 && image.naturalHeight === 200;
                }""", timeout=30000)
                page.locator("#native-walkbox-clear").click()
                expect(corners).to_have_value("", timeout=30000)
                clicked = []
                for x, y in ((40, 80), (180, 80), (180, 140), (40, 140)):
                    preview.scroll_into_view_if_needed()
                    rect = preview.evaluate("""img => {
                        const r = img.getBoundingClientRect();
                        const scale = Math.min(r.width / img.naturalWidth, r.height / img.naturalHeight);
                        return {x: r.left + (r.width - img.naturalWidth * scale) / 2,
                                y: r.top + (r.height - img.naturalHeight * scale) / 2, scale};
                    }""")
                    page.mouse.click(rect["x"] + (x + .5) * rect["scale"],
                                     rect["y"] + (y + .5) * rect["scale"])
                    expect(corners).to_have_value(re.compile(r"^\d+,\d+" + r"; \d+,\d+" * len(clicked) + "$"), timeout=30000)
                    actual = tuple(map(int, corners.input_value().split("; ")[-1].split(",")))
                    assert abs(actual[0] - x) <= 2 and abs(actual[1] - y) <= 2
                    clicked.append(actual)
                page.locator("#native-walkbox-undo").click()
                draft = "; ".join(f"{x},{y}" for x, y in clicked[:3])
                expect(corners).to_have_value(draft, timeout=30000)
                page.locator("#native-walkbox-add").click()
                expect(report).to_have_value(re.compile(r"Walkbox 1 für Cellar gespeichert"), timeout=30000)
                page.locator("#native-project-export-button").click()
                with page.expect_download() as drawn_download:
                    page.locator("#native-project-export-file a[download]").first.click()
                drawn_file = evidence / "click-authored-project.json"
                drawn_download.value.save_as(str(drawn_file))
                drawn = parse_document(drawn_file.read_text())
                cellar = next(r for r in drawn.rooms if r.name == "Cellar")
                assert cellar.walkboxes[0].corners == (*clicked[:3], clicked[2])
                assert next(r for r in drawn.rooms if r.name == "Harbor") == restored
                expect(corners).to_have_value(draft, timeout=30000)
                page.locator("#native-walkbox-corner input").click()
                page.get_by_role("option", name="Eckpunkt 2 verschieben", exact=True).click()
                preview.scroll_into_view_if_needed()
                rect = preview.evaluate("""img => {
                    const r = img.getBoundingClientRect();
                    const scale = Math.min(r.width / img.naturalWidth, r.height / img.naturalHeight);
                    return {x: r.left + (r.width - img.naturalWidth * scale) / 2,
                            y: r.top + (r.height - img.naturalHeight * scale) / 2, scale};
                }""")
                page.mouse.click(rect["x"] + 200.5 * rect["scale"],
                                 rect["y"] + 80.5 * rect["scale"])
                expect(corners).not_to_have_value(draft, timeout=30000)
                moved = [tuple(map(int, point.split(","))) for point in corners.input_value().split("; ")]
                assert len(moved) == 3 and moved[0] == clicked[0] and moved[2] == clicked[2]
                assert abs(moved[1][0] - 200) <= 2 and abs(moved[1][1] - 80) <= 2
                page.locator("#native-walkbox-add").click()
                expect(page.locator("#native-walkbox-corner input")).to_have_value("Eckpunkt hinzufügen", timeout=30000)
                page.locator("#native-project-export-button").click()
                with page.expect_download() as moved_download:
                    page.locator("#native-project-export-file a[download]").first.click()
                moved_file = evidence / "click-moved-corner-project.json"
                moved_download.value.save_as(str(moved_file))
                moved_doc = parse_document(moved_file.read_text())
                moved_cellar = next(r for r in moved_doc.rooms if r.name == "Cellar")
                assert moved_cellar.walkboxes[0].corners == (*moved, moved[2])
                assert next(r for r in moved_doc.rooms if r.name == "Harbor") == restored
                page.screenshot(path=str(evidence / "authored-concave.png"),
                                full_page=True)
                page.screenshot(path=str(evidence / "authored-triangle.png"),
                                full_page=True)
                page.screenshot(path=str(evidence / "authored-boxm.png"), full_page=True)
                (evidence / "result.json").write_text(
                    json.dumps({"boxm_studio_roundtrip": True,
                                "existing_routes_preserved_on_append": True,
                                "new_route_connected_explicitly": True,
                                "triangle_studio_json_roundtrip": True,
                                "triangle_preserves_connected_boxm": True,
                                "detached_edge_edit_rejected_without_project_change": True,
                                "r08_concave_chromium_roundtrip": True,
                                "boxm_form_reopened_and_edited": True,
                                "gate_form_reopened_and_edited": True,
                                "gate_removed_without_changing_original_project": True,
                                "walkbox_preview_world_size_and_room_switch": True,
                                "walkbox_click_authoring_and_undo": True,
                                "walkbox_single_corner_move": True,
                                "routes": [list(row) for row in room.box_routes]},
                               sort_keys=True, indent=2) + "\n", encoding="utf-8")
                print("Native BOXM Studio click-path and JSON roundtrip passed")
            except Exception:
                if not page.is_closed():
                    page.screenshot(path=str(evidence / "failure.png"), full_page=True)
                raise
            finally:
                browser.close()


if __name__ == "__main__":
    main()
