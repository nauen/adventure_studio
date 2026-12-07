"""Normal Studio authoring: a cold costume swap versus a prepared swap."""
from contextlib import suppress
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from playwright.sync_api import Error as BrowserError, expect, sync_playwright

from adventure_studio.scumm_project import ACTOR_COSTUME_CHANGE_KIND, parse_document
from adventure_studio.studio_project import canonical_studio_project
from adventure_studio.studio_sequences import _describe
from calibrate_v6_costume_preload import ACTOR, CHANGE_PANEL, COSTUME, PREP_PANEL, ROOM, VERB, costume_fixture
from test_v6_costume_preload import LABEL


def without_preload(project):
    native = project.get("native", project)
    sequence, = (seq for seq in native["interaction_sequences"] if
                 (seq["room"], seq["hotspot_id"], seq["verb"]) == (ROOM, PREP_PANEL, VERB))
    operation = sequence["steps"].pop()
    assert operation == {"type": "preload_costume", "costume": COSTUME}, operation
    return project


def run(output, from_desktop=None):
    output.mkdir(parents=True, exist_ok=True)
    mobile = from_desktop is not None
    original = output / "station-existing.studio.json"
    if not mobile:
        with TemporaryDirectory() as work:
            story, raw = costume_fixture(Path(work))
            original.write_text(canonical_studio_project(story, raw))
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



        def steps_numbered(captions):
            field = page.locator("#native-action-steps textarea, #native-action-steps input")
            for number, text in enumerate(captions, 1):
                expect(field).to_have_value(re.compile(rf"^{number}\. {re.escape(text)}(?:\s|$)", re.M))

        def select_panel(name):
            select("native-hotspot", name)
            select("native-action-verb", VERB)

        def author(warm):
            select_panel(PREP_PANEL)
            select("native-action-kind", "Warten")
            duration = page.locator("#native-action-amount input")
            expect(duration).to_be_visible()
            duration.fill("1")
            duration.press("Tab")
            page.locator("#native-action-add").click()
            steps_numbered(["Warten: 1 s"])
            if warm:
                select("native-action-kind", LABEL)
                target = page.locator("#native-action-target input").first
                expect(target).to_have_accessible_name("Kostüm zum Vorladen")
                select("native-action-target", COSTUME)
                page.locator("#native-action-add").click()
                steps_numbered(["Warten: 1 s", f"{LABEL}: {COSTUME}"])
            select_panel(CHANGE_PANEL)
            select("native-action-kind", ACTOR_COSTUME_CHANGE_KIND)
            select("native-action-actor", ACTOR)
            expect(page.locator("#native-action-target input").first).to_have_accessible_name("Neues Kostüm")
            select("native-action-target", COSTUME)
            page.locator("#native-action-add").click()
            steps_numbered([f"{ACTOR}: Kostüm wechseln zu {COSTUME}"])

        try:
            for case in (("prepared",) if mobile else ("cold", "prepared")):
                warm = case == "prepared"
                path = output / f"{case}.studio.json"
                if mobile:
                    open_project(from_desktop / path.name)
                else:
                    open_project(original)
                    author(warm)
                    download("studio-project-save", "studio-project-download", path)
                    open_project(path)
                select("native-condition-sequence", f"{ROOM} / {PREP_PANEL} / {VERB} [sonst/immer]")
                steps_numbered(["Warten: 1 s", *([f"{LABEL}: {COSTUME}"] if warm else [])])
                select("native-condition-sequence", f"{ROOM} / {CHANGE_PANEL} / {VERB} [sonst/immer]")
                steps_numbered([f"{ACTOR}: Kostüm wechseln zu {COSTUME}"])
                if mobile:
                    download("studio-project-save", "studio-project-download", path)
                archive = output / f"{case}.zip"
                download("native-game-export-button", "native-game-export-file", archive)
                with ZipFile(archive) as linked:
                    doc = parse_document(linked.read("project.json").decode())
                    assert COSTUME not in {actor.costume for actor in doc.actors}
                    sequences = {seq.hotspot_id: seq for seq in doc.interaction_sequences if
                                 (seq.room, seq.verb) == (ROOM, VERB)}
                    assert [_describe(step) for step in sequences[PREP_PANEL].steps] == [
                        "Warten: 1 s", *([f"{LABEL}: {COSTUME}"] if warm else [])]
                    assert [_describe(step) for step in sequences[CHANGE_PANEL].steps] == [
                        f"{ACTOR}: Kostüm wechseln zu {COSTUME}"]
                    hashes = {name: sha256(linked.read(name)).hexdigest()
                              for name in ("project.json", "tentacle.000", "tentacle.001")}
                if mobile:
                    assert path.read_bytes() == (from_desktop / path.name).read_bytes()
                    assert archive.read_bytes() == (from_desktop / archive.name).read_bytes()
                evidence[case] = {"project_sha256": sha256(path.read_bytes()).hexdigest(),
                                  "archive_sha256": sha256(archive.read_bytes()).hexdigest(), "linked_sha256": hashes}
            if not mobile:
                assert without_preload(json.loads((output / "prepared.studio.json").read_text())) == json.loads(
                    (output / "cold.studio.json").read_text())
                with ZipFile(output / "prepared.zip") as left, ZipFile(output / "cold.zip") as right:
                    assert without_preload(json.loads(left.read("project.json"))) == json.loads(right.read("project.json"))
            (output / "browser-v6-costume-preload.json").write_text(json.dumps(evidence, indent=2) + "\n")
        except Exception:
            with suppress(BrowserError):
                page.screenshot(path=str(output / "costume-preload-browser-failure.png"), timeout=10000)
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]) if len(sys.argv) > 2 else None)
