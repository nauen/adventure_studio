"""Continue the actual authored observatory with a real speaker, original score and native export."""
from pathlib import Path
from hashlib import sha256
from dataclasses import replace
from zipfile import ZipFile
import re,sys
from playwright.sync_api import expect,sync_playwright
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.scumm_project import parse_document,canonical_json
from adventure_studio.scumm_export_inspection import inspect_export
from adventure_studio.studio_linked_costume import linked_costume_choices,preview_linked_costume,add_linked_costume
from adventure_studio.studio_actors import set_actor_costume,move_actor,set_actor_talk_target,actor_summary
from adventure_studio.studio_sequences import compose_story_project,import_room_sound
from adventure_studio.studio_room_ambience import prepare_room_ambience
from adventure_studio.scumm_verb_presentation import GERMAN_CLASSIC_ACTION_NAMES
from adventure_studio.studio_role_voices import role_choices,role_plan,voice_targets
from gradio_browser_v6_costume_preload import download
from author_lighthouse_chapter import select
from studio_browser_tabs import select_studio_tab

START,GOAL="Werkraum","Kuppel"
ORDER=("Give","PickUp","Use","Open","LookAt","Push","Close","TalkTo","Pull","WalkTo")
SOURCE_ARCHIVE_SHA="715010be414df33b6a28cc29447814c9bd1e3307245ca4b02490f06f4d0d3ea6"
SOURCE_TRACKS={START:"d27c96620adc2d41fbd1e3d0cb5107e35817ce8a9742796ba8d05ac1e28c29fb",GOAL:"a6dbd9b2a700dad4a7828ef3fcde6504c045ce36344280d83807a6e80678362e"}

def color_set(costume):
    return {costume.palette[costume.palette_first+i] for f in costume.frames for i in f.pixels if i}

def author(source,archive,assets,out):
    assert sha256(archive.read_bytes()).hexdigest()==SOURCE_ARCHIVE_SHA
    story,raw=parse_studio_project(source.read_text())
    old=parse_document(raw);assert old.ego_costume=="MaraOriginal"
    assert len(old.actors)==1 and old.actors[0].id=="SpeakerFenna"
    with ZipFile(archive) as z: prior=parse_document(z.read("project.json").decode())
    original=next(c for c in prior.costumes if c.name=="FennaOriginal")
    rows=tuple(row for row in inspect_export(archive) if row.tag in ("COST","PALS"))
    choices,palettes=linked_costume_choices(rows)
    costume_key=next(row.key for row in rows if row.tag=="COST" and row.number==2)
    costume_label=next(label for label,key in choices if key==costume_key)
    target_colors=color_set(original)
    # Choose the actual deployment palette that reproduces the source
    # character colors, not an arbitrary room palette.
    candidates=[]
    for label,key in palettes:
        try:
            _,summary,ticket=preview_linked_costume(raw,"FennaOriginal",rows,costume_key,key)
            copied=add_linked_costume(raw,"FennaOriginal",rows,costume_key,key,ticket)
            result=next(c for c in parse_document(copied).costumes if c.name=="FennaOriginal")
            colors=color_set(result)
            error=sum(min(sum((a-b)**2 for a,b in zip(u,v)) for v in target_colors) for u in colors)
            candidates.append((error,label,key,summary,ticket,copied))
        except ValueError: pass
    assert candidates
    error,palette_label,palette_key,summary,ticket,copied=min(candidates,key=lambda v:v[0])
    assert error==0,(error,palette_label)
    print("Approved costume source",costume_label,palette_label,summary,flush=True)
    out.mkdir(parents=True,exist_ok=True)
    final=out/"das-letzte-sternzeichen.studio.json";game=out/"das-letzte-sternzeichen.zip";mobile=out/"mobil.zip"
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
            select_studio_tab(p,"Native Interaktionsabläufe")
        def room(name):
            select(p,"native-room",name);expect(field("native-workspace-context")).to_have_value(name)
        def checkpoint(name,want):
            path=out/name;download(p,"studio-project-save","studio-project-download",path)
            ss,rr=parse_studio_project(path.read_text())
            expected=parse_document(compose_story_project(ss,want));actual=parse_document(rr)
            assert ss==story
            assert actual.actors==expected.actors, (actor_summary(rr),actor_summary(want))
            assert actual==expected
            print("Actual Studio checkpoint",name,flush=True)
            return path,rr
        try:
            open_project(source);room(START)
            src=p.locator("#linked-costume-archive");src.locator("input[type=file]").set_input_files(str(archive))
            expect(src).to_contain_text(archive.name);click("linked-costume-load")
            select(p,"linked-costume-choice",costume_label);select(p,"linked-costume-palette",palette_label)
            fill("linked-costume-name","FennaOriginal");click("linked-costume-preview")
            expect(p.locator("#linked-costume-note")).to_contain_text(summary)
            p.locator("#linked-costume-image").screenshot(path=str(out/"fenna-original.png"))
            click("linked-costume-apply");expect(field("native-project-report")).to_have_value("Actor-/Costume-Daten geändert und validiert")
            raw=copied
            # The definition list refreshes asynchronously. A generic report
            # from an earlier edit is not evidence that the next edit finished.
            select(p,"native-costume-select","FennaOriginal")
            path,raw=checkpoint("sternzeichen-recovered-costume-actors.studio.json",raw)
            open_project(path);room(START)
            actors=p.get_by_role("textbox",name="Actors im Projekt",exact=True)
            expect(actors).to_have_value(actor_summary(raw))
            select(p,"native-action-actor","SpeakerFenna");select(p,"native-costume-select","FennaOriginal")
            p.get_by_role("button",name="Ausgewähltem Actor diese Costume zuweisen",exact=True).click()
            expect(field("native-project-report")).to_have_value("Actor-/Costume-Daten geändert und validiert")
            raw=set_actor_costume(raw,"SpeakerFenna","FennaOriginal")
            expect(actors).to_have_value(actor_summary(raw))
            path,raw=checkpoint("sternzeichen-costume-assigned-actors.studio.json",raw)
            open_project(path);room(START)
            actors=p.get_by_role("textbox",name="Actors im Projekt",exact=True)
            expect(actors).to_have_value(actor_summary(raw))
            select(p,"native-placement-actor","SpeakerFenna");select(p,"native-placement-room",START)
            expect(field("native-placement-x")).to_have_value("185")
            fill("native-placement-x",208);fill("native-placement-y",132);select(p,"native-placement-direction","W")
            click("native-placement-save");expect(field("native-project-report")).to_have_value("Actor-/Costume-Daten geändert und validiert")
            raw=move_actor(raw,"SpeakerFenna",START,208,132,"W")
            expect(actors).to_have_value(actor_summary(raw))
            path,raw=checkpoint("sternzeichen-positioned-actors.studio.json",raw)
            open_project(path);room(START)
            actors=p.get_by_role("textbox",name="Actors im Projekt",exact=True)
            expect(actors).to_have_value(actor_summary(raw))
            select(p,"native-action-actor","SpeakerFenna");select(p,"native-hotspot","Fenna")
            click("native-actor-talk-save");expect(field("native-project-report")).to_have_value("Actor-/Costume-Daten geändert und validiert")
            raw=set_actor_talk_target(raw,"SpeakerFenna",START,"Fenna")
            expect(actors).to_have_value(actor_summary(raw))
            path,raw=checkpoint("sternzeichen-actors.studio.json",raw)
            for name in (START,GOAL):
                open_project(path);room(name)
                sound=assets/f"{name}-Originalmusik.voc"
                assert sha256(sound.read_bytes()).hexdigest()==SOURCE_TRACKS[name]
                sound_id=name+"Score"
                fill("native-voc-id",sound_id);p.locator("#native-voc-file input[type=file]").set_input_files(str(sound))
                p.get_by_role("button",name="VOC dem Raum zuweisen",exact=True).click()
                expect(field("native-project-report")).to_have_value(re.compile(f"VOC {sound_id} für {name} gespeichert"))
                raw=import_room_sound(raw,name,sound_id,str(sound))
                ambience=p.locator("#room-ambience");ambience.locator("button").first.press("Enter")
                click("room-ambience-load");expect(field("room-ambience-loaded")).to_have_value("Räume und Töne geladen.")
                select(p,"room-ambience-source",f"{name}: {sound_id}")
                picker=ambience.locator("#room-ambience-targets");picker.get_by_role("combobox").click()
                picker.get_by_role("option",name=name,exact=True).click()
                fill("room-ambience-suffix","Score");fill("room-ambience-name","Sternzeichen")
                click("room-ambience-review");expect(field("room-ambience-summary")).to_have_value(re.compile(f"{name}: {sound_id}"))
                click("room-ambience-adopt");expect(field("room-ambience-summary")).to_have_value("Raumkulisse gespeichert.")
                raw=prepare_room_ambience(raw,f"{name}|{sound_id}",[name],"Score","Sternzeichen",False).project
                path,raw=checkpoint(f"{name}-score.studio.json",raw)
            open_project(path);select_studio_tab(p,"Projektübersicht")
            panel=p.locator("#studio-classic-actions");panel.locator("button").first.press("Enter")
            panel.get_by_role("button",name="Gespeicherte Beschriftungen laden").click()
            expect(field("studio-classic-status")).to_have_value("Gespeicherte Beschriftungen geladen.")
            panel.get_by_role("button",name="Deutsche Kurzbeschriftungen").click()
            expect(field("studio-classic-status")).to_have_value("Vorlage geladen. Noch nicht gespeichert.")
            panel.get_by_role("button",name="Startbeschriftungen übernehmen").click()
            expect(field("studio-classic-status")).to_have_value("Startbeschriftungen gespeichert.")
            raw=canonical_json(replace(parse_document(raw),classic_action_labels=tuple((verb,GERMAN_CLASSIC_ACTION_NAMES[verb]) for verb in ORDER)))
            path,raw=checkpoint("sternzeichen-presentation.studio.json",raw)
            open_project(path)
            panel=p.locator("#studio-role-voice");panel.locator("button").first.press("Enter")
            [(label,role)]=role_choices(raw);[entry]=role_plan(raw,role)
            select(p,"studio-voice-role",label);select(p,"studio-voice-model","de_DE-kerstin-low.onnx")
            click("studio-voice-load");expect(p.locator("#studio-voice-plan-status")).to_contain_text("1 Zeilen geladen.")
            _,scene,subtitle,_=entry
            assert "bevor die Wolken kommen" in subtitle
            select(p,"studio-voice-line",f"1. {scene}: {subtitle}")
            click("studio-voice-prepare");expect(p.locator("#studio-voice-status")).to_contain_text("1 Zeilen vorbereitet. Noch nicht zugeordnet.",timeout=240000)
            expect(p.get_by_test_id("waveform-Alle vorbereiteten Aufnahmen")).to_be_visible()
            panel.screenshot(path=str(out/"fenna-stimme.png"))
            click("studio-voice-adopt");expect(p.locator("#studio-voice-status")).to_contain_text("1 Sprachzeilen gespeichert.")
            download(p,"studio-project-save","studio-project-download",final)
            ss,rr=parse_studio_project(final.read_text());new=parse_document(rr);before=parse_document(raw)
            assert ss==story and replace(new,sound_assets=before.sound_assets,dialogue_voice_cues=before.dialogue_voice_cues)==before
            assert len(voice_targets(rr))==1 and voice_targets(rr)[0].sound_id
            assert new.actors[0].costume=="FennaOriginal" and new.actors[0].talk_hotspot=="Fenna"
            download(p,"native-game-export-button","native-game-export-file",game)
            open_project(final,430)
            download(p,"native-game-export-button","native-game-export-file",mobile)
            assert game.read_bytes()==mobile.read_bytes()
            with ZipFile(game) as z: assert parse_document(z.read("project.json").decode())==new
            print("Reviewed original image resources, animated figures, original looped score, German voice and byte-identical desktop/mobile exports",flush=True)
        except BaseException:
            if p is not None:p.screenshot(path=str(out/"studio-failure.png"),timeout=20000)
            raise
        finally:browser.close()

if __name__=="__main__":author(*map(Path,sys.argv[1:]))
