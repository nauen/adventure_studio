"""Switch one existing Lighthouse walkbox between a fixed value and its original slot."""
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


def run(evidence: Path, source: Path, compiler: Path | None = None) -> None:
    evidence.mkdir(parents=True, exist_ok=True)
    story, original = parse_studio_project(source.read_text(encoding="utf-8"))
    before = parse_document(original)
    room = next(room for room in before.rooms if room.name == "Workshop")
    box, = room.walkboxes
    assert box.scale == 0x8000 and box.scale_slot is None and room.scale_slots
    native = read_boxedit(_native_box_file(room))
    expected = {"fixed": replace(room, walkboxes=(replace(box, scale=132),)), "slot": room}
    report = {}

    def validate(raw, mode):
        after = parse_document(raw)
        saved_room = next(r for r in after.rooms if r.name == room.name)
        assert saved_room == expected[mode]
        assert tuple(r for r in after.rooms if r.name != room.name) == tuple(
            r for r in before.rooms if r.name != room.name)
        exported = read_boxedit(_native_box_file(saved_room))
        assert exported.matrix_bytes == native.matrix_bytes and exported.scale_bytes == native.scale_bytes
        assert exported.boxes[0].scale_word == (132 if mode == "fixed" else 0x8000)

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
        status = page.locator("#native-project-report textarea, #native-project-report input")
        info = page.locator("#native-box-scale-info textarea, #native-box-scale-info input")
        mode_control = page.locator("#native-box-scale-mode")
        slot_control = page.locator("#native-box-scale-slot")

        def open_workshop(project, mode):
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(project))
            page.get_by_role("tab", name="Native Interaktionsabläufe").click()
            expect(status).to_have_value(re.compile("Story, Actors, Costumes und Interaktionen gemeinsam geladen"),
                                         timeout=60000)
            selector = page.locator("#native-room input")
            if selector.input_value() != "Workshop":
                selector.press("ArrowDown")
                option = page.locator("#native-room").get_by_role("option", name="Workshop", exact=True)
                expect(option).to_be_visible(timeout=30000)
                option.click()
            expect(selector).to_have_value("Workshop", timeout=30000)
            await_walkbox_selection(page, "Workshop", 1)
            page.get_by_text("Maßstab der ausgewählten Walkbox", exact=True).click()
            expect(info).to_have_value(re.compile(
                "fester Wert 132" if mode == "fixed" else "Perspektiv-Slot 1"), timeout=30000)

        def download(selector, path):
            link = page.locator(f"#{selector} a[download]").first
            expect(link).to_be_visible(timeout=180000)
            with page.expect_download(timeout=60000) as artifact:
                link.click()
            artifact.value.save_as(str(path))

        def choose(mode):
            mode_control.get_by_role("radio", name="Fester Maßstab" if mode == "fixed"
                                     else "Perspektiv-Slot", exact=True).check()
            if mode == "fixed":
                amount = page.locator("#native-box-scale-fixed input")
                amount.fill("132")
                amount.press("Tab")
            else:
                slot_control.locator("input").press("ArrowDown")
                option = slot_control.get_by_role("option", name="1", exact=True)
                expect(option).to_be_visible(timeout=30000)
                option.click()
            page.locator("#native-box-scale-save").click()
            expect(status).to_have_value(re.compile("Walkbox 1: Maßstab gespeichert"), timeout=30000)
            expect(info).to_have_value(re.compile(
                "fester Wert 132" if mode == "fixed" else "Perspektiv-Slot 1"), timeout=30000)

        try:
            open_workshop(source, "slot")
            for mode in ("fixed", "slot"):
                choose(mode)
                target = evidence / f"lighthouse-scale-{mode}.studio.json"
                page.locator("#studio-project-save").click()
                download("studio-project-download", target)
                saved_story, raw = parse_studio_project(target.read_text(encoding="utf-8"))
                assert saved_story == story
                validate(raw, mode)
                open_workshop(target, mode)
                report[mode] = {"project_sha256": hashlib.sha256(target.read_bytes()).hexdigest()}
                if compiler is not None:
                    page.get_by_text("Spielbares SCUMM-ZIP erzeugen (experimentell)", exact=True).click()
                    page.locator("#studio-scummc-path textarea, #studio-scummc-path input").fill(str(compiler))
                    page.locator("#native-game-export-button").click()
                    linked = evidence / f"lighthouse-scale-{mode}.zip"
                    download("native-game-export-file", linked)
                    with ZipFile(linked) as bundle:
                        validate(bundle.read("project.json").decode("utf-8"), mode)
                        report[mode]["linked_sha256"] = {name: hashlib.sha256(bundle.read(name)).hexdigest()
                                                           for name in ("tentacle.000", "tentacle.001")}
            (evidence / "browser-walkbox-scaling.json").write_text(json.dumps(report, indent=2) + "\n",
                                                                  encoding="utf-8")
        except Exception:
            page.screenshot(path=str(evidence / "browser-walkbox-scaling-failure.png"), full_page=True)
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    compiler = os.environ.get("ADVENTURE_STUDIO_SCUMMC")
    run(Path(os.environ["ADVENTURE_STUDIO_WALKBOX_SCALING_EVIDENCE"]),
        Path(os.environ["ADVENTURE_STUDIO_SCALING_PROJECT"]), Path(compiler) if compiler else None)
