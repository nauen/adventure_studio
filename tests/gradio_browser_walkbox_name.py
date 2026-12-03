"""Author a name in the real room editor without changing the walking resources."""
from dataclasses import replace
import hashlib
import json
import os
from pathlib import Path
import re
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_assets import _native_box_file
from adventure_studio.scumm_boxedit_io import read_boxedit
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project
from gradio_browser_lighthouse import await_walkbox_selection


WORKSHOP = "Workshop"
NAME = "Südgang"


def run(evidence: Path, source: Path, uppercase: Path | None, compiler: Path | None):
    evidence.mkdir(parents=True, exist_ok=True)
    story, raw = parse_studio_project(source.read_text(encoding="utf-8"))
    before = parse_document(raw)
    room = next(item for item in before.rooms if item.name == WORKSHOP)
    assert len(room.walkboxes) == 1 and room.native_boxedit is None
    original = read_boxedit(_native_box_file(room))

    def verify(native):
        after = parse_document(native)
        expected = replace(room, walkboxes=(replace(room.walkboxes[0], name_bytes=NAME.encode("utf-8")),))
        assert after == replace(before, rooms=tuple(expected if item.name == WORKSHOP else item
                                                    for item in before.rooms))

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
        report = page.locator("#native-project-report textarea, #native-project-report input")
        name = page.locator("#native-box-name textarea, #native-box-name input")
        info = page.locator("#native-box-name-info textarea, #native-box-name-info input")

        def open_workshop(project):
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(project))
            page.get_by_role("tab", name="Native Interaktionsabläufe").click()
            expect(report).to_have_value(re.compile("Story, Actors, Costumes und Interaktionen gemeinsam geladen"),
                                         timeout=60000)
            room = page.locator("#native-room input")
            if room.input_value() != WORKSHOP:
                room.press("ArrowDown")
                page.locator("#native-room").get_by_role("option", name=WORKSHOP, exact=True).click()
            await_walkbox_selection(page, WORKSHOP, 1)
            page.get_by_text("Ausgewählte Laufzone benennen", exact=True).click()

        def download(button, selector, target):
            button.click()
            link = page.locator(f"#{selector} a[download]").first
            expect(link).to_be_visible(timeout=180000)
            with page.expect_download(timeout=60000) as artifact:
                link.click()
            artifact.value.save_as(str(target))

        try:
            open_workshop(source)
            expect(name).to_have_value(original.boxes[0].name.decode("utf-8"), timeout=30000)
            name.fill(NAME)
            page.locator("#native-box-name-save").click()
            expect(report).to_have_value("Walkbox 1: Name gespeichert.", timeout=30000)
            saved = evidence / "lighthouse-named-workshop.studio.json"
            download(page.locator("#studio-project-save"), "studio-project-download", saved)
            new_story, native = parse_studio_project(saved.read_text(encoding="utf-8"))
            assert new_story == story
            verify(native)
            open_workshop(saved)
            expect(name).to_have_value(NAME, timeout=30000)
            page.get_by_text("Laufzonen-Dateien austauschen", exact=True).click()
            resource = evidence / "workshop-named.box"
            download(page.locator("#native-box-exchange-export"), "native-box-exchange-download", resource)
            authored = read_boxedit(resource.read_bytes())
            assert authored == replace(original, boxes=(replace(original.boxes[0], name=NAME.encode("utf-8")),))
            details = {"passed": True, "name_hex": NAME.encode("utf-8").hex(),
                       "name_file_sha256": hashlib.sha256(resource.read_bytes()).hexdigest()}
            if compiler is not None:
                page.get_by_text("Spielbares SCUMM-ZIP erzeugen (experimentell)", exact=True).click()
                page.locator("#studio-scummc-path textarea, #studio-scummc-path input").fill(str(compiler))
                linked = evidence / "adventure.zip"
                download(page.locator("#native-game-export-button"), "native-game-export-file", linked)
                with ZipFile(linked) as bundle:
                    verify(bundle.read("project.json").decode("utf-8"))
                    details["linked_sha256"] = {key: hashlib.sha256(bundle.read(key)).hexdigest()
                                                for key in ("tentacle.000", "tentacle.001")}
            page.locator("#native-box-name-clear").click()
            expect(report).to_have_value("Walkbox 1: Name gelöscht.", timeout=30000)
            expect(name).to_have_value("", timeout=30000)
            page.locator("#native-walkbox-history-undo").click()
            expect(report).to_have_value("Workshop: Laufzonen-Änderung rückgängig gemacht.", timeout=30000)
            expect(name).to_have_value(NAME, timeout=30000)
            if uppercase is not None:
                open_workshop(uppercase)
                expect(info).to_have_value(re.compile("Original-BOXD hat kein Namensfeld"), timeout=30000)
                expect(page.locator("#native-box-name-save")).to_be_disabled()
            (evidence / "browser-walkbox-name.json").write_text(json.dumps(details, indent=2) + "\n",
                                                               encoding="utf-8")
        except Exception:
            page.screenshot(path=str(evidence / "browser-walkbox-name-failure.png"), full_page=True)
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    uppercase = os.environ.get("ADVENTURE_STUDIO_UPPERCASE_PROJECT")
    compiler = os.environ.get("ADVENTURE_STUDIO_SCUMMC")
    run(Path(os.environ["ADVENTURE_STUDIO_WALKBOX_NAME_EVIDENCE"]),
        Path(os.environ["ADVENTURE_STUDIO_NAME_PROJECT"]),
        Path(uppercase) if uppercase else None, Path(compiler) if compiler else None)
