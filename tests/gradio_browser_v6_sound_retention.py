"""Author the locked and control cases in Chrome, then reopen on a phone."""
from contextlib import suppress
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from playwright.sync_api import Error as BrowserError, expect, sync_playwright

from adventure_studio.scumm_project import DelayStep, SoundEffectStep, parse_document
from adventure_studio.studio_sequences import SOUND_EFFECT_LABELS, _describe
from build_v6_sound_retention_probe import steps
from test_v6_sound_retention_fixture import ROOM, retention_fixture


def run(output, from_desktop=None):
    expect.set_options(timeout=60000)
    output.mkdir(parents=True, exist_ok=True)
    mobile = from_desktop is not None
    original = output / "retention-existing.studio.json"
    if not mobile:
        with TemporaryDirectory() as work:
            saved, _ = retention_fixture(Path(work))
            original.write_text(saved)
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
                choice = wrapper.get_by_role("option", name=label, exact=True)
                expect(choice).to_be_visible()
                choice.click()
            expect(field).to_have_value(label)

        def open_project(path):
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            expect(page.locator("#story-change-report textarea")).to_have_value("Gemeinsames Studio-Projekt geladen")
            if mobile:
                page.get_by_role("button", name="More tabs", exact=True).click()
                page.get_by_role("button", name="Native Interaktionsabläufe", exact=True).click()
            if not mobile:
                page.get_by_role("tab", name="Native Interaktionsabläufe", exact=True).click()
            expect(page.get_by_role("tab", name="Native Interaktionsabläufe", exact=True)).to_have_attribute("aria-selected", "true")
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

        def caption(op, target):
            return _describe(DelayStep(1) if op == "wait" else SoundEffectStep(target, op))

        def assert_numbered(actions):
            listed = page.locator("#native-action-steps textarea, #native-action-steps input")
            for number, (op, target) in enumerate(actions, 1):
                expect(listed).to_have_value(re.compile(rf"^{number}\. {re.escape(caption(op, target))}(?:\s|$)", re.M))

        def author(plan):
            for hotspot, actions in plan.items():
                select("native-hotspot", hotspot)
                select("native-action-verb", "Pull")
                for i, (op, target) in enumerate(actions, 1):
                    select("native-action-kind", "Warten" if op == "wait" else SOUND_EFFECT_LABELS[op])
                    if op == "wait":
                        duration = page.locator("#native-action-amount input")
                        expect(duration).to_be_visible()
                        duration.fill("1")
                        duration.press("Tab")
                    else:
                        expect(page.get_by_text("Ton in diesem Raum", exact=True)).to_be_visible()
                        select("native-action-target", f"Sound: {target}")
                    page.locator("#native-action-add").click()
                    assert_numbered(actions[:i])

        try:
            for case in (("locked",) if mobile else ("unprotected", "locked")):
                plan = steps(case == "locked")
                path = output / f"{case}.studio.json"
                if mobile:
                    open_project(from_desktop / path.name)
                else:
                    open_project(original)
                    author(plan)
                for hotspot, actions in plan.items():
                    select("native-condition-sequence", f"{ROOM} / {hotspot} / Pull [sonst/immer]")
                    assert_numbered(actions)
                download("studio-project-save", "studio-project-download", path)
                archive = output / f"{case}.zip"
                download("native-game-export-button", "native-game-export-file", archive)
                with ZipFile(archive) as linked:
                    doc = parse_document(linked.read("project.json").decode())
                    for hotspot, actions in plan.items():
                        seq, = (seq for seq in doc.interaction_sequences if
                                (seq.room, seq.hotspot_id, seq.verb) == (ROOM, hotspot, "Pull"))
                        assert seq.steps == tuple(DelayStep(1) if op == "wait" else SoundEffectStep(target, op)
                                                  for op, target in actions)
                    component_hashes = {name: sha256(linked.read(name)).hexdigest()
                                        for name in ("project.json", "tentacle.000", "tentacle.001")}
                if mobile:
                    assert path.read_bytes() == (from_desktop / path.name).read_bytes()
                    assert archive.read_bytes() == (from_desktop / archive.name).read_bytes()
                evidence[case] = {"project_sha256": sha256(path.read_bytes()).hexdigest(),
                                  "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
                                  "linked_sha256": component_hashes}
            (output / "browser-v6-sound-retention.json").write_text(json.dumps(evidence, indent=2) + "\n")
        except Exception:
            with suppress(BrowserError):
                page.screenshot(path=str(output / "sound-retention-browser-failure.png"), timeout=10000)
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]) if len(sys.argv) > 2 else None)
