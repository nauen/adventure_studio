"""Author the Lighthouse scale change in the real Studio, then export it unchanged."""

from contextlib import suppress
from dataclasses import replace
from hashlib import sha256
import json
import os
from pathlib import Path
import re
from zipfile import ZipFile

from playwright.sync_api import Error as BrowserError, expect, sync_playwright

from adventure_studio.scumm_actor_scale import ActorScaleStep
from adventure_studio.scumm_project import DelayStep, parse_document
from adventure_studio.studio_project import parse_studio_project


ACTOR = "SpeakerHarborMaster"
IDENTITY = ("Harbor", "Door", "Pull")
STEPS = (ActorScaleStep(ACTOR, 117), DelayStep(3), ActorScaleStep(ACTOR, None))
LINES = (f"1. Actor {ACTOR}: feste Größe 117/255", "2. Warten: 3 s",
         f"3. Actor {ACTOR}: Walkbox-Perspektive")


def run(evidence: Path, source: Path):
    evidence.mkdir(parents=True, exist_ok=True)
    story, native = parse_studio_project(source.read_text())
    original = parse_document(native)

    def verify(raw):
        edited = parse_document(raw)
        action, = (s for s in edited.interaction_sequences if (s.room, s.hotspot_id, s.verb) == IDENTITY)
        assert action.skippable and action.steps == STEPS
        assert replace(edited, interaction_sequences=tuple(s for s in edited.interaction_sequences if s is not action)) == original

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = None

        def open_project(path):
            nonlocal page
            if page is not None:
                page.close()
            page = browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            expect(page.locator("#story-change-report textarea")).to_have_value(
                "Gemeinsames Studio-Projekt geladen", timeout=60000)
            tab = page.get_by_role("tab", name="Native Interaktionsabläufe")
            tab.click(timeout=60000)
            expect(tab).to_have_attribute("aria-selected", "true", timeout=30000)
            expect(status()).to_have_value(re.compile("Story, Actors, Costumes und Interaktionen gemeinsam geladen"),
                                          timeout=60000)

        def status():
            return page.locator("#native-project-report textarea, #native-project-report input")

        def steps():
            return page.locator("#native-action-steps textarea, #native-action-steps input")

        def select(control, label):
            field = page.locator(f"#{control} input")
            if field.input_value() != label:
                field.press("ArrowDown", no_wait_after=True)
                option = page.locator(f"#{control}").get_by_role("option", name=label, exact=True)
                expect(option).to_be_visible(timeout=30000)
                option.click(no_wait_after=True)
            expect(field).to_have_value(label, timeout=30000)

        def download(button, file_box, target):
            page.locator(button).press("Enter", no_wait_after=True)
            link = page.locator(f"{file_box} a[download]").first
            expect(link).to_be_visible(timeout=180000)
            with page.expect_download(timeout=60000) as artifact:
                link.click(no_wait_after=True)
            artifact.value.save_as(str(target))

        try:
            open_project(source)
            for control, label in zip(("native-room", "native-hotspot", "native-action-verb"), IDENTITY):
                select(control, label)
            for i, kind in enumerate(("Actor Größe festlegen", "Warten", "Actor Walkbox-Perspektive")):
                select("native-action-kind", kind)
                amount = page.locator("#native-action-amount input")
                if kind == "Warten":
                    amount.fill("3")
                else:
                    select("native-action-actor", ACTOR)
                    help_box = page.locator("#native-actor-scale-info")
                    expect(help_box).to_contain_text("Z-Verdeckung zurück", timeout=30000)
                    if i == 0:
                        expect(page.get_by_text("Native Figurengröße (0–255)", exact=True)).to_be_visible(timeout=30000)
                        expect(help_box).to_contain_text("ignoriert Walkboxen", timeout=30000)
                        expect(amount).to_have_value("255", timeout=30000)
                        amount.fill("117")
                    else:
                        expect(amount).to_be_hidden(timeout=30000)
                        expect(help_box).to_contain_text("folgt wieder", timeout=30000)
                page.locator("#native-action-add").press("Enter", no_wait_after=True)
                expect(steps()).to_have_value("\n".join(LINES[:i+1]), timeout=30000)
            identity = "Harbor / Door / Pull [sonst/immer]"
            select("native-condition-sequence", identity)
            page.get_by_role("checkbox", name="Mit Escape überspringbar").check()
            page.get_by_role("button", name="Skip-Einstellung speichern").click(no_wait_after=True)
            expect(status()).to_have_value("Escape-Überspringen gespeichert", timeout=30000)
            project = evidence / "lighthouse-actor-scale.studio.json"
            download("#studio-project-save", "#studio-project-download", project)
            edited_story, edited_native = parse_studio_project(project.read_text())
            assert edited_story == story
            verify(edited_native)
            open_project(project)
            select("native-room", "Harbor")
            select("native-condition-sequence", identity)
            expect(steps()).to_have_value("\n".join(LINES), timeout=30000)
            expect(page.get_by_role("checkbox", name="Mit Escape überspringbar")).to_be_checked(timeout=30000)
            steps().screenshot(path=str(evidence / "authored-actor-scale.png"))
            linked = evidence / "adventure.zip"
            download("#native-game-export-button", "#native-game-export-file", linked)
            with ZipFile(linked) as bundle:
                verify(bundle.read("project.json").decode())
                assert bundle.read("story.json").decode() == story
                hashes = {name: sha256(bundle.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
            (evidence / "browser-actor-scale.json").write_text(json.dumps({
                "passed": True, "actor": ACTOR, "fixed_size": 117,
                "reopened_sha256": sha256(project.read_bytes()).hexdigest(), "linked_sha256": hashes,
            }, indent=2) + "\n")
        except Exception:
            with suppress(BrowserError):
                if page is not None:
                    page.screenshot(path=str(evidence / "browser-actor-scale-failure.png"), timeout=5000)
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    run(Path(os.environ["ADVENTURE_STUDIO_ACTOR_SCALE_EVIDENCE"]),
        Path(os.environ["ADVENTURE_STUDIO_ACTOR_SCALE_PROJECT"]))
