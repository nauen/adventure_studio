"""Bind a speech behavior in the normal figure form, reopen, export and clear it."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_actors import add_costume_frame, set_costume_speaking_pose
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, set_sequence_condition
from gradio_browser_v6_costume_preload import download, select
from prepare_professor_voice_frame import run as make_mouth
from test_native_actor_talk_behavior import ACTOR, ROOM, fixture


def seed():
    story, raw, cue = fixture()
    from examples.build_professor import EXAMPLE, author_project
    with TemporaryDirectory() as work:
        root = Path(work)
        author_project(EXAMPLE.read_text(), root)
        mouth = root / "mouth.png"
        make_mouth(root / "assistant.png", mouth)
        raw = add_costume_frame(raw, "AssistantCoat", str(mouth), "MouthOpen")
    raw = set_costume_speaking_pose(raw, "AssistantCoat", "MouthOpen")
    raw = append_sequence_step(raw, ROOM, "Door", "Pull", "Gesprochene Zeile", ACTOR, None, None, None,
                               subtitle="This old notebook has a matching seal.")
    for value, label, y in ((0, "NO STATEMENT", 22), (1, "STATEMENT RECORDED", 64)):
        raw = append_sequence_step(raw, ROOM, "Door", "Push", "Raummeldung anzeigen",
                                   None, None, None, None, x=38, y=y, subtitle=label)
        raw = set_sequence_condition(raw, f"{ROOM}|Door|Push", "var:AssistantSpoke", value)
    return story, raw, cue


def run(output: Path):
    output.mkdir(parents=True, exist_ok=True)
    story, raw, cue = seed()
    seed_path, saved, archive, cleared = (output / name for name in
                                         ("seed.studio.json", "speech.studio.json", "adventure.zip", "cleared.studio.json"))
    seed_path.write_text(canonical_studio_project(story, raw))
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        for width, entry in ((1440, seed_path), (430, saved)):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            expect.set_options(timeout=60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
                page.locator("#studio-project-file input[type=file]").set_input_files(str(entry))
                expect(page.locator("#story-change-report textarea")).to_have_value("Gemeinsames Studio-Projekt geladen")
                native = page.get_by_role("tab", name="Native Interaktionsabläufe", exact=True)
                if width == 430:
                    page.get_by_role("button", name="More tabs", exact=True).click()
                    page.get_by_role("button", name="Native Interaktionsabläufe", exact=True).click()
                else:
                    native.click()
                expect(native).to_have_attribute("aria-selected", "true")
                report = page.locator("#native-project-report :is(textarea,input)").first
                expect(report).to_have_value(re.compile("Story, Actors, Costumes und Interaktionen gemeinsam geladen"))
                select(page, "native-placement-actor", ACTOR)
                field = page.locator("#native-talk-cue").get_by_role("combobox")
                label = f"Aussage protokollieren ({ROOM})"
                if width == 1440:
                    select(page, "native-talk-cue", label)
                    page.locator("#native-talk-cue-save").click()
                    expect(report).to_have_value("Sprechverhalten gespeichert.")
                    expect(field).to_have_value(label)
                    download(page, "studio-project-save", "studio-project-download", saved)
                else:
                    expect(field).to_have_value(label)
                    download(page, "native-game-export-button", "native-game-export-file", archive)
                    field.click()
                    page.locator("#native-talk-cue").get_by_role("option", name="Kein Ablauf", exact=True).click()
                    page.locator("#native-talk-cue-save").click()
                    expect(report).to_have_value("Sprechverhalten gespeichert.")
                    download(page, "studio-project-save", "studio-project-download", cleared)
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                raise
            finally:
                page.context.close()
        browser.close()

    def binding(path, expected):
        saved_story, saved_raw = parse_studio_project(path.read_text())
        assert saved_story == story
        doc = parse_document(saved_raw)
        assert next(a.talk_cue for a in doc.actors if a.id == ACTOR) == expected
        assert doc.room_cues == parse_document(raw).room_cues
        return doc

    doc = binding(saved, cue)
    assert binding(cleared, None) == parse_document(raw)
    with ZipFile(archive) as bundle:
        assert parse_document(bundle.read("project.json").decode()) == doc
        hashes = {name: sha256(bundle.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
    (output / "browser-talk-report.json").write_text(json.dumps({
        "passed": True, "cleared": True, "reopen_width": 430, "linked_sha256": hashes,
        "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
