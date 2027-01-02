"""Repair actual Station 7 playtest feedback using ordinary Studio controls."""
from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile
from dataclasses import replace
import json,re,sys
from playwright.sync_api import expect,sync_playwright
from adventure_studio.studio_project import parse_studio_project, canonical_studio_project
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_sequences import (compose_story_project,author_room_walkbox,
    author_room_walkbox_zplane,author_room_scale_curve,author_room_camera_plan,room_camera_form_values,
    author_exit_position,author_object_feedback,sequence_choices,sequence_steps,author_room_box_connections)
from adventure_studio.studio_costume_size import resize_costume
from adventure_studio.studio_scene_block import build_staging_step,prepare_scene_block,EGO_SPEAKER
from adventure_studio.studio_role_voices import voice_targets,role_plan
from adventure_studio.scumm_project import VoiceLineStep
from adventure_studio.studio_shared_artwork import prepare_shared_artwork,ArtSource
from adventure_studio.studio_object_image_walk_point import set_object_image_walk_point
from author_lighthouse_chapter import select
from gradio_browser_v6_costume_preload import download
from studio_browser_tabs import select_studio_tab
from gradio_browser_lighthouse import await_walkbox_selection,visible_preview,click_image_pixel

SOURCE="f3120403cb2a965ce94d191934954a652af51e16e1469c836d91c60399db18d3"
# Actor feet: narrow foreground in front of table; two distinct service levels,
# with sloped polygons following the actual painted stair treads.
BOXES={
  "Control":("8,139; 80,139; 80,143; 8,143",
             "80,132; 311,132; 311,143; 80,143"),
  "Service":("8,139; 311,139; 311,143; 8,143",
             "82,112; 98,112; 126,139; 110,139",
             "230,112; 246,112; 219,139; 203,139",
             "8,108; 311,108; 311,112; 8,112"),
}
POINTS={
 "Control":{"Tool":(40,141),"Door":(288,135)},
 "Service":{"AlarmPanel":(48,111),"StatusPanel":(68,111),"Back2":(20,111),
          "Door2":(296,111),"Relay":(109,111)},
 "Reactor":{"CoolingPanel":(237,136),"DoorLocalRepairPower":(34,136),"Coolant":(235,136)},
}
ARRIVALS=(("Control","Door",(24,111)),("Service","Back2",(288,136)),
          ("Reactor","Back3",(296,111)))

def author(source,assets,out,resume=None,route_checkpoint=None):
    assert sha256(source.read_bytes()).hexdigest()==SOURCE
    story,raw=parse_studio_project(source.read_text())
    old=parse_document(raw);out.mkdir(parents=True,exist_ok=True)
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
        def save(name):
            nonlocal path,raw
            path=out/(name+".studio.json")
            download(p,"studio-project-save","studio-project-download",path)
            ss,rr=parse_studio_project(path.read_text())
            assert ss==story
            assert parse_document(rr)==parse_document(compose_story_project(story,raw)),name
            raw=rr
            print("Ordinary Studio checkpoint:",name,sha256(path.read_bytes()).hexdigest(),flush=True)
        def restart():
            open_project(path);select_studio_tab(p,"Native Interaktionsabläufe")
        def set_point(name,obj,point):
            nonlocal raw
            room(name);select(p,"native-hotspot",obj);select(p,"native-object-walk-image","Bild 1")
            view=visible_preview(p,"native-object-walk-preview")
            width=next(r.geometry.room_width for r in parse_document(raw).rooms if r.name==name)
            p.wait_for_function("(width) => document.querySelector('#native-object-walk-preview img')?.naturalWidth === width",arg=width)
            click_image_pixel(p,view,*point)
            expect(field("native-object-walk-point")).to_have_value(f"Bild 1: {point[0]}, {point[1]}")
            click("native-object-walk-all")
            expect(field("native-project-report")).to_have_value("Anlaufpunkt für alle Bildzustände übernommen.")
            raw=set_object_image_walk_point(raw,name,obj,1,point,all_images=True)
        def arrival(name,obj,target):
            nonlocal raw
            room(name);select(p,"native-hotspot",obj);click("native-position-reload")
            expect(field("native-position-context")).to_have_value(re.compile(f"Entwurf geladen – {name} / {obj}:"))
            h=next(h for r in parse_document(raw).rooms if r.name==name for h in r.hotspots if h.id==obj)
            for id_,v in (("native-exit-x",h.x),("native-exit-y",h.y),("native-arrival-x",target[0]),("native-arrival-y",target[1])):fill(id_,v)
            click("native-exit-save");expect(field("native-project-report")).to_have_value(f"Raumausgang {obj} für {name} gespeichert")
            raw=author_exit_position(raw,name,obj,h.x,h.y,arrival_position=target)
        def camera(name,x,y):
            nonlocal raw
            room(name);_,_,c,stationary=room_camera_form_values(raw,name)
            click("native-camera-reload");expect(field("native-camera-context")).to_have_value(name)
            fill("native-camera-ego-x",x);fill("native-camera-ego-y",y);fill("native-camera-cues",c)
            p.locator("#native-camera-stationary input[type=checkbox]").set_checked(stationary);click("native-camera-add")
            expect(field("native-project-report")).to_have_value(re.compile("Ego-Weltstart und native Kamerafolge übernommen"))
            raw=author_room_camera_plan(raw,name,x,y,c,stationary)
        def scaling(name,s1,y1,s2,y2,boxes):
            nonlocal raw
            room(name)
            for id_,v in (("slot",1),("scale1",s1),("y1",y1),("scale2",s2),("y2",y2),("boxes",boxes)):fill("native-scal-"+id_,v)
            click("native-scal-add")
            expect(field("native-project-report")).to_have_value(re.compile("SCAL"))
            raw=author_room_scale_curve(raw,name,1,s1,y1,s2,y2,boxes)
        try:
            if resume is None:
                restart();room("Service");accordion("native-shared-art","native-shared-art-add")
                art=assets/"service-stairs-native.png"
                p.locator("#native-shared-art-source input[type=file]").set_input_files(str(art))
                click("native-shared-art-add");expect(field("native-shared-art-list")).to_have_value("Service / Hintergrund")
                click("native-shared-art-review");expect(field("native-shared-art-status")).to_have_value(re.compile("1 Bilder, \\d+ gemeinsame Kunstfarbplätze"))
                p.locator("#native-shared-art-preview").screenshot(path=str(out/"studio-gemalte-treppen.png"))
                click("native-shared-art-adopt");expect(field("native-shared-art-status")).to_have_value("Bilder übernommen.")
                raw=prepare_shared_artwork(raw,(ArtSource("Service",art.read_bytes()),)).project
                save("01-gemalte-treppen")
                for name,boxes in BOXES.items():
                    restart();room(name)
                    for idx,box in enumerate(boxes,1):
                        fill("native-walkbox-index",idx);await_walkbox_selection(p,name,idx)
                        fill("native-walkbox-corners",box);click("native-walkbox-add")
                        expect(field("native-project-report")).to_have_value(re.compile(f"Walkbox {idx} für {name} gespeichert"))
                        raw=author_room_walkbox(raw,name,idx,box)
                        if name=="Service" and idx>1:
                            fill("native-zplane-box-index",idx)
                            expect(field("native-zplane-box-selection")).to_have_value(re.compile(f"Service.*{idx}"))
                            fill("native-zplane-box-layer",1);click("native-zplane-box-add")
                            expect(field("native-project-report")).to_have_value(re.compile("Z-Ebene"))
                            raw=author_room_walkbox_zplane(raw,name,idx,1)
                    p.locator("#native-walkbox-preview").screenshot(path=str(out/f"studio-{name}-laufbereiche.png"))
                    save("02-zonen-"+name)
                restart();camera("Control",60,141);camera("Service",24,111);save("03-raumstarts")
                for name,points in POINTS.items():
                    restart()
                    for obj,point in points.items():set_point(name,obj,point)
                    for source_room,obj,target in ARRIVALS:
                        if source_room==name:arrival(name,obj,target)
                    save("04-anlaufpunkte-"+name)
                restart()
                for name,percentage in (("StationHero",130),("StationTechnicianCostume",130),("StationPilotCostume",125)):
                    select(p,"native-costume-select",name);accordion("costume-size","costume-size-review")
                    fill("costume-size-percent",percentage);click("costume-size-review")
                    expect(field("costume-size-status")).to_have_value("Alle Bilder geprüft. Noch nicht übernommen.")
                    p.locator("#costume-size-preview").screenshot(path=str(out/f"studio-{name}-massstab.png"))
                    click("costume-size-adopt");expect(field("costume-size-status")).to_have_value("Figurengröße übernommen.")
                    raw=resize_costume(raw,name,percentage)
                save("05-figurenmassstab")
                restart()
                scaling("Control",230,132,255,143,"1,2");save("06-brueckenperspektive")
                restart();scaling("Service",215,111,255,141,"1,2,3,4");save("07-deckperspektive")
                # The actual player had the module and tool, but did not know
                # how to continue. Append one explicit voiced next-action hint
                # to the existing repair stage; retain the old successful voice.
                restart();room("Reactor")
                identity=next(k for _,k in sequence_choices(raw) if k.startswith("Reactor|DoorLocalRepairPower|Use"))
                select(p,"native-condition-sequence",next(l for l,k in sequence_choices(raw) if k==identity))
                accordion("studio-scene-block","scene-block-load");click("scene-block-load")
                expect(field("scene-block-loaded")).to_have_value(next(l for l,k in sequence_choices(raw) if k==identity))
                select(p,"scene-block-position","Am Ende");select(p,"scene-block-kind","Gesprochene Zeile")
                select(p,"scene-block-actor","Spielfigur (Ego – Sprechzeile)")
                hint="Setze das blaue Kuehlmodul in das Pult rechts neben dem Reaktor ein. Dann zur Luftschleuse."
                fill("scene-block-subtitle",hint);click("scene-block-add")
                expect(field("scene-block-list")).to_have_value(re.compile(re.escape(hint)))
                click("scene-block-review");expect(field("scene-block-status")).to_have_value("1 Regieschritte geprüft. Noch nicht eingefügt.")
                click("scene-block-adopt");expect(field("scene-block-status")).to_have_value(re.compile("Regieblock eingefügt"))
                loc=next(r for r in parse_document(raw).rooms if r.name=="Reactor")
                step=build_staging_step("Gesprochene Zeile",EGO_SPEAKER,None,None,None,None,subtitle=hint,speech_placement=loc.story_subtitles)
                raw=prepare_scene_block(raw,identity,len(sequence_steps(raw,identity)),(step,)).candidate
                save("08-gezielter-kuehlhinweis")
                restart();accordion("studio-role-voice","studio-voice-load")
                plan=role_plan(raw,"Ego");assert len(plan)==1 and plan[0][2]==hint
                select(p,"studio-voice-role","Spielfigur (Ego)");select(p,"studio-voice-model","de_DE-ramona-low.onnx")
                click("studio-voice-load");expect(p.locator("#studio-voice-plan-status")).to_contain_text("1 Zeilen geladen.")
                expect(field("studio-voice-spoken")).to_have_value(hint)
                spoken=hint.replace("Kuehlmodul","Kühlmodul")
                fill("studio-voice-spoken",spoken);click("studio-voice-correct")
                expect(p.locator("#studio-voice-plan-status")).to_contain_text("Aussprachekorrektur gespeichert.")
                expect(field("studio-voice-spoken")).to_have_value(spoken)
                click("studio-voice-prepare");expect(p.locator("#studio-voice-status")).to_contain_text("1 Zeilen vorbereitet. Noch nicht zugeordnet.",timeout=240000)
                expect(p.get_by_test_id("waveform-Alle vorbereiteten Aufnahmen").locator("button.play-pause-button")).to_be_enabled()
                click("studio-voice-adopt");expect(p.locator("#studio-voice-status")).to_contain_text("1 Sprachzeilen gespeichert.")
                final=out/"notfall-station-7.studio.json";download(p,"studio-project-save","studio-project-download",final)
                ss,raw=parse_studio_project(final.read_text());assert ss==story;path=final
            else:
                assert sha256(resume.read_bytes()).hexdigest()=="cdffa9502b7b3bbf9f0d90e61f3e45f2a01ae4b43855015c86e81d560483d94a"
                path=resume
                ss,raw=parse_studio_project(path.read_text())
                assert ss==story and path.read_text()==canonical_studio_project(story,raw)
                hint="Setze das blaue Kuehlmodul in das Pult rechts neben dem Reaktor ein. Dann zur Luftschleuse."
                assert any(t.text==hint and t.sound_id for t in voice_targets(raw))
                print("Resuming exact previously browser-authored project",sha256(path.read_bytes()).hexdigest(),flush=True)
            # Multiple authored floor areas must be connected by explicit native
            # Next-Hop routes. Geometry alone intentionally does not infer reachability.
            before_routes=parse_document(raw)
            routes=(("Control","1-2"),("Service","1-2; 1-3; 2-4; 3-4"))
            if route_checkpoint is not None:
                assert resume is not None
                checkpoint_sha=sha256(route_checkpoint.read_bytes()).hexdigest()
                assert checkpoint_sha in ("da881211910b9cad5ea7ab9b9e623d95ca823d56101ab4926872129dd2f391e3",
                                          "563f5d96468a998198542c7240426a592325fa063520e6106a0a26a956199640")
                expected=author_room_box_connections(raw,"Control","1-2")
                remaining=routes[1:]
                if checkpoint_sha=="563f5d96468a998198542c7240426a592325fa063520e6106a0a26a956199640":
                    expected=author_room_box_connections(expected,"Service","1-2; 1-3; 2-4; 3-4")
                    remaining=()
                cs,cr=parse_studio_project(route_checkpoint.read_text())
                assert cs==story and parse_document(cr)==parse_document(compose_story_project(story,expected))
                path=route_checkpoint;raw=cr;routes=remaining
                print("Resuming exact connected walkbox checkpoint",checkpoint_sha,flush=True)
            for name,links in routes:
                restart();room(name);click("native-box-routes-load")
                expect(field("native-box-routes-note")).to_have_value("Keine explizite BOXM-Matrix; Walkboxen sind beim Export getrennt.")
                count=next(len(r.walkboxes) for r in parse_document(raw).rooms if r.name==name)
                expect(field("native-box-routes-draft-note")).to_have_value(re.compile(f"{name}: {count} Walkboxen;.*gültiger Entwurf: keine"))
                fill("native-box-routes-connections",links)
                expect(field("native-box-routes-connections")).to_have_value(links)
                expect(field("native-box-routes-draft-note")).to_have_value(re.compile(f"{name}: {count} Walkboxen;.*gültiger Entwurf: {re.escape(links)},"))
                click("native-box-routes-add")
                expect(field("native-project-report")).to_have_value(re.compile(f"BOXM-Wege für {name} gespeichert: {re.escape(links)};"))
                expect(field("native-box-routes-note")).to_have_value(re.compile("verlustfrei darstellbar"))
                raw=author_room_box_connections(raw,name,links)
                save("09-verbundene-laufwege-"+name)
            for a,b in zip(before_routes.rooms,parse_document(raw).rooms):
                if a.name in ("Control","Service"):
                    assert a==replace(b,box_routes=a.box_routes)
                    assert all(v is not None for row in b.box_routes[1:] for v in row[1:])
                else: assert a==b
            # Reopen the last actual browser checkpoint in a fresh desktop
            # session. Saving identical bytes on the previous page reuses its
            # existing file URL and cannot provide a new download witness.
            restart()
            final=out/"notfall-station-7.studio.json"
            download(p,"studio-project-save","studio-project-download",final)
            assert final.read_bytes()==path.read_bytes()
            ss,raw=parse_studio_project(final.read_text());assert ss==story
            voiced={ (t.room,t.text,t.sound_id) for t in voice_targets(raw)}
            _ss,old_raw=parse_studio_project(source.read_text())
            prior={ (t.room,t.text,t.sound_id) for t in voice_targets(old_raw)}
            assert prior<=voiced and len(voiced)==len(prior)+1 and all(t.sound_id for t in voice_targets(raw))
            # Product data only, no fixture reconstruction. All old narrative,
            # original assets except the Service painting and COST geometry,
            # voices, time-critical puzzles and evacuation remain.
            new=parse_document(raw)
            assert len(new.interaction_sequences)==len(old.interaction_sequences)
            for seq,prior_seq in zip(new.interaction_sequences,old.interaction_sequences):
                if seq.hotspot_id=="DoorLocalRepairPower":assert seq.steps[:-1]==prior_seq.steps and seq.steps[-1].text==hint and seq.steps[-1].sound_id
                else: assert seq==prior_seq
            assert new.actors==old.actors and all(v in new.sound_assets for v in old.sound_assets)
            for rm in old.rooms:
                now=next(r for r in new.rooms if r.name==rm.name)
                if rm.name!="Service":assert now.pixels==rm.pixels
                assert now.use_rules==rm.use_rules and now.talk_rules==rm.talk_rules
            assert len(new.rooms[1].walkboxes)==4
            game=out/"notfall-station-7.zip";mobile=out/"mobil.zip"
            download(p,"native-game-export-button","native-game-export-file",game)
            open_project(final,430);select_studio_tab(p,"Native Interaktionsabläufe")
            download(p,"studio-project-save","studio-project-download",out/"mobil.studio.json")
            assert (out/"mobil.studio.json").read_bytes()==final.read_bytes()
            download(p,"native-game-export-button","native-game-export-file",mobile)
            assert mobile.read_bytes()==game.read_bytes()
            with ZipFile(game) as z:assert parse_document(z.read("project.json").decode())==new
            (out/"station-feedback.json").write_text(json.dumps({"passed":True,"project_sha256":sha256(final.read_bytes()).hexdigest(),"game_sha256":sha256(game.read_bytes()).hexdigest(),"native_dual_deck_walkboxes":True,"desktop_mobile_zip_equal":True},indent=2))
        except BaseException:
            if p is not None:
                try:p.screenshot(path=str(out/"browser-failure.png"),timeout=5000)
                except Exception:pass
            raise
        finally:browser.close()
if __name__=="__main__":author(*(Path(x) for x in sys.argv[1:]))
