"""Import the existing Lighthouse geometry, routing and scaling as separate files."""
import hashlib
from hashlib import sha256
import json
import os
from pathlib import Path
import re
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_boxedit_io import _block
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_walkbox_exchange import export_room_walkbox_exchange
from gradio_browser_lighthouse import await_walkbox_selection
from gradio_browser_walkbox_exchange import extracted_workshop


def run(evidence: Path, source: Path, reference_zip: Path, compiler: Path | None):
    evidence.mkdir(parents=True, exist_ok=True)
    story, old = parse_studio_project(source.read_text(encoding="utf-8"))
    before = parse_document(old)
    original = extracted_workshop(reference_zip, ((56, 80), (296, 80), (296, 145), (56, 145)))
    files = {}
    i = 0
    while i < len(original):
        kind, _, end = _block(original, i)
        p = evidence / ("workshop." + kind.decode("ascii").lower())
        p.write_bytes(original[i:end])
        files[kind] = p
        i = end
    expected = b"".join(files[k].read_bytes() for k in (b"BOXD", b"BOXM", b"SCAL"))

    def verify(raw):
        doc = parse_document(raw)
        assert tuple(r for r in doc.rooms if r.name != "Workshop") == tuple(
            r for r in before.rooms if r.name != "Workshop")
        assert export_room_walkbox_exchange(raw, "Workshop") == expected

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
        status = page.locator("#native-project-report textarea, #native-project-report input")
        info = page.locator("#native-box-exchange-info textarea, #native-box-exchange-info input")
        apply = page.locator("#native-box-exchange-apply")

        def open_workshop(project):
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(project))
            page.get_by_role("tab", name="Native Interaktionsabläufe").click()
            expect(status).to_have_value(re.compile("Story, Actors, Costumes und Interaktionen gemeinsam geladen"),
                                         timeout=60000)
            room = page.locator("#native-room input")
            if room.input_value() != "Workshop":
                room.press("ArrowDown")
                page.locator("#native-room").get_by_role("option", name="Workshop", exact=True).click()
            await_walkbox_selection(page, "Workshop", 1)
            page.get_by_text("Laufzonen-Dateien austauschen", exact=True).click()

        def download(button, selector, target):
            button.click()
            link = page.locator(f"#{selector} a[download]").first
            expect(link).to_be_visible(timeout=180000)
            with page.expect_download(timeout=60000) as artifact:
                link.click()
            artifact.value.save_as(str(target))

        def select(kind, selector):
            page.locator(f"#{selector} input[type=file]").set_input_files(str(files[kind]))

        def preview(expectation, enabled):
            page.locator("#native-box-exchange-preview").click()
            expect(info).to_have_value(re.compile(expectation), timeout=30000)
            (expect(apply).to_be_enabled if enabled else expect(apply).to_be_disabled)(timeout=30000)

        try:
            open_workshop(source)
            select(b"BOXD", "native-box-exchange-file")
            preview(r"Fehlende Begleitdatei: BOXM und SCAL\.", False)
            page.get_by_text("Getrennte BOXM- und SCAL-Dateien", exact=True).click()
            select(b"BOXM", "native-box-exchange-boxm")
            preview(r"Fehlende Begleitdatei: SCAL\.", False)
            select(b"SCAL", "native-box-exchange-scal")
            preview(r"Workshop · BOXD[\s\S]*Noch nicht übernommen", True)
            apply.click()
            expect(status).to_have_value("Laufzonen-Daten für Workshop im Projekt übernommen.", timeout=30000)
            saved = evidence / "lighthouse-companions.studio.json"
            download(page.locator("#studio-project-save"), "studio-project-download", saved)
            new_story, native = parse_studio_project(saved.read_text(encoding="utf-8"))
            assert new_story == story
            verify(native)
            open_workshop(saved)
            resource = evidence / "workshop-downloaded.box"
            download(page.locator("#native-box-exchange-export"), "native-box-exchange-download", resource)
            assert resource.read_bytes() == expected
            details = {"passed": True, "resource_sha256": hashlib.sha256(expected).hexdigest(),
                       "missing_file_checks": 2, "room": "Workshop", "left_x": 56, "scale": [80, 80, 240, 145]}
            if compiler is not None:
                page.get_by_text("Spielbares SCUMM-ZIP erzeugen (experimentell)", exact=True).click()
                page.locator("#studio-scummc-path textarea, #studio-scummc-path input").fill(str(compiler))
                linked = evidence / "adventure.zip"
                download(page.locator("#native-game-export-button"), "native-game-export-file", linked)
                with ZipFile(linked) as bundle:
                    verify(bundle.read("project.json").decode("utf-8"))
                    details["linked_sha256"] = {name: hashlib.sha256(bundle.read(name)).hexdigest()
                                                for name in ("tentacle.000", "tentacle.001")}
            (evidence / "browser-walkbox-exchange.json").write_text(json.dumps(details, indent=2) + "\n",
                                                                     encoding="utf-8")
        except Exception:
            page.screenshot(path=str(evidence / "browser-walkbox-companions-failure.png"), full_page=True)
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    compiler = os.environ.get("ADVENTURE_STUDIO_SCUMMC")
    run(Path(os.environ["ADVENTURE_STUDIO_COMPANION_EVIDENCE"]),
        Path(os.environ["ADVENTURE_STUDIO_COMPANION_PROJECT"]),
        Path(os.environ["ADVENTURE_STUDIO_BOX_REFERENCE_ZIP"]), Path(compiler) if compiler else None)
