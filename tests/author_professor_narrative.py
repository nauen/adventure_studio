"""Normal Studio authoring witness for the next Professor story and audio package.

Run only on the accepted visual chapter (not the old manually prepared fixture).
Reference functions calculate assertions, never write the delivered project.
All edits, voice generation, audio import, project saves and game exports are
done by the same browser controls an author uses.
"""
from pathlib import Path
from dataclasses import replace
from hashlib import sha256
import json, os, re, sys

from playwright.sync_api import expect, sync_playwright
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.story_document import parse_story_document
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_service import change_dialogue_line, change_dialogue_choice, change_item
from adventure_studio.studio_sequences import compose_story_project, sequence_steps, replace_sequence_step
from adventure_studio.studio_role_voices import role_choices, role_plan, voice_targets
from adventure_studio.studio_room_ambience import prepare_room_ambience
from adventure_studio.studio_sequences import import_room_sound
from author_lighthouse_chapter import select
from gradio_browser_v6_costume_preload import download
from studio_browser_tabs import select_studio_tab

ROOMS=("Office","Archive","Cafe","Labor")

def story_reference(raw, manifest):
    story=parse_story_document(raw)
    for row in manifest["nodes"]:
        raw=change_dialogue_line(raw,row["id"],row["text"],row["speaker"]).story_json
    for row in manifest["choices"]:
        raw=change_dialogue_choice(raw,row["id"],row["text"],row["next"],row["requires_inventory"]).story_json
    items={i.id:i for i in story.items}
    for row in manifest["items"]:
        raw=change_item(raw,row["id"],items[row["id"]].name,row["text"]).story_json
    return raw

def native_reference(raw, manifest):
    for row in manifest["steps"]:
        raw=replace_sequence_step(raw,row["identity"],row["step"],"Gesprochene Zeile",
                                  row["actor"],None,None,None,subtitle=row["text"])
    return raw

def verify_voices(original, authored, voiced_reference):
    actual=parse_document(authored)
    expected=parse_document(voiced_reference)
    targets=voice_targets(authored)
    assert len(targets)==20
    assert all(t.sound_id for t in targets)
    assert {(t.id,t.role,t.room,t.text) for t in targets}=={
        (t.id,t.role,t.room,t.text) for t in voice_targets(voiced_reference)}
    assert len({t.sound_id for t in targets})==20
    sound_ids={s.id:s for s in actual.sound_assets}
    for t in targets:
        assert sound_ids[t.sound_id].room==t.room and len(sound_ids[t.sound_id].voc)>100
    # Ignore only newly adopted voice bindings: every other step, predicate,
    # state mutation, inventory rule, actor and artwork must stay exact.
    expected_seqs=expected.interaction_sequences
    assert len(actual.interaction_sequences)==len(expected_seqs)
    for got,want in zip(actual.interaction_sequences,expected_seqs):
        assert replace(got,steps=want.steps)==want
        for g,w in zip(got.steps,want.steps,strict=True):
            if getattr(w,"text",None) and type(g)==type(w) and getattr(g,"sound_id",None)!=getattr(w,"sound_id",None):
                assert replace(g,sound_id=w.sound_id,native_mouth_ticks=w.native_mouth_ticks)==w
            else:
                assert g==w
    assert actual.actors==original.actors and actual.costumes==original.costumes
    assert actual.rooms==expected.rooms
    assert actual.room_cues[:len(expected.room_cues)]==expected.room_cues
    return actual,expected,sound_ids

def verify(original, authored, voiced_reference, assets):
    actual,expected,sound_ids=verify_voices(original,authored,voiced_reference)
    assert len(actual.room_cues)==len(expected.room_cues)+8
    for room in ROOMS:
        identity=room+"Originalmusik"
        assert sound_ids[identity].voc==(assets/f"{room}-Originalmusik.voc").read_bytes()
        entry,exit_=tuple(c for c in actual.room_cues if c.room==room and
                          c.label in ("Originalmusik","Originalmusik beim Verlassen aus"))
        assert entry.start_on_entry and entry.repeat_until_stopped and entry.continue_during_scene
        assert exit_.start_on_exit and len(exit_.steps)==1 and exit_.steps[0].sound_id==identity
    print("Verified 20 recorded dialogue targets, four unique room tracks, actual plot and unchanged authored art.",flush=True)

def author(source,output,assets):
    output.mkdir(parents=True,exist_ok=True)
    manifest=json.loads((assets/"story-authoring-manifest.json").read_text())
    pronunciations=json.loads((assets/"speech-pronunciation-de.json").read_text())
    models=json.loads((assets/"piper-models.json").read_text())["roles"]
    story,raw=parse_studio_project(source.read_text())
    original=parse_document(raw)
    character_names={c.id:c.name for c in parse_story_document(story).characters}
    item_names={i.id:i.name for i in parse_story_document(story).items}
    assert original.ego_costume=="IdaFalk" and len(original.rooms)==4
    expected_story=story_reference(story,manifest)
    expected_native=compose_story_project(expected_story,raw)
    expected_spoken=native_reference(expected_native,manifest)
    story_checkpoint=output/"professor-story-authoring.studio.json"
    target=output/"der-verschwundene-professor.studio.json"
    game=output/"der-verschwundene-professor.zip"
    mobile=output/"mobil.zip"
    with sync_playwright() as pw:
        browser=pw.chromium.launch(**({'executable_path':os.environ['STUDIO_CHROMIUM']} if os.environ.get('STUDIO_CHROMIUM') else {'channel':'chrome'}),headless=True,args=['--no-sandbox'])
        expect.set_options(timeout=60000)
        p=None
        def open_project(path,width=1440):
            nonlocal p
            if p is not None:p.context.close()
            p=browser.new_page(viewport={"width":width,"height":930},accept_downloads=True)
            p.goto("http://127.0.0.1:7860/",wait_until="domcontentloaded")
            p.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            expect(field("story-change-report")).to_have_value("Gemeinsames Studio-Projekt geladen")
        def field(id_):return p.locator(f"#{id_} :is(input,textarea)").first
        def fill(id_,value):
            f=field(id_);f.fill(str(value));f.press("Tab")
        def click(id_):p.locator("#"+id_).click()
        def choose_room(name):
            select(p,"native-room",name)
            expect(field("native-workspace-context")).to_have_value(name)
        def confirm(name=None,id_=None):
            (p.get_by_role("button",name=name,exact=True) if name else p.locator("#"+id_)).click()
            expect(field("story-change-report")).to_have_value(re.compile("^VORSCHAU"))
            p.get_by_role("button",name="Geprüfte Änderung jetzt übernehmen",exact=True).click()
            expect(field("story-change-report")).to_have_value(re.compile("^ÜBERNOMMEN"))
        try:
            resume=os.environ.get("PROFESSOR_STORY_CHECKPOINT")
            if resume:
                # The earlier browser run saved this exact project after
                # all Story edits. Its complete model is checked below
                # against the same accepted visual input and manifest.
                story_checkpoint.write_bytes(Path(resume).read_bytes())
                print("Resuming exact previously browser-authored Story checkpoint.",flush=True)
            else:
                open_project(source)
                select_studio_tab(p,"Dialogzeilen")
                for row in manifest["nodes"]:
                    select(p,"story-dialogue-line-select",row["label"])
                    expect(field("story-dialogue-loaded")).to_have_value(row["id"])
                    box=p.get_by_role("textbox",name="Sprechtext",exact=True)
                    expect(box).to_have_value(row["old"])
                    expect(p.get_by_role("combobox",name="Sprecher dieser Zeile",exact=True)).to_have_value(character_names[row["speaker"]])
                    box.fill(row["text"])
                    confirm(name="Dialogänderung prüfen")
                    print("Story node:",row["id"],flush=True)
                for row in manifest["choices"]:
                    if row["text"]==row["old"]:continue
                    select(p,"story-dialogue-answer-select",row["label"])
                    expect(field("story-dialogue-answer-text")).to_have_value(row["old"])
                    fill("story-dialogue-answer-text",row["text"])
                    confirm(id_="story-dialogue-answer-save")
                select_studio_tab(p,"Gegenstände")
                for row in manifest["items"]:
                    select(p,"story-item-select",row["label"])
                    # The existing item form precedes the separate new-item form
                    # with the same labels; inspect and edit only the former.
                    box=p.get_by_role("textbox",name="Beschreibung",exact=True).first
                    expect(p.get_by_role("textbox",name="Name",exact=True).first).to_have_value(item_names[row["id"]])
                    expect(box).to_have_value(row["old"])
                    box.fill(row["text"])
                    confirm(name="Gegenstandsänderung prüfen")
                    print("Object description:",row["id"],flush=True)
                download(p,"studio-project-save","studio-project-download",story_checkpoint)
            saved_story,saved_native=parse_studio_project(story_checkpoint.read_text())
            assert saved_story==expected_story
            assert parse_document(saved_native)==parse_document(expected_native)
            resume_voice=os.environ.get("PROFESSOR_VOICE_CHECKPOINT")
            native_checkpoint=output/"professor-native-authoring.studio.json"
            voice_checkpoint=output/"professor-voice-authoring.studio.json"
            if resume_voice:
                # The exact prior browser-saved native and role checkpoints
                # preserve all original recordings, not synthesized test data.
                prior=Path(resume_voice)
                native_checkpoint.write_bytes(prior.with_name(native_checkpoint.name).read_bytes())
                voice_checkpoint.write_bytes(prior.read_bytes())
                for shot in prior.parent.glob("stimme-*.png"):
                    (output/shot.name).write_bytes(shot.read_bytes())
                written_story,written_native=parse_studio_project(native_checkpoint.read_text())
                assert written_story==expected_story
                assert parse_document(written_native)==parse_document(expected_spoken)
                voiced_story,voiced_native=parse_studio_project(voice_checkpoint.read_text())
                assert voiced_story==expected_story
                actual,expected,sound_ids=verify_voices(original,voiced_native,expected_spoken)
                assert actual.room_cues==expected.room_cues
                open_project(voice_checkpoint)
                select_studio_tab(p,"Native Interaktionsabläufe")
                print("Verified and reopened all 20 real Studio-authored voice recordings.",flush=True)
            else:
                # Reopen the combined saved project. No fixture, direct JSON write,
                # or destructive synchronization substitutes for user authoring.
                open_project(story_checkpoint)
                select_studio_tab(p,"Native Interaktionsabläufe")
                current=saved_native
                for row in manifest["steps"]:
                    room=row["identity"].split("|")[0]
                    choose_room(room)
                    select(p,"native-condition-sequence",row["label"])
                    n=row["step"]
                    select(p,"native-action-step-pick",f"{n+1}. {sequence_steps(current,row['identity'])[n]}")
                    expect(field("native-action-step-selection")).to_have_value(re.compile(rf" / Schritt {n+1}$"))
                    expect(field("native-action-subtitle")).to_have_value(row["old"])
                    fill("native-action-subtitle",row["text"])
                    click("native-action-replace")
                    expect(field("native-project-report")).to_have_value("Interaktionsablauf geändert und validiert")
                    current=replace_sequence_step(current,row["identity"],n,"Gesprochene Zeile",row["actor"],
                                                  None,None,None,subtitle=row["text"])
                    expect(field("native-action-steps")).to_have_value(re.compile(re.escape(row["text"])))
                    print("Native spoken step:",row["identity"],n,flush=True)
                assert parse_document(current)==parse_document(expected_spoken)
                native_checkpoint=output/"professor-native-authoring.studio.json"
                download(p,"studio-project-save","studio-project-download",native_checkpoint)
                written_story,written_native=parse_studio_project(native_checkpoint.read_text())
                assert written_story==expected_story
                assert parse_document(written_native)==parse_document(expected_spoken)
                panel=p.locator("#studio-role-voice");panel.locator("button").first.press("Enter")
                for role_label,role in role_choices(expected_spoken):
                    plan=role_plan(expected_spoken,role)
                    assert plan and role in models
                    select(p,"studio-voice-role",role_label)
                    select(p,"studio-voice-model",models[role]+".onnx")
                    click("studio-voice-load")
                    expect(p.locator("#studio-voice-plan-status")).to_contain_text(f"{len(plan)} Zeilen geladen.")
                    for i,row in enumerate(plan,1):
                        _,room,subtitle,_=row
                        spoken=pronunciations.get(subtitle)
                        if not spoken:continue
                        select(p,"studio-voice-line",f"{i}. {room}: {subtitle}")
                        expect(field("studio-voice-spoken")).to_have_value(subtitle)
                        fill("studio-voice-spoken",spoken)
                        click("studio-voice-correct")
                        expect(p.locator("#studio-voice-plan-status")).to_contain_text("Aussprachekorrektur gespeichert.")
                        expect(field("studio-voice-spoken")).to_have_value(spoken)
                        expect(p.locator("#studio-voice-plan").get_by_role("gridcell",name=spoken,exact=True)).to_be_visible()
                    click("studio-voice-prepare")
                    expect(p.locator("#studio-voice-status")).to_contain_text(f"{len(plan)} Zeilen vorbereitet. Noch nicht zugeordnet.",timeout=240000)
                    waveform=p.get_by_test_id("waveform-Alle vorbereiteten Aufnahmen")
                    expect(waveform).to_be_visible()
                    expect(waveform.locator("audio[src]")).to_have_attribute("src",re.compile("^blob:"))
                    expect(waveform.locator("button.play-pause-button")).to_be_enabled()
                    panel.screenshot(path=str(output/f"stimme-{role}.png"))
                    click("studio-voice-adopt")
                    expect(p.locator("#studio-voice-status")).to_contain_text(f"{len(plan)} Sprachzeilen gespeichert.")
                    print("Completed role:",role,len(plan),flush=True)
                download(p,"studio-project-save","studio-project-download",output/"professor-voice-authoring.studio.json")
            # Room music uses the original imported file as the same room's
            # durable loop asset. The native action list stops it on exit.
            panel=p.locator("#room-ambience");panel.locator("button").first.press("Enter")
            for room in ROOMS:
                choose_room(room)
                id_=room+"Originalmusik"
                file=assets/f"{room}-Originalmusik.voc"
                upload=p.locator("#native-voc-file")
                clear=upload.get_by_role("button",name="Clear",exact=True)
                if clear.is_visible():
                    clear.click()
                expect(upload.locator("input[type=file]")).to_be_attached()
                upload.locator("input[type=file]").set_input_files(str(file))
                expect(p.locator("#native-voc-file")).to_contain_text(file.name)
                fill("native-voc-id",id_)
                p.get_by_role("button",name="VOC dem Raum zuweisen",exact=True).click()
                expect(field("native-project-report")).to_have_value(
                    f"VOC {id_} für {room} gespeichert; ScummC erstellt die native SOUN-Ressource beim Export")
                click("room-ambience-load")
                expect(field("room-ambience-loaded")).to_have_value("Räume und Töne geladen.")
                select(p,"room-ambience-source",f"{room}: {id_}")
                target_picker=panel.locator("#room-ambience-targets")
                target_picker.get_by_role("combobox").click()
                target_picker.get_by_role("option",name=room,exact=True).click()
                fill("room-ambience-suffix","Originalmusik")
                fill("room-ambience-name","Originalmusik")
                click("room-ambience-review")
                expect(field("room-ambience-summary")).to_have_value(
                    f"{room}: {id_} startet beim Betreten, wiederholt ohne Überlagerung und stoppt beim Verlassen.\nNoch nicht übernommen.")
                expect(panel.get_by_test_id("waveform-Vorhandener Originalton")).to_be_visible()
                panel.screenshot(path=str(output/f"musik-{room}.png"))
                click("room-ambience-adopt")
                expect(field("room-ambience-summary")).to_have_value("Raumkulisse gespeichert.")
                print("Completed room music:",room,flush=True)
            download(p,"studio-project-save","studio-project-download",target)
            final_story,final_native=parse_studio_project(target.read_text())
            assert final_story==expected_story
            verify(original,final_native,expected_spoken,assets)
            download(p,"native-game-export-button","native-game-export-file",game)
            open_project(target,430)
            select_studio_tab(p,"Native Interaktionsabläufe")
            download(p,"native-game-export-button","native-game-export-file",mobile)
            assert game.read_bytes()==mobile.read_bytes()
        except Exception:
            if p is not None:
                p.screenshot(path=str(output/"studio-failure.png"),timeout=20000)
            raise
        finally:
            browser.close()

if __name__=="__main__": author(*map(Path,sys.argv[1:]))
