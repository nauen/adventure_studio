"""Author two resource-resolved native walking targets in unchanged Station 7."""
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import tempfile
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import DelayStep, MoveActorStep, WaitActorStep, parse_document
from adventure_studio.scumm_walk_target import (
    WALK_TO_ACTOR_KIND, WALK_TO_OBJECT_KIND, WalkActorTargetStep,
)
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import compose_story_project
from examples.build_station import EXAMPLE, author_project


ROOM, TECH, ROBOT = "Service", "SpeakerTechnician", "SpeakerRobot"
ESCAPE_HOTSPOT = "Robot"
ESCAPE_STEPS = (MoveActorStep(TECH, 48, 82), DelayStep(5),
                WalkActorTargetStep(TECH, "actor", ROBOT, 24), WaitActorStep(TECH),
                MoveActorStep(ROBOT, 64, 135))
STEPS = {
    "StatusPanel": WalkActorTargetStep(TECH, "actor", ROBOT, 24),
    "AlarmPanel": WalkActorTargetStep(TECH, "object", "Door2"),
    "Relay": MoveActorStep(ROBOT, 64, 135),
}


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    source, saved, game = (output / name for name in
                           ("station-existing.studio.json", "station-walk-targets.studio.json", "adventure.zip"))
    with tempfile.TemporaryDirectory() as work:
        source.write_text(author_project(EXAMPLE.read_text(), Path(work)))
    story, raw = parse_studio_project(source.read_text())
    original = parse_document(raw)
    area = next(room for room in original.rooms if room.name == ROOM)
    target = next(item for item in area.hotspots if item.id == "Door2")
    robot = next(actor for actor in original.actors if actor.id == ROBOT)

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = None

        def field(id):
            return page.locator(f"#{id} input, #{id} textarea").first

        def select(id, label):
            box = field(id)
            if box.input_value() != label:
                box.click()
                page.locator(f"#{id}").get_by_role("option", name=label, exact=True).click()
            expect(box).to_have_value(label)

        def fill(id, value):
            box = field(id)
            expect(box).to_be_visible()
            box.fill(str(value))
            box.press("Tab")

        def load(path, width):
            nonlocal page
            if page is not None:
                page.context.close()
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(30000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            expect(field("story-change-report")).to_have_value("Gemeinsames Studio-Projekt geladen", timeout=60000)
            if width == 390:
                page.get_by_role("button", name="More tabs", exact=True).click()
                page.get_by_role("button", name="Native Interaktionsabläufe", exact=True).click()
            else:
                page.get_by_role("tab", name="Native Interaktionsabläufe", exact=True).click()
            expect(field("native-project-report")).to_have_value(re.compile("Story, Actors, Costumes und Interaktionen gemeinsam geladen"))
            select("native-room", ROOM)

        def download(button, box, destination):
            page.locator(f"#{button}").click()
            link = page.locator(f"#{box} a[download]").first
            expect(link).to_be_visible(timeout=240000)
            with page.expect_download() as downloaded:
                link.click()
            downloaded.value.save_as(str(destination))

        def append(hotspot, step):
            select("native-hotspot", hotspot)
            select("native-action-verb", "LookAt")
            if isinstance(step, MoveActorStep):
                select("native-action-kind", "Actor versetzen")
                select("native-action-actor", step.actor_id)
                fill("native-action-x", step.x)
                fill("native-action-y", step.y)
                expected = f"{step.actor_id}: zu ({step.x}, {step.y}) setzen"
            elif isinstance(step, DelayStep):
                select("native-action-kind", "Warten")
                fill("native-action-amount", step.seconds)
                expected = f"Warten: {step.seconds} s"
            elif isinstance(step, WaitActorStep):
                select("native-action-kind", "Auf Actor warten")
                select("native-action-actor", TECH)
                expected = f"Auf Actor {TECH} warten"
            elif step.target_kind == "actor":
                select("native-action-kind", WALK_TO_ACTOR_KIND)
                select("native-action-actor", TECH)
                select("native-action-target", robot.display_name or robot.id)
                expect(field("native-action-amount")).to_have_value("0")
                fill("native-action-amount", step.distance)
                expected = f"{ROBOT} laufen lassen (Versatz: 24)"
            else:
                select("native-action-kind", WALK_TO_OBJECT_KIND)
                select("native-action-actor", TECH)
                select("native-action-target", target.label or target.id)
                expect(field("native-action-amount")).to_be_hidden()
                expected = f"{target.id} laufen lassen"
            page.locator("#native-action-add").click()
            expect(field("native-action-steps")).to_have_value(re.compile(re.escape(expected)), timeout=30000)

        try:
            load(source, 1440)
            for hotspot, step in STEPS.items():
                append(hotspot, step)
            for step in ESCAPE_STEPS:
                append(ESCAPE_HOTSPOT, step)
            expect(field("native-condition-selection")).to_have_value(f"{ROOM} / {ESCAPE_HOTSPOT} / LookAt")
            page.get_by_role("checkbox", name="Mit Escape überspringbar", exact=True).check()
            page.get_by_role("button", name="Skip-Einstellung speichern", exact=True).click()
            expect(field("native-project-report")).to_have_value("Escape-Überspringen gespeichert", timeout=30000)
            download("studio-project-save", "studio-project-download", saved)
            saved_story, saved_raw = parse_studio_project(saved.read_text())
            assert saved_story == story
            edited = parse_document(saved_raw)
            added = tuple(s for s in edited.interaction_sequences if s.room == ROOM
                          and s.verb == "LookAt" and s.hotspot_id in (*STEPS, ESCAPE_HOTSPOT))
            assert {s.hotspot_id: s.steps for s in added} == {
                **{key: (step,) for key, step in STEPS.items()}, ESCAPE_HOTSPOT: ESCAPE_STEPS}
            assert {s.hotspot_id for s in added if s.skippable} == {ESCAPE_HOTSPOT}
            assert replace(edited, interaction_sequences=tuple(s for s in edited.interaction_sequences if s not in added)) == original
            for width in (390, 1440):
                load(saved, width)
                # The visible project-loaded report precedes the initial
                # interaction draft. Wait for the actual editor state first.
                expect(field("native-condition-selection")).to_have_value(re.compile(r".+ / .+ / .+"), timeout=30000)
                for hotspot in ("StatusPanel", "AlarmPanel"):
                    select("native-condition-sequence", f"{ROOM} / {hotspot} / LookAt [sonst/immer]")
                    expect(field("native-condition-selection")).to_have_value(
                        f"{ROOM} / {hotspot} / LookAt", timeout=30000)
                    expect(field("native-action-step-selection")).to_have_value(
                        f"{ROOM} / {hotspot} / LookAt / Schritt 1", timeout=30000)
                    expect(field("native-action-steps")).to_have_value(re.compile(
                        re.escape(STEPS[hotspot].target_id) + " laufen lassen"))
                select("native-condition-sequence", f"{ROOM} / {ESCAPE_HOTSPOT} / LookAt [sonst/immer]")
                expect(field("native-condition-selection")).to_have_value(f"{ROOM} / {ESCAPE_HOTSPOT} / LookAt")
                expect(field("native-action-steps")).to_have_value(re.compile(f"{ROBOT} laufen lassen"))
                expect(page.get_by_role("checkbox", name="Mit Escape überspringbar", exact=True)).to_be_checked()
            download("native-game-export-button", "native-game-export-file", game)
            with ZipFile(game) as bundle:
                assert parse_document(bundle.read("project.json").decode()) == parse_document(
                    compose_story_project(story, saved_raw))
                hashes = {name: sha256(bundle.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
            (output / "browser-walk-targets.json").write_text(json.dumps({
                "passed": True, "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
                "archive_sha256": sha256(game.read_bytes()).hexdigest(), "linked_sha256": hashes,
            }, indent=2) + "\n")
        except Exception:
            if page is not None:
                page.screenshot(path=str(output / "chrome-at-failure.png"), timeout=10000)
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    run(Path(sys.argv[1]))
