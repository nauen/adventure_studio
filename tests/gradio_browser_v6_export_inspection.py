"""Inspect a built and an uploaded Professor ZIP through the real Studio."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from gradio_browser_v6_costume_preload import download, select


def run(original_browser_output, rd_dump, output, mobile):
    output.mkdir(parents=True, exist_ok=True)
    reference = original_browser_output / "adventure.zip"
    known_sha = sha256(reference.read_bytes()).hexdigest()
    stock_costumes = {f"room-{int(p.parent.name.split('.')[1])}/COST-{int(p.suffix[1:])}.bin": p.read_bytes()
                     for p in rd_dump.glob("lfl.*/COST.*")}
    assert len(stock_costumes) == 5
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 390 if mobile else 1440, "height": 900}, accept_downloads=True)
        page.set_default_timeout(60000)
        expect.set_options(timeout=60000)
        for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
            page.route(f"https://{host}/**", lambda route: route.abort())

        def input_field(selector):
            return page.locator(f"#{selector} input, #{selector} textarea").first

        def inspect():
            page.locator("#native-export-inspect").click()

        try:
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            if not mobile:
                source = original_browser_output / "professor-live-archive.studio.json"
                page.locator("#studio-project-file input[type=file]").set_input_files(str(source))
                expect(input_field("story-change-report")).to_have_value("Gemeinsames Studio-Projekt geladen")
            native = page.get_by_role("tab", name="Native Interaktionsabläufe", exact=True)
            more = page.get_by_role("button", name="More tabs", exact=True)
            expect(native.or_(more).first).to_be_visible()
            if native.is_visible():
                native.click()
            else:
                more.click()
                page.get_by_role("button", name="Native Interaktionsabläufe", exact=True).click()
            expect(native).to_have_attribute("aria-selected", "true")
            source_widget = page.locator("#native-export-inspect-source")
            upload = source_widget.locator("input[type=file]")
            if mobile:
                upload.set_input_files(str(reference))
                expect(source_widget.get_by_text(reference.name, exact=False).first).to_be_visible()
            else:
                observed = output / "adventure.zip"
                download(page, "native-game-export-button", "native-game-export-file", observed)
                assert observed.read_bytes() == reference.read_bytes()

            inspect()
            message = input_field("native-export-inspect-status")
            expect(message).to_have_value(re.compile(r"adventure.zip: 5 Räume, 144 Ressourcen\."))
            select(page, "native-export-inspect-kind", "COST")
            option = page.locator("#native-export-inspect-entry").get_by_role("combobox")
            option.click()
            choices = page.locator("#native-export-inspect-entry").get_by_role("option")
            expect(choices).to_have_count(5)
            first = sorted(stock_costumes)[0]
            r, n = first.split("/")
            label = f"Raum {int(r.removeprefix('room-'))} · COST · ID {int(n.removeprefix('COST-').removesuffix('.bin'))}"
            page.locator("#native-export-inspect-entry").get_by_role("option", name=label, exact=True).click()
            chosen = output / "costume.bin"
            download(page, "native-export-inspect-one", "native-export-inspect-download", chosen)
            assert chosen.read_bytes() == stock_costumes[first]
            all_costumes = output / "costumes.zip"
            download(page, "native-export-inspect-zip", "native-export-inspect-download", all_costumes)
            with ZipFile(all_costumes) as resources:
                assert {name: resources.read(name) for name in resources.namelist()} == stock_costumes
            broken = output / "missing-index.zip"
            with ZipFile(reference) as exported, ZipFile(broken, "w") as fixture:
                fixture.writestr("tentacle.001", exported.read("tentacle.001"))
            if mobile:
                source_widget.get_by_role("button", name=re.compile("Clear", re.I)).click()
            upload.set_input_files(str(broken))
            expect(source_widget.get_by_text(broken.name, exact=False).first).to_be_visible()
            inspect()
            expect(message).to_have_value(re.compile(r"Kein Spielpaket geprüft: tentacle\.000"))
            expect(page.locator("#native-export-inspect-download a[download]")).to_have_count(0)
            assert sha256(reference.read_bytes()).hexdigest() == known_sha
            (output / "browser-v6-export-inspection.json").write_text(json.dumps({
                "export_sha256": known_sha, "selected_key": first,
                "selected_sha256": sha256(chosen.read_bytes()).hexdigest(),
                "batch_sha256": sha256(all_costumes.read_bytes()).hexdigest(),
                "costumes_byte_equal_to_rd": len(stock_costumes), "missing_index_diagnostic": True,
                "already_built_source": not mobile,
            }, indent=2) + "\n")
        except Exception:
            page.screenshot(path=str(output / "browser-failure.png"), timeout=10000)
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:4]), mobile=len(sys.argv) > 4)
