"""Assign a distinct v6 font, save/reopen, then link in the normal Studio."""

from dataclasses import replace
from hashlib import sha256
import json
import os
from pathlib import Path
import re
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.localization import CharsetPlan
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_native_charset_assignment import NativeCharsetAssignment, verify_custom_charset_for_export
from adventure_studio.studio_project import parse_studio_project


def source_font(linked):
    # A true ScummC-generated 16-pixel font, distinct from the Lighthouse
    # dialog font in the accepted baseline. Extract only a test input asset.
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
            verify_custom_charset_for_export(NativeCharsetAssignment(candidate, ()), CharsetPlan(()))
        except ValueError:
            continue
        if model.height == 16:
            return candidate
    raise AssertionError("The reference game must contain a distinct 16-pixel SCUMM font")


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
            hashes = None
            if compiler is not None:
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
                "passed": True, "exported": hashes is not None, "char_sha256": digest, "linked_sha256": hashes,
                "removed_without_other_changes": True}, indent=2) + "\n")
        except Exception:
            page.screenshot(path=str(evidence / "browser-char-assignment-failure.png"), full_page=True)
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    run(Path(os.environ["ADVENTURE_STUDIO_CHAR_PROJECT"]), Path(os.environ["ADVENTURE_STUDIO_CHAR_REFERENCE"]),
        None, Path(os.environ["ADVENTURE_STUDIO_CHAR_EVIDENCE"]))
