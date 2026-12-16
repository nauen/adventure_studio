"""Protect and release a named room using only normal Studio controls."""
from contextlib import suppress
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from playwright.sync_api import Error as BrowserError, expect, sync_playwright

from adventure_studio.scumm_project import DelayStep, RoomPreloadStep, RoomProtectionStep, SoundEffectStep, parse_document
from adventure_studio.studio_sequences import _describe
from test_v6_room_preload import LABEL, ROOM, TARGET, HOTSPOT, VERB
from test_v6_room_retention import PROTECT, RELEASE
from test_v6_sound_retention_fixture import PRESSURE, retention_fixture


def actions(locked):
    return [
        (LABEL, TARGET, RoomPreloadStep(TARGET)),
        *([(PROTECT, TARGET, RoomProtectionStep(TARGET, "lock"))] if locked else []),
        ("Warten", None, DelayStep(7)),
        ("Sound vorladen", PRESSURE[0], SoundEffectStep(PRESSURE[0], "load")),
        *([(RELEASE, TARGET, RoomProtectionStep(TARGET, "unlock"))] if locked else []),
        ("Warten", None, DelayStep(7)),
        ("Sound vorladen", PRESSURE[1], SoundEffectStep(PRESSURE[1], "load")),
    ]


def without_protection(project):
    native = project.get("native", project)
    seq, = (seq for seq in native["interaction_sequences"] if
            (seq["room"], seq["hotspot_id"], seq["verb"]) == (ROOM, HOTSPOT, VERB))
    removed = [item for item in seq["steps"] if item["type"] == "room_protection"]
    assert removed == [{"type": "room_protection", "room": TARGET, "operation": op}
                       for op in ("lock", "unlock")]
    seq["steps"] = [item for item in seq["steps"] if item["type"] != "room_protection"]
    return project


def run(output, from_desktop=None):
    output.mkdir(parents=True, exist_ok=True)
    mobile = from_desktop is not None
    original = output / "station-existing.studio.json"
    if not mobile:
        with TemporaryDirectory() as work:
            raw, _ = retention_fixture(Path(work))
            original.write_text(raw)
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


        def assert_steps(plan):
            field = page.locator("#native-action-steps textarea, #native-action-steps input")
            for number, (_, _, step) in enumerate(plan, 1):
                expect(field).to_have_value(re.compile(rf"^{number}\. {re.escape(_describe(step))}(?:\s|$)", re.M))

        def author(plan):
            select("native-hotspot", HOTSPOT)
            select("native-action-verb", VERB)
            for index, (caption, target, step) in enumerate(plan, 1):
                select("native-action-kind", caption)
                if isinstance(step, DelayStep):
                    duration = page.locator("#native-action-amount input")
                    expect(duration).to_be_visible()
                    duration.fill("7")
                    duration.press("Tab")
                else:
                    label, option = ("Ton in diesem Raum", "Sound") if isinstance(step, SoundEffectStep) else (
                        "Raum zum Vorladen" if isinstance(step, RoomPreloadStep) else "Raum für Speicherschutz", "Raum")
                    expect(page.get_by_text(label, exact=True)).to_be_visible()
                    select("native-action-target", f"{option}: {target}")
                page.locator("#native-action-add").click()
                assert_steps(plan[:index])

        try:
            for case in (("locked",) if mobile else ("unprotected", "locked")):
                plan = actions(case == "locked")
                path = output / f"{case}.studio.json"
                if mobile:
                    open_project(from_desktop / path.name)
                else:
                    open_project(original)
                    author(plan)
                select("native-condition-sequence", f"{ROOM} / {HOTSPOT} / {VERB} [sonst/immer]")
                assert_steps(plan)
                download("studio-project-save", "studio-project-download", path)
                archive = output / f"{case}.zip"
                download("native-game-export-button", "native-game-export-file", archive)
                with ZipFile(archive) as linked:
                    doc = parse_document(linked.read("project.json").decode())
                    seq, = (s for s in doc.interaction_sequences if
                            (s.room, s.hotspot_id, s.verb) == (ROOM, HOTSPOT, VERB))
                    assert seq.steps == tuple(step for _, _, step in plan), seq.steps
                    hashes = {name: sha256(linked.read(name)).hexdigest()
                              for name in ("project.json", "tentacle.000", "tentacle.001")}
                if mobile:
                    assert path.read_bytes() == (from_desktop / path.name).read_bytes()
                    assert archive.read_bytes() == (from_desktop / archive.name).read_bytes()
                evidence[case] = {"project_sha256": sha256(path.read_bytes()).hexdigest(),
                                  "archive_sha256": sha256(archive.read_bytes()).hexdigest(), "linked_sha256": hashes}
            if not mobile:
                assert without_protection(json.loads((output / "locked.studio.json").read_text())) == json.loads(
                    (output / "unprotected.studio.json").read_text())
                with ZipFile(output / "locked.zip") as left, ZipFile(output / "unprotected.zip") as right:
                    assert without_protection(json.loads(left.read("project.json"))) == json.loads(right.read("project.json"))
            (output / "browser-v6-room-retention.json").write_text(json.dumps(evidence, indent=2) + "\n")
        except Exception:
            with suppress(BrowserError):
                page.screenshot(path=str(output / "room-retention-browser-failure.png"), timeout=10000)
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]) if len(sys.argv) > 2 else None)
