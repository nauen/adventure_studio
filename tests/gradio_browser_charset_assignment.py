"""Assign a distinct v6 font, save/reopen, then link in the normal Studio."""

from dataclasses import replace
from hashlib import sha256
import json
import os
from pathlib import Path
import re
from struct import pack
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.localization import CharsetPlan
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_native_charset_assignment import NativeCharsetAssignment, verify_custom_charset_for_export
from adventure_studio.studio_project import parse_studio_project


def _slanted_test_font(template):
    # This is the source asset the author chooses. Derive a visible, valid
    # alternate by gently slanting printable Latin glyphs before upload.
    # No project JSON or linked game is edited to construct the evidence.
    records = bytearray()
    offsets = []
    depth = template.bits_per_pixel
    offset_base = 4 + 4 * len(template.glyphs)
    for code, glyph in enumerate(template.glyphs):
        if glyph is None:
            offsets.append(0)
            continue
        offsets.append(offset_base + len(records))
        tilt = 2 if 33 <= code <= 126 and glyph.width <= 253 else 0
        width = glyph.width + tilt
        records.extend(pack("<BBbb", width, glyph.height, glyph.x_offset, glyph.y_offset))
        tiles = bytearray(width * glyph.height)
        for row in range(glyph.height):
            shift = (tilt * (glyph.height - row - 1)) // max(1, glyph.height - 1)
            offset = row * width + shift
            tiles[offset:offset + glyph.width] = glyph.pixels[row * glyph.width:(row + 1) * glyph.width]
        image = bytearray((len(tiles) * depth + 7) // 8)
        for i, index in enumerate(tiles):
            bit = i * depth
            image[bit // 8] |= index << (8 - depth - bit % 8)
        records.extend(image)
    body = (bytes(template.palette) + pack("<BBH", depth, template.height, len(offsets))
            + b"".join(pack("<I", off) for off in offsets) + records)
    payload = pack("<IH", len(body) - 9, 0x0363) + body
    return pack(">4sI", b"CHAR", 8 + len(payload)) + payload


def source_font(linked):
    # The 16px stock font from the first fixture was already the live caption
    # font, so the exact native comparison could not show any pixel change.
    # Choose the true 10px alternate and make visibly distinct source glyphs.
    with ZipFile(linked) as bundle:
        linked_native = bytes(value ^ 0x69 for value in bundle.read("tentacle.001"))
    from adventure_studio.scumm_native_charset import parse_scummc_charset
    pos = 0
    while (pos := linked_native.find(b"CHAR", pos)) >= 0:
        length = int.from_bytes(linked_native[pos + 4:pos + 8], "big")
        candidate = linked_native[pos:pos + length]
        pos += 4
        try:
            model = parse_scummc_charset(candidate)
            if model.height != 10:
                continue
            authored = _slanted_test_font(model)
            verify_custom_charset_for_export(NativeCharsetAssignment(authored, ()), CharsetPlan(()))
        except ValueError:
            continue
        if authored not in linked_native:
            return authored
    raise AssertionError("The reference must contain a usable alternate SCUMM font")

def run(source, font_reference, compiler, evidence):
    evidence.mkdir(parents=True, exist_ok=True)
    story, raw = parse_studio_project(source.read_text(encoding="utf-8"))
    before = parse_document(raw)
    assert before.custom_charset is None
    char = source_font(font_reference)
    font_path = evidence / "custom-lighthouse.char"
    font_path.write_bytes(char)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
        status = page.locator("#native-project-report textarea, #native-project-report input")
        picked = page.locator("#native-char-assigned textarea, #native-char-assigned input")
        def open_studio(path):
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            page.get_by_role("tab", name="Native Interaktionsabläufe").click()
            expect(status).to_have_value(re.compile("Story, Actors, Costumes und Interaktionen gemeinsam geladen"),
                                         timeout=60000)
        def panel():
            page.get_by_text("Eigene SCUMM-Schrift prüfen (.char)", exact=True).click()
        def download(button, widget, path):
            page.locator(button).click()
            link = page.locator(widget + " a[download]").first
            expect(link).to_be_visible(timeout=180000)
            with page.expect_download(timeout=60000) as artifact:
                link.click()
            artifact.value.save_as(str(path))
        try:
            open_studio(source)
            panel()
            expect(picked).to_have_value(re.compile("Keine eigene Schrift zugewiesen"), timeout=30000)
            page.locator("#native-char-source input[type=file]").set_input_files(str(font_path))
            page.locator("#native-char-preview").click()
            expect(page.locator("#native-char-status textarea, #native-char-status input")).to_have_value(
                re.compile("Vorschau: .*nicht übernommen"), timeout=30000)
            page.locator("#native-char-apply").click()
            digest = sha256(char).hexdigest()
            expect(picked).to_have_value(re.compile("Eigene Spielschrift zugewiesen.*" + digest[:12]), timeout=30000)
            output = evidence / "lighthouse-custom-font.studio.json"
            download("#studio-project-save", "#studio-project-download", output)
            new_story, resulting = parse_studio_project(output.read_text(encoding="utf-8"))
            assert new_story == story
            checked = parse_document(resulting)
            assert checked.custom_charset == NativeCharsetAssignment(char, ())
            assert replace(checked, custom_charset=None) == before
            open_studio(output)
            panel()
            expect(picked).to_have_value(re.compile("Eigene Spielschrift zugewiesen.*" + digest[:12]), timeout=30000)
            picked.screenshot(path=str(evidence / "assigned-char.png"))
            page.get_by_text("Spielbares SCUMM-ZIP erzeugen (experimentell)", exact=True).click()
            page.locator("#studio-scummc-path textarea, #studio-scummc-path input").fill(str(compiler))
            linked = evidence / "adventure.zip"
            download("#native-game-export-button", "#native-game-export-file", linked)
            with ZipFile(linked) as game:
                assert parse_document(game.read("project.json").decode()) == checked
                assert char in bytes(value ^ 0x69 for value in game.read("tentacle.001"))
                hashes = {name: sha256(game.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
            page.locator("#native-char-remove").click()
            expect(picked).to_have_value(re.compile("Keine eigene Schrift zugewiesen"), timeout=30000)
            cleared = evidence / "lighthouse-standard-font.studio.json"
            download("#studio-project-save", "#studio-project-download", cleared)
            _, cleared_native = parse_studio_project(cleared.read_text(encoding="utf-8"))
            assert parse_document(cleared_native) == before
            (evidence / "browser-char-assignment.json").write_text(json.dumps({
                "passed": True, "char_sha256": digest, "linked_sha256": hashes,
                "removed_without_other_changes": True}, indent=2) + "\n")
        except Exception:
            page.screenshot(path=str(evidence / "browser-char-assignment-failure.png"), full_page=True)
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    run(*(Path(os.environ[k]) for k in ("ADVENTURE_STUDIO_CHAR_PROJECT", "ADVENTURE_STUDIO_CHAR_REFERENCE",
                                         "ADVENTURE_STUDIO_SCUMMC", "ADVENTURE_STUDIO_CHAR_EVIDENCE")))
