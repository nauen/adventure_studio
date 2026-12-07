"""Author a first-visit room preload normally and reopen the same project on mobile."""
from contextlib import suppress
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from playwright.sync_api import Error as BrowserError, expect, sync_playwright

from examples.build_station import EXAMPLE, author_project
from adventure_studio.scumm_project import DelayStep, RoomPreloadStep, parse_document
from test_v6_room_preload import HOTSPOT, LABEL, ROOM, TARGET, VERB


def run(output, from_desktop=None):
    output.mkdir(parents=True, exist_ok=True)
    mobile = from_desktop is not None
    original = output / "station-existing.studio.json"
    if not mobile:
        with TemporaryDirectory() as work:
            original.write_text(author_project(EXAMPLE.read_text(), Path(work)))
    evidence = {}
    with sync_playwright() as pw:
        expect.set_options(timeout=60000)
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 390 if mobile else 1440, "height": 900}, accept_downloads=True)
        page.set_default_timeout(60000)
        for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
            page.route(f"https://{host}/**", lambda route: route.abort())

        def select(element, text):
            wrapper = page.locator(f"#{element}")
            field = wrapper.get_by_role("combobox")
            if field.input_value() != text:
                field.click()
                wrapper.get_by_role("option", name=text, exact=True).click()
            expect(field).to_have_value(text)

        def open_project(path):
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            expect(page.locator("#story-change-report textarea")).to_have_value("Gemeinsames Studio-Projekt geladen")
            native = page.get_by_role("tab", name="Native Interaktionsabläufe", exact=True)
            if mobile:
                page.get_by_role("button", name="More tabs", exact=True).click()
                page.get_by_role("button", name="Native Interaktionsabläufe", exact=True).click()
            else:
                native.click()
            expect(native).to_have_attribute("aria-selected", "true")
            expect(page.locator("#native-project-report textarea, #native-project-report input")).to_have_value(
                re.compile("Story, Actors, Costumes und Interaktionen gemeinsam geladen"))
            select("native-room", ROOM)
            expect(page.locator("#native-hotspot [role=combobox]")).to_have_value("AlarmPanel")

        def download(button, widget, path):
            anchor = page.locator(f"#{widget} a[download]").first
            old = anchor.get_attribute("href") if anchor.count() else None
            page.locator(f"#{button}").click()
            page.wait_for_function(
                "([selector,old]) => { const link=document.querySelector(selector); "
                "return link && link.getAttribute('href') !== old; }",
                arg=[f"#{widget} a[download]", old], timeout=240000)
            with page.expect_download() as downloaded:
                anchor.click()
            downloaded.value.save_as(str(path))

        def named_step(text):
            expect(page.locator("#native-action-steps textarea, #native-action-steps input")).to_have_value(
                re.compile(re.escape(text)))

        def capture(path, case):
            open_project(path)
            select("native-condition-sequence", f"{ROOM} / {HOTSPOT} / {VERB} [sonst/immer]")
            named_step("1. Warten: 1 s")
            if case == "prepared":
                named_step(f"2. {LABEL}: {TARGET}")
            if mobile:
                download("studio-project-save", "studio-project-download", output / path.name)
                assert path.read_bytes() == (output / path.name).read_bytes()
            archive = output / f"{case}.zip"
            download("native-game-export-button", "native-game-export-file", archive)
            if mobile:
                assert archive.read_bytes() == (from_desktop / archive.name).read_bytes()
            with ZipFile(archive) as linked:
                doc = parse_document(linked.read("project.json").decode())
                sequence, = (seq for seq in doc.interaction_sequences if
                             (seq.room, seq.hotspot_id, seq.verb) == (ROOM, HOTSPOT, VERB))
                wanted = (DelayStep(1), RoomPreloadStep(TARGET)) if case == "prepared" else (DelayStep(1),)
                assert sequence.steps == wanted
                hashes = {name: sha256(linked.read(name)).hexdigest()
                          for name in ("project.json", "tentacle.000", "tentacle.001")}
            evidence[case] = {"project_sha256": sha256(path.read_bytes()).hexdigest(),
                              "archive_sha256": sha256(archive.read_bytes()).hexdigest(), "linked_sha256": hashes}

        try:
            if mobile:
                capture(from_desktop / "prepared.studio.json", "prepared")
            else:
                open_project(original)
                select("native-hotspot", HOTSPOT)
                select("native-action-verb", VERB)
                select("native-action-kind", "Warten")
                duration = page.locator("#native-action-amount input")
                expect(duration).to_be_visible()
                duration.fill("1")
                duration.press("Tab")
                page.locator("#native-action-add").click()
                named_step("1. Warten: 1 s")
                cold = output / "cold.studio.json"
                download("studio-project-save", "studio-project-download", cold)
                capture(cold, "cold")
                select("native-hotspot", HOTSPOT)
                select("native-action-verb", VERB)
                select("native-action-kind", LABEL)
                expect(page.get_by_text("Raum zum Vorladen", exact=True)).to_be_visible()
                select("native-action-target", f"Raum: {TARGET}")
                page.locator("#native-action-add").click()
                named_step(f"2. {LABEL}: {TARGET}")
                prepared = output / "prepared.studio.json"
                download("studio-project-save", "studio-project-download", prepared)
                capture(prepared, "prepared")
                def without_preload(project):
                    native = project.get("native", project)
                    sequence, = (seq for seq in native["interaction_sequences"] if
                                 (seq["room"], seq["hotspot_id"], seq["verb"]) == (ROOM, HOTSPOT, VERB))
                    removed = sequence["steps"].pop()
                    assert removed == {"type": "preload_room", "room": TARGET}
                    return project

                assert without_preload(json.loads(prepared.read_text())) == json.loads(cold.read_text())
                with ZipFile(output / "prepared.zip") as left, ZipFile(output / "cold.zip") as right:
                    assert without_preload(json.loads(left.read("project.json"))) == json.loads(right.read("project.json"))
            (output / "browser-v6-room-preload.json").write_text(json.dumps(evidence, indent=2) + "\n")
        except Exception:
            with suppress(BrowserError):
                page.screenshot(path=str(output / "room-preload-browser-failure.png"), timeout=10000)
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]) if len(sys.argv) > 2 else None)
