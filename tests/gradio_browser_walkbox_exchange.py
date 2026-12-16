"""Chrome: preview, adopt, save, reopen and export a real Lighthouse room file."""
from dataclasses import replace
import hashlib
import json
import os
from pathlib import Path
import re
from struct import pack
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_assets import _native_box_file
from adventure_studio.scumm_binary import _descendants, parse_chunks
from adventure_studio.scumm_boxedit_compiler import NativeBoxeditLayout
from adventure_studio.scumm_boxedit_io import read_boxedit, write_boxedit
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project
from examples.build_lighthouse import EXAMPLE, author_project
from gradio_browser_lighthouse import await_walkbox_selection


WORKSHOP = "Workshop"


def extracted_workshop(reference_zip: Path, expected_corners) -> bytes:
    """Start from the linked Lighthouse ROOM resources, not a Studio-made box file."""
    with ZipFile(reference_zip) as archive:
        raw = archive.read("tentacle.001")
    plain = bytes(byte ^ 0x69 for byte in raw)
    candidates = []
    for room in _descendants(parse_chunks(raw, xor_key=0x69)):
        if room.tag != "ROOM":
            continue
        chunks = [room.find(tag) for tag in ("BOXD", "BOXM", "SCAL")]
        if not all(len(matches) == 1 for matches in chunks):
            continue
        box, = chunks[0]
        if box.size != 50:
            continue
        original = read_boxedit(plain[box.offset:box.end])
        if original.boxes[0].corners == expected_corners:
            candidates.append(read_boxedit(b"".join(plain[c.offset:c.end] for (c,) in chunks)))
    if len(candidates) != 1:
        raise AssertionError(f"Expected one matching Workshop in reference link, got {len(candidates)}")
    resource, = candidates
    # Deliberately non-default reserved field and non-canonical chunk order.
    # An importer that switches to lowercase boxd would replace these bytes.
    return write_boxedit(replace(resource, reserved_zero=resource.reserved_zero[:18] + pack("<H", 177),
                                 trailing_order=(b"SCAL", b"BOXM")))


def run(evidence: Path, compiler: Path, reference_zip: Path | None = None) -> None:
    evidence.mkdir(parents=True, exist_ok=True)
    source = evidence / "lighthouse-exchange-baseline.studio.json"
    baseline = author_project(EXAMPLE.read_text(encoding="utf-8"), evidence / "assets")
    source.write_text(baseline, encoding="utf-8")
    story, raw = parse_studio_project(baseline)
    old = parse_document(raw)
    room = next(r for r in old.rooms if r.name == WORKSHOP)
    assert len(room.walkboxes) == 1, room.walkboxes
    box = replace(room.walkboxes[0], corners=((56, 80), (296, 80), (296, 145), (56, 145)),
                  scale=0x8000, scale_slot=None, name_bytes=b"WorkshopFloor")
    scale = pack("<16H", 80, 80, 240, 145, *([0] * 12))
    expected = replace(room, walkboxes=(box,), scale_curves=(), scale_slots=scale)
    resource = evidence / "workshop-authored.box"
    if reference_zip is None:
        resource.write_bytes(_native_box_file(expected))
    else:
        resource.write_bytes(extracted_workshop(reference_zip, box.corners))
        extracted = read_boxedit(resource.read_bytes())
        assert extracted.boxes[0].scale_word == box.scale and extracted.scale_bytes == scale
        box = replace(box, name_bytes=b"")
        expected = replace(expected, walkboxes=(box,), native_boxedit=NativeBoxeditLayout(
            extracted.reserved_zero, extracted.trailing_order))

    def validate(native):
        after = parse_document(native)
        edited = next(r for r in after.rooms if r.name == WORKSHOP)
        assert _native_box_file(edited) == resource.read_bytes()
        assert tuple(r for r in after.rooms if r.name != WORKSHOP) == tuple(
            r for r in old.rooms if r.name != WORKSHOP)
        assert edited == replace(expected, box_matrix_bytes=edited.box_matrix_bytes,
                                 box_routes=edited.box_routes)
        assert edited.box_routes == room.box_routes or not room.box_routes

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
        report = page.locator("#native-project-report textarea, #native-project-report input")
        info = page.locator("#native-box-exchange-info textarea, #native-box-exchange-info input")
        apply = page.locator("#native-box-exchange-apply")

        def open_workshop(project):
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(project))
            page.get_by_role("tab", name="Native Interaktionsabläufe").click()
            expect(report).to_have_value(re.compile("Story, Actors, Costumes und Interaktionen gemeinsam geladen"),
                                         timeout=60000)
            room_field = page.locator("#native-room input")
            initial_room = old.rooms[0].name
            # The upload message can arrive before the first room's walkbox
            # fields (and their queued updates) have finished loading.
            expect(room_field).to_have_value(initial_room, timeout=30000)
            await_walkbox_selection(page, initial_room, 1)
            if initial_room != WORKSHOP:
                room_field.click(no_wait_after=True)
                page.locator("#native-room").get_by_role("option", name=WORKSHOP, exact=True).click(no_wait_after=True)
            expect(room_field).to_have_value(WORKSHOP, timeout=30000)
            await_walkbox_selection(page, WORKSHOP, 1)
            page.get_by_text("Laufzonen-Dateien austauschen", exact=True).click()

        def save_download(selector, path):
            link = page.locator(f"#{selector} a[download]").first
            expect(link).to_be_visible(timeout=180000)
            with page.expect_download(timeout=60000) as artifact:
                link.click()
            artifact.value.save_as(str(path))

        try:
            open_workshop(source)
            page.locator("#native-box-exchange-file input[type=file]").set_input_files(str(resource))
            expect(apply).to_be_disabled()
            page.locator("#native-box-exchange-preview").click()
            expect(info).to_have_value(re.compile(r"Workshop.*[\s\S]*geänderte Boxnummern: 1\.[\s\S]*Noch nicht übernommen"),
                                       timeout=30000)
            expect(apply).to_be_enabled()
            page.locator("#studio-project-save").click()
            preview_save = evidence / "lighthouse-exchange-preview-only.studio.json"
            save_download("studio-project-download", preview_save)
            assert parse_studio_project(preview_save.read_text(encoding="utf-8")) == (story, raw)
            apply.click()
            expect(report).to_have_value(re.compile("Laufzonen-Daten für Workshop im Projekt übernommen"),
                                         timeout=30000)
            page.locator("#studio-project-save").click()
            saved = evidence / "lighthouse-exchange-edited.studio.json"
            save_download("studio-project-download", saved)
            new_story, native = parse_studio_project(saved.read_text(encoding="utf-8"))
            assert new_story == story
            validate(native)
            open_workshop(saved)
            page.locator("#native-box-exchange-export").click()
            downloaded = evidence / "workshop-downloaded.box"
            save_download("native-box-exchange-download", downloaded)
            assert downloaded.read_bytes() == resource.read_bytes()
            page.get_by_text("Spielbares SCUMM-ZIP erzeugen (experimentell)", exact=True).click()
            page.locator("#studio-scummc-path textarea, #studio-scummc-path input").fill(str(compiler))
            page.locator("#native-game-export-button").click()
            archive = evidence / "adventure.zip"
            save_download("native-game-export-file", archive)
            with ZipFile(archive) as bundle:
                assert bundle.read("story.json").decode("utf-8") == story
                validate(bundle.read("project.json").decode("utf-8"))
                for name in ("tentacle.000", "tentacle.001"):
                    destination = evidence / "game" / name
                    destination.parent.mkdir(exist_ok=True)
                    destination.write_bytes(bundle.read(name))
                hashes = {name: hashlib.sha256(bundle.read(name)).hexdigest()
                          for name in ("tentacle.000", "tentacle.001")}
            (evidence / "browser-walkbox-exchange.json").write_text(json.dumps(
                {"passed": True, "room": WORKSHOP, "left_x": 56, "scale": [80, 80, 240, 145],
                 "resource_sha256": hashlib.sha256(downloaded.read_bytes()).hexdigest(),
                 "linked_sha256": hashes}, indent=2) + "\n", encoding="utf-8")
        except Exception:
            page.screenshot(path=str(evidence / "browser-walkbox-exchange-failure.png"), full_page=True)
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    run(Path(os.environ["ADVENTURE_STUDIO_WALKBOX_EXCHANGE_EVIDENCE"]),
        Path(os.environ["ADVENTURE_STUDIO_SCUMMC"]),
        Path(os.environ["ADVENTURE_STUDIO_BOX_REFERENCE_ZIP"])
        if os.environ.get("ADVENTURE_STUDIO_BOX_REFERENCE_ZIP") else None)
