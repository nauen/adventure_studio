"""Author relative-facing actions and verify the same saved Station 7 export."""
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import tempfile
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import DelayStep, MoveActorStep, parse_document
from adventure_studio.scumm_room_palette_actions import RoomColor
from adventure_studio.scumm_walk_target import (
    FACE_ACTOR_KIND, FACE_OBJECT_KIND, FaceActorTargetStep,
)
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import compose_story_project
from examples.build_station import EXAMPLE, author_project
from station_actor_direction_artwork import model_only_direction_costume


ROOM, TECH, ROBOT = "Service", "SpeakerTechnician", "SpeakerRobot"
PHASE_MARKER = 12
START = (145, 41, 204)
FINISH = (34, 236, 114)
RESET = (115, 121, 131)
STEPS = {
    "AlarmPanel": (FaceActorTargetStep(ROBOT, "object", "Door2"), RoomColor(PHASE_MARKER, *RESET)),
    "StatusPanel": (RoomColor(PHASE_MARKER, *START), DelayStep(3),
                    FaceActorTargetStep(ROBOT, "actor", TECH), RoomColor(PHASE_MARKER, *FINISH)),
    "Relay": (MoveActorStep(TECH, 304, 85), RoomColor(PHASE_MARKER, *RESET)),
}
ESCAPE_HOTSPOT = "StatusPanel"


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    source, saved, game = (output / name for name in
                           ("station-existing.studio.json", "station-facing-targets.studio.json", "adventure.zip"))
    with tempfile.TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        raw = model_only_direction_costume(raw, Path(work) / "directions")
        source.write_text(canonical_studio_project(story, raw))
    original = parse_document(raw)
    area = next(room for room in original.rooms if room.name == ROOM)
    target = next(item for item in area.hotspots if item.id == "Door2")
    tech = next(actor for actor in original.actors if actor.id == TECH)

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
            elif isinstance(step, RoomColor):
                select("native-action-kind", "Raumfarbe setzen")
                expect(field("native-action-amount")).to_have_accessible_name("Palettenplatz (0–255)")
                fill("native-action-amount", step.index)
                color = "#" + "".join(f"{channel:02x}" for channel in step.rgb)
                fill("native-action-subtitle", color)
                expected = f"Raumfarbe: Platz {step.index} → {color}"
            else:
                kind, destination = ((FACE_ACTOR_KIND, tech.display_name or tech.id)
                                     if step.target_kind == "actor"
                                     else (FACE_OBJECT_KIND, target.label or target.id))
                select("native-action-kind", kind)
                select("native-action-actor", ROBOT)
                select("native-action-target", destination)
                expect(field("native-action-amount")).to_be_hidden()
                expect(field("native-action-face-direction")).to_be_hidden()
                expected = f"{ROBOT} zu {step.target_id} drehen"
            page.locator("#native-action-add").click()
            expect(field("native-action-steps")).to_have_value(re.compile(re.escape(expected)), timeout=30000)

        try:
            load(source, 1440)
            for hotspot, steps in STEPS.items():
                for step in steps:
                    append(hotspot, step)
            select("native-condition-sequence", f"{ROOM} / {ESCAPE_HOTSPOT} / LookAt [sonst/immer]")
            expect(field("native-condition-selection")).to_have_value(f"{ROOM} / {ESCAPE_HOTSPOT} / LookAt")
            page.get_by_role("checkbox", name="Mit Escape überspringbar", exact=True).check()
            page.get_by_role("button", name="Skip-Einstellung speichern", exact=True).click()
            expect(field("native-project-report")).to_have_value("Escape-Überspringen gespeichert", timeout=30000)
            download("studio-project-save", "studio-project-download", saved)
            saved_story, saved_raw = parse_studio_project(saved.read_text())
            assert saved_story == story
            edited = parse_document(saved_raw)
            added = tuple(s for s in edited.interaction_sequences if s.room == ROOM
                          and s.verb == "LookAt" and s.hotspot_id in STEPS)
            assert {s.hotspot_id: s.steps for s in added} == STEPS
            assert {s.hotspot_id for s in added if s.skippable} == {ESCAPE_HOTSPOT}
            assert replace(edited, interaction_sequences=tuple(s for s in edited.interaction_sequences if s not in added)) == original
            for width in (390, 1440):
                load(saved, width)
                # The visible project-loaded report precedes the initial
                # interaction draft. Wait for the actual editor state first.
                expect(field("native-condition-selection")).to_have_value(re.compile(r".+ / .+ / .+"), timeout=30000)
                for hotspot, target_id in (("AlarmPanel", "Door2"), ("StatusPanel", TECH)):
                    select("native-condition-sequence", f"{ROOM} / {hotspot} / LookAt [sonst/immer]")
                    expect(field("native-condition-selection")).to_have_value(f"{ROOM} / {hotspot} / LookAt")
                    expect(field("native-action-steps")).to_have_value(re.compile(
                        f"{ROBOT} zu {target_id} drehen"))
                expect(page.get_by_role("checkbox", name="Mit Escape überspringbar", exact=True)).to_be_checked()
            download("native-game-export-button", "native-game-export-file", game)
            with ZipFile(game) as bundle:
                assert parse_document(bundle.read("project.json").decode()) == parse_document(
                    compose_story_project(story, saved_raw))
                hashes = {name: sha256(bundle.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
            (output / "browser-facing-targets.json").write_text(json.dumps({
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
