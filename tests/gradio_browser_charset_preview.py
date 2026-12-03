"""Review a real ScummC glyph table via the regular Studio in Chrome."""
from hashlib import sha256
import json
import os
import re
from pathlib import Path
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_native_charset import parse_scummc_charset


def run(linked: Path, evidence: Path):
    evidence.mkdir(parents=True, exist_ok=True)
    with ZipFile(linked) as bundle:
        native = bytes(byte ^ 0x69 for byte in bundle.read("tentacle.001"))
    candidates = []
    pos = 0
    while (pos := native.find(b"CHAR", pos)) >= 0:
        size = int.from_bytes(native[pos + 4:pos + 8], "big")
        if 33 <= size <= len(native) - pos:
            candidate = native[pos:pos + size]
            try:
                font = parse_scummc_charset(candidate)
            except ValueError:
                pass
            else:
                if all(code < len(font.glyphs) and font.glyphs[code] is not None
                       and any(font.glyphs[code].pixels) for code in (65, 128)):
                    candidates.append(candidate)
        pos += 4
    assert candidates, "The reference export must contain an actual CHAR with the two test slots"
    source = evidence / "lighthouse-extracted.char"
    source.write_bytes(candidates[0])
    catalog = evidence / "language-catalog.json"
    catalog.write_text(json.dumps({"format_version": 1, "source_language": "de", "languages": ["de"],
                                   "lines": [{"id": "test.label", "translations": {"de": "Aä"}}]},
                                  ensure_ascii=False), encoding="utf-8")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        try:
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.get_by_role("tab", name="Native Interaktionsabläufe").click()
            page.get_by_text("Eigene SCUMM-Schrift prüfen (.char)", exact=True).click()
            page.locator("#native-char-source input[type=file]").set_input_files(str(source))
            page.locator("#native-localization-catalog input[type=file]").set_input_files(str(catalog))
            trigger = page.get_by_role("button", name="Schriftvorschau anzeigen")
            status = page.locator("#native-char-status input, #native-char-status textarea")
            trigger.click()
            expect(status).to_have_value(re.compile(r"Vorschau: .*1 mit Prüfbedarf"), timeout=30000)
            expect(page.locator("#native-char-image img").first).to_be_visible(timeout=30000)
            coverage = page.locator("#native-char-coverage")
            def status_cell(row):
                return coverage.get_by_test_id(f"cell-{row}-4").locator("span[data-editable]")

            expect(status_cell(1)).to_have_text("Zuordnung fehlt", timeout=30000)
            mapping = page.locator("#native-char-mapping input, #native-char-mapping textarea")
            mapping.fill('{"ä": 228}')
            trigger.click()
            expect(status_cell(1)).to_have_text("Slot stimmt nicht", timeout=30000)
            mapping.fill('{"ä": 128}')
            trigger.click()
            expect(status).to_have_value(re.compile(r"Vorschau: .*0 mit Prüfbedarf"), timeout=30000)
            expect(status_cell(0)).to_have_text("vorhanden")
            expect(status_cell(1)).to_have_text("vorhanden")
            coverage.screenshot(path=str(evidence / "glyph-coverage.png"))
            page.locator("#native-char-image img").first.screenshot(path=str(evidence / "glyph-preview.png"))
            assert source.read_bytes() == candidates[0]
            (evidence / "browser-char-preview.json").write_text(json.dumps(
                {"passed": True, "readonly": True, "char_sha256": sha256(candidates[0]).hexdigest(),
                 "catalog_characters": 2, "wrong_mapping_detected": True}, indent=2) + "\n")
        except Exception:
            page.screenshot(path=str(evidence / "browser-char-preview-failure.png"), full_page=True)
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    run(Path(os.environ["ADVENTURE_STUDIO_CHAR_REFERENCE"]), Path(os.environ["ADVENTURE_STUDIO_CHAR_EVIDENCE"]))
