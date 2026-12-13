"""Use the room editor's persisted-history controls in a real Lighthouse project."""
from dataclasses import replace
import hashlib
import json
import os
from pathlib import Path
import re
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_boxedit_io import read_boxedit
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project
from gradio_browser_lighthouse import await_walkbox_selection


WORKSHOP = "Workshop"
SIDE = ((0, 80), (56, 80), (56, 145), (0, 145))
LINKED_ROUTES = ((0, None, None), (None, 1, 2), (None, 1, 2))


def run(evidence: Path, source: Path, compiler: Path | None = None) -> None:
    evidence.mkdir(parents=True, exist_ok=True)
    story, original = parse_studio_project(source.read_text(encoding="utf-8"))
    before = parse_document(original)
    workshop = next(r for r in before.rooms if r.name == WORKSHOP)
    assert len(workshop.walkboxes) == 1 and workshop.walkboxes[0].corners[0] == (56, 80)

    def verify(raw, restored):
        after = parse_document(raw)
        room = next(r for r in after.rooms if r.name == WORKSHOP)
        assert tuple(r for r in after.rooms if r.name != WORKSHOP) == tuple(
            r for r in before.rooms if r.name != WORKSHOP)
        if restored:
            assert len(room.walkboxes) == 2 and room.walkboxes[1].corners == SIDE
            assert room.walkboxes[1].flags == 128 and room.box_routes == LINKED_ROUTES
            assert room == replace(workshop, walkboxes=room.walkboxes, box_routes=LINKED_ROUTES,
                                   box_matrix_bytes=room.box_matrix_bytes)
        else:
            assert room == replace(workshop, box_routes=(), box_matrix_bytes=None)
        assert room.walkboxes[0] == workshop.walkboxes[0]

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
        status = page.locator("#native-project-report textarea, #native-project-report input")
        index = page.locator("#native-walkbox-index input")
        corners = page.locator("#native-walkbox-corners textarea, #native-walkbox-corners input")
        routes = page.locator("#native-box-routes-connections textarea, #native-box-routes-connections input")
        undo = page.locator("#native-walkbox-history-undo")
        redo = page.locator("#native-walkbox-history-redo")

        def select_room(name):
            room = page.locator("#native-room input")
            if room.input_value() != name:
                room.press("ArrowDown")
                option = page.locator("#native-room").get_by_role("option", name=name, exact=True)
                expect(option).to_be_visible(timeout=30000)
                option.click()
            expect(room).to_have_value(name, timeout=30000)

        def open_project(path, *, navigate=False):
            if navigate:
                page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            picker = page.locator("#studio-project-file")
            file_input = picker.locator("input[type=file]")
            if not navigate:
                # A populated single-file Gradio picker renders the Clear
                # button in place of its upload input. Clear via the UI
                # rather than making a new tab/session for this assertion.
                picker.get_by_role("button", name="Clear", exact=True).click()
                expect(file_input).to_have_count(1, timeout=30000)
            file_input.set_input_files(str(path))
            page.get_by_role("tab", name="Native Interaktionsabläufe").click()
            expect(status).to_have_value(re.compile("Story, Actors, Costumes und Interaktionen gemeinsam geladen"),
                                         timeout=60000)
            select_room(WORKSHOP)
            await_walkbox_selection(page, WORKSHOP, 1)

        def download(button, selector, target):
            link = page.locator(f"#{selector} a[download]").first
            prior = link.get_attribute("href") if link.count() else None
            button.click()
            if prior:
                expect(link).not_to_have_attribute("href", prior, timeout=180000)
            expect(link).to_be_visible(timeout=180000)
            with page.expect_download(timeout=60000) as artifact:
                link.click()
            artifact.value.save_as(str(target))

        def save(target, *, restored):
            download(page.locator("#studio-project-save"), "studio-project-download", target)
            current_story, native = parse_studio_project(target.read_text(encoding="utf-8"))
            assert current_story == story
            verify(native, restored)

        try:
            open_project(source, navigate=True)
            expect(undo).to_be_disabled()
            expect(redo).to_be_disabled()
            index.fill("2")
            await_walkbox_selection(page, WORKSHOP, 2)
            expect(corners).to_have_value("")
            corners.fill("0,80; 56,80; 56,145; 0,145")
            page.locator("#native-walkbox-add").click()
            expect(status).to_have_value(re.compile("Walkbox 2 für Workshop gespeichert"), timeout=30000)
            routes.fill("1-2")
            page.locator("#native-box-routes-add").click()
            expect(status).to_have_value(re.compile("BOXM-Wege für Workshop gespeichert"), timeout=30000)
            flag = page.locator("#native-walkbox-flag input")
            flag.press("ArrowDown")
            page.locator("#native-walkbox-flag").get_by_role("option", name="Unsichtbar", exact=True).click()
            expect(flag).to_have_value("Unsichtbar")
            # The dropdown label updates before the selected property's state.
            # Only edit after the matching response has loaded; otherwise it can
            # overwrite the click or the save can see an obsolete selection.
            expect(page.locator("#native-walkbox-flag-info")).to_contain_text(
                "als Zielbereich übersprungen", timeout=30000)
            active = page.locator("#native-walkbox-flag-state input")
            save_flag = page.locator("#native-walkbox-flag-save")
            expect(save_flag).to_be_enabled(timeout=30000)
            expect(active).not_to_be_checked()
            active.set_checked(True)
            expect(active).to_be_checked()
            save_flag.click()
            expect(status).to_have_value(re.compile("Walkbox 2: Unsichtbar gespeichert"), timeout=30000)
            page.locator("#native-walkbox-remove").click()
            expect(status).to_have_value("Walkbox 2 aus Workshop entfernt.", timeout=30000)
            expect(index).to_have_value("1")
            expect(routes).to_have_value("", timeout=30000)

            # A different room must not offer to undo an action from Workshop.
            select_room("LanternRoom")
            expect(undo).to_be_disabled(timeout=30000)
            select_room(WORKSHOP)
            expect(undo).to_be_enabled(timeout=30000)
            undo.click()
            expect(status).to_have_value("Workshop: Laufzonen-Änderung rückgängig gemacht.", timeout=30000)
            expect(routes).to_have_value("1-2", timeout=30000)
            index.fill("2")
            await_walkbox_selection(page, WORKSHOP, 2)
            expect(corners).to_have_value("0,80; 56,80; 56,145; 0,145")
            expect(active).to_be_checked(timeout=30000)
            restored = evidence / "lighthouse-history-restored.studio.json"
            save(restored, restored=True)
            page.get_by_text("Laufzonen-Dateien austauschen", exact=True).click()
            restored_file = evidence / "workshop-history-restored.box"
            download(page.locator("#native-box-exchange-export"), "native-box-exchange-download", restored_file)
            restored_box = read_boxedit(restored_file.read_bytes())
            assert restored_box.boxes[1].flags == 128 and restored_box.matrix == LINKED_ROUTES

            expect(redo).to_be_enabled(timeout=30000)
            redo.click()
            expect(status).to_have_value("Workshop: Laufzonen-Änderung wiederholt.", timeout=30000)
            expect(index).to_have_value("1")
            expect(routes).to_have_value("", timeout=30000)
            final = evidence / "lighthouse-history-redone.studio.json"
            save(final, restored=False)

            # Load within the same tab/session; history must reset explicitly.
            open_project(final)
            expect(undo).to_be_disabled(timeout=30000)
            expect(redo).to_be_disabled(timeout=30000)
            report = {"passed": True, "restored_flags": 128, "restored_matrix": LINKED_ROUTES,
                      "restored_file_sha256": hashlib.sha256(restored_file.read_bytes()).hexdigest()}
            if compiler is not None:
                page.get_by_text("Spielbares SCUMM-ZIP erzeugen (experimentell)", exact=True).click()
                page.locator("#studio-scummc-path textarea, #studio-scummc-path input").fill(str(compiler))
                linked = evidence / "adventure.zip"
                download(page.locator("#native-game-export-button"), "native-game-export-file", linked)
                with ZipFile(linked) as bundle:
                    verify(bundle.read("project.json").decode("utf-8"), restored=False)
                    report["linked_sha256"] = {name: hashlib.sha256(bundle.read(name)).hexdigest()
                                               for name in ("tentacle.000", "tentacle.001")}
            (evidence / "browser-walkbox-history.json").write_text(json.dumps(report, indent=2) + "\n",
                                                                  encoding="utf-8")
        except Exception:
            page.screenshot(path=str(evidence / "browser-walkbox-history-failure.png"), full_page=True)
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    compiler = os.environ.get("ADVENTURE_STUDIO_SCUMMC")
    run(Path(os.environ["ADVENTURE_STUDIO_WALKBOX_HISTORY_EVIDENCE"]),
        Path(os.environ["ADVENTURE_STUDIO_HISTORY_PROJECT"]), Path(compiler) if compiler else None)
