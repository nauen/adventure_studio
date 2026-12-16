"""Save a thought at the normal authoring entry point and reopen that same project."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import VoiceLineStep, parse_document
from adventure_studio.studio_actors import add_costume_frame, set_costume_speaking_pose, set_actor_talk_cue
from adventure_studio.studio_project import canonical_studio_project
from adventure_studio.studio_sequences import THOUGHT_KIND, append_sequence_step
from examples.build_professor import EXAMPLE, author_project
from gradio_browser_v6_costume_preload import download, select
from gradio_browser_v6_script_cache import choose_action
from prepare_professor_voice_frame import run as make_mouth
from test_native_actor_talk_behavior import ACTOR, ROOM, fixture

THOUGHT = "The seal matches the notebook."
SPEECH = "Please wait here while I check the seal."


def seed(path):
    story, raw, cue = fixture()
    with TemporaryDirectory() as work:
        root = Path(work)
        author_project(EXAMPLE.read_text(), root)
        mouth = root / "mouth.png"
        make_mouth(root / "assistant.png", mouth)
        raw = add_costume_frame(raw, "AssistantCoat", str(mouth), "MouthOpen")
    raw = set_costume_speaking_pose(raw, "AssistantCoat", "MouthOpen")
    raw = set_actor_talk_cue(raw, ACTOR, cue)
    raw = append_sequence_step(raw, ROOM, "Door", "Pull", "Gesprochene Zeile",
                               ACTOR, None, None, None, subtitle=SPEECH)
    path.write_text(canonical_studio_project(story, raw))


def open_editor(page, path, width):
    page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
    page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
    expect(page.locator("#story-change-report textarea")).to_have_value("Gemeinsames Studio-Projekt geladen")
    tab = page.get_by_role("tab", name="Native Interaktionsabläufe", exact=True)
    if width == 430:
        page.get_by_role("button", name="More tabs", exact=True).click()
        page.get_by_role("button", name="Native Interaktionsabläufe", exact=True).click()
    else:
        tab.click()
    expect(tab).to_have_attribute("aria-selected", "true")
    expect(page.locator("#native-project-report :is(textarea,input)").first).to_have_value(
        re.compile("Story, Actors, Costumes und Interaktionen gemeinsam geladen"))
    select(page, "native-room", ROOM)
    select(page, "native-hotspot", "Door")


def run(output, author_only=False):
    output.mkdir(parents=True, exist_ok=True)
    original, saved, archive = (output / name for name in ("seed.studio.json", "thought.studio.json", "adventure.zip"))
    seed(original)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, path in ((1440, original), (430, saved)):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_editor(page, path, width)
                text = page.locator("#native-action-subtitle textarea")
                if width == 1440:
                    select(page, "native-action-verb", "Push")
                    choose_action(page, THOUGHT_KIND)
                    select(page, "native-action-actor", "Assistentin")
                    expect(page.locator("#native-action-target input")).to_be_hidden()
                    expect(text).to_be_visible()
                    text.fill(THOUGHT)
                    page.locator("#native-action-add").click()
                select(page, "native-condition-sequence", f"{ROOM} / Door / Push [sonst/immer]")
                expect(page.locator("#native-action-steps textarea")).to_have_value(
                    f"1. Gedanke ({ACTOR}): {THOUGHT}")
                if width == 1440:
                    download(page, "studio-project-save", "studio-project-download", saved)
                elif not author_only:
                    download(page, "native-game-export-button", "native-game-export-file", archive)
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                raise
            finally:
                page.context.close()
        browser.close()
    if author_only:
        return
    with ZipFile(archive) as linked:
        doc = parse_document(linked.read("project.json").decode())
        steps = {seq.verb: seq.steps for seq in doc.interaction_sequences
                 if (seq.room, seq.hotspot_id) == (ROOM, "Door") and seq.verb in {"Push", "Pull"}}
        assert steps == {"Push": (VoiceLineStep(None, THOUGHT, ACTOR, thought=True),),
                         "Pull": (VoiceLineStep(None, SPEECH, ACTOR),)}
        hashes = {name: sha256(linked.read(name)).hexdigest() for name in
                  ("tentacle.000", "tentacle.001", "project.json")}
    (output / "browser-thought-report.json").write_text(json.dumps({
        "passed": True, "reopen_width": 430, "linked_sha256": hashes,
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
        "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]), author_only="--author-only" in sys.argv[2:])
