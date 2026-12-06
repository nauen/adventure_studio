"""Author complementary proximity conditions and reopen the same saved Station 7 export."""
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import tempfile
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import MoveActorStep, parse_document
from adventure_studio.scumm_room_palette_actions import RoomColor
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import (append_sequence_step, compose_story_project,
                                               duplicate_sequence_variant, replace_sequence_step,
                                               sequence_choices, set_sequence_condition)
from examples.build_station import EXAMPLE, author_project


ROOM, TECH, ROBOT = "Service", "SpeakerTechnician", "SpeakerRobot"
PANEL = (ROOM, "StatusPanel", "Close")
IDENTITY = "|".join(PANEL)
CONDITION = f"native:actor-distance:{TECH}:object:Relay"
NEAR = "#fa3060"
FAR = "#30faf0"
RESET = "#737983"
STEPS = {
    "Door2": (MoveActorStep(TECH, 31, 85), RoomColor(12, 115, 121, 131)),
    "Robot": (MoveActorStep(TECH, 33, 85),),
}


def run(output, previously_authored=None):
    output.mkdir(parents=True, exist_ok=True)
    source, saved, game = (output / name for name in
                           ("station-existing.studio.json", "station-proximity.studio.json", "adventure.zip"))
    with tempfile.TemporaryDirectory() as work:
        source.write_text(author_project(EXAMPLE.read_text(), Path(work)))
    story, raw = parse_studio_project(source.read_text())
    expected = raw
    for hotspot, actions in STEPS.items():
        for step in actions:
            if isinstance(step, MoveActorStep):
                expected = append_sequence_step(expected, ROOM, hotspot, "LookAt", "Actor versetzen",
                                                TECH, None, None, None, step.x, step.y)
            else:
                expected = append_sequence_step(expected, ROOM, hotspot, "LookAt", "Raumfarbe setzen",
                                                None, None, None, 12, subtitle=RESET)
    expected = append_sequence_step(expected, *PANEL, "Raumfarbe setzen", None, None, None, 12, subtitle=NEAR)
    expected = set_sequence_condition(expected, IDENTITY, CONDITION, 64, "<=")
    key = next(value for _, value in sequence_choices(expected) if value.startswith(IDENTITY))
    expected = duplicate_sequence_variant(expected, key, CONDITION, 64, ">")
    alternate = next(value for _, value in sequence_choices(expected)
                     if value.startswith(IDENTITY) and value != key)
    expected = replace_sequence_step(expected, alternate, 0, "Raumfarbe setzen", None, None, None, 12, subtitle=FAR)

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

        def begin(hotspot, verb):
            select("native-hotspot", hotspot)
            select("native-action-verb", verb)

        def color(value):
            select("native-action-kind", "Raumfarbe setzen")
            expect(field("native-action-amount")).to_have_accessible_name("Palettenplatz (0–255)")
            fill("native-action-amount", 12)
            fill("native-action-subtitle", value)
            return f"Raumfarbe: Platz 12 → {value}"

        def select_rule(operator):
            select("native-condition-sequence",
                   f"{ROOM} / StatusPanel / Close [wenn Abstand: {TECH} zu Relay {operator} 64]")
            expect(field("native-condition-selection")).to_have_value(f"{ROOM} / StatusPanel / Close")
            expect(field("native-condition-box")).to_have_value("Raumobjekt: Ersatzrelais")
            expect(field("native-condition-state")).to_have_value("64")
            expect(field("native-condition-operator")).to_have_value(operator)

        try:
            if previously_authored is None:
                load(source, 1440)
                for hotspot, steps in STEPS.items():
                    for step in steps:
                        begin(hotspot, "LookAt")
                        if isinstance(step, MoveActorStep):
                            select("native-action-kind", "Actor versetzen")
                            select("native-action-actor", TECH)
                            fill("native-action-x", step.x)
                            fill("native-action-y", step.y)
                            summary = f"{TECH}: zu ({step.x}, {step.y}) setzen"
                        else:
                            summary = color(RESET)
                        page.locator("#native-action-add").click()
                        expect(field("native-action-steps")).to_have_value(re.compile(re.escape(summary)), timeout=30000)
                begin("StatusPanel", "Close")
                summary = color(NEAR)
                page.locator("#native-action-add").click()
                expect(field("native-action-steps")).to_have_value(re.compile(re.escape(summary)), timeout=30000)
                expect(field("native-condition-selection")).to_have_value(f"{ROOM} / StatusPanel / Close")
                select("native-condition-object", f"Abstand: Technikerin ({TECH})")
                select("native-condition-box", "Raumobjekt: Ersatzrelais")
                fill("native-condition-state", 64)
                select("native-condition-operator", "<=")
                page.locator("#native-condition-save").click()
                select_rule("<=")
                select("native-condition-operator", ">")
                page.locator("#native-variant-add").click()
                select_rule(">")
                expect(field("native-action-step-selection")).to_have_value(f"{ROOM} / StatusPanel / Close / Schritt 1")
                summary = color(FAR)
                page.locator("#native-action-replace").click()
                expect(field("native-action-steps")).to_have_value(re.compile(re.escape(summary)), timeout=30000)
                download("studio-project-save", "studio-project-download", saved)
            else:
                saved.write_bytes(previously_authored.read_bytes())
            saved_story, saved_raw = parse_studio_project(saved.read_text())
            assert saved_story == story and parse_document(saved_raw) == parse_document(expected)
            for width in (390, 1440):
                load(saved, width)
                expect(field("native-condition-selection")).to_have_value(re.compile(r".+ / .+ / .+"), timeout=30000)
                select_rule("<=")
                expect(field("native-action-steps")).to_have_value(re.compile(re.escape(NEAR)))
                select_rule(">")
                expect(field("native-action-steps")).to_have_value(re.compile(re.escape(FAR)))
            download("native-game-export-button", "native-game-export-file", game)
            with ZipFile(game) as bundle:
                assert parse_document(bundle.read("project.json").decode()) == parse_document(
                    compose_story_project(story, saved_raw))
                hashes = {name: sha256(bundle.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
            (output / "browser-proximity.json").write_text(json.dumps({
                "passed": True, "authored_here": previously_authored is None,
                "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
                "archive_sha256": sha256(game.read_bytes()).hexdigest(), "linked_sha256": hashes,
            }, indent=2) + "\n")
        except Exception:
            if page is not None:
                page.screenshot(path=str(output / "chrome-at-failure.png"), timeout=10000)
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
