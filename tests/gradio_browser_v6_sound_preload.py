"""Save a normal Studio sound start with and without a separate preload."""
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
from adventure_studio.scumm_project import SoundEffectStep, parse_document
from adventure_studio.scumm_voc_fixture import original_voc_effect
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import import_room_sound
from test_v6_sound_preload import KIND, SOUND


def run(output, from_desktop=None):
    output.mkdir(parents=True, exist_ok=True)
    mobile = from_desktop is not None
    original = output / "station-existing.studio.json"
    if not mobile:
        with TemporaryDirectory() as work:
            folder = Path(work)
            story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), folder))
            sound = folder / "test-tone.voc"
            sound.write_bytes(original_voc_effect(frequency=1250, duration_ms=1500))
            original.write_text(canonical_studio_project(story, import_room_sound(
                raw, "Service", SOUND, str(sound))), encoding="utf-8")

    evidence = {}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 390 if mobile else 1440, "height": 900}, accept_downloads=True)
        page.set_default_timeout(60000)
        for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
            page.route(f"https://{host}/**", lambda route: route.abort())

        def select(control, label):
            wrapper = page.locator(f"#{control}")
            field = wrapper.get_by_role("combobox")
            if field.input_value() != label:
                field.click()
                option = wrapper.get_by_role("option", name=label, exact=True)
                expect(option).to_be_visible()
                option.click()
            expect(field).to_have_value(label)

        def open_project(path):
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            expect(page.locator("#story-change-report textarea")).to_have_value("Gemeinsames Studio-Projekt geladen",
                                                                               timeout=60000)
            if mobile:
                page.get_by_role("button", name="More tabs", exact=True).click()
                page.get_by_role("button", name="Native Interaktionsabläufe", exact=True).click()
            else:
                page.get_by_role("tab", name="Native Interaktionsabläufe", exact=True).click()
            expect(page.get_by_role("tab", name="Native Interaktionsabläufe", exact=True)).to_have_attribute("aria-selected", "true")
            expect(page.locator("#native-project-report textarea, #native-project-report input")).to_have_value(
                re.compile("Story, Actors, Costumes und Interaktionen gemeinsam geladen"), timeout=60000)
            select("native-room", "Service")
            # The room text changes before the server replaces the Control
            # hotspot options. Wait for the default Service object.
            expect(page.locator("#native-hotspot [role=combobox]")).to_have_value("AlarmPanel", timeout=60000)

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

        def step(expected):
            index = 2 if expected == "vorladen" else 1
            expect(page.locator("#native-action-steps textarea, #native-action-steps input")).to_have_value(
                re.compile(rf"{index}\. Sound {SOUND}: {expected}"), timeout=60000)

        def author(hotspot, kind, expected):
            select("native-hotspot", hotspot)
            select("native-action-verb", "Pull")
            select("native-action-kind", kind)
            expect(page.get_by_text("Ton in diesem Raum", exact=True)).to_be_visible()
            select("native-action-target", f"Sound: {SOUND}")
            page.locator("#native-action-add").click()
            step(expected)

        def capture(path, label):
            warmed = label == "preload"
            open_project(path)
            select("native-condition-sequence", "Service / StatusPanel / Pull [sonst/immer]")
            step("starten")
            if warmed:
                select("native-condition-sequence", "Service / AlarmPanel / Pull [sonst/immer]")
                step("vorladen")
            if mobile:
                mobile_saved = output / "preload.studio.json"
                download("studio-project-save", "studio-project-download", mobile_saved)
                assert path.read_bytes() == mobile_saved.read_bytes()
            archive = output / f"{label}.zip"
            download("native-game-export-button", "native-game-export-file", archive)
            with ZipFile(archive) as linked:
                doc = parse_document(linked.read("project.json").decode())
                prepared_steps = {(seq.hotspot_id, resource.operation) for seq in doc.interaction_sequences
                                  for resource in seq.steps if isinstance(resource, SoundEffectStep)
                                  and resource.sound_id == SOUND}
                wanted = {("StatusPanel", "start")}
                if warmed:
                    wanted.add(("AlarmPanel", "load"))
                assert prepared_steps == wanted
                hashes = {name: sha256(linked.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
            evidence[label] = {"project_sha256": sha256(path.read_bytes()).hexdigest(),
                               "archive_sha256": sha256(archive.read_bytes()).hexdigest(), "linked_sha256": hashes}

        try:
            if mobile:
                saved = from_desktop / "preload.studio.json"
                capture(saved, "preload")
            else:
                open_project(original)
                author("StatusPanel", "Sound starten", "starten")
                # Give the cold project the same real Pull verb and original
                # action. The warm project adds only the resource operation.
                select("native-hotspot", "AlarmPanel")
                select("native-action-verb", "Pull")
                select("native-action-kind", "Warten")
                duration = page.locator("#native-action-amount input")
                expect(duration).to_be_visible(timeout=60000)
                duration.fill("1")
                duration.press("Tab")
                page.locator("#native-action-add").click()
                expect(page.locator("#native-action-steps textarea, #native-action-steps input")).to_have_value(
                    re.compile(r"1\. Warten: 1 s"), timeout=60000)
                cold = output / "cold.studio.json"
                download("studio-project-save", "studio-project-download", cold)
                capture(cold, "cold")
                author("AlarmPanel", KIND, "vorladen")
                warm = output / "preload.studio.json"
                download("studio-project-save", "studio-project-download", warm)
                capture(warm, "preload")
            (output / "browser-v6-sound-preload.json").write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
        except Exception:
            with suppress(BrowserError):
                page.screenshot(path=str(output / "sound-preload-browser-failure.png"), timeout=10000)
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]) if len(sys.argv) > 2 else None)
