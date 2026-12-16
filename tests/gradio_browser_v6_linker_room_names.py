"""Normal Studio can embed and read real v6 room labels without guessed names."""
import json
from hashlib import sha256
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_export_inspection import inspect_export
from adventure_studio.scumm_binary import parse_chunks
from examples.build_station import EXAMPLE, author_project
from gradio_browser_v6_costume_preload import download, select

ROOMS = {1:"Reactor", 2:"ResRoom", 3:"Control", 4:"Service", 5:"Airlock"}


def index_chunks(data):
    decoded = bytes(n ^ 0x69 for n in data)
    return {tag.tag: decoded[tag.offset:tag.end] for tag in parse_chunks(decoded)}


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    source = output / "station.studio.json"
    with TemporaryDirectory() as work:
        source.write_text(author_project(EXAMPLE.read_text(), Path(work)))
    original = output / "normal.zip"
    proof = {}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = None
        try:
            for width in (1440, 430):
                page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
                page.set_default_timeout(60000)
                expect.set_options(timeout=60000)
                for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                    page.route(f"https://{host}/**", lambda route: route.abort())
                page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
                page.locator("#studio-project-file input[type=file]").set_input_files(str(source))
                expect(page.locator("#story-change-report textarea")).to_have_value("Gemeinsames Studio-Projekt geladen")
                native = page.get_by_role("tab", name="Native Interaktionsabläufe", exact=True)
                more = page.get_by_role("button", name="More tabs", exact=True)
                expect(native.or_(more).first).to_be_visible()
                if native.is_visible():
                    native.click()
                else:
                    more.click()
                    page.get_by_role("button", name="Native Interaktionsabläufe", exact=True).click()
                expect(native).to_have_attribute("aria-selected", "true")
                option = page.locator("#native-export-write-room-names input[type=checkbox]")
                expect(option).not_to_be_checked()
                if width == 1440:
                    download(page, "native-game-export-button", "native-game-export-file", original)
                    assert all(row.room_name is None for row in inspect_export(original))
                named = output / f"named-{width}.zip"
                option.check()
                download(page, "native-game-export-button", "native-game-export-file", named)
                assert {r.room:r.room_name for r in inspect_export(named)} == ROOMS
                page.locator("#native-export-inspect").click()
                select(page, "native-export-inspect-room", "Raum 4 (Service)")
                select(page, "native-export-inspect-kind", "SOUN")
                select(page, "native-export-inspect-entry", "Raum 4 (Service) · SOUN · ID 1")
                audio = output / f"service-sound-{width}.bin"
                download(page, "native-export-inspect-one", "native-export-inspect-download", audio)
                expected = next(row.data for row in inspect_export(named) if row.key == "room-4/SOUN-1")
                assert audio.read_bytes() == expected
                # Opening a metadata-free existing package must make the
                # previous embedded names disappear from the same inspector.
                uploader = page.locator("#native-export-inspect-source")
                uploader.locator("input[type=file]").set_input_files(str(original))
                expect(uploader.get_by_text(original.name, exact=False).first).to_be_visible()
                page.locator("#native-export-inspect").click()
                select(page, "native-export-inspect-room", "Raum 4")
                proof[str(width)] = sha256(named.read_bytes()).hexdigest()
                page.context.close()
        except Exception:
            if page:
                page.screenshot(path=str(output / "chrome-at-failure.png"), timeout=10000)
            raise
        finally:
            browser.close()
    assert proof["1440"] == proof["430"]
    with ZipFile(original) as a, ZipFile(output / "named-430.zip") as b:
        ai, bi = (index_chunks(z.read("tentacle.000")) for z in (a, b))
        assert ai.keys() == bi.keys() and [key for key in ai if ai[key] != bi[key]] == ["RNAM"]
        assert a.read("tentacle.001") == b.read("tentacle.001")
    (output / "browser-room-names.json").write_text(json.dumps({
        "passed": True, "rooms": ROOMS, "changed_index_chunks": ["RNAM"],
        "named_export_sha256": proof["430"],
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
