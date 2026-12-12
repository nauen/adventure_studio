"""Recover and reuse one native room's walkbox bundle in regular Studio."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_walkbox_exchange import apply_room_walkbox_exchange, preview_room_walkbox_exchange
from gradio_browser_v6_costume_preload import download, open_project, select
from scripts.probe_linked_walkbox_reuse import BASELINE, COMPLETE


def run(evidence, output):
    output.mkdir(parents=True, exist_ok=True)
    package, original, saved, rebuilt = (
        output / name for name in ("station.zip", "station.studio.json", "with-walkboxes.studio.json", "reimported.zip")
    )
    with ZipFile(evidence) as archive:
        package.write_bytes(archive.read("recorded-baseline.zip"))
        original.write_bytes(archive.read("station.studio.json"))
    digest = lambda p: sha256(p.read_bytes()).hexdigest()
    assert digest(package) == BASELINE
    story, raw = parse_studio_project(original.read_text())
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, start in ((1440, original), (430, saved)):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, start, width == 430)
                page.locator("#native-export-inspect-source input[type=file]").set_input_files(str(package))
                page.locator("#native-export-inspect").click()
                expect(page.locator("#native-export-inspect-status textarea")).to_have_value(re.compile(r"station.zip: 5 Räume"))
                button, widget = "native-export-room-box-save", "native-export-room-box-file"
                link = page.locator(f"#{widget} a[download]")
                select(page, "native-export-inspect-room", "Raum 3")
                expect(page.locator(f"#{button}")).to_be_enabled()
                bundle = output / f"service-{width}.box"
                download(page, button, widget, bundle)
                assert digest(bundle) == COMPLETE
                select(page, "native-export-inspect-room", "Raum 1")
                expect(page.locator(f"#{button}")).to_be_disabled()
                expect(link).to_have_count(0)
                expect(page.locator("#native-export-room-box-note")).to_contain_text("Keine direkt importierbare Boxdatei")
                exchange = page.locator("#native-box-exchange-file")
                if not exchange.is_visible():
                    page.get_by_text("Laufzonen-Dateien austauschen", exact=True).click()
                expect(exchange).to_be_visible()
                if width == 1440:
                    exchange.locator("input[type=file]").set_input_files(str(bundle))
                    page.locator("#native-box-exchange-preview").click()
                    info = page.locator("#native-box-exchange-info textarea, #native-box-exchange-info input")
                    expect(info).to_have_value(re.compile("Service · BOXD"))
                    apply = page.locator("#native-box-exchange-apply")
                    expect(apply).to_be_enabled()
                    apply.click()
                    expect(page.locator("#native-project-report :is(textarea,input)").first).to_have_value(
                        "Laufzonen-Daten für Service im Projekt übernommen.")
                    download(page, "studio-project-save", "studio-project-download", saved)
                    actual_story, actual_raw = parse_studio_project(saved.read_text())
                    preview = preview_room_walkbox_exchange(raw, "Service", bundle.read_bytes())
                    assert actual_story == story
                    assert parse_document(actual_raw) == parse_document(apply_room_walkbox_exchange(raw, "Service", preview))
                else:
                    reopened = output / "service-reopened.box"
                    download(page, "native-box-exchange-export", "native-box-exchange-download", reopened)
                    assert digest(reopened) == COMPLETE
                    download(page, "native-game-export-button", "native-game-export-file", rebuilt)
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                (output / f"chrome-{width}-aria.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.context.close()
        browser.close()
    assert digest(package) == BASELINE
    with ZipFile(package) as before, ZipFile(rebuilt) as after:
        matches = {name: before.read(name) == after.read(name) for name in ("tentacle.000", "tentacle.001")}
    (output / "walkbox-studio.json").write_text(json.dumps({
        "reopen_width": 430, "linked_unchanged": matches, "bundle_sha256": COMPLETE,
        "package_sha256": BASELINE, "rebuilt_sha256": digest(rebuilt),
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
