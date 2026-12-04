"""Set both independent Pilot pacing controls in the real Studio."""

from contextlib import suppress
from dataclasses import replace
from hashlib import sha256
import json
import os
from pathlib import Path
import re
from zipfile import ZipFile

from playwright.sync_api import Error as BrowserError, expect, sync_playwright

from adventure_studio.scumm_actor_cadence import ActorAnimationCadenceStep, ActorWalkPaceStep
from adventure_studio.scumm_project import (
    AnimateActorStep, DelayStep, FaceActorStep, WalkActorStep, WaitActorStep, parse_document,
)
from adventure_studio.studio_project import parse_studio_project
from station_actor_pacing_scenario import ACTOR, IDENTITY, STEPS


def run(evidence: Path, source: Path, previous_download: Path | None = None):
    evidence.mkdir(parents=True, exist_ok=True)
    story, raw = parse_studio_project(source.read_text())
    original = parse_document(raw)
    assert not any((s.room, s.hotspot_id, s.verb) == IDENTITY for s in original.interaction_sequences)

    def verify(raw):
        edited = parse_document(raw)
        action, = [s for s in edited.interaction_sequences if (s.room, s.hotspot_id, s.verb) == IDENTITY]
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

        def select(control, label):
            field = page.locator(f"#{control} input")
            if field.input_value() != label:
                field.press("ArrowDown", no_wait_after=True)
                option = page.locator(f"#{control}").get_by_role("option", name=label, exact=True)
                expect(option).to_be_visible(timeout=30000)
                option.click(no_wait_after=True)
            expect(field).to_have_value(label, timeout=30000)

        def numeric(control, value, default=None):
            field = page.locator(f"#{control} input")
            if default is not None:
                expect(field).to_have_value(str(default), timeout=30000)
            field.fill(str(value))
            field.press("Tab")

        def download(button, file_box, target):
            page.locator(button).press("Enter", no_wait_after=True)
            link = page.locator(f"{file_box} a[download]").first
            expect(link).to_be_visible(timeout=240000)
            with page.expect_download(timeout=60000) as artifact:
                link.click(no_wait_after=True)
            artifact.value.save_as(str(target))

        kinds = {
            ActorWalkPaceStep: "Actor Lauftempo", ActorAnimationCadenceStep: "Actor Animationsrhythmus",
            WalkActorStep: "Actor laufen lassen", WaitActorStep: "Auf Actor warten",
            DelayStep: "Warten", FaceActorStep: "Actor drehen", AnimateActorStep: "Actor animieren",
        }
        try:
            project = evidence / "station-actor-pacing.studio.json"
            if previous_download is not None:
                # Resume only from the actual earlier Chrome download, verified below.
                project.write_bytes(previous_download.read_bytes())
                identity = "Airlock / EvacuationPanel / Pull [sonst/immer]"
            else:
                open_project(source)
                for control, label in zip(("native-room", "native-hotspot", "native-action-verb"), IDENTITY):
                    select(control, label)
                step_view = page.locator("#native-action-steps textarea, #native-action-steps input")
                for number, action in enumerate(STEPS, 1):
                    select("native-action-kind", kinds[type(action)])
                    if not isinstance(action, DelayStep):
                        select("native-action-actor", ACTOR)
                    if isinstance(action, ActorWalkPaceStep):
                        hint = page.locator("#native-actor-pacing-info")
                        expect(hint).to_contain_text("nicht die Kostümanimation", timeout=30000)
                        numeric("native-action-x", action.x, default=8)
                        numeric("native-action-y", action.y, default=2)
                    elif isinstance(action, ActorAnimationCadenceStep):
                        expect(page.locator("#native-actor-pacing-info")).to_contain_text("0 pausiert nicht", timeout=30000)
                        numeric("native-action-amount", action.ticks, default=0)
                    elif isinstance(action, WalkActorStep):
                        numeric("native-action-x", action.x)
                        numeric("native-action-y", action.y)
                    elif isinstance(action, DelayStep):
                        numeric("native-action-amount", action.seconds)
                    elif isinstance(action, FaceActorStep):
                        select("native-action-face-direction", action.direction)
                    elif isinstance(action, AnimateActorStep):
                        select("native-action-animation", action.animation)
                    page.locator("#native-action-add").press("Enter", no_wait_after=True)
                    expect(step_view).to_have_value(re.compile(rf"(?:^|\n){number}\. "), timeout=30000)
                identity = "Airlock / EvacuationPanel / Pull [sonst/immer]"
                select("native-condition-sequence", identity)
                page.get_by_role("checkbox", name="Mit Escape überspringbar").check()
                page.get_by_role("button", name="Skip-Einstellung speichern").click(no_wait_after=True)
                expect(status()).to_have_value("Escape-Überspringen gespeichert", timeout=30000)
                download("#studio-project-save", "#studio-project-download", project)
            edited_story, edited_native = parse_studio_project(project.read_text())
            assert edited_story == story
            verify(edited_native)
            open_project(project)
            select("native-room", "Airlock")
            select("native-condition-sequence", identity)
            expect(page.locator("#native-action-steps textarea, #native-action-steps input")).to_have_value(
                re.compile(rf"(?:^|\n){len(STEPS)}\. Actor {ACTOR}: stand\s*$"), timeout=30000)
            expect(page.get_by_role("checkbox", name="Mit Escape überspringbar")).to_be_checked(timeout=30000)
            linked = evidence / "adventure.zip"
            download("#native-game-export-button", "#native-game-export-file", linked)
            with ZipFile(linked) as bundle:
                verify(bundle.read("project.json").decode())
                assert bundle.read("story.json").decode() == story
                hashes = {n: sha256(bundle.read(n)).hexdigest() for n in ("tentacle.000", "tentacle.001")}
            (evidence / "browser-actor-pacing.json").write_text(json.dumps({
                "passed": True, "actor": ACTOR, "saved_sha256": sha256(project.read_bytes()).hexdigest(),
                "continued_from_chrome_download": previous_download is not None,
                "linked_sha256": hashes,
            }, indent=2) + "\n")
        except Exception:
            with suppress(BrowserError):
                if page is not None:
                    page.screenshot(path=str(evidence / "browser-actor-pacing-failure.png"), timeout=5000)
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    from_previous = os.environ.get("ADVENTURE_STUDIO_ACTOR_PACING_PREVIOUS")
    run(Path(os.environ["ADVENTURE_STUDIO_ACTOR_PACING_EVIDENCE"]),
        Path(os.environ["ADVENTURE_STUDIO_ACTOR_PACING_PROJECT"]), Path(from_previous) if from_previous else None)
