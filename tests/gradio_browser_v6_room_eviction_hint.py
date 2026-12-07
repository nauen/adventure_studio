"""Compare an ordinary room eviction hint across desktop and phone Studio."""
from contextlib import suppress
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from playwright.sync_api import Error as BrowserError, expect, sync_playwright

from adventure_studio.scumm_project import DelayStep, RoomPreloadStep, RoomEvictionHintStep, SoundEffectStep, parse_document
from adventure_studio.studio_sequences import _describe
from test_v6_room_preload import LABEL, ROOM, HOTSPOT, VERB
from test_v6_room_eviction_hint import HINT
from adventure_studio.studio_project import canonical_studio_project
from calibrate_v6_room_eviction_priority import CANDIDATES, PRESSURE, priority_project


def actions(marked):
    older, target = CANDIDATES
    return [
        (LABEL, older, RoomPreloadStep(older)),
        ("Warten", None, DelayStep(7)),
        (LABEL, target, RoomPreloadStep(target)),
        *([(HINT, target, RoomEvictionHintStep(target))] if marked else []),
        ("Warten", None, DelayStep(7)),
        ("Sound vorladen", PRESSURE, SoundEffectStep(PRESSURE, "load")),
    ]


def without_hint(project):
    native = project.get("native", project)
    seq, = (seq for seq in native["interaction_sequences"] if
            (seq["room"], seq["hotspot_id"], seq["verb"]) == (ROOM, HOTSPOT, VERB))
    hints = [item for item in seq["steps"] if item["type"] == "room_eviction_hint"]
    assert hints == [{"type": "room_eviction_hint", "room": CANDIDATES[1]}]
    seq["steps"] = [item for item in seq["steps"] if item["type"] != "room_eviction_hint"]
    return project


def run(output, from_desktop=None):
    output.mkdir(parents=True, exist_ok=True)
    mobile = from_desktop is not None
    original = output / "station-existing.studio.json"
    if not mobile:
        with TemporaryDirectory() as work:
            story, native = priority_project(Path(work), with_actions=False)
            original.write_text(canonical_studio_project(story, native))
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
                        "Raum zum Vorladen" if isinstance(step, RoomPreloadStep) else "Raum zum Vormerken", "Raum")
                    expect(page.get_by_text(label, exact=True)).to_be_visible()
                    select("native-action-target", f"{option}: {target}")
                page.locator("#native-action-add").click()
                assert_steps(plan[:index])

        try:
            for case in (("marked",) if mobile else ("control", "marked")):
                plan = actions(case == "marked")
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
                assert without_hint(json.loads((output / "marked.studio.json").read_text())) == json.loads(
                    (output / "control.studio.json").read_text())
                with ZipFile(output / "marked.zip") as left, ZipFile(output / "control.zip") as right:
                    assert without_hint(json.loads(left.read("project.json"))) == json.loads(right.read("project.json"))
            (output / "browser-v6-room-priority.json").write_text(json.dumps(evidence, indent=2) + "\n")
        except Exception:
            with suppress(BrowserError):
                page.screenshot(path=str(output / "room-priority-browser-failure.png"), timeout=10000)
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]) if len(sys.argv) > 2 else None)
