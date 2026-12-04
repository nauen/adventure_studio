"""Author the existing Professor's assistant with marked native speech in Chrome."""

from contextlib import suppress
from hashlib import sha256
import json
import os
from pathlib import Path
import re
from zipfile import ZipFile

from playwright.sync_api import Error as BrowserError, expect, sync_playwright

from adventure_studio.scumm_classic_voice_link import project_classic_voice_plan, validate_classic_sou
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project


ACTOR = "SpeakerAssistant"
ROOM = "Office"
OBJECT = "Door"
COSTUME = "OfficeAssistantSpeaking"
SOUND = "AssistantNaturalVoice"
MARKS = (42,94,143)


def run(evidence: Path, source: Path, original_png: Path, mouth_png: Path, voc: Path, subtitle: str):
    evidence.mkdir(parents=True,exist_ok=True)
    story, original_raw = parse_studio_project(source.read_text())
    original = parse_document(original_raw)

    def verify(raw):
        doc = parse_document(raw)
        matching = [s for s in doc.interaction_sequences if (s.room,s.hotspot_id,s.verb)==(ROOM,OBJECT,"Pull")]
        assert len(matching)==1 and matching[0].skippable and len(matching[0].steps)==1
        (line,) = matching[0].steps
        assert line.actor_id==ACTOR and line.sound_id==SOUND and line.text==subtitle and line.native_mouth_ticks==MARKS
        assert tuple(s for s in doc.interaction_sequences if s is not matching[0])==original.interaction_sequences
        assert doc.rooms==original.rooms
        assert tuple(a for a in doc.actors if a.id!=ACTOR)==tuple(a for a in original.actors if a.id!=ACTOR)
        assert next(a for a in doc.actors if a.id==ACTOR).costume==COSTUME
        assert tuple(c for c in doc.costumes if c.name!=COSTUME)==original.costumes
        coat=next(c for c in doc.costumes if c.name==COSTUME)
        frames={a.name:next(d.commands for d in a.directions if d.direction=="W") for a in coat.animations}
        assert frames["talk_start"]==("MouthOpen",) and frames["talk_stop"]==frames["stand"]
        return doc

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome",headless=True,args=["--no-sandbox"])
        page = None

        def open_project(path):
            nonlocal page
            if page is not None:
                page.close()
            page = browser.new_page(viewport={"width":1440,"height":900},accept_downloads=True)
            page.goto("http://127.0.0.1:7860/",wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            expect(page.locator("#story-change-report textarea")).to_have_value("Gemeinsames Studio-Projekt geladen",timeout=60000)
            tab=page.get_by_role("tab",name="Native Interaktionsabläufe")
            tab.click(timeout=60000)
            expect(tab).to_have_attribute("aria-selected","true",timeout=30000)
            expect(status()).to_have_value(re.compile("Story, Actors, Costumes und Interaktionen gemeinsam geladen"),timeout=60000)

        def status():
            return page.locator("#native-project-report textarea, #native-project-report input")

        def select(element, text, regex=None):
            field=page.locator(f"#{element} input")
            if field.input_value()!=text:
                field.press("ArrowDown",no_wait_after=True)
                option=page.locator(f"#{element}").get_by_role("option",name=text,exact=True)
                expect(option).to_be_visible(timeout=30000)
                option.click(no_wait_after=True)
            expect(field).to_have_value(regex if regex is not None else text,timeout=30000)

        def click(text):
            page.get_by_role("button",name=text,exact=True).click(timeout=60000)

        def asset_change(text):
            click(text)
            expect(status()).to_have_value("Actor-/Costume-Daten geändert und validiert",timeout=60000)

        def receive(field, target):
            link=page.locator(f"{field} a[download]").first
            expect(link).to_be_visible(timeout=240000)
            with page.expect_download(timeout=60000) as artifact:
                link.click(no_wait_after=True)
            artifact.value.save_as(str(target))

        try:
            open_project(source)
            select("native-room",ROOM)
            page.locator("#native-costume-file input[type=file]").set_input_files(str(original_png))
            page.locator("#native-costume-name input, #native-costume-name textarea").fill(COSTUME)
            asset_change("Costume aus PNG erstellen")
            select("native-costume-select",COSTUME)
            page.locator("#native-frame-file input[type=file]").set_input_files(str(mouth_png))
            page.locator("#native-frame-id input, #native-frame-id textarea").fill("MouthOpen")
            asset_change("Frame zur Costume hinzufügen")
            select("native-speaking-frame","MouthOpen")
            asset_change("Frame als Sprechpose verwenden")
            select("native-room",ROOM)
            select("native-action-actor",ACTOR)
            select("native-costume-select",COSTUME)
            asset_change("Ausgewähltem Actor diese Costume zuweisen")

            select("native-room",ROOM)
            page.locator("#native-voc-file input[type=file]").set_input_files(str(voc))
            page.locator("#native-voc-id input, #native-voc-id textarea").fill(SOUND)
            click("VOC dem Raum zuweisen")
            expect(status()).to_have_value(re.compile("VOC AssistantNaturalVoice für Office gespeichert"),timeout=60000)
            select("native-hotspot",OBJECT)
            select("native-action-verb","Pull")
            select("native-action-kind","Gesprochene Zeile")
            select("native-action-actor",ACTOR)
            select("native-action-target",f"Sound: {SOUND}",re.compile(f"(?:Sound: )?{SOUND}"))
            page.locator("#native-action-subtitle input, #native-action-subtitle textarea").fill(subtitle)
            page.locator("#native-action-add").press("Enter",no_wait_after=True)
            expect(status()).to_have_value("Interaktionsablauf geändert und validiert",timeout=60000)
            identity="Office / Door / Pull [sonst/immer]"
            select("native-condition-sequence",identity)
            page.get_by_role("checkbox",name="Mit Escape überspringbar").check()
            click("Skip-Einstellung speichern")
            expect(status()).to_have_value("Escape-Überspringen gespeichert",timeout=60000)
            box=page.locator("#native-classic-voice")
            box.get_by_text("Native Sprache und Mundbewegung",exact=True).click()
            expect(box.locator("#native-classic-voice-summary input, #native-classic-voice-summary textarea")).to_have_value(
                f"VOC {SOUND}",timeout=30000)
            box.get_by_role("checkbox",name="Native Sprachwiedergabe verwenden").check()
            box.locator("#native-classic-voice-ticks textarea, #native-classic-voice-ticks input").fill("42, 94, 143")
            box.locator("#native-classic-voice-save").click()
            expect(status()).to_have_value("Native Sprachwiedergabe und Mundmarken gespeichert.",timeout=60000)
            edited=evidence/"professor-marked-voice.studio.json"
            page.locator("#studio-project-save").press("Enter",no_wait_after=True)
            receive("#studio-project-download",edited)
            saved_story,saved_raw=parse_studio_project(edited.read_text())
            assert saved_story==story
            verify(saved_raw)
            open_project(edited)
            select("native-room",ROOM)
            select("native-condition-sequence",identity)
            expect(page.locator("#native-action-steps textarea, #native-action-steps input")).to_have_value(
                re.compile(r"3 Mundmarken"),timeout=30000)
            game=evidence/"adventure.zip"
            page.locator("#native-game-export-button").press("Enter",no_wait_after=True)
            receive("#native-game-export-file",game)
            with ZipFile(game) as archive:
                compiled=verify(archive.read("project.json").decode())
                assert archive.read("story.json").decode()==story
                plan=project_classic_voice_plan(compiled)
                native=validate_classic_sou(archive.read("tentacle.sou"),plan)
                assert len(native)==1 and plan[0].voc==voc.read_bytes()
                hashes={name:sha256(archive.read(name)).hexdigest() for name in ("tentacle.000","tentacle.001","tentacle.sou")}
            (evidence/"browser-professor-voice.json").write_text(json.dumps({
                "passed":True,"studio_sha256":sha256(edited.read_bytes()).hexdigest(),"linked_sha256":hashes,
                "mouth_marks":MARKS,"speech_offset":native[0].offset,"control_size":native[0].control_size,
            },indent=2)+"\n")
        except Exception:
            with suppress(BrowserError):
                if page is not None:
                    page.screenshot(path=str(evidence/"professor-voice-browser-failure.png"),timeout=5000)
            raise
        finally:
            browser.close()


if __name__=="__main__":
    run(Path(os.environ["ADVENTURE_STUDIO_VOICE_EVIDENCE"]),Path(os.environ["ADVENTURE_STUDIO_VOICE_PROJECT"]),
        Path(os.environ["ADVENTURE_STUDIO_VOICE_POSE0"]),Path(os.environ["ADVENTURE_STUDIO_VOICE_MOUTH"]),
        Path(os.environ["ADVENTURE_STUDIO_VOICE_VOC"]),os.environ["ADVENTURE_STUDIO_VOICE_SUBTITLE"])
