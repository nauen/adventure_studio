"""Reposition the existing marked Professor line using only normal Studio controls."""
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_classic_voice_link import project_classic_voice_plan, validate_classic_sou
from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_speech_placement import SpeechPlacement
from adventure_studio.studio_project import parse_studio_project
from gradio_browser_v6_actor_thought import open_editor
from gradio_browser_v6_costume_preload import download, select

POINT = SpeechPlacement(24, 88, "left")
IDENTITY = "Office / Door / Pull [sonst/immer]"


def run(output, seed):
    output.mkdir(parents=True, exist_ok=True)
    story, raw = parse_studio_project(seed.read_text())
    original = parse_document(raw)
    saved = output / "professor-marked-voice.studio.json"
    documents = []

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, path, archive in ((1440, seed, output / "adventure.zip"),
                                     (430, saved, output / "adventure-mobile.zip")):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_editor(page, path, width)
                select(page, "native-condition-sequence", IDENTITY)
                steps = page.locator("#native-action-steps textarea")
                expect(steps).to_have_value(re.compile("3 Mundmarken"))
                mode = page.get_by_role("radio", name="Fest, linksbündig")
                fixed_x = page.locator("#native-speech-x input")
                fixed_y = page.locator("#native-speech-y input")
                if width == 1440:
                    expect(fixed_x).to_be_hidden()
                    mode.check()
                    expect(fixed_x).to_be_visible()
                    fixed_x.fill(str(POINT.x))
                    fixed_y.fill(str(POINT.y))
                    page.locator("#native-action-replace").click()
                    expect(steps).to_have_value(re.compile(r"3 Mundmarken.*bei \(24, 88\)"))
                    download(page, "studio-project-save", "studio-project-download", saved)
                else:
                    expect(mode).to_be_checked()
                    expect(fixed_x).to_have_value(str(POINT.x))
                    expect(fixed_y).to_have_value(str(POINT.y))
                download(page, "native-game-export-button", "native-game-export-file", archive)
                documents.append(archive)
            except Exception:
                page.screenshot(path=str(output / f"positioned-speech-{width}-failure.png"), timeout=10000)
                raise
            finally:
                page.context.close()
        browser.close()

    assert documents[0].read_bytes() == documents[1].read_bytes()
    expected = replace(original, interaction_sequences=tuple(
        replace(seq, steps=(replace(seq.steps[0], placement=POINT), *seq.steps[1:]))
        if (seq.room, seq.hotspot_id, seq.verb) == ("Office", "Door", "Pull") else seq
        for seq in original.interaction_sequences))
    saved_story, saved_raw = parse_studio_project(saved.read_text())
    assert saved_story == story and parse_document(saved_raw) == expected
    with ZipFile(documents[0]) as bundle:
        doc = parse_document(bundle.read("project.json").decode())
        assert doc == expected
        plan = project_classic_voice_plan(doc)
        assert plan == project_classic_voice_plan(original)
        native = validate_classic_sou(bundle.read("tentacle.sou"), plan)
        assert len(native) == 1
        hashes = {name: hashlib.sha256(bundle.read(name)).hexdigest() for name in
                  ("tentacle.000", "tentacle.001", "tentacle.sou")}
    (output / "browser-professor-voice.json").write_text(json.dumps({
        "passed": True, "linked_sha256": hashes, "mobile_export_identical": True,
        "placement": [POINT.x, POINT.y, POINT.alignment],
        "saved_sha256": hashlib.sha256(saved.read_bytes()).hexdigest(),
        "archive_sha256": hashlib.sha256(documents[0].read_bytes()).hexdigest(),
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
