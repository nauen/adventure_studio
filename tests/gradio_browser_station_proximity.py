"""Author complementary proximity conditions and reopen the same saved Station 7 export."""
from hashlib import sha256
import json
from pathlib import Path
import re
import tempfile
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import MoveActorStep, MoveObjectStep, parse_document
from adventure_studio.scumm_actor_scale import ActorScaleStep
from adventure_studio.scumm_room_palette_actions import RoomColor
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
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


def run(output, previously_authored=None, *, point=False, scale=False, room_object=False, current_scale=False):
    scale_fixture = scale or current_scale
    first_op, second_op = (">=", "<") if current_scale else ("<=", ">")
    uses_point = point or room_object
    x, y = (104, 40) if room_object else (80, 130)
    subject = "AlarmPanel" if room_object else TECH
    subject_label = "Alarm ausloesen (Raumobjekt: AlarmPanel)" if room_object else f"Technikerin ({TECH})"
    condition = f"native:actor-distance:{TECH}:point:80:130" if point else CONDITION
    boundary = 48 if uses_point else 300 if scale else 64
    target_name = f"Raumpunkt ({x}, {y})" if uses_point else ROBOT if scale else "Relay"
    target_choice = "Raumpunkt" if uses_point else "Figur: Wartungsroboter" if scale else "Raumobjekt: Ersatzrelais"
    steps_by_hotspot = ({
        "Door2": (MoveActorStep(TECH, 32, 81), RoomColor(12, 115, 121, 131)),
        "Robot": (MoveActorStep(TECH, 32, 85),),
    } if point else STEPS)
    if scale:
        condition = f"native:actor-distance:{TECH}:actor:{ROBOT}"
        steps_by_hotspot = {
            "Door2": (ActorScaleStep(ROBOT, 127),),
            "AlarmPanel": (ActorScaleStep(ROBOT, 255),),
        }
    if current_scale:
        condition = f"native:actor-scale-x:{ROBOT}"
        boundary = 200
        steps_by_hotspot = {
            "Door2": (ActorScaleStep(ROBOT, 127),),
            "AlarmPanel": (ActorScaleStep(ROBOT, 255),),
        }
    if room_object:
        condition = f"native:actor-distance:object@{subject}:point:{x}:{y}"
        steps_by_hotspot = {
            "Door2": (MoveObjectStep(subject, 80, 40), RoomColor(12, 115, 121, 131)),
            "Robot": (MoveObjectStep(subject, 40, 40),),
        }
    output.mkdir(parents=True, exist_ok=True)
    source, saved, game = (output / name for name in
                           ("station-existing.studio.json", "station-proximity.studio.json", "adventure.zip"))
    with tempfile.TemporaryDirectory() as work:
        source.write_text(author_project(EXAMPLE.read_text(), Path(work)))
    story, raw = parse_studio_project(source.read_text())
    expected = raw
    for hotspot, actions in steps_by_hotspot.items():
        for step in actions:
            if isinstance(step, MoveActorStep):
                expected = append_sequence_step(expected, ROOM, hotspot, "LookAt", "Actor versetzen",
                                                TECH, None, None, None, step.x, step.y)
            elif isinstance(step, ActorScaleStep):
                expected = append_sequence_step(expected, ROOM, hotspot, "LookAt", "Actor Größe festlegen",
                                                ROBOT, None, None, step.scale)
            elif isinstance(step, MoveObjectStep):
                expected = append_sequence_step(expected, ROOM, hotspot, "LookAt", "Objekt versetzen",
                                                None, None, step.hotspot_id, 1, step.x, step.y)
            else:
                expected = append_sequence_step(expected, ROOM, hotspot, "LookAt", "Raumfarbe setzen",
                                                None, None, None, 12, subtitle=RESET)
    expected = append_sequence_step(expected, *PANEL, "Raumfarbe setzen", None, None, None, 12, subtitle=NEAR)
    if uses_point or scale_fixture:
        # Seed only the existing movement, scale and marker witnesses. All distance
        # conditions, the alternative and its distinct effect are authored below.
        source.write_text(canonical_studio_project(story, expected))
        assert not any(item.condition_native for item in parse_document(expected).interaction_sequences
                       if (item.room, item.hotspot_id, item.verb) == PANEL)
        seeded_label = next(label for label, identity in sequence_choices(expected) if identity == IDENTITY)
    expected = set_sequence_condition(expected, IDENTITY, condition, boundary, first_op)
    key = next(value for _, value in sequence_choices(expected) if value.startswith(IDENTITY))
    expected = duplicate_sequence_variant(expected, key, condition, boundary, second_op)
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
            expect(field("native-action-amount")).to_have_accessible_name("Palettenplatz (0–255)", timeout=30000)
            fill("native-action-amount", 12)
            fill("native-action-subtitle", value)
            expect(field("native-action-amount")).to_have_value("12")
            expect(field("native-action-subtitle")).to_have_value(value)
            return f"Raumfarbe: Platz 12 → {value}"

        def wait_for_condition_draft():
            # Selecting the stored variant updates its dropdown before the queued
            # condition form is ready. Wait for the author-visible draft identity.
            expect(field("native-condition-selection")).to_have_value(
                f"{ROOM} / StatusPanel / Close", timeout=30000)

        def select_rule(operator):
            clause = (f"{ROBOT}: Aktuelle Figurengröße" if current_scale else f"Abstand: {subject} zu {target_name}")
            select("native-condition-sequence", f"{ROOM} / StatusPanel / Close [wenn {clause} {operator} {boundary}]")
            wait_for_condition_draft()
            if current_scale:
                expect(field("native-condition-object")).to_have_value("Wartungsroboter: Aktuelle Größe")
                expect(field("native-condition-state")).to_have_accessible_name("Aktuelle Figurengröße (255 = normal)")
            else:
                expect(field("native-condition-box")).to_have_value(target_choice)
            expect(field("native-condition-state")).to_have_value(str(boundary))
            expect(field("native-condition-operator")).to_have_value(operator)
            if uses_point:
                expect(field("native-condition-point-x")).to_have_value(str(x))
                expect(field("native-condition-point-y")).to_have_value(str(y))

        try:
            if previously_authored is None:
                load(source, 1440)
                if uses_point or scale_fixture:
                    select("native-condition-sequence", seeded_label)
                else:
                    for hotspot, steps in steps_by_hotspot.items():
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
                wait_for_condition_draft()
                if current_scale:
                    select("native-condition-object", "Wartungsroboter: Aktuelle Größe")
                else:
                    select("native-condition-object", f"Abstand: {subject_label}")
                    select("native-condition-box", target_choice)
                if uses_point:
                    expect(field("native-condition-point-x")).to_have_accessible_name("Raumpunkt X")
                    expect(field("native-condition-point-y")).to_have_accessible_name("Raumpunkt Y")
                    fill("native-condition-point-x", 320)
                    fill("native-condition-point-y", y)
                fill("native-condition-state", boundary)
                select("native-condition-operator", first_op)
                page.locator("#native-condition-save").click()
                if uses_point:
                    expect(page.get_by_text(re.compile("Bitte einen Raumpunkt innerhalb"))).to_be_visible(timeout=30000)
                    fill("native-condition-point-x", x)
                    page.locator("#native-condition-save").click()
                select_rule(first_op)
                select("native-condition-operator", second_op)
                page.locator("#native-variant-add").click()
                select_rule(second_op)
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
                select_rule(first_op)
                expect(field("native-action-steps")).to_have_value(re.compile(re.escape(NEAR)))
                select_rule(second_op)
                expect(field("native-action-steps")).to_have_value(re.compile(re.escape(FAR)))
            download("native-game-export-button", "native-game-export-file", game)
            with ZipFile(game) as bundle:
                assert parse_document(bundle.read("project.json").decode()) == parse_document(
                    compose_story_project(story, saved_raw))
                hashes = {name: sha256(bundle.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
            (output / "browser-proximity.json").write_text(json.dumps({
                "passed": True, "authored_here": previously_authored is None, "point": point, "scale": scale,
                "room_object": room_object, "current_scale": current_scale,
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
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("previously_authored", nargs="?", type=Path)
    variant = parser.add_mutually_exclusive_group()
    variant.add_argument("--point", action="store_true")
    variant.add_argument("--scale", action="store_true")
    variant.add_argument("--room-object", action="store_true")
    variant.add_argument("--current-scale", action="store_true")
    options = parser.parse_args()
    run(options.output, options.previously_authored, point=options.point, scale=options.scale,
        room_object=options.room_object, current_scale=options.current_scale)
