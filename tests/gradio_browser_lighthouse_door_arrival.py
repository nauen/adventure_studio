"""Choose two destination objects at the normal Lighthouse door; reopen and export."""
import hashlib
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project
from examples.build_lighthouse import EXAMPLE, author_project
from gradio_browser_v6_costume_preload import download, select

ENTRIES = ("Back2", "Door2")
LABELS = {"Back2": "back (Back2)", "Door2": "Zum Maschinenraum (Door2)"}


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    seed = output / "seed.studio.json"
    with TemporaryDirectory() as work:
        seed.write_text(author_project(EXAMPLE.read_text(), Path(work)))
    story, raw = parse_studio_project(seed.read_text())
    original = parse_document(raw)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        for entry in ENTRIES:
            folder = output / entry
            folder.mkdir(exist_ok=True)
            saved, archive = folder / "lighthouse.studio.json", folder / "adventure.zip"
            for width, source in ((1440, seed), (430, saved)):
                page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
                page.set_default_timeout(60000)
                expect.set_options(timeout=60000)
                for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                    page.route(f"https://{host}/**", lambda route: route.abort())
                try:
                    page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
                    page.locator("#studio-project-file input[type=file]").set_input_files(str(source))
                    expect(page.locator("#story-change-report textarea")).to_have_value("Gemeinsames Studio-Projekt geladen")
                    if width == 430:
                        page.get_by_role("button", name="More tabs", exact=True).click()
                        page.get_by_role("button", name="Native Interaktionsabläufe", exact=True).click()
                    else:
                        page.get_by_role("tab", name="Native Interaktionsabläufe", exact=True).click()
                    result = page.locator("#native-project-report :is(textarea,input)").first
                    expect(result).to_have_value(re.compile("Story, Actors, Costumes und Interaktionen gemeinsam geladen"))
                    select(page, "native-room", "Harbor")
                    select(page, "native-hotspot", "Door")
                    status = page.locator("#native-arrival-target :is(textarea,input)").first
                    if width == 1440:
                        expect(status).to_have_value("Workshop: Ankunft 60,100")
                        select(page, "native-arrival-object", LABELS[entry])
                        expect(page.locator("#native-arrival-x input")).to_have_value("")
                        expect(page.locator("#native-arrival-y input")).to_have_value("")
                        page.locator("#native-exit-save").click()
                        expect(result).to_have_value("Raumausgang Door für Harbor gespeichert")
                        expect(status).to_have_value(f"Workshop: Ankunft an {LABELS[entry]}")
                        download(page, "studio-project-save", "studio-project-download", saved)
                        loaded_story, native = parse_studio_project(saved.read_text())
                        changed = parse_document(native)
                        assert loaded_story == story and changed.rooms[1:] == original.rooms[1:]
                        before, after = original.rooms[0], changed.rooms[0]
                        assert before.use_rules == after.use_rules
                        door = next(h for h in after.hotspots if h.id == "Door")
                        assert (door.exit_destination, door.arrival_object, door.arrival_position) == ("Workshop", entry, None)
                    else:
                        expect(status).to_have_value(f"Workshop: Ankunft an {LABELS[entry]}")
                        expect(page.locator("#native-arrival-object input")).to_have_value(LABELS[entry])
                        download(page, "native-game-export-button", "native-game-export-file", archive)
                except Exception:
                    page.screenshot(path=str(folder / f"chrome-{width}-failure.png"), timeout=10000)
                    raise
                finally:
                    page.context.close()
            with ZipFile(archive) as bundle:
                native_export = parse_document(bundle.read("project.json").decode())
                assert next(h for r in native_export.rooms if r.name == "Harbor"
                            for h in r.hotspots if h.id == "Door").arrival_object == entry
                hashes = {name: hashlib.sha256(bundle.read(name)).hexdigest()
                          for name in ("tentacle.000", "tentacle.001")}
            (folder / "browser-report.json").write_text(json.dumps({
                "passed": True, "entry": entry, "reopen_width": 430, "linked_sha256": hashes,
                "saved_sha256": hashlib.sha256(saved.read_bytes()).hexdigest(),
                "archive_sha256": hashlib.sha256(archive.read_bytes()).hexdigest(),
            }, indent=2) + "\n")
        browser.close()


if __name__ == "__main__":
    run(Path(sys.argv[1]))
