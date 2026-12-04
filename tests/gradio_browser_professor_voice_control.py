"""Change only the three mouth marks of the previously accepted Chrome download."""

from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_classic_voice_link import project_classic_voice_plan, validate_classic_sou
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import compose_story_project

SOURCE_HASH = "c86abf4e0e96e42264aa39bbb6089ce4b2ab9eaf4684d6194a6198d9ceff490a"
ORIGINAL_MARKS = (42, 94, 143)
MOVED_MARKS = (68, 120, 169)
IDENTITY = "Office / Door / Pull [sonst/immer]"


def run(source, output):
    output.mkdir(parents=True, exist_ok=True)
    assert sha256(source.read_bytes()).hexdigest() == SOURCE_HASH
    story, native = parse_studio_project(source.read_text())
    base = parse_document(compose_story_project(story, native))
    (sequence,) = [s for s in base.interaction_sequences
                   if (s.room, s.hotspot_id, s.verb) == ("Office", "Door", "Pull")]
    (line,) = sequence.steps
    assert line.native_mouth_ticks == ORIGINAL_MARKS
    expected = replace(base, interaction_sequences=tuple(
        replace(s, steps=(replace(line, native_mouth_ticks=MOVED_MARKS),)) if s == sequence else s
        for s in base.interaction_sequences
    ))
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])

        def select(field, label):
            entry = page.locator(f"#{field} input")
            if entry.input_value() != label:
                entry.press("ArrowDown", no_wait_after=True)
                option = page.locator(f"#{field}").get_by_role("option", name=label, exact=True)
                expect(option).to_be_visible(timeout=30000)
                option.click(no_wait_after=True)
            expect(entry).to_have_value(label, timeout=30000)

        def open_project(path):
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            expect(page.locator("#story-change-report textarea")).to_have_value(
                "Gemeinsames Studio-Projekt geladen", timeout=60000)
            page.get_by_role("tab", name="Native Interaktionsabläufe").click(timeout=60000)
            select("native-room", "Office")
            select("native-condition-sequence", IDENTITY)
            # Selecting an existing one-step interaction may preselect its first step.
            expect(page.locator("#native-action-steps textarea, #native-action-steps input")).to_have_value(
                re.compile(r"3 Mundmarken"), timeout=30000)
            box = page.locator("#native-classic-voice")
            box.get_by_text("Native Sprache und Mundbewegung", exact=True).click()
            return box

        def download(button, area, target):
            page.locator(button).press("Enter", no_wait_after=True)
            link = page.locator(f"{area} a[download]").first
            expect(link).to_be_visible(timeout=240000)
            with page.expect_download(timeout=60000) as artifact:
                link.click(no_wait_after=True)
            artifact.value.save_as(str(target))

        page = browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
        box = open_project(source)
        ticks = box.locator("#native-classic-voice-ticks textarea, #native-classic-voice-ticks input")
        expect(ticks).to_have_value("42, 94, 143", timeout=30000)
        ticks.fill("68, 120, 169")
        box.locator("#native-classic-voice-save").click()
        expect(page.locator("#native-project-report textarea, #native-project-report input")).to_have_value(
            "Native Sprachwiedergabe und Mundmarken gespeichert.", timeout=60000)
        saved = output / "professor-marked-voice.studio.json"
        download("#studio-project-save", "#studio-project-download", saved)
        saved_story, saved_native = parse_studio_project(saved.read_text())
        assert saved_story == story and parse_document(compose_story_project(saved_story, saved_native)) == expected

        page.close()
        page = browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
        box = open_project(saved)
        expect(box.locator("#native-classic-voice-ticks textarea, #native-classic-voice-ticks input")).to_have_value(
            "68, 120, 169", timeout=30000)
        game = output / "adventure.zip"
        download("#native-game-export-button", "#native-game-export-file", game)
        browser.close()

    with ZipFile(game) as bundle:
        doc = parse_document(bundle.read("project.json").decode())
        assert doc == expected and bundle.read("story.json").decode() == story
        plan = project_classic_voice_plan(doc)
        result = validate_classic_sou(bundle.read("tentacle.sou"), plan)
        assert len(result) == len(plan) == 1
        assert plan[0].voc == project_classic_voice_plan(base)[0].voc
        hashes = {name: sha256(bundle.read(name)).hexdigest()
                  for name in ("tentacle.000", "tentacle.001", "tentacle.sou")}
    (output / "browser-professor-voice.json").write_text(json.dumps({
        "passed": True, "studio_sha256": sha256(saved.read_bytes()).hexdigest(),
        "linked_sha256": hashes, "mouth_marks": MOVED_MARKS,
        "speech_offset": result[0].offset, "control_size": result[0].control_size,
        "voc_sha256": sha256(plan[0].voc).hexdigest(),
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
