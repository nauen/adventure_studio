"""Set named walk and stand animations in the ordinary Studio and reopen on mobile."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, append_selected_sequence_step, compose_story_project
from adventure_studio.scumm_actor_movement_animation import MOVEMENT_ANIMATION_KINDS
from gradio_browser_v6_costume_preload import download
from test_native_object_script_running import source_fixture

ACTION = "Airlock / EvacuationPanel / Pull"
KEY = "Airlock|EvacuationPanel|Pull"
PILOT = "SpeakerPilot"
WALK_KIND, STAND_KIND = MOVEMENT_ANIMATION_KINDS


def run(output):
    output.mkdir()
    story, raw = source_fixture()
    raw = append_sequence_step(raw, "Airlock", "EvacuationPanel", "Pull", "Warten",
                               None, None, None, 1)
    raw = append_sequence_step(raw, "Airlock", "EvacuationPanel", "Open", WALK_KIND,
                               PILOT, "walk", None, None)
    for kind, animation, x, y, direction in (
        (STAND_KIND, "stand", None, None, None),
        ("Actor laufen lassen", None, 104, 132, None),
        ("Auf Actor warten", None, None, None, None),
        ("Actor drehen", None, None, None, "E"),
        ("Actor animieren", "stand", None, None, None),
    ):
        raw = append_selected_sequence_step(raw, "Airlock|EvacuationPanel|Open", kind, PILOT,
                                            animation, None, None, x=x, y=y, direction=direction)
    source = output / "original.studio.json"
    source.write_text(canonical_studio_project(story, compose_story_project(story, raw)))
    story, raw = parse_studio_project(source.read_text())
    steps_to_add = ((WALK_KIND, "gesture", None, None), (STAND_KIND, "walk", None, None),
                    ("Actor laufen lassen", None, 216, 132))
    expected = raw
    for kind, animation, x, y in steps_to_add:
        expected = append_selected_sequence_step(expected, KEY, kind, PILOT, animation, None, None, x=x, y=y)
    expected = parse_document(expected)
    saved = output / "saved.studio.json"
    archive = output / "studio.zip"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=35000)
        for width, load in ((1440, source), (390, saved)):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(45000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())

            def choose(id, label):
                widget = page.locator(f"#{id}")
                combo = widget.get_by_role("combobox")
                if combo.input_value() != label:
                    combo.click()
                    widget.get_by_role("option", name=label, exact=True).click()
                expect(combo).to_have_value(label)

            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(load))
            expect(page.locator("#story-change-report textarea")).to_have_value("Gemeinsames Studio-Projekt geladen")
            if width < 400:
                page.get_by_role("button", name="More tabs", exact=True).click()
                page.get_by_role("button", name="Native Interaktionsabläufe", exact=True).click()
            else:
                page.get_by_role("tab", name="Native Interaktionsabläufe", exact=True).click()
            expect(page.locator("#native-project-report textarea, #native-project-report input")).to_have_value(
                re.compile("Story, Actors, Costumes und Interaktionen gemeinsam geladen"))
            workspace = "#native-room-workspace"
            if page.locator(f"{workspace} button.label-wrap.open").count():
                page.locator(f"{workspace} button.label-wrap.open").click()
            choose("native-room", "Airlock")
            choose("native-hotspot", "EvacuationPanel")
            choose("native-condition-sequence", ACTION + " [sonst/immer]")
            expect(page.locator("#native-condition-selection textarea")).to_have_value(ACTION)
            steps = page.locator("#native-action-steps textarea")
            sequence = re.compile(r"Laufanimation für SpeakerPilot: gesture.*Ruheanimation für SpeakerPilot: walk.*216", re.S)
            if width > 400:
                for kind, animation, x, y in steps_to_add:
                    choose("native-action-kind", kind)
                    choose("native-action-actor", PILOT)
                    if animation is not None:
                        choose("native-action-animation", animation)
                    if x is not None:
                        for control, value in (("x", x), ("y", y)):
                            field = page.locator(f"#native-action-{control} input")
                            field.fill(str(value))
                            field.press("Tab")
                    page.locator("#native-action-add-selected").click()
                    expect(steps).to_have_value(re.compile(
                        "Laufanimation für SpeakerPilot: gesture" if kind == WALK_KIND else
                        "Ruheanimation für SpeakerPilot: walk" if kind == STAND_KIND else "216"))
                expect(steps).to_have_value(sequence)
                download(page, "studio-project-save", "studio-project-download", saved)
                stored_story, stored_raw = parse_studio_project(saved.read_text())
                assert stored_story == story and parse_document(stored_raw) == expected
            else:
                expect(steps).to_have_value(sequence)
                picker = page.locator("#native-action-step-pick")
                combo = picker.get_by_role("combobox")
                for kind, option, animation in ((WALK_KIND, "Laufanimation", "gesture"),
                                                (STAND_KIND, "Ruheanimation", "walk")):
                    if option not in combo.input_value():
                        combo.click()
                        picker.get_by_role("option", name=re.compile(option)).click()
                    expect(page.locator("#native-action-kind [role=combobox]")).to_have_value(kind)
                    expect(page.locator("#native-action-animation [role=combobox]")).to_have_value(animation)
                download(page, "native-game-export-button", "native-game-export-file", archive)
            page.context.close()
        browser.close()
    with ZipFile(archive) as linked:
        assert parse_document(linked.read("project.json").decode()) == expected
        hashes = {name: sha256(linked.read(name)).hexdigest()
                  for name in ("project.json", "tentacle.000", "tentacle.001")}
    (output / "browser-actor-movement-animation-roles.json").write_text(json.dumps({
        "linked_sha256": hashes, "project_sha256": sha256(saved.read_bytes()).hexdigest(),
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
