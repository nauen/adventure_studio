"""Chrome acceptance for separate SCAL exchange without replacing room routes."""
from dataclasses import replace
import hashlib
import json
import os
from pathlib import Path
import re
from struct import pack

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_boxedit_io import read_boxedit
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project


def run(evidence: Path, source: Path) -> None:
    evidence.mkdir(parents=True, exist_ok=True)
    story, raw = parse_studio_project(source.read_text(encoding="utf-8"))
    before = parse_document(raw)
    old = next(room for room in before.rooms if room.name == "Workshop")
    assert old.walkboxes and old.box_routes and old.scale_slots
    payload = pack("<16H", 100, 80, 225, 145, *([0] * 12))
    resource = evidence / "alternate-workshop.scal"
    resource.write_bytes(b"SCAL" + (8 + len(payload)).to_bytes(4, "big") + payload)

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
        report = page.locator("#native-project-report textarea, #native-project-report input")
        info = page.locator("#native-box-exchange-info textarea, #native-box-exchange-info input")

        def open_workshop(project):
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(project))
            page.get_by_role("tab", name="Native Interaktionsabläufe").click()
            expect(report).to_have_value(re.compile("Story, Actors, Costumes und Interaktionen gemeinsam geladen"),
                                         timeout=60000)
            room = page.locator("#native-room input")
            if room.input_value() != "Workshop":
                room.click()
                page.locator("#native-room").get_by_role("option", name="Workshop", exact=True).click()
            expect(room).to_have_value("Workshop", timeout=30000)
            page.get_by_text("Laufzonen-Dateien austauschen", exact=True).click()

        def download(selector, path):
            link = page.locator(f"#{selector} a[download]").first
            expect(link).to_be_visible(timeout=60000)
            with page.expect_download(timeout=30000) as artifact:
                link.click()
            artifact.value.save_as(str(path))

        try:
            open_workshop(source)
            page.locator("#native-box-exchange-file input[type=file]").set_input_files(str(resource))
            page.locator("#native-box-exchange-preview").click()
            expect(info).to_have_value(re.compile(r"SCAL[\s\S]*Routen bleiben gleich\. Skalierung ändert sich"),
                                       timeout=30000)
            page.locator("#native-box-exchange-apply").click()
            expect(report).to_have_value(re.compile("Laufzonen-Daten für Workshop im Projekt übernommen"),
                                         timeout=30000)
            page.locator("#studio-project-save").click()
            saved = evidence / "lighthouse-exchange-standalone-scal.studio.json"
            download("studio-project-download", saved)
            new_story, new_raw = parse_studio_project(saved.read_text(encoding="utf-8"))
            assert new_story == story
            after = parse_document(new_raw)
            assert after.rooms == tuple(replace(room, scale_slots=payload) if room.name == "Workshop" else room
                                        for room in before.rooms)
            open_workshop(saved)
            page.locator("#native-box-exchange-export-scale").click()
            returned = evidence / "scal-downloaded.scal"
            download("native-box-exchange-download", returned)
            assert returned.read_bytes() == resource.read_bytes()
            assert read_boxedit(returned.read_bytes()).scale_bytes == payload
            (evidence / "browser-standalone-scal.json").write_text(json.dumps(
                {"passed": True, "geometry_and_routes_preserved": True,
                 "resource_sha256": hashlib.sha256(returned.read_bytes()).hexdigest()}, indent=2) + "\n",
                encoding="utf-8")
        except Exception:
            page.screenshot(path=str(evidence / "browser-standalone-scal-failure.png"), full_page=True)
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    run(Path(os.environ["ADVENTURE_STUDIO_STANDALONE_SCAL_EVIDENCE"]), Path(os.environ["ADVENTURE_STUDIO_SCAL_PROJECT"]))
