"""Actual native scene authoring on the accepted, portable-logbook chapter."""
from pathlib import Path
from hashlib import sha256
from dataclasses import replace,fields
from zipfile import ZipFile
import re,sys
from playwright.sync_api import expect,sync_playwright
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.scumm_project import (parse_document,VoiceLineStep,AnimateActorStep,
    ObjectStateStep,DelayStep,EndGameStep)
from adventure_studio.scumm_speech_placement import SpeechPlacement
from adventure_studio.studio_service import add_room_item
from adventure_studio.studio_sequences import compose_story_project,promote_story_finale
from adventure_studio.studio_full_object_artwork import prepare_full_object_artwork
from adventure_studio.studio_role_voices import role_choices,role_plan,voice_targets
from author_lighthouse_chapter import select
from gradio_browser_v6_costume_preload import download
from studio_browser_tabs import select_studio_tab

SOURCE="225e3199030344620634e8fe46d243a35c1ee16bb091756d93e3e1773812e1da"
KAI="StartKai";TARGET="DoorLocalHafenkarte";ACTOR="SpeakerFenna"
LAMP="SignalLamp";FERRY="FerrySignal"
FIRST="Zwei kurze Lichtzeichen. Pass auf, Mara."
FINAL="Sie antwortet! Die Faehre hat den sicheren Kurs."
PLACEMENT=SpeechPlacement(160,18,"center",304)
STEPS=(VoiceLineStep(None,FIRST,ACTOR,placement=PLACEMENT),
       AnimateActorStep(ACTOR,"Animation44"),DelayStep(1),
       ObjectStateStep(LAMP,2),DelayStep(1),ObjectStateStep(LAMP,1),DelayStep(1),
       ObjectStateStep(LAMP,2),DelayStep(1),ObjectStateStep(LAMP,1),DelayStep(1),
       ObjectStateStep(FERRY,2),DelayStep(2),AnimateActorStep(ACTOR,"Animation48"),DelayStep(1),
       VoiceLineStep(None,FINAL,ACTOR,placement=PLACEMENT),EndGameStep())
DECO=((LAMP,"Signallampe","Fenna warnt die Schiffe mit Lichtzeichen.",256,60,48,48),
      (FERRY,"Faehre in der Ferne","Die Faehre wartet auf den sicheren Kurs.",112,64,48,32))

def author(source,output,lamp,ferry,resume_art=None,resume_timeline=None):
    assert sha256(source.read_bytes()).hexdigest()==SOURCE
    output.mkdir(parents=True,exist_ok=True)
    story,raw=parse_studio_project(source.read_text());old=parse_document(raw)
    expected_story=story
    for identity,name,desc,*_ in DECO:
        expected_story=add_room_item(expected_story,KAI,identity,name,desc,"decoration").story_json
    expected_raw=compose_story_project(expected_story,raw)
    for (identity,_,_,x,y,w,h),asset in zip(DECO,(lamp,ferry)):
        expected_raw=prepare_full_object_artwork(expected_raw,KAI,identity,x,y,w,h,True,(asset.read_bytes(),)).project
    art_model=parse_document(expected_raw)
    promoted=parse_document(promote_story_finale(expected_raw))
    expected=replace(promoted,interaction_sequences=tuple(
        replace(seq,steps=STEPS,block_input=True,hide_cursor=True) if seq.story_finale else seq
        for seq in promoted.interaction_sequences))
    actual=output/"die-letzte-nachtwache.studio.json";game=output/"die-letzte-nachtwache.zip";mobile=output/"mobil.zip"
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel="chrome",headless=True,args=["--no-sandbox"])
        expect.set_options(timeout=90000);p=None
        def field(id_):return p.locator(f"#{id_} :is(input,textarea)").first
        def fill(id_,v):
            f=field(id_);f.fill(str(v));f.press("Tab")
        def click(id_):p.locator("#"+id_).click()
        def open_project(path,width=1440):
            nonlocal p
            if p is not None:p.context.close()
            p=browser.new_page(viewport={"width":width,"height":930},accept_downloads=True)
            p.goto("http://127.0.0.1:7860/",wait_until="domcontentloaded")
            p.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            expect(field("story-change-report")).to_have_value("Gemeinsames Studio-Projekt geladen")
        def confirm(button,marker):
            button.click()
            expect(field("story-change-report")).to_have_value(re.compile("^VORSCHAU[\\s\\S]*"+re.escape(marker)))
            p.get_by_role("button",name="Geprüfte Änderung jetzt übernehmen",exact=True).click()
            expect(field("story-change-report")).to_have_value(re.compile("^ÜBERNOMMEN[\\s\\S]*"+re.escape(marker)))
        def room():
            select(p,"native-room",KAI);expect(field("native-workspace-context")).to_have_value(KAI)
        try:
            art_checkpoint=output/"nachtwache-finale-art-authoring.studio.json"
            if resume_art is None:
                open_project(source);select_studio_tab(p,"Gegenstände")
                for identity,name,desc,*_ in DECO:
                    fill("story-new-item-id",identity);fill("story-new-item-name",name)
                    fill("story-new-item-description",desc);select(p,"story-new-item-role","Dekoration")
                    confirm(p.locator("#story-new-item-preview"),"hinzugefügt: item "+identity)
                select_studio_tab(p,"Native Interaktionsabläufe");click("native-sync")
                expect(field("native-project-report")).to_have_value(re.compile("Story-Räume übernommen"))
                room();select(p,"native-hotspot",LAMP)
                p.locator("#full-object-art button").first.press("Enter")
                for (identity,_,_,x,y,w,h),asset in zip(DECO,(lamp,ferry)):
                    select(p,"native-hotspot",identity)
                    click("full-object-art-load");expect(field("full-object-art-context")).to_have_value(f"{KAI} / {identity}")
                    for label,v in (("x",x),("y",y),("width",w),("height",h)):fill("full-object-art-"+label,v)
                    p.locator("#full-object-art-base input").set_checked(True)
                    p.locator("#full-object-art-files input[type=file]").set_input_files(str(asset))
                    click("full-object-art-review");expect(field("full-object-art-status")).to_have_value(re.compile("^2 Bildzustände auf gemeinsamer Fläche geprüft"))
                    p.locator("#full-object-art-preview").screenshot(path=str(output/f"{identity}-studio.png"))
                    click("full-object-art-adopt");expect(field("full-object-art-status")).to_have_value("Bildfläche und Zustände übernommen.")
                download(p,"studio-project-save","studio-project-download",art_checkpoint)
            else:
                art_checkpoint.write_bytes(resume_art.read_bytes())
            ss,rr=parse_studio_project(art_checkpoint.read_text());assert ss==expected_story and parse_document(rr)==art_model
            print("Actual original harbor and ferry signal art made in normal Studio.",flush=True)
            checkpoint=output/"nachtwache-finale-timeline-authoring.studio.json"
            if resume_timeline is None:
                open_project(art_checkpoint);select_studio_tab(p,"Native Interaktionsabläufe")
                click("native-finale-promote")
                expect(field("native-project-report")).to_have_value("Story-Spielende als Schlussregie übernommen. Spielende bleibt letzter Schritt.")
                expect(field("native-condition-sequence")).to_have_value(re.compile("Story-Schlussregie"))
                expect(field("native-action-steps")).to_have_value("1. Spiel beenden")
                count=1
                def append(kind,form=None):
                    nonlocal count
                    select(p,"native-action-kind",kind)
                    if form:form()
                    click("native-action-add-selected");count+=1
                    expect(field("native-action-steps")).to_have_value(re.compile(rf"^{count}\. Spiel beenden$",re.MULTILINE))
                    print(f"Normally authored step {count-1}: {kind}",flush=True)
                def voice(text):
                    def form():
                        box=field("native-action-actor")
                        if box.input_value() not in ("Fenna",ACTOR):
                            box.click(no_wait_after=True)
                            p.get_by_role("option",name="Fenna",exact=True).click(no_wait_after=True)
                        # The normal dropdown can display either the name or its stored actor ID
                        # while the action-kind refresh finishes; both identify this same actor.
                        expect(box).to_have_value(re.compile(r"^(Fenna|SpeakerFenna)$"))
                        expect(field("native-action-target")).to_have_value(re.compile(r"^(|Nur Untertitel)$"))
                        fill("native-action-subtitle",text)
                        p.locator("#native-speech-position").get_by_text("Fest, zentriert",exact=True).click()
                        fill("native-speech-x",160);fill("native-speech-y",18);fill("native-speech-right",304)
                    append("Gesprochene Zeile",form)
                for index,step in enumerate(STEPS[:-1]):
                    if isinstance(step,VoiceLineStep):voice(step.text)
                    elif isinstance(step,AnimateActorStep):
                        def form(step=step):
                            select(p,"native-action-actor",step.actor_id);select(p,"native-action-animation",step.animation)
                        append("Actor animieren",form)
                    elif isinstance(step,DelayStep):append("Warten",lambda step=step:fill("native-action-amount",step.seconds))
                    elif isinstance(step,ObjectStateStep):
                        def form(step=step):
                            select(p,"native-action-target",f"Objekt: {step.hotspot_id}");fill("native-action-amount",step.state)
                        append("Objektzustand setzen",form)
                    if index==len(STEPS)-3:
                        prefix=output/"nachtwache-finale-prefix-authoring.studio.json"
                        download(p,"studio-project-save","studio-project-download",prefix)
                        ps,pr=parse_studio_project(prefix.read_text())
                        pd=parse_document(pr)
                        review=replace(promoted,interaction_sequences=tuple(
                            replace(seq,steps=STEPS[:index+1]+(EndGameStep(),)) if seq.story_finale else seq
                            for seq in promoted.interaction_sequences))
                        if pd!=review:
                            print("Prefix fields", [f.name for f in fields(pd) if getattr(pd,f.name)!=getattr(review,f.name)],flush=True)
                            print([seq.steps for seq in pd.interaction_sequences if seq.story_finale],flush=True)
                        assert ps==expected_story and pd==review, "Saved intermediate timeline differs from reviewed prefix"
                        print("Actual warning and ferry response timeline saved; final voiced line remains.",flush=True)
                for id_ in ("native-scene-block-input","native-scene-hide-cursor"):
                    p.locator(f"#{id_} input[type=checkbox]").check()
                click("native-scene-input-save");expect(field("native-project-report")).to_have_value(re.compile("^Szenenbedienung gespeichert:"))
                p.locator("#native-action-steps").screenshot(path=str(output/"nachtwache-schlussregie-studio.png"))
                download(p,"studio-project-save","studio-project-download",checkpoint)
            else:
                checkpoint.write_bytes(resume_timeline.read_bytes())
            ss,rr=parse_studio_project(checkpoint.read_text());unvoiced=parse_document(rr)
            assert ss==expected_story
            if unvoiced!=expected:
                print("Unexpected fields", [f.name for f in fields(unvoiced) if getattr(unvoiced,f.name)!=getattr(expected,f.name)],flush=True)
                print([s.steps for s in unvoiced.interaction_sequences if s.story_finale],flush=True)
                raise AssertionError("Actual finale differs from reviewed timeline")
            assert (unvoiced.actors,unvoiced.costumes,unvoiced.room_cues,unvoiced.dialogue_voice_cues)==(old.actors,old.costumes,old.room_cues,old.dialogue_voice_cues)
            print("Actual Story goal promoted, authored and saved with a real warning, receiver response and protected ending.",flush=True)
            open_project(checkpoint);select_studio_tab(p,"Native Interaktionsabläufe")
            panel=p.locator("#studio-role-voice");panel.locator("button").first.press("Enter")
            [(label,role)]=role_choices(rr)
            assert role==ACTOR and len(role_plan(rr,role))==2
            select(p,"studio-voice-role",label);select(p,"studio-voice-model","de_DE-kerstin-low.onnx")
            click("studio-voice-load");expect(p.locator("#studio-voice-plan-status")).to_contain_text("2 Zeilen geladen.")
            select(p,"studio-voice-line",f"2. {KAI}: {FINAL}")
            expect(field("studio-voice-spoken")).to_have_value(FINAL)
            fill("studio-voice-spoken",FINAL.replace("Faehre","Fähre"))
            click("studio-voice-correct");expect(p.locator("#studio-voice-plan-status")).to_contain_text("Aussprachekorrektur gespeichert.")
            click("studio-voice-prepare");expect(p.locator("#studio-voice-status")).to_contain_text("2 Zeilen vorbereitet. Noch nicht zugeordnet.",timeout=240000)
            expect(p.get_by_test_id("waveform-Alle vorbereiteten Aufnahmen")).to_be_visible()
            panel.screenshot(path=str(output/"nachtwache-finale-stimme.png"))
            click("studio-voice-adopt");expect(p.locator("#studio-voice-status")).to_contain_text("2 Sprachzeilen gespeichert.")
            download(p,"studio-project-save","studio-project-download",actual)
            ss,rr=parse_studio_project(actual.read_text());voiced=parse_document(rr)
            assert ss==expected_story
            assert len(voice_targets(rr))==3 and all(t.sound_id for t in voice_targets(rr))
            original_sounds={sound.id:sound for sound in unvoiced.sound_assets}
            current_sounds={sound.id:sound for sound in voiced.sound_assets}
            assert all(current_sounds.get(key)==value for key,value in original_sounds.items())
            new_steps=[step for seq in voiced.interaction_sequences if seq.story_finale
                       for step in seq.steps if isinstance(step,VoiceLineStep)]
            assert len(new_steps)==2 and len({step.sound_id for step in new_steps})==2
            assert all(step.sound_id in current_sounds.keys()-original_sounds.keys()
                       and step.native_mouth_ticks==() for step in new_steps)
            # Role recording intentionally assigns an empty mouth-marker track.
            # Remove only the two new voice bindings and their generated marker tracks.
            stripped=tuple(replace(seq,steps=tuple(replace(step,sound_id=None,native_mouth_ticks=None) if isinstance(step,VoiceLineStep) else step for step in seq.steps)) if seq.story_finale else seq for seq in voiced.interaction_sequences)
            restored=replace(voiced,sound_assets=unvoiced.sound_assets,interaction_sequences=stripped)
            if restored!=unvoiced:
                print("Voicing changed additional fields",[f.name for f in fields(restored) if getattr(restored,f.name)!=getattr(unvoiced,f.name)],flush=True)
            assert restored==unvoiced
            print("Both normal role recordings adopted, original sounds and all other staged data preserved.",flush=True)
            download(p,"native-game-export-button","native-game-export-file",game)
            open_project(actual,430);select_studio_tab(p,"Native Interaktionsabläufe")
            expect(field("native-condition-sequence")).to_have_value(re.compile("Story-Schlussregie"))
            expect(field("native-action-steps")).to_have_value(re.compile(rf"^{len(STEPS)}\. Spiel beenden$",re.MULTILINE))
            download(p,"native-game-export-button","native-game-export-file",mobile)
            assert game.read_bytes()==mobile.read_bytes()
            with ZipFile(game) as z:assert parse_document(z.read("project.json").decode())==voiced
            print("Exact normally authored and voiced finale saved, reopened and byte-identical on desktop/mobile.",flush=True)
        except BaseException:
            if p is not None:p.screenshot(path=str(output/"studio-failure.png"),timeout=20000)
            raise
        finally:browser.close()

if __name__=="__main__":author(*(Path(s) for s in sys.argv[1:]))
