"""Normal Studio authoring of an original second act from the accepted Sternzeichen."""
from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile
import json,re,sys
from playwright.sync_api import expect,sync_playwright
from adventure_studio.studio_project import parse_studio_project,canonical_studio_project
from adventure_studio.story_document import parse_story_document
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_service import append_story_chapter,add_connected_scene,add_room_item,change_puzzle
from adventure_studio.studio_sequences import compose_story_project,author_room_walkbox,author_room_camera_plan,author_story_subtitles,author_exit_position
from adventure_studio.studio_scene_artwork import prepare_scene_artwork
from adventure_studio.studio_scene_asset import bind_scene_image
from adventure_studio.studio_full_object_artwork import prepare_full_object_artwork
from adventure_studio.studio_object_asset import bind_object_images
from adventure_studio.studio_object_image_walk_point import set_object_image_walk_point
from adventure_studio.scumm_speech_placement import SpeechPlacement
from adventure_studio.studio_room_ambience import prepare_room_ambience
from gradio_browser_lighthouse import click_image_pixel,visible_preview,await_walkbox_selection
from author_lighthouse_chapter import select
from gradio_browser_v6_costume_preload import download
from studio_browser_tabs import select_studio_tab
SOURCE_SHA="7f39a40fcb3a0d4b4de126e77d5f2373a0b7200fde0f5d30fd84772f38fff8f5"
K,S,R="Kuppel","SignalRoom","RelayRoom"
GATE,EVIDENCE,GOAL,FUSE="DoorRouteTallichtEntrance","TallichtEvidence","DoorLocalTallichtGoal","ItemRelayFuse"
ARGS=(K,"Tallicht","Das Licht im Tal","Die Kometenbeobachtung zeigt ein zweites Licht im Tal: eine eingeschlossene Seilbahngondel bittet um Hilfe.",S,"Funkzentrale","Warme Funkzentrale im Bergobservatorium. Links der Rückweg zur Kuppel, rechts die Tür zum Maschinenraum. Das historische Funkgerät zeigt einen Fehler und braucht die Sicherung aus dem Maschinenraum.","Belichtete Sternplatte","Die Platte zeigt das Notsignal der Gondel und ihre genaue Position.","Funkluke","Die alte Funkluke. Mit der belichteten Sternplatte kennt Mara den Grund hinunterzugehen.","Funkgerät","Die Sicherung fehlt. Mit der Sternplatte kann Mara der Rettungsstelle die Position der Gondel melden.","Die Funkstelle antwortet. Das Rettungsteam hat die Gondel erreicht!")
ROOM_ARGS=(S,R,"Maschinenraum","Historischer Maschinenraum der Seilbahn, Rückweg links. Rechts liegt die Ersatzsicherung im Regal.","Zum Maschinenraum","RelayMachine","Seilbahnmotor","Der Motor steht still. Eine Sicherung für die Funkanlage liegt im Regal.",112,76)
FUSE_ARGS=(R,FUSE,"Ersatzsicherung","Eine passende Sicherung für das Funkgerät.","pickup")
OLD_TITLE="Da ist er! Der Komet zieht ueber dem Tal vorbei. Vaters Beobachtung ist vollendet."
NEW_TITLE="Der Komet! Doch im Tal blinkt eine Gondel. Die Sternplatte zeigt ihren Standort."
OBJECTS=[
 (K,EVIDENCE,(152,96,24,16),False,"plate.png",True,(164,132),None),
 (K,GATE,(272,112,40,32),True,"hatch.png",False,(288,132),(45,132)),
 (S,"BackRouteTallichtEntrance",(8,8,56,120),True,None,False,(40,132),(288,132)),
 (S,"DoorRouteEnterRelayRoom",(280,24,40,112),True,None,False,(296,132),(45,132)),
 (S,GOAL,(192,56,48,32),True,"radio-on.png",False,(216,132),None),
 (R,"BackRouteEnterRelayRoom",(8,0,88,104),True,None,False,(48,132),(296,132)),
 (R,FUSE,(560,72,24,16),False,"fuse.png",True,(572,132),None),
 (R,"RelayMachine",(192,0,112,80),True,None,False,(248,132),None)]
def author(source,assets,out,resume=None,object_checkpoint=None):
    assert sha256(source.read_bytes()).hexdigest()==SOURCE_SHA
    story,raw=parse_studio_project(source.read_text());old= parse_document(raw)
    old_story=parse_story_document(story)
    out.mkdir(parents=True,exist_ok=True)
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel="chrome",headless=True,args=["--no-sandbox"])
        expect.set_options(timeout=120000);p=None;current=None;path=source
        def field(id_):return p.locator(f"#{id_} :is(input,textarea)").first
        def fill(id_,v):
            f=field(id_);f.fill(str(v));f.press("Tab")
        def click(id_):p.locator("#"+id_).click()
        def accordion(id_,control):
            if not p.locator("#"+control).is_visible():p.locator("#"+id_+" button").first.press("Enter")
        def open_project(path,width=1440):
            nonlocal p,current
            if p is not None:p.context.close()
            p=browser.new_page(viewport={"width":width,"height":930},accept_downloads=True)
            p.goto("http://127.0.0.1:7860/",wait_until="domcontentloaded")
            p.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            expect(field("story-change-report")).to_have_value("Gemeinsames Studio-Projekt geladen")
            current=None
        def room(name):
            nonlocal current
            if current!=name:select(p,"native-room",name);current=name
            expect(field("native-workspace-context")).to_have_value(name)
        def confirm(expected):
            nonlocal story
            expect(field("story-change-report")).to_have_value(re.compile("VORSCHAU"))
            p.get_by_role("button",name="Geprüfte Änderung jetzt übernehmen",exact=True).click()
            expect(field("story-change-report")).to_have_value(re.compile("ÜBERNOMMEN"))
            story=expected
        def save(name):
            nonlocal path,raw
            path=out/(name+".studio.json")
            download(p,"studio-project-save","studio-project-download",path)
            ss,rr=parse_studio_project(path.read_text())
            assert ss==story,(name,"Story")
            assert path.read_text()==canonical_studio_project(story,raw),(name,"Native")
            raw=rr
            print("Ordinary Studio checkpoint:",name,sha256(path.read_bytes()).hexdigest(),flush=True)
        def background(name,file):
            nonlocal raw,story
            room(name);data=(assets/file).read_bytes()
            accordion("scene-artwork","scene-artwork-load");click("scene-artwork-load")
            expect(field("scene-artwork-context")).to_have_value(name)
            p.locator("#scene-artwork-source input[type=file]").set_input_files(str(assets/file))
            accordion("scene-image-brief","scene-image-bind")
            p.locator("#scene-image-bind input[type=checkbox]").check()
            origin="Original ImageGen / Tallicht / PNG SHA256 "+sha256(data).hexdigest()
            fill("scene-image-origin",origin);fill("scene-artwork-height",144)
            wanted=prepare_scene_artwork(raw,name,data,144,(),True).project
            bound=bind_scene_image(story,wanted,name,data,origin)
            click("scene-artwork-review")
            expect(field("scene-artwork-status")).to_have_value("Kulisse und 0 Klickbereiche geprüft. Noch nicht übernommen.")
            p.locator("#scene-artwork-preview").screenshot(path=str(out/f"{name}-native-vorschau.png"))
            click("scene-artwork-adopt");expect(field("scene-artwork-status")).to_have_value("Bilder übernommen.")
            raw,story=wanted,bound
            width=next(r.geometry.room_width for r in parse_document(raw).rooms if r.name==name)
            corners=f"10,125; {width-11},125; {width-11},141; 10,141"
            fill("native-walkbox-index",1);await_walkbox_selection(p,name,1)
            fill("native-walkbox-corners",corners);click("native-walkbox-add")
            expect(field("native-project-report")).to_have_value(re.compile("Walkbox 1 für "+name+" gespeichert"))
            raw=author_room_walkbox(raw,name,1,corners)
            click("native-camera-reload");expect(field("native-camera-context")).to_have_value(name)
            fill("native-camera-ego-x",48);fill("native-camera-ego-y",132);fill("native-camera-cues","follow_ego")
            p.locator("#native-camera-stationary input[type=checkbox]").check();click("native-camera-add")
            expect(field("native-project-report")).to_have_value(re.compile("Ego-Weltstart und native Kamerafolge übernommen"))
            raw=author_room_camera_plan(raw,name,48,132,"follow_ego",True)
            accordion("room-story-subtitles","room-story-subtitle-save")
            select(p,"room-story-subtitle-align","Zentriert")
            for id_,v in (("x",160),("y",18),("right",304)):fill("room-story-subtitle-"+id_,v)
            click("room-story-subtitle-save");expect(field("native-project-report")).to_have_value("Story-Untertitel gespeichert.")
            raw=author_story_subtitles(raw,name,SpeechPlacement.from_form(160,18,"center",304))
        def object_art(name,obj,box,base,file,crop,point,arrival):
            nonlocal raw,story
            room(name);select(p,"native-hotspot",obj)
            accordion("full-object-art","full-object-art-load");click("full-object-art-load")
            expect(field("full-object-art-context")).to_have_value(f"{name} / {obj}")
            for axis,v in zip(("x","y","width","height"),box):fill("full-object-art-"+axis,v)
            p.locator("#full-object-art-base input").set_checked(base)
            data=((assets/file).read_bytes(),) if file else ()
            want=prepare_full_object_artwork(raw,name,obj,*box,base,data,crop,"",0).project
            if file:
                p.locator("#full-object-art-files input[type=file]").set_input_files([str(assets/file)])
                accordion("object-image-brief","object-image-crop")
                p.locator("#object-image-crop input[type=checkbox]").set_checked(crop)
                p.locator("#object-image-bind input[type=checkbox]").check()
                origin="Original ImageGen / Tallicht / PNG SHA256 "+sha256(data[0]).hexdigest()
                fill("object-image-origin",origin)
                new=bind_object_images(story,want,name,obj,data,origin)
            click("full-object-art-review")
            expect(field("full-object-art-status")).to_have_value(re.compile(f"^{int(base)+int(bool(file))} Bildzustände auf gemeinsamer Fläche geprüft"))
            p.locator("#full-object-art-preview").screenshot(path=str(out/f"{obj}-native-vorschau.png"))
            click("full-object-art-adopt");expect(field("full-object-art-status")).to_have_value("Bildfläche und Zustände übernommen.")
            raw=want
            if file:story=new
            select(p,"native-hotspot",obj);select(p,"native-object-walk-image","Bild 1")
            view=visible_preview(p,"native-object-walk-preview")
            width=next(r.geometry.room_width for r in parse_document(raw).rooms if r.name==name)
            p.wait_for_function("(width) => document.querySelector('#native-object-walk-preview img')?.naturalWidth === width",arg=width)
            click_image_pixel(p,view,*point)
            expect(field("native-object-walk-point")).to_have_value(f"Bild 1: {point[0]}, {point[1]}")
            raw=set_object_image_walk_point(raw,name,obj,1,point)
            if arrival:
                click("native-position-reload")
                expect(field("native-position-context")).to_have_value(re.compile(f"Entwurf geladen – {name} / {obj}:"))
                for id_,v in (("native-exit-x",box[0]),("native-exit-y",box[1]),("native-arrival-x",arrival[0]),("native-arrival-y",arrival[1])):fill(id_,v)
                click("native-exit-save");expect(field("native-project-report")).to_have_value(f"Raumausgang {obj} für {name} gespeichert")
                raw=author_exit_position(raw,name,obj,*box[:2],arrival_position=arrival)
        def ambience(source,target):
            nonlocal raw
            accordion("room-ambience","room-ambience-load")
            click("room-ambience-load");expect(field("room-ambience-loaded")).to_have_value("Räume und Töne geladen.")
            select(p,"room-ambience-source",source.replace("|",": "))
            picker=p.locator("#room-ambience-targets");picker.get_by_role("combobox").click()
            picker.get_by_role("option",name=target,exact=True).click()
            fill("room-ambience-suffix","Score");fill("room-ambience-name","Tallicht beim Betreten")
            click("room-ambience-review");expect(field("room-ambience-summary")).to_have_value(re.compile(f"{target}: {target}Score"))
            click("room-ambience-adopt");expect(field("room-ambience-summary")).to_have_value("Raumkulisse gespeichert.")
            raw=prepare_room_ambience(raw,source,[target],"Score","Tallicht beim Betreten",False).project
        try:
            if object_checkpoint is not None:
                # The last exact canonical saved browser checkpoint retains all
                # room artwork and five completed object authoring operations.
                assert sha256(object_checkpoint.read_bytes()).hexdigest()=="144349f89a579a6ea28a5d8a1f2024ee473594c74e9049113982366ad2a5de16"
                story,raw=parse_studio_project(object_checkpoint.read_text())
                path=object_checkpoint
                open_project(path);select_studio_tab(p,"Native Interaktionsabläufe");room(R)
                actual_width=next(r.geometry.room_width for r in parse_document(raw).rooms if r.name==R)
                assert actual_width==640
                # The machinery room is a scrolling 640px canvas; use the
                # actual room width for the traversable floor and object points.
                corners="10,125; 629,125; 629,141; 10,141"
                fill("native-walkbox-index",1);await_walkbox_selection(p,R,1)
                fill("native-walkbox-corners",corners);click("native-walkbox-add")
                expect(field("native-project-report")).to_have_value(re.compile("Walkbox 1 für "+R+" gespeichert"))
                raw=author_room_walkbox(raw,R,1,corners)
                save("maschinenraum-breit")
                start_object=5
            else:
                if resume is not None:
                    # The previous real browser run saved exactly this approved story
                    # and native projection before the title edit was lost.
                    assert sha256(resume.read_bytes()).hexdigest()=="2c81440dcfc5be91078fcb1381b16686937828530e5d55e56b4dd943ba89e073"
                    expected=append_story_chapter(story,*ARGS).story_json
                    expected=add_connected_scene(expected,*ROOM_ARGS).story_json
                    expected=add_room_item(expected,*FUSE_ARGS).story_json
                    expected=change_puzzle(expected,"TallichtGoal",ARGS[-1],(EVIDENCE,FUSE),ARGS[-3],ARGS[-2]).story_json
                    assert resume.read_text()==canonical_studio_project(expected,compose_story_project(expected,raw))
                    story,raw=parse_studio_project(resume.read_text())
                    open_project(resume);select_studio_tab(p,"Rätsel")
                    path=resume
                    print("Verified exact saved Studio chapter checkpoint",sha256(resume.read_bytes()).hexdigest(),flush=True)
                else:
                    open_project(source);select_studio_tab(p,"Szenen");select(p,"story-scene-select","Sternkuppel")
                    accordion("story-chapter-continuation","story-chapter-preview")
                    expect(field("story-chapter-previous")).to_have_value(re.compile("^AimTelescope:"))
                    ids=("id","title","synopsis","scene-id","scene-title","scene-description","evidence","evidence-description","entrance","entrance-description","goal","goal-description","goal-text")
                    for id_,value in zip(ids,ARGS[1:]):fill("story-chapter-"+id_,value)
                    click("story-chapter-preview")
                    expect(field("story-change-report")).to_have_value(re.compile(r"VORSCHAU[\s\S]*Spielziel geändert: AimTelescope → TallichtGoal"))
                    p.locator("#story-change-report").screenshot(path=str(out/"Kapitelvorschau.png"))
                    download(p,"studio-project-save","studio-project-download",out/"not-applied.studio.json")
                    assert (out/"not-applied.studio.json").read_bytes()==source.read_bytes()
                    confirm(append_story_chapter(story,*ARGS).story_json)
                    select(p,"story-scene-select","Funkzentrale");accordion("story-new-scene","story-new-scene-preview")
                    for id_,v in zip(("id","title","description","exit","prop-id","prop-title","prop-description","prop-x","prop-y"),ROOM_ARGS[1:]):fill("story-new-scene-"+id_,v)
                    click("story-new-scene-preview");confirm(add_connected_scene(story,*ROOM_ARGS).story_json)
                    select(p,"story-scene-select","Maschinenraum");select_studio_tab(p,"Gegenstände")
                    for id_,v in zip(("id","name","description"),FUSE_ARGS[1:4]):fill("story-new-item-"+id_,v)
                    select(p,"story-new-item-role","Inventargegenstand");click("story-new-item-preview");confirm(add_room_item(story,*FUSE_ARGS).story_json)
                    select_studio_tab(p,"Rätsel");select(p,"story-puzzle-select",ARGS[-1])
                    picker=p.locator("#story-puzzle-carried");picker.get_by_role("combobox").click()
                    picker.get_by_role("option",name="Ersatzsicherung (Maschinenraum)",exact=True).click()
                    p.get_by_role("button",name="Rätseländerung prüfen",exact=True).click()
                    confirm(change_puzzle(story,"TallichtGoal",ARGS[-1],(EVIDENCE,FUSE),ARGS[-3],ARGS[-2]).story_json)
                select(p,"story-puzzle-select",OLD_TITLE)
                title=p.get_by_role("textbox",name="Rätseltitel",exact=True)
                expect(title).to_have_value(OLD_TITLE)
                expect(field("story-puzzle-target-name")).to_have_value("Teleskop")
                title.fill(NEW_TITLE);title.press("Tab")
                expect(title).to_have_value(NEW_TITLE)
                p.get_by_role("button",name="Rätseländerung prüfen",exact=True).click()
                expect(field("story-change-report")).to_have_value(re.compile(r"VORSCHAU[\s\S]*geändert: puzzle AimTelescope"))
                prev=next(x for x in old_story.puzzles if x.id=="AimTelescope")
                confirm(change_puzzle(story,prev.id,NEW_TITLE,prev.requires,prev.target_label,prev.target_description).story_json)
                select_studio_tab(p,"Native Interaktionsabläufe");click("native-sync")
                expect(field("native-project-report")).to_have_value(re.compile("Story-Räume übernommen"))
                raw=compose_story_project(story,raw);save("zweites-kapitel-story")
                open_project(path);select_studio_tab(p,"Native Interaktionsabläufe")
                background(S,"signal-room.png");save("funkzentrale")
                open_project(path);select_studio_tab(p,"Native Interaktionsabläufe")
                background(R,"relay-room.png");save("maschinenraum")
                start_object=0
            for index,args in enumerate(OBJECTS):
                if index<start_object:continue
                open_project(path);select_studio_tab(p,"Native Interaktionsabläufe")
                object_art(*args);save(f"objekt-{index}")
            open_project(path);select_studio_tab(p,"Native Interaktionsabläufe")
            ambience("Kuppel|KuppelScore",S);ambience("WeatherDeck|WeatherDeckStorm",R)
            save("das-letzte-sternzeichen");final=path
            desktop=out/"das-letzte-sternzeichen.zip"
            download(p,"native-game-export-button","native-game-export-file",desktop)
            open_project(final,430);select_studio_tab(p,"Szenen");accordion("story-chapter-continuation","story-chapter-preview")
            expect(field("story-chapter-previous")).to_have_value(re.compile("^TallichtGoal:"))
            p.locator("#story-chapter-continuation").screenshot(path=str(out/"Kapitel-mobil.png"))
            select_studio_tab(p,"Native Interaktionsabläufe")
            download(p,"studio-project-save","studio-project-download",out/"mobile.studio.json")
            assert (out/"mobile.studio.json").read_bytes()==final.read_bytes()
            download(p,"native-game-export-button","native-game-export-file",out/"mobile.zip")
            assert desktop.read_bytes()==(out/"mobile.zip").read_bytes()
            with ZipFile(desktop) as z:assert parse_document(z.read("project.json").decode())==parse_document(raw)
            actual=parse_document(raw);s= parse_story_document(story)
            assert len(s.chapters)==2 and len(s.scenes)==7 and s.final_puzzle_id=="TallichtGoal"
            assert actual.actors==old.actors and actual.costumes==old.costumes
            assert actual.dialogue_voice_cues==old.dialogue_voice_cues and actual.dialogue_animation_cues==old.dialogue_animation_cues
            assert all(c in actual.room_cues for c in old.room_cues)
            assert all(a in actual.sound_assets for a in old.sound_assets)
            for before in old.rooms:
                after=next(r for r in actual.rooms if r.name==before.name)
                assert before.pixels==after.pixels and before.palette==after.palette[:len(before.palette)]
                for h in before.hotspots:
                    retained=next(item for item in after.hotspots if item.id==h.id)
                    if h.id!="DoorLocalAimTelescope":assert h==retained,(before.name,h.id)
            report={"passed":True,"chapters":2,"rooms":7,"source_sha256":SOURCE_SHA,
                    "project_sha256":sha256(final.read_bytes()).hexdigest(),"game_sha256":sha256(desktop.read_bytes()).hexdigest(),
                    "desktop_mobile_zip_equal":True,"prior_assets_preserved":True}
            (out/"chapter-evidence.json").write_text(json.dumps(report,indent=2)+"\n")
            print(json.dumps(report),flush=True)
        except BaseException:
            if p is not None:p.screenshot(path=str(out/"chapter-browser-failure.png"),timeout=20000)
            raise
        finally:browser.close()
if __name__=="__main__": author(*map(Path,sys.argv[1:]))
