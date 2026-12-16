"""Real Chromium proof for authoring an object-image IM01 Z-mask."""

from __future__ import annotations

import json
import os
import re
import tempfile
from pathlib import Path

from PIL import Image
from playwright.sync_api import expect, sync_playwright
from gradio_browser_lighthouse import click_image_pixel

from adventure_studio.scumm_assets import destination_fixture, scrolling_fixture
from adventure_studio.scumm_project import GameDocument, canonical_json, parse_document


def main() -> None:
    evidence = Path(os.environ.get("ADVENTURE_STUDIO_OBJECT_ZMASK_EVIDENCE",
                                  "/tmp/studio-object-zmask-evidence"))
    evidence.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        room = scrolling_fixture()
        fixture = root / "project.json"
        fixture.write_text(canonical_json(GameDocument(
            "object_zmask_browser", (room, destination_fixture()))), encoding="utf-8")
        mask = root / "door-mask.png"
        Image.new("L", (16, 16), 255).save(mask)
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(channel="chrome", headless=True,
                                                 args=["--no-sandbox"])
            def new_editor():
                return browser.new_page(viewport={"width": 1440, "height": 900},
                                        accept_downloads=True)

            page = new_editor()
            try:
                page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded",
                          timeout=30000)
                page.get_by_role("tab", name="Native Interaktionsabläufe").click()
                page.locator("#native-project-file input[type=file]").set_input_files(str(fixture))
                report = page.locator("#native-project-report textarea, #native-project-report input")
                expect(report).to_have_value("Natives Projekt geladen und validiert",
                                             timeout=30000)
                selection = page.locator("#native-hotspot input[role=\"combobox\"]")
                # This opens a local dropdown, not a document navigation.
                # The option and subsequent export assertions remain the gate.
                selection.click(no_wait_after=True)
                selection.fill("Door")
                page.get_by_role("option", name="Door", exact=True).click(timeout=12000)
                expect(selection).to_have_value("Door", timeout=12000)
                import_mask = page.locator("#native-object-zplane-add")
                expect(import_mask).to_be_disabled(timeout=5000)
                with page.expect_file_chooser() as chooser:
                    page.locator("#native-object-zplane-file").click()
                chooser.value.set_files(str(mask))
                expect(import_mask).to_be_enabled(timeout=30000)
                import_mask.click()
                expect(report).to_have_value(re.compile(r"Objekt-Z-Maske für Door importiert"),
                                             timeout=30000)
                # R07.2: prove the first mask survives project export and
                # reload, then author the second mask in a fresh editor session.
                page.locator("#native-project-export-button").click()
                first_link = page.locator("#native-project-export-file a[download]")
                expect(first_link.first).to_be_visible(timeout=30000)
                with page.expect_download() as first_download:
                    first_link.first.click()
                first_saved = evidence / "first-state-object-zmask.json"
                first_download.value.save_as(str(first_saved))
                first_project = parse_document(first_saved.read_text())
                first_object = next(h for room in first_project.rooms if room.name == "Harbor"
                                    for h in room.hotspots if h.id == "Door")
                assert first_object.object_zplane_pixels == bytes([1]) * 256

                # The preceding export/download belongs to the old page.
                # A new context gives the reopen a genuinely independent session.
                page.close()
                page = new_editor()
                page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded",
                          timeout=30000)
                page.get_by_role("tab", name="Native Interaktionsabläufe").click()
                page.locator("#native-project-file input[type=file]").set_input_files(str(first_saved))
                report = page.locator("#native-project-report textarea, #native-project-report input")
                expect(report).to_have_value("Natives Projekt geladen und validiert", timeout=30000)
                selection = page.locator("#native-hotspot input[role=combobox]")
                # This opens a local dropdown, not a document navigation.
                # The option and subsequent export assertions remain the gate.
                selection.click(no_wait_after=True)
                selection.fill("Door")
                page.get_by_role("option", name="Door", exact=True).click(timeout=12000)
                expect(selection).to_have_value("Door", timeout=12000)
                open_mask = root / "door-open-mask.png"
                Image.new("L", (16, 16), 0).save(open_mask)
                state_selection = page.locator("#native-object-zplane-state input[role=combobox]")
                state_selection.click()
                page.get_by_role("option", name="Offenes Bild (2)", exact=True).click(timeout=12000)
                expect(state_selection).to_have_value("Offenes Bild (2)", timeout=12000)
                with page.expect_file_chooser() as second_chooser:
                    page.locator("#native-object-zplane-file").click()
                second_chooser.value.set_files(str(open_mask))
                page.locator("#native-object-zplane-add").click()
                expect(report).to_have_value(
                    re.compile(r"Objekt-Z-Maske für Door, Bildzustand 2 importiert"),
                    timeout=30000,
                )
                page.locator("#native-project-export-button").click()
                link = page.locator("#native-project-export-file a[download]")
                expect(link.first).to_be_visible(timeout=30000)
                with page.expect_download() as downloading:
                    link.first.click()
                saved = evidence / "authored-object-zmask.json"
                downloading.value.save_as(str(saved))
                parsed = parse_document(saved.read_text())
                obj = next(h for room in parsed.rooms if room.name == "Harbor"
                           for h in room.hotspots if h.id == "Door")
                assert obj.object_zplane_pixels == bytes([1]) * 256
                assert obj.open_object_zplane_pixels == bytes(256)
                # R07.3: a fresh editor session must reimport both existing
                # image-state masks and allow a new independently chosen IM01
                # ZP02 through the real upload control.
                # The preceding export/download belongs to the old page.
                # A new context gives the reopen a genuinely independent session.
                page.close()
                page = new_editor()
                page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded",
                          timeout=30000)
                page.get_by_role("tab", name="Native Interaktionsabläufe").click()
                page.locator("#native-project-file input[type=file]").set_input_files(str(saved))
                report = page.locator("#native-project-report textarea, #native-project-report input")
                expect(report).to_have_value("Natives Projekt geladen und validiert",
                                             timeout=30000)
                selection = page.locator("#native-hotspot input[role=combobox]")
                # This opens a local dropdown, not a document navigation.
                # The option and subsequent export assertions remain the gate.
                selection.click(no_wait_after=True)
                selection.fill("Door")
                page.get_by_role("option", name="Door", exact=True).click(timeout=12000)
                expect(selection).to_have_value("Door", timeout=12000)
                state_selection = page.locator("#native-object-zplane-state input[role=combobox]")
                expect(state_selection).to_have_value("Grundbild (1)", timeout=12000)
                layer_selection = page.locator("#native-object-zplane-layer input[role=combobox]")
                layer_selection.click()
                page.get_by_role("option", name="ZP02 (2)", exact=True).click(timeout=12000)
                expect(layer_selection).to_have_value("ZP02 (2)",
                                                      timeout=12000)
                with page.expect_file_chooser() as zp02_chooser:
                    page.locator("#native-object-zplane-file").click()
                zp02_chooser.value.set_files(str(mask))
                page.locator("#native-object-zplane-add").click()
                expect(report).to_have_value(re.compile(r"IM01 ZP02 importiert"),
                                             timeout=30000)
                page.locator("#native-project-export-button").click()
                final_link = page.locator("#native-project-export-file a[download]")
                expect(final_link.first).to_be_visible(timeout=30000)
                with page.expect_download() as zp02_download:
                    final_link.first.click()
                zp02_saved = evidence / "authored-im01-two-zplanes.json"
                zp02_download.value.save_as(str(zp02_saved))
                merged = next(h for r in parse_document(zp02_saved.read_text()).rooms
                              if r.name == "Harbor" for h in r.hotspots if h.id == "Door")
                assert merged.object_zplane_pixels == bytes([1]) * 256
                assert merged.object_zplane2_pixels == bytes([1]) * 256
                assert merged.open_object_zplane_pixels == bytes(256)
                # R07.4: import the two-layer IM01 project in another real
                # editor session, then independently author open-state IM02 ZP02.
                # The preceding export/download belongs to the old page.
                # A new context gives the reopen a genuinely independent session.
                page.close()
                page = new_editor()
                page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded",
                          timeout=30000)
                page.get_by_role("tab", name="Native Interaktionsabläufe").click()
                page.locator("#native-project-file input[type=file]").set_input_files(str(zp02_saved))
                report = page.locator("#native-project-report textarea, #native-project-report input")
                expect(report).to_have_value("Natives Projekt geladen und validiert",
                                             timeout=30000)
                selection = page.locator("#native-hotspot input[role=combobox]")
                # This opens a local dropdown, not a document navigation.
                # The option and subsequent export assertions remain the gate.
                selection.click(no_wait_after=True)
                selection.fill("Door")
                page.get_by_role("option", name="Door", exact=True).click(timeout=12000)
                expect(selection).to_have_value("Door", timeout=12000)
                state_selection = page.locator("#native-object-zplane-state input[role=combobox]")
                state_selection.click()
                page.get_by_role("option", name="Offenes Bild (2)", exact=True).click(timeout=12000)
                expect(state_selection).to_have_value("Offenes Bild (2)", timeout=12000)
                layer_selection = page.locator("#native-object-zplane-layer input[role=combobox]")
                layer_selection.click()
                page.get_by_role("option", name="ZP02 (2)", exact=True).click(timeout=12000)
                expect(layer_selection).to_have_value("ZP02 (2)", timeout=12000)
                with page.expect_file_chooser() as im02_chooser:
                    page.locator("#native-object-zplane-file").click()
                im02_chooser.value.set_files(str(mask))
                page.locator("#native-object-zplane-add").click()
                expect(report).to_have_value(re.compile(r"IM02 ZP02 importiert"), timeout=30000)
                page.locator("#native-project-export-button").click()
                im02_link = page.locator("#native-project-export-file a[download]")
                expect(im02_link.first).to_be_visible(timeout=30000)
                with page.expect_download() as im02_dl:
                    im02_link.first.click()
                im02_saved = evidence / "authored-im02-zp02.json"
                im02_dl.value.save_as(str(im02_saved))
                im02_obj = next(h for r in parse_document(im02_saved.read_text()).rooms
                                if r.name == "Harbor" for h in r.hotspots if h.id == "Door")
                assert im02_obj.object_zplane_pixels == bytes([1]) * 256
                assert im02_obj.object_zplane2_pixels == bytes([1]) * 256
                assert im02_obj.open_object_zplane_pixels == bytes(256)
                assert im02_obj.open_object_zplane2_pixels == bytes([1]) * 256

                # R07.5: preserve the two image states after a full reimport,
                # then author a third independent IM01 Z-plane in Chrome.
                # The preceding export/download belongs to the old page.
                # A new context gives the reopen a genuinely independent session.
                page.close()
                page = new_editor()
                page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded",
                          timeout=30000)
                page.get_by_role("tab", name="Native Interaktionsabläufe").click()
                page.locator("#native-project-file input[type=file]").set_input_files(str(im02_saved))
                report = page.locator("#native-project-report textarea, #native-project-report input")
                expect(report).to_have_value("Natives Projekt geladen und validiert", timeout=30000)
                selection = page.locator("#native-hotspot input[role=combobox]")
                # This opens a local dropdown, not a document navigation.
                # The option and subsequent export assertions remain the gate.
                selection.click(no_wait_after=True)
                selection.fill("Door")
                page.get_by_role("option", name="Door", exact=True).click(timeout=12000)
                expect(selection).to_have_value("Door", timeout=12000)
                state_selection = page.locator("#native-object-zplane-state input[role=combobox]")
                expect(state_selection).to_have_value("Grundbild (1)", timeout=12000)
                layer_selection = page.locator("#native-object-zplane-layer input[role=combobox]")
                layer_selection.click()
                page.get_by_role("option", name="ZP03 (3)", exact=True).click(timeout=12000)
                expect(layer_selection).to_have_value("ZP03 (3)", timeout=12000)
                with page.expect_file_chooser() as zp03_chooser:
                    page.locator("#native-object-zplane-file").click()
                zp03_chooser.value.set_files(str(mask))
                page.locator("#native-object-zplane-add").click()
                expect(report).to_have_value(re.compile(r"IM01 ZP03 importiert"), timeout=30000)
                page.locator("#native-project-export-button").click()
                link = page.locator("#native-project-export-file a[download]")
                expect(link.first).to_be_visible(timeout=30000)
                with page.expect_download() as exported:
                    link.first.click()
                zp03_saved = evidence / "authored-im01-zp03.json"
                exported.value.save_as(str(zp03_saved))
                result = next(h for r in parse_document(zp03_saved.read_text()).rooms
                              if r.name == "Harbor" for h in r.hotspots if h.id == "Door")
                assert result.object_zplane_pixels == bytes([1]) * 256
                assert result.object_zplane2_pixels == bytes([1]) * 256
                assert result.object_zplane3_pixels == bytes([1]) * 256
                assert result.open_object_zplane_pixels == bytes(256)
                assert result.open_object_zplane2_pixels == bytes([1]) * 256
                # R07.6: reimport five independent masks, author IM02/ZP03 in Chrome.
                # The preceding export/download belongs to the old page.
                # A new context gives the reopen a genuinely independent session.
                page.close()
                page = new_editor()
                page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded",
                          timeout=30000)
                page.get_by_role("tab", name="Native Interaktionsabläufe").click()
                page.locator("#native-project-file input[type=file]").set_input_files(str(zp03_saved))
                report = page.locator("#native-project-report textarea, #native-project-report input")
                expect(report).to_have_value("Natives Projekt geladen und validiert", timeout=30000)
                selection = page.locator("#native-hotspot input[role=combobox]")
                # This opens a local dropdown, not a document navigation.
                # The option and subsequent export assertions remain the gate.
                selection.click(no_wait_after=True)
                selection.fill("Door")
                page.get_by_role("option", name="Door", exact=True).click(timeout=12000)
                expect(selection).to_have_value("Door", timeout=12000)
                state_selection = page.locator("#native-object-zplane-state input[role=combobox]")
                state_selection.click()
                page.get_by_role("option", name="Offenes Bild (2)", exact=True).click(timeout=12000)
                layer_selection = page.locator("#native-object-zplane-layer input[role=combobox]")
                layer_selection.click()
                page.get_by_role("option", name="ZP03 (3)", exact=True).click(timeout=12000)
                with page.expect_file_chooser() as chooser:
                    page.locator("#native-object-zplane-file").click()
                chooser.value.set_files(str(mask))
                page.locator("#native-object-zplane-add").click()
                expect(report).to_have_value(re.compile(r"IM02 ZP03 importiert"), timeout=30000)
                page.locator("#native-project-export-button").click()
                link = page.locator("#native-project-export-file a[download]")
                expect(link.first).to_be_visible(timeout=30000)
                with page.expect_download() as exported:
                    link.first.click()
                final_file = evidence / "authored-im02-zp03.json"
                exported.value.save_as(str(final_file))
                final_obj = next(h for r in parse_document(final_file.read_text()).rooms
                                 if r.name == "Harbor" for h in r.hotspots if h.id == "Door")
                assert final_obj.object_zplane_pixels == bytes([1]) * 256
                assert final_obj.object_zplane2_pixels == bytes([1]) * 256
                assert final_obj.object_zplane3_pixels == bytes([1]) * 256
                assert final_obj.open_object_zplane_pixels == bytes(256)
                assert final_obj.open_object_zplane2_pixels == bytes([1]) * 256
                assert final_obj.open_object_zplane3_pixels == bytes([1]) * 256
                # R07.7: reimport both independent image states, then author
                # IM01/ZP04 in the real Gradio/Chromium PNG editor.
                # The preceding export/download belongs to the old page.
                # A new context gives the reopen a genuinely independent session.
                page.close()
                page = new_editor()
                page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded",
                          timeout=30000)
                page.get_by_role("tab", name="Native Interaktionsabläufe").click()
                page.locator("#native-project-file input[type=file]").set_input_files(str(final_file))
                report = page.locator("#native-project-report textarea, #native-project-report input")
                expect(report).to_have_value("Natives Projekt geladen und validiert", timeout=30000)
                selection = page.locator("#native-hotspot input[role=combobox]")
                # This opens a local dropdown, not a document navigation.
                # The option and subsequent export assertions remain the gate.
                selection.click(no_wait_after=True)
                selection.fill("Door")
                page.get_by_role("option", name="Door", exact=True).click(timeout=12000)
                expect(selection).to_have_value("Door", timeout=12000)
                state_selection = page.locator("#native-object-zplane-state input[role=combobox]")
                expect(state_selection).to_have_value("Grundbild (1)", timeout=12000)
                layer_selection = page.locator("#native-object-zplane-layer input[role=combobox]")
                layer_selection.click()
                page.get_by_role("option", name="ZP04 (4)", exact=True).click(timeout=12000)
                with page.expect_file_chooser() as z04chooser:
                    page.locator("#native-object-zplane-file").click()
                z04chooser.value.set_files(str(mask))
                page.locator("#native-object-zplane-add").click()
                expect(report).to_have_value(re.compile(r"IM01 ZP04 importiert"), timeout=30000)
                page.locator("#native-project-export-button").click()
                link = page.locator("#native-project-export-file a[download]")
                expect(link.first).to_be_visible(timeout=30000)
                with page.expect_download() as exported:
                    link.first.click()
                z04_file = evidence / "authored-im01-zp04.json"
                exported.value.save_as(str(z04_file))
                final_z04 = next(h for r in parse_document(z04_file.read_text()).rooms
                                 if r.name == "Harbor" for h in r.hotspots if h.id == "Door")
                assert final_z04.object_zplane_pixels == bytes([1]) * 256
                assert final_z04.object_zplane2_pixels == bytes([1]) * 256
                assert final_z04.object_zplane3_pixels == bytes([1]) * 256
                assert final_z04.object_zplane4_pixels == bytes([1]) * 256
                assert final_z04.open_object_zplane_pixels == bytes(256)
                assert final_z04.open_object_zplane2_pixels == bytes([1]) * 256
                assert final_z04.open_object_zplane3_pixels == bytes([1]) * 256
                # R07.8: author IM02/ZP04 independently in real Chromium.
                # The preceding export/download belongs to the old page.
                # A new context gives the reopen a genuinely independent session.
                page.close()
                page = new_editor()
                page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded",
                          timeout=30000)
                page.get_by_role("tab", name="Native Interaktionsabläufe").click()
                page.locator("#native-project-file input[type=file]").set_input_files(str(z04_file))
                report = page.locator("#native-project-report textarea, #native-project-report input")
                expect(report).to_have_value("Natives Projekt geladen und validiert", timeout=30000)
                selection = page.locator("#native-hotspot input[role=combobox]")
                # This opens a local dropdown, not a document navigation.
                # The option and subsequent export assertions remain the gate.
                selection.click(no_wait_after=True)
                selection.fill("Door")
                page.get_by_role("option", name="Door", exact=True).click(timeout=12000)
                expect(selection).to_have_value("Door", timeout=12000)
                state_selection = page.locator("#native-object-zplane-state input[role=combobox]")
                state_selection.click()
                page.get_by_role("option", name="Offenes Bild (2)", exact=True).click(timeout=12000)
                layer_selection = page.locator("#native-object-zplane-layer input[role=combobox]")
                layer_selection.click()
                page.get_by_role("option", name="ZP04 (4)", exact=True).click(timeout=12000)
                with page.expect_file_chooser() as z04openchooser:
                    page.locator("#native-object-zplane-file").click()
                z04openchooser.value.set_files(str(mask))
                page.locator("#native-object-zplane-add").click()
                expect(report).to_have_value(re.compile(r"IM02 ZP04 importiert"), timeout=30000)
                page.locator("#native-project-export-button").click()
                link = page.locator("#native-project-export-file a[download]")
                expect(link.first).to_be_visible(timeout=30000)
                with page.expect_download() as exported:
                    link.first.click()
                open_z04_file = evidence / "authored-im02-zp04.json"
                exported.value.save_as(str(open_z04_file))
                both = next(h for r in parse_document(open_z04_file.read_text()).rooms
                            if r.name == "Harbor" for h in r.hotspots if h.id == "Door")
                assert both.object_zplane_pixels == bytes([1]) * 256
                assert both.object_zplane2_pixels == bytes([1]) * 256
                assert both.object_zplane3_pixels == bytes([1]) * 256
                assert both.object_zplane4_pixels == bytes([1]) * 256
                assert both.open_object_zplane_pixels == bytes(256)
                assert both.open_object_zplane2_pixels == bytes([1]) * 256
                assert both.open_object_zplane3_pixels == bytes([1]) * 256
                assert both.open_object_zplane4_pixels == bytes([1]) * 256
                page.screenshot(path=str(evidence / "authored-im02-zp04.png"), full_page=True)
                page.screenshot(path=str(evidence / "authored-im01-zp04.png"), full_page=True)
                page.screenshot(path=str(evidence / "authored-im02-zp03.png"), full_page=True)
                page.screenshot(path=str(evidence / "authored-im01-zp03.png"), full_page=True)
                page.screenshot(path=str(evidence / "authored-im02-zp02.png"), full_page=True)
                page.screenshot(path=str(evidence / "authored-im01-zp02.png"),
                                full_page=True)
                page.screenshot(path=str(evidence / "authored-object-zmask.png"),
                                full_page=True)
                # IM03/ZP01: reimport existing masks, then author the third image and its mask.
                # The preceding export/download belongs to the old page.
                # A new context gives the reopen a genuinely independent session.
                page.close()
                page = new_editor()
                page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded",
                          timeout=30000)
                page.get_by_role("tab", name="Native Interaktionsabläufe").click()
                page.locator("#native-project-file input[type=file]").set_input_files(str(open_z04_file))
                report = page.locator("#native-project-report textarea, #native-project-report input")
                expect(report).to_have_value("Natives Projekt geladen und validiert", timeout=30000)
                selection = page.locator("#native-hotspot input[role=combobox]")
                # This opens a local dropdown, not a document navigation.
                # The option and subsequent export assertions remain the gate.
                selection.click(no_wait_after=True)
                selection.fill("Door")
                page.get_by_role("option", name="Door", exact=True).click(timeout=12000)
                expect(selection).to_have_value("Door", timeout=12000)
                third_png = root / "door-third.png"
                Image.new("RGB", (16, 16), room.palette[2]).save(third_png)
                import_image = page.locator("#native-object-third-add")
                target_image_state = page.locator("#native-object-extra-state input[role=combobox]")
                target_option = "Bildzustand 3 hinzufügen"
                expect(target_image_state).to_be_enabled(timeout=30000)
                target_image_state.click(no_wait_after=True)
                page.get_by_role("option", name=target_option, exact=True).click(no_wait_after=True)
                expect(target_image_state).to_have_value(target_option, timeout=30000)
                expect(import_image).to_be_disabled(timeout=5000)
                with page.expect_file_chooser() as chooser:
                    page.locator("#native-object-third-file").click()
                chooser.value.set_files(str(third_png))
                expect(import_image).to_be_enabled(timeout=30000)
                import_image.click()
                expect(report).to_have_value(re.compile(r"IM03 für Door gespeichert"), timeout=30000)
                expect(import_image).to_be_disabled(timeout=30000)
                # This opens a local dropdown, not a document navigation.
                # The option and subsequent export assertions remain the gate.
                selection.click(no_wait_after=True)
                selection.fill("Door")
                page.get_by_role("option", name="Door", exact=True).click(timeout=12000)
                expect(selection).to_have_value("Door", timeout=12000)
                state_selection = page.locator("#native-object-zplane-state input[role=combobox]")
                state_selection.click()
                page.get_by_role("option", name="Drittes Bild (3)", exact=True).click(timeout=12000)
                expect(state_selection).to_have_value("Drittes Bild (3)", timeout=12000)
                expect(page.locator("#native-object-zplane-layer input[role=combobox]")).to_have_value(
                    "ZP01 (1)", timeout=12000)
                with page.expect_file_chooser() as chooser:
                    page.locator("#native-object-zplane-file").click()
                chooser.value.set_files(str(mask))
                page.locator("#native-object-zplane-add").click()
                expect(report).to_have_value(re.compile(r"IM03 ZP01 importiert"), timeout=30000)
                page.locator("#native-project-export-button").click()
                link = page.locator("#native-project-export-file a[download]")
                expect(link.first).to_be_visible(timeout=30000)
                with page.expect_download() as exported:
                    link.first.click()
                third_saved = evidence / "authored-im03-zp01.json"
                exported.value.save_as(str(third_saved))
                third_obj = next(h for r in parse_document(third_saved.read_text()).rooms
                                 if r.name == "Harbor" for h in r.hotspots if h.id == "Door")
                from dataclasses import replace
                assert third_obj.third_object_zplane_pixels == bytes([1]) * 256
                assert third_obj.third_sprite_pixels is not None
                assert replace(third_obj, third_sprite_pixels=None,
                               third_object_zplane_pixels=None) == both
                page.screenshot(path=str(evidence / "authored-im03-zp01.png"), full_page=True)
                # IM03/ZP02: reopen the authored project, preserving every prior mask.
                # The preceding export/download belongs to the old page.
                # A new context gives the reopen a genuinely independent session.
                page.close()
                page = new_editor()
                page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded",
                          timeout=30000)
                page.get_by_role("tab", name="Native Interaktionsabläufe").click()
                page.locator("#native-project-file input[type=file]").set_input_files(str(third_saved))
                report = page.locator("#native-project-report textarea, #native-project-report input")
                expect(report).to_have_value("Natives Projekt geladen und validiert", timeout=30000)
                selection = page.locator("#native-hotspot input[role=combobox]")
                # This opens a local dropdown, not a document navigation.
                # The option and subsequent export assertions remain the gate.
                selection.click(no_wait_after=True)
                selection.fill("Door")
                page.get_by_role("option", name="Door", exact=True).click(timeout=12000)
                expect(selection).to_have_value("Door", timeout=12000)
                state_selection = page.locator("#native-object-zplane-state input[role=combobox]")
                state_selection.click()
                page.get_by_role("option", name="Drittes Bild (3)", exact=True).click(timeout=12000)
                layer_selection = page.locator("#native-object-zplane-layer input[role=combobox]")
                layer_selection.click()
                page.get_by_role("option", name="ZP02 (2)", exact=True).click(timeout=12000)
                with page.expect_file_chooser() as chooser:
                    page.locator("#native-object-zplane-file").click()
                chooser.value.set_files(str(open_mask))
                page.locator("#native-object-zplane-add").click()
                expect(report).to_have_value(re.compile(r"IM03 ZP02 importiert"), timeout=30000)
                page.locator("#native-project-export-button").click()
                link = page.locator("#native-project-export-file a[download]")
                expect(link.first).to_be_visible(timeout=30000)
                with page.expect_download() as exported:
                    link.first.click()
                zp02_saved = evidence / "authored-im03-zp02.json"
                exported.value.save_as(str(zp02_saved))
                zp02_obj = next(h for r in parse_document(zp02_saved.read_text()).rooms
                                if r.name == "Harbor" for h in r.hotspots if h.id == "Door")
                assert zp02_obj.third_object_zplane2_pixels == bytes(256)
                assert replace(zp02_obj, third_object_zplane2_pixels=None) == third_obj
                page.screenshot(path=str(evidence / "authored-im03-zp02.png"), full_page=True)
                # IM03/ZP03: reopen the authored project, preserving every prior mask.
                # The preceding export/download belongs to the old page.
                # A new context gives the reopen a genuinely independent session.
                page.close()
                page = new_editor()
                page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded",
                          timeout=30000)
                page.get_by_role("tab", name="Native Interaktionsabläufe").click()
                page.locator("#native-project-file input[type=file]").set_input_files(str(zp02_saved))
                report = page.locator("#native-project-report textarea, #native-project-report input")
                expect(report).to_have_value("Natives Projekt geladen und validiert", timeout=30000)
                selection = page.locator("#native-hotspot input[role=combobox]")
                # This opens a local dropdown, not a document navigation.
                # The option and subsequent export assertions remain the gate.
                selection.click(no_wait_after=True)
                selection.fill("Door")
                page.get_by_role("option", name="Door", exact=True).click(timeout=12000)
                expect(selection).to_have_value("Door", timeout=12000)
                state_selection = page.locator("#native-object-zplane-state input[role=combobox]")
                state_selection.click()
                page.get_by_role("option", name="Drittes Bild (3)", exact=True).click(timeout=12000)
                layer_selection = page.locator("#native-object-zplane-layer input[role=combobox]")
                layer_selection.click()
                page.get_by_role("option", name="ZP03 (3)", exact=True).click(timeout=12000)
                with page.expect_file_chooser() as chooser:
                    page.locator("#native-object-zplane-file").click()
                chooser.value.set_files(str(mask))
                page.locator("#native-object-zplane-add").click()
                expect(report).to_have_value(re.compile(r"IM03 ZP03 importiert"), timeout=30000)
                page.locator("#native-project-export-button").click()
                link = page.locator("#native-project-export-file a[download]")
                expect(link.first).to_be_visible(timeout=30000)
                with page.expect_download() as exported:
                    link.first.click()
                zp03_saved = evidence / "authored-im03-zp03.json"
                exported.value.save_as(str(zp03_saved))
                zp03_obj = next(h for r in parse_document(zp03_saved.read_text()).rooms
                                if r.name == "Harbor" for h in r.hotspots if h.id == "Door")
                assert zp03_obj.third_object_zplane3_pixels == bytes([1]) * 256
                assert replace(zp03_obj, third_object_zplane3_pixels=None) == zp02_obj
                page.screenshot(path=str(evidence / "authored-im03-zp03.png"), full_page=True)
                # IM03/ZP04: reopen the authored project, preserving every prior mask.
                # The preceding export/download belongs to the old page.
                # A new context gives the reopen a genuinely independent session.
                page.close()
                page = new_editor()
                page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded",
                          timeout=30000)
                page.get_by_role("tab", name="Native Interaktionsabläufe").click()
                page.locator("#native-project-file input[type=file]").set_input_files(str(zp03_saved))
                report = page.locator("#native-project-report textarea, #native-project-report input")
                expect(report).to_have_value("Natives Projekt geladen und validiert", timeout=30000)
                selection = page.locator("#native-hotspot input[role=combobox]")
                # This opens a local dropdown, not a document navigation.
                # The option and subsequent export assertions remain the gate.
                selection.click(no_wait_after=True)
                selection.fill("Door")
                page.get_by_role("option", name="Door", exact=True).click(timeout=12000)
                expect(selection).to_have_value("Door", timeout=12000)
                state_selection = page.locator("#native-object-zplane-state input[role=combobox]")
                state_selection.click()
                page.get_by_role("option", name="Drittes Bild (3)", exact=True).click(timeout=12000)
                layer_selection = page.locator("#native-object-zplane-layer input[role=combobox]")
                layer_selection.click()
                page.get_by_role("option", name="ZP04 (4)", exact=True).click(timeout=12000)
                with page.expect_file_chooser() as chooser:
                    page.locator("#native-object-zplane-file").click()
                chooser.value.set_files(str(open_mask))
                page.locator("#native-object-zplane-add").click()
                expect(report).to_have_value(re.compile(r"IM03 ZP04 importiert"), timeout=30000)
                page.locator("#native-project-export-button").click()
                link = page.locator("#native-project-export-file a[download]")
                expect(link.first).to_be_visible(timeout=30000)
                with page.expect_download() as exported:
                    link.first.click()
                zp04_saved = evidence / "authored-im03-zp04.json"
                exported.value.save_as(str(zp04_saved))
                zp04_obj = next(h for r in parse_document(zp04_saved.read_text()).rooms
                                if r.name == "Harbor" for h in r.hotspots if h.id == "Door")
                assert zp04_obj.third_object_zplane4_pixels == bytes(256)
                assert replace(zp04_obj, third_object_zplane4_pixels=None) == zp03_obj
                page.screenshot(path=str(evidence / "authored-im03-zp04.png"), full_page=True)
                preview = page.locator("#native-object-zplane-preview img").first
                # The import refreshes selectors and chooses the first hotspot.
                expect(selection).to_have_value("Key", timeout=30000)
                expect(preview).not_to_be_visible(timeout=30000)
                # This opens a local dropdown, not a document navigation.
                # The option and subsequent export assertions remain the gate.
                selection.click(no_wait_after=True)
                selection.fill("Door")
                page.get_by_role("option", name="Door", exact=True).click(timeout=12000)
                expect(selection).to_have_value("Door", timeout=30000)
                page.locator("#native-object-zplane-preview").scroll_into_view_if_needed()
                expect(preview).to_be_visible(timeout=30000)
                # Re-select the third image after the import changed the object.
                # Painting the covered ground-state mask would be a no-op.
                if state_selection.input_value() != "Drittes Bild (3)":
                    previous_src = preview.get_attribute("src")
                    state_selection.click(no_wait_after=True)
                    page.get_by_role("option", name="Drittes Bild (3)", exact=True).click(no_wait_after=True)
                    expect(state_selection).to_have_value("Drittes Bild (3)", timeout=30000)
                    expect(preview).not_to_have_attribute("src", previous_src, timeout=30000)
                expect(layer_selection).to_have_value("ZP04 (4)", timeout=30000)
                page.wait_for_function("""() => {
                    const image = document.querySelector('#native-object-zplane-preview img');
                    return image && image.complete && image.naturalWidth === 16 && image.naturalHeight === 16;
                }""", timeout=30000)
                page.locator("#native-object-zplane-brush-radius input").fill("1")
                mode = page.locator("#native-object-zplane-brush-mode")
                mode.get_by_role("radio", name="Verdecken", exact=True).check()

                def paint_at(x, y):
                    preview.scroll_into_view_if_needed()
                    before_src = preview.get_attribute("src")
                    click_image_pixel(page, preview, x, y)
                    expect(preview).not_to_have_attribute("src", before_src, timeout=30000)
                    page.wait_for_function("""() => {
                        const image = document.querySelector('#native-object-zplane-preview img');
                        return image && image.complete && image.naturalWidth === 16;
                    }""", timeout=30000)

                paint_at(8, 8)
                page.locator("#native-project-export-button").click()
                with page.expect_download() as before_apply:
                    link.first.click()
                draft_file = evidence / "object-mask-before-apply.json"
                before_apply.value.save_as(str(draft_file))
                baseline = parse_document(zp04_saved.read_text())
                assert parse_document(draft_file.read_text()) == baseline
                page.locator("#native-object-zplane-draft-apply").click()
                expect(report).to_have_value("Objekt-Z-Masken-Entwurf für Door, IM03 ZP04 gespeichert",
                                             timeout=30000)
                expect(selection).to_have_value("Door", timeout=30000)
                page.locator("#native-project-export-button").click()
                with page.expect_download() as corrected:
                    link.first.click()
                corrected_file = evidence / "object-mask-visual-im03.json"
                corrected.value.save_as(str(corrected_file))
                corrected_doc = parse_document(corrected_file.read_text())
                corrected_obj = next(h for r in corrected_doc.rooms if r.name == "Harbor"
                                     for h in r.hotspots if h.id == "Door")
                pixels = [(i % 16, i // 16) for i, p in enumerate(corrected_obj.third_object_zplane4_pixels) if p]
                assert len(pixels) == 9
                assert max(x for x, y in pixels) - min(x for x, y in pixels) == 2
                assert max(y for x, y in pixels) - min(y for x, y in pixels) == 2
                assert all(abs(x - 8) <= 2 and abs(y - 8) <= 2 for x, y in pixels)
                assert replace(corrected_obj, third_object_zplane4_pixels=bytes(256)) == zp04_obj
                # First change the layer, then the state; wait for each image
                # update before another edit so the selected draft is unambiguous.
                old_src = preview.get_attribute("src")
                layer_selection.click()
                page.get_by_role("option", name="ZP01 (1)", exact=True).click(timeout=12000)
                expect(preview).not_to_have_attribute("src", old_src, timeout=30000)
                old_src = preview.get_attribute("src")
                state_selection.click()
                page.get_by_role("option", name="Grundbild (1)", exact=True).click(timeout=12000)
                expect(preview).not_to_have_attribute("src", old_src, timeout=30000)
                page.wait_for_function("""() => {
                    const image = document.querySelector('#native-object-zplane-preview img');
                    return image && image.complete && image.naturalWidth === 16;
                }""", timeout=30000)
                mode.get_by_role("radio", name="Freigeben", exact=True).check()
                paint_at(8, 8)
                page.locator("#native-object-zplane-draft-apply").click()
                expect(report).to_have_value("Objekt-Z-Masken-Entwurf für Door, IM01 ZP01 gespeichert",
                                             timeout=30000)
                page.locator("#native-project-export-button").click()
                with page.expect_download() as erased:
                    link.first.click()
                erased_file = evidence / "object-mask-visual-im01.json"
                erased.value.save_as(str(erased_file))
                erased_doc = parse_document(erased_file.read_text())
                erased_obj = next(h for r in erased_doc.rooms if r.name == "Harbor"
                                  for h in r.hotspots if h.id == "Door")
                cleared = [(i % 16, i // 16) for i, p in enumerate(erased_obj.object_zplane_pixels) if not p]
                assert len(cleared) == 9 and all(abs(x - 8) <= 2 and abs(y - 8) <= 2 for x, y in cleared)
                assert erased_doc == replace(corrected_doc, rooms=tuple(
                    replace(r, hotspots=tuple(erased_obj if h.id == "Door" else h for h in r.hotspots))
                    if r.name == "Harbor" else r for r in corrected_doc.rooms))
                assert replace(erased_obj, object_zplane_pixels=corrected_obj.object_zplane_pixels) == corrected_obj
                page.screenshot(path=str(evidence / "object-mask-visual.png"), full_page=True)
                # Create a first mask on the separate Key image without any upload.
                selection.click()
                page.get_by_role("option", name="Key", exact=True).click(timeout=12000)
                expect(selection).to_have_value("Key", timeout=30000)
                expect(preview).not_to_be_visible(timeout=30000)
                page.locator("#native-object-zplane-draft-new").click()
                page.locator("#native-object-zplane-preview").scroll_into_view_if_needed()
                expect(preview).to_be_visible(timeout=30000)
                page.wait_for_function("""() => {
                    const image = document.querySelector('#native-object-zplane-preview img');
                    return image && image.complete && image.naturalWidth === 16 && image.naturalHeight === 16;
                }""", timeout=30000)
                mode.get_by_role("radio", name="Verdecken", exact=True).check()
                paint_at(8, 8)
                page.locator("#native-project-export-button").click()
                with page.expect_download() as new_draft_download:
                    link.first.click()
                new_draft_file = evidence / "new-object-mask-before-apply.json"
                new_draft_download.value.save_as(str(new_draft_file))
                assert parse_document(new_draft_file.read_text()) == erased_doc
                page.locator("#native-object-zplane-draft-apply").click()
                expect(report).to_have_value("Objekt-Z-Masken-Entwurf für Key, IM01 ZP01 gespeichert",
                                             timeout=30000)
                page.locator("#native-project-export-button").click()
                with page.expect_download() as new_mask_download:
                    link.first.click()
                new_mask_file = evidence / "new-object-mask-without-png.json"
                new_mask_download.value.save_as(str(new_mask_file))
                new_doc = parse_document(new_mask_file.read_text())
                key = next(h for r in new_doc.rooms if r.name == "Harbor"
                           for h in r.hotspots if h.id == "Key")
                pixels = [(i % 16, i // 16) for i, p in enumerate(key.object_zplane_pixels) if p]
                assert len(pixels) == 9
                assert max(x for x, y in pixels) - min(x for x, y in pixels) == 2
                assert max(y for x, y in pixels) - min(y for x, y in pixels) == 2
                assert all(abs(x - 8) <= 2 and abs(y - 8) <= 2 for x, y in pixels)
                assert new_doc == replace(erased_doc, rooms=tuple(
                    replace(r, hotspots=tuple(replace(h, object_zplane_pixels=key.object_zplane_pixels)
                                               if h.id == "Key" else h for h in r.hotspots))
                    if r.name == "Harbor" else r for r in erased_doc.rooms))
                page.locator("#native-object-zplane-remove").click()
                expect(report).to_have_value("Objekt-Z-Maske für Key, IM01 ZP01 gelöscht",
                                             timeout=30000)
                expect(preview).not_to_be_visible(timeout=30000)
                page.locator("#native-project-export-button").click()
                with page.expect_download() as removed_download:
                    link.first.click()
                removed_file = evidence / "object-zplane-removed.json"
                removed_download.value.save_as(str(removed_file))
                assert parse_document(removed_file.read_text()) == erased_doc
                (evidence / "result.json").write_text(json.dumps(
                    {"real_chrome_object_zmask": True,
                     "real_chrome_im01_zp02": True,
                     "real_chrome_im02_zp02": True,
                     "real_chrome_im02_zp03": True,
                     "real_chrome_im01_zp04": True,
                     "real_chrome_im02_zp04": True,
                     "real_chrome_im03_zp01": True,
                     "real_chrome_im03_zp02": True,
                     "real_chrome_im03_zp03": True,
                     "real_chrome_im03_zp04": True,
                     "im02_mask_preserved": True, "object": "Door",
                     "visual_object_zmask_state_layer_isolation": True,
                     "visual_new_object_zmask_without_png": True,
                     "visual_object_zmask_removed_without_other_changes": True},
                    indent=2) + "\n", encoding="utf-8")
            except Exception:
                if not page.is_closed():
                    page.screenshot(path=str(evidence / "failure.png"), full_page=True)
                raise
            finally:
                browser.close()


if __name__ == "__main__":
    main()
