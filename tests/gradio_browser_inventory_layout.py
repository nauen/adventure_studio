"""Change the classic HUD grid in Studio; keep the exact saved and native exports."""
import json
from hashlib import sha256
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_inventory_paging_demo import build_inventory_paging_demo
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import compose_story_project
from examples.build_lighthouse import EXAMPLE, author_project

NATIVE_TAB = "Native Interaktionsabläufe"


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as work:
        source = output / "lighthouse-input.studio.json"
        source.write_text(author_project(EXAMPLE.read_text(), Path(work)))
        paging = build_inventory_paging_demo(Path(work) / "paging") / "project.json"
        paging_source = output / "paging-input.json"
        paging_source.write_bytes(paging.read_bytes())
    proof = {}
    expect.set_options(timeout=60000)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = None

        def tab(name, mobile=False):
            if mobile:
                page.get_by_role("button", name="More tabs", exact=True).click()
                page.get_by_role("button", name=name, exact=True).click()
            else:
                page.get_by_role("tab", name=name, exact=True).click()

        def open_project(path, mobile=False, native=False):
            nonlocal page
            if page:
                page.context.close()
            page = browser.new_page(viewport={"width": 390 if mobile else 1440, "height": 900},
                                    accept_downloads=True)
            page.route("https://fonts.googleapis.com/**", lambda route: route.abort())
            page.route("https://fonts.gstatic.com/**", lambda route: route.abort())
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            if native:
                tab(NATIVE_TAB)
                page.locator("#native-project-file input[type=file]").set_input_files(str(path))
                expect(page.locator("#native-project-report textarea, #native-project-report input")
                       ).to_have_value("Natives Projekt geladen und validiert")
            else:
                page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
                expect(page.locator("#story-change-report textarea")).to_have_value("Gemeinsames Studio-Projekt geladen")
            tab("Gegenstände", mobile)

        def preview(columns, rows):
            slots = page.locator("#inventory-layout-preview .inventory-layout-slot")
            expect(slots).to_have_count(columns * rows)
            expect(page.get_by_role("img", name=f"{columns} Spalten, {rows} Zeilen; {columns * rows} sichtbare Plätze")
                   ).to_be_visible()

        def change(columns, rows=2):
            for name, value in (("columns", columns), ("rows", rows)):
                control = page.locator(f"#inventory-{name}")
                field = control.locator("input").first
                expect(field).to_be_enabled()
                if field.input_value() != str(value):
                    field.click()
                    control.get_by_role("option", name=str(value), exact=True).click()
            preview(columns, rows)
            page.locator("#inventory-layout-save").click()
            expect(page.locator("#inventory-layout-report")).to_have_text(f"Gespeichertes Raster: {columns} × {rows}")

        def download(button, wrapper, file):
            page.locator(f"#{button}").click()
            link = page.locator(f"#{wrapper} a[download]").first
            expect(link).to_be_visible(timeout=240000)
            with page.expect_download() as downloaded:
                link.click()
            downloaded.value.save_as(str(file))

        def export(name, expected):
            tab(NATIVE_TAB)
            destination = output / f"{name}.zip"
            download("native-game-export-button", "native-game-export-file", destination)
            with ZipFile(destination) as bundle:
                assert parse_document(bundle.read("project.json").decode()) == expected
                proof[name] = {f: sha256(bundle.read(f)).hexdigest() for f in ("tentacle.000", "tentacle.001")}
            return destination

        try:
            open_project(source)
            preview(4, 2)
            change(2)
            saved = output / "lighthouse-compact.studio.json"
            download("studio-project-save", "studio-project-download", saved)
            story, raw = parse_studio_project(saved.read_text())
            expected = parse_document(compose_story_project(story, raw))
            assert expected.inventory_layout == (2, 2)
            assert story == parse_studio_project(source.read_text())[0]
            open_project(saved, mobile=True)
            preview(2, 2)
            expect(page.locator("#inventory-rows input")).to_have_value("2")
            expect(page.locator("#inventory-columns input")).to_have_value("2")
            open_project(saved)
            preview(2, 2)
            export("lighthouse-compact", expected)
            open_project(source)
            preview(4, 2)
            legacy_story, legacy_raw = parse_studio_project(source.read_text())
            export("lighthouse-classic", parse_document(compose_story_project(legacy_story, legacy_raw)))

            # The existing compact native probe isolates icon paging and exact click dispatch.
            open_project(paging_source, native=True)
            preview(4, 2)
            change(2)
            from dataclasses import replace
            export("paging-compact", replace(parse_document(paging_source.read_text()), inventory_layout=(2, 2)))
            (output / "browser-inventory-layout.json").write_text(json.dumps(proof, indent=2) + "\n")
        except Exception:
            if page:
                page.screenshot(path=str(output / "chrome-at-failure.png"), timeout=10000)
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    run(Path(sys.argv[1]))
