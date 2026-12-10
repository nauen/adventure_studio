"""Recover editable sources from the exact previously played Station 7 package."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_export_inspection import inspect_export
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project
from gradio_browser_v6_costume_preload import download, select

SOURCE_SHA = "c0d058605cb580e9bb78501cb1b4336c4b62f73fa11301fdb7a0882ad42c5f47"
ITEMS = (
    (3, 1, "AdLib (MIDI-Datei)", "adl.mid", "station-device-adl.mid"),
    (3, 1, "General MIDI", "gmd.mid", "station-device-gmd.mid"),
    (4, 2, "Creative Voice", "siren.voc", "assets/station-siren.voc"),
    (5, 3, "General MIDI", "room.mid", "assets/evacuation-theme.mid"),
    (5, 4, "Creative Voice", "evacuation.voc", "assets/evacuation-signal.voc"),
)


def run(archived_proof, output):
    output.mkdir(parents=True, exist_ok=True)
    assert sha256(archived_proof.read_bytes()).hexdigest() == SOURCE_SHA
    source = output / "adventure.zip"
    project = output / "existing.studio.json"
    with ZipFile(archived_proof) as evidence:
        source.write_bytes(evidence.read("adventure.zip"))
        project.write_bytes(evidence.read("station-device-sound.studio.json"))
        expected = {name: evidence.read(origin) for _, _, _, name, origin in ITEMS}
    archive_hash = sha256(source.read_bytes()).hexdigest()
    original_block = next(item.data for item in inspect_export(source) if item.key == "room-3/SOUN-1")

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        try:
            for width in (1440, 430):
                target = output / str(width)
                target.mkdir(exist_ok=True)
                page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
                page.set_default_timeout(60000)
                expect.set_options(timeout=60000)
                for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                    page.route(f"https://{host}/**", lambda route: route.abort())
                page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")

                def field(selector):
                    return page.locator(f"#{selector} :is(input,textarea)").first

                native = page.get_by_role("tab", name="Native Interaktionsabläufe", exact=True)
                more = page.get_by_role("button", name="More tabs", exact=True)
                expect(native.or_(more).first).to_be_visible()
                if native.is_visible():
                    native.click()
                else:
                    more.click()
                    page.get_by_role("button", name="Native Interaktionsabläufe", exact=True).click()
                expect(native).to_have_attribute("aria-selected", "true")

                uploader = page.locator("#native-export-inspect-source")
                uploader.locator("input[type=file]").set_input_files(str(source))
                expect(uploader.get_by_text(source.name, exact=False).first).to_be_visible()
                page.locator("#native-export-inspect").click()
                expect(field("native-export-inspect-status")).to_have_value(re.compile(r"adventure.zip: \d+ Räume, \d+ Ressourcen\."))
                select(page, "native-export-inspect-kind", "SOUN")
                for room, native_id, label, name, _ in ITEMS:
                    select(page, "native-export-inspect-entry", f"Raum {room} · SOUN · ID {native_id}")
                    select(page, "native-export-sound-kind", label)
                    # The prior link is deliberately removed when the
                    # author changes source. Wait for that queued event,
                    # rather than racing an old link that is about to vanish.
                    expect(page.locator("#native-export-sound-file a[download]")).to_have_count(0)
                    delivered = target / name
                    download(page, "native-export-sound-save", "native-export-sound-file", delivered)
                    assert delivered.read_bytes() == expected[name], (width, name)
                select(page, "native-export-inspect-entry", "Raum 3 · SOUN · ID 1")
                original = target / "original.bin"
                download(page, "native-export-inspect-one", "native-export-inspect-download", original)
                assert original.read_bytes() == original_block
                select(page, "native-export-inspect-kind", "COST")
                expect(page.locator("#native-export-sound-sources:visible")).to_have_count(0)
                expect(page.locator("#native-export-sound-file a[download]")).to_have_count(0)
                assert sha256(source.read_bytes()).hexdigest() == archive_hash

                if width == 1440:
                    page.locator("#studio-project-file input[type=file]").set_input_files(str(project))
                    expect(field("story-change-report")).to_have_value("Gemeinsames Studio-Projekt geladen")
                    select(page, "native-room", "Service")
                    page.get_by_label("Musik-ID", exact=True).fill("RecoveredTrack")
                    page.locator("#native-music-file input[type=file]").set_input_files(str(target / "room.mid"))
                    page.get_by_role("button", name="MIDI dem Raum zuweisen", exact=True).click()
                    expect(field("native-project-report")).to_have_value(re.compile("MIDI RecoveredTrack für Service gespeichert"))
                    field("native-voc-id").fill("RecoveredSound")
                    page.locator("#native-voc-file input[type=file]").set_input_files(str(target / "siren.voc"))
                    page.get_by_role("button", name="VOC dem Raum zuweisen", exact=True).click()
                    expect(field("native-project-report")).to_have_value(re.compile("VOC RecoveredSound für Service gespeichert"))
                    saved = target / "reimported.studio.json"
                    download(page, "studio-project-save", "studio-project-download", saved)
                    _story, raw = parse_studio_project(saved.read_text())
                    doc = parse_document(raw)
                    assert next(item.midi for item in doc.music_assets if item.id == "RecoveredTrack") == expected["room.mid"]
                    assert next(item.voc for item in doc.sound_assets if item.id == "RecoveredSound") == expected["siren.voc"]
                page.context.close()
        except Exception:
            page.screenshot(path=str(output / "chrome-at-failure.png"), timeout=10000)
            raise
        finally:
            browser.close()
    (output / "browser-audio-recovery.json").write_text(json.dumps({
        "passed": True, "source_export_sha256": archive_hash, "outer_reference_sha256": SOURCE_SHA,
        "both_widths_exact": [1440, 430], "original_soun_sha256": sha256(original_block).hexdigest(),
        "midi_and_voc_reimported": True,
        "recovered_sha256": {name: sha256(value).hexdigest() for name, value in expected.items()},
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:3]))
