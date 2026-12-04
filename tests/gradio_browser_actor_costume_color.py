"""Author a visible alarm costume change through the real Station 7 Studio."""
from contextlib import suppress
import hashlib
import json
import os
from pathlib import Path
import re
import traceback
from zipfile import ZipFile

from playwright.sync_api import Error as BrowserError, expect, sync_playwright

from adventure_studio.scumm_project import DelayStep, parse_document
from adventure_studio.scumm_actor_palette_mapping import ActorPaletteStep
from adventure_studio.studio_project import parse_studio_project


IDENTITY = ("Service", "StatusPanel", "Pull")
EXPECTED = (ActorPaletteStep("SpeakerTechnician", 4, 7), DelayStep(3),
            ActorPaletteStep("SpeakerTechnician", 4, None))
LINES = ["1. Actor SpeakerTechnician: Kostümfarbe 4 → Raumfarbe 7", "2. Warten: 3 s",
         "3. Actor SpeakerTechnician: Kostümfarbe 4 wiederherstellen"]


def run(evidence: Path, source: Path, resume: Path | None = None):
    evidence.mkdir(parents=True, exist_ok=True)
    story, old = parse_studio_project(source.read_text(encoding="utf-8"))
    before = parse_document(old)
    assert not any((s.room, s.hotspot_id, s.verb) == IDENTITY for s in before.interaction_sequences)

    def verify(native):
        after = parse_document(native)
        selected, = [s for s in after.interaction_sequences if (s.room, s.hotspot_id, s.verb) == IDENTITY]
        assert selected.skippable and selected.steps == EXPECTED
        assert tuple(s for s in after.interaction_sequences if s is not selected) == before.interaction_sequences
        assert after.rooms == before.rooms

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = status = steps = None

        def fresh_session():
            nonlocal page, status, steps
            previous = page
            page = browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
            status = page.locator("#native-project-report textarea, #native-project-report input")
            steps = page.locator("#native-action-steps textarea, #native-action-steps input")
            if previous is not None:
                previous.close()

        def select(control, label):
            field = page.locator(f"#{control} input")
            if field.input_value() != label:
                field.press("ArrowDown", no_wait_after=True)
                option = page.locator(f"#{control}").get_by_role("option", name=label, exact=True)
                expect(option).to_be_visible(timeout=30000)
                option.click(no_wait_after=True)
            expect(field).to_have_value(label, timeout=30000)

        def open_project(path):
            fresh_session()
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            # The combined-load event can re-render the tabs while it is running.
            expect(page.locator("#story-change-report textarea")).to_have_value(
                "Gemeinsames Studio-Projekt geladen", timeout=60000)
            tab = page.get_by_role("tab", name="Native Interaktionsabläufe")
            tab.press("Enter", no_wait_after=True)
            expect(tab).to_have_attribute("aria-selected", "true", timeout=30000)
            expect(status).to_have_value(re.compile("Story, Actors, Costumes und Interaktionen gemeinsam geladen"),
                                         timeout=60000)

        def add(text):
            page.locator("#native-action-add").press("Enter", no_wait_after=True)
            expect(steps).to_have_value(text, timeout=30000)

        def save_download(button, selector, target):
            button.press("Enter", no_wait_after=True)
            link = page.locator(f"#{selector} a[download]").first
            expect(link).to_be_visible(timeout=180000)
            with page.expect_download(timeout=60000) as artifact:
                link.click(no_wait_after=True)
            artifact.value.save_as(str(target))

        try:
            output = evidence / "station-actor-costume-color.studio.json"
            if resume is not None:
                # A targeted recheck can start from the exact previous Chrome download.
                output.write_bytes(resume.read_bytes())
            else:
                open_project(source)
                select("native-room", "Service")
                select("native-hotspot", "StatusPanel")
                select("native-action-verb", "Pull")
                for i, action in enumerate(EXPECTED):
                    if isinstance(action, ActorPaletteStep):
                        select("native-action-kind", "Actor Kostümfarbe")
                        select("native-action-actor", "SpeakerTechnician")
                        expect(page.get_by_text("Sichtbarer Kostümfarbplatz", exact=True)).to_be_visible(timeout=30000)
                        page.locator("#native-action-amount input").fill(str(action.slot))
                        target = page.locator("#native-action-x input")
                        if action.color is not None:
                            target.fill("13")
                            target.press("Tab")
                            expect(page.locator("#native-actor-palette-info")).to_contain_text(
                                re.compile("nativer Schatten.*nicht die RGB-Farbe"), timeout=30000)
                        target.fill(str(action.color if action.color is not None else -1))
                        target.press("Tab")
                        expected_color = (r"#E6782D.*#E150B4" if action.color is not None
                                          else r"#E6782D.*Originalfarbe wiederherstellen")
                        expect(page.locator("#native-actor-palette-info")).to_contain_text(
                            re.compile(expected_color), timeout=30000)
                    else:
                        select("native-action-kind", "Warten")
                        page.locator("#native-action-amount input").fill(str(action.seconds))
                    add("\n".join(LINES[:i+1]))
                select("native-condition-sequence", "Service / StatusPanel / Pull [sonst/immer]")
                page.get_by_role("checkbox", name="Mit Escape überspringbar").check()
                page.get_by_role("button", name="Skip-Einstellung speichern").click(no_wait_after=True)
                expect(status).to_have_value("Escape-Überspringen gespeichert", timeout=30000)
                save_download(page.locator("#studio-project-save"), "studio-project-download", output)
            new_story, native = parse_studio_project(output.read_text(encoding="utf-8"))
            assert new_story == story
            verify(native)
            open_project(output)
            select("native-condition-sequence", "Service / StatusPanel / Pull [sonst/immer]")
            expect(steps).to_have_value("\n".join(LINES), timeout=30000)
            expect(page.get_by_role("checkbox", name="Mit Escape überspringbar")).to_be_checked(timeout=30000)
            # The normal native export button uses the server-configured ScummC path.
            linked = evidence / "adventure.zip"
            save_download(page.locator("#native-game-export-button"), "native-game-export-file", linked)
            with ZipFile(linked) as bundle:
                verify(bundle.read("project.json").decode("utf-8"))
                assert bundle.read("story.json").decode("utf-8") == story
                hashes = {name: hashlib.sha256(bundle.read(name)).hexdigest()
                          for name in ("tentacle.000", "tentacle.001")}
            (evidence / "browser-actor-costume-color.json").write_text(json.dumps(
                {"passed": True, "room": "Service", "actor": "SpeakerTechnician", "slot": 4,
                 "reopened_sha256": hashlib.sha256(output.read_bytes()).hexdigest(),
                 "continued_from_chrome_download": resume is not None,
                 "linked_sha256": hashes}, indent=2) + "\n",
                encoding="utf-8")
        except Exception:
            traceback.print_exc()
            if page is not None:
                # A diagnostic screenshot must not replace the original failing operation.
                with suppress(BrowserError):
                    page.screenshot(path=str(evidence / "browser-actor-costume-color-failure.png"),
                                    timeout=5000)
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    previous = os.environ.get("ADVENTURE_STUDIO_ACTOR_COSTUME_COLOR_PREVIOUS")
    run(Path(os.environ["ADVENTURE_STUDIO_ACTOR_COSTUME_COLOR_EVIDENCE"]),
        Path(os.environ["ADVENTURE_STUDIO_ACTOR_COSTUME_COLOR_PROJECT"]),
        Path(previous) if previous else None)
