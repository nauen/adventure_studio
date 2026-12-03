"""Start with a true author-supplied TTF and build a v6 native playable font."""
from dataclasses import replace
from hashlib import sha256
import json
import os
from pathlib import Path
import re
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_native_charset import parse_scummc_charset
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project


def run(source, typeface, compiler, evidence):
    evidence.mkdir(parents=True, exist_ok=True)
    story, raw = parse_studio_project(source.read_text(encoding="utf-8"))
    before = parse_document(raw)
    assert before.custom_charset is None
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
        status = page.locator("#native-project-report textarea, #native-project-report input")
        picked = page.locator("#native-char-assigned textarea, #native-char-assigned input")
        edition = page.get_by_text("Spielbares SCUMM-ZIP erzeugen (experimentell)", exact=True)
        compiler_input = page.locator("#studio-scummc-path textarea, #studio-scummc-path input")

        def open_project(path):
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            page.get_by_role("tab", name="Native Interaktionsabläufe").click()
            expect(status).to_have_value(re.compile("Story, Actors, Costumes und Interaktionen gemeinsam geladen"),
                                         timeout=60000)

        def set_compiler():
            if not compiler_input.is_visible():
                edition.click()
            compiler_input.fill(str(compiler))

        def download(button, widget, path):
            page.locator(button).click()
            link = page.locator(widget + " a[download]").first
            expect(link).to_be_visible(timeout=180000)
            with page.expect_download(timeout=60000) as artifact:
                link.click()
            artifact.value.save_as(str(path))

        def find_native_font_settings():
            page.get_by_text("Eigene SCUMM-Schrift prüfen (.char)", exact=True).click()

        try:
            open_project(source)
            set_compiler()
            page.get_by_text("TTF/OTF in eine SCUMM-Spielschrift wandeln", exact=True).click()
            page.locator("#native-ttf-source input[type=file]").set_input_files(str(typeface))
            adopt = page.locator("#native-ttf-adopt")
            expect(adopt).to_be_disabled()
            page.locator("#native-ttf-preview").click()
            preview_text = page.locator("#native-ttf-status textarea, #native-ttf-status input")
            expect(preview_text).to_have_value(
                re.compile(r"Native CHAR-Datei erstellt: .* Noch nicht zugewiesen\."), timeout=60000)
            expect(page.locator("#native-ttf-image img").first).to_be_visible(timeout=30000)
            page.locator("#native-ttf-image img").first.screenshot(path=str(evidence / "scalable-font-preview.png"))
            adopt.click()
            expect(preview_text).to_have_value(
                "Spielschrift zugewiesen. Das gemeinsame Studio-Projekt jetzt speichern.", timeout=30000)

            saved = evidence / "lighthouse-scalable-font.studio.json"
            download("#studio-project-save", "#studio-project-download", saved)
            authored_story, authored_native = parse_studio_project(saved.read_text(encoding="utf-8"))
            assert authored_story == story
            checked = parse_document(authored_native)
            assert replace(checked, custom_charset=None) == before
            assert checked.custom_charset is not None and not checked.custom_charset.special_mapping
            selected = checked.custom_charset.char_bytes
            actual_font = parse_scummc_charset(selected)
            assert len(actual_font.glyphs) >= 127 and any(actual_font.glyphs[ord("A")].pixels)
            digest = sha256(selected).hexdigest()
            (evidence / "custom-lighthouse.char").write_bytes(selected)
            open_project(saved)
            find_native_font_settings()
            expect(picked).to_have_value(re.compile("Eigene Spielschrift zugewiesen.*" + digest[:12]), timeout=30000)
            set_compiler()
            linked = evidence / "adventure.zip"
            download("#native-game-export-button", "#native-game-export-file", linked)
            with ZipFile(linked) as game:
                assert parse_document(game.read("project.json").decode()) == checked
                assert selected in bytes(value ^ 0x69 for value in game.read("tentacle.001"))
                hashes = {name: sha256(game.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
            page.locator("#native-char-remove").click()
            expect(picked).to_have_value(re.compile("Keine eigene Schrift zugewiesen"), timeout=30000)
            cleared = evidence / "lighthouse-standard-font.studio.json"
            download("#studio-project-save", "#studio-project-download", cleared)
            _, cleared_native = parse_studio_project(cleared.read_text(encoding="utf-8"))
            assert parse_document(cleared_native) == before
            (evidence / "browser-char-assignment.json").write_text(json.dumps({
                "passed": True, "source_typeface_sha256": sha256(typeface.read_bytes()).hexdigest(),
                "char_sha256": digest, "linked_sha256": hashes, "removed_without_other_changes": True,
            }, indent=2) + "\n")
        except Exception:
            page.screenshot(path=str(evidence / "browser-scalable-font-failure.png"), full_page=True)
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    run(*(Path(os.environ[k]) for k in ("ADVENTURE_STUDIO_CHAR_PROJECT", "ADVENTURE_STUDIO_CHOSEN_TTF",
                                         "ADVENTURE_STUDIO_SCUMMC", "ADVENTURE_STUDIO_CHAR_EVIDENCE")))
