"""Continue the actual fresh Studio Story with original illustrated media.

No Story graph or playable project is manufactured by this witness. Original
media from the accepted author's Lighthouse is reused through ordinary Studio
controls, including its stock native costume recovery and role voice editor.
"""
from pathlib import Path
from hashlib import sha256
from io import BytesIO
from zipfile import ZipFile
from dataclasses import replace
import re,sys
from PIL import Image
from playwright.sync_api import expect,sync_playwright
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_export_inspection import inspect_export
from adventure_studio.studio_linked_costume import preview_linked_costume,add_linked_costume
from adventure_studio.studio_actors import set_ego_costume,add_actor,set_actor_talk_target
from adventure_studio.studio_sequences import compose_story_project,author_exit_position,author_room_walkbox,author_room_camera_plan,import_room_sound
from adventure_studio.studio_shared_artwork import ArtSource,prepare_shared_artwork
from adventure_studio.studio_room_ambience import prepare_room_ambience
from adventure_studio.studio_role_voices import role_choices,role_plan,voice_targets
from gradio_browser_v6_costume_preload import download
from author_lighthouse_chapter import select
from studio_browser_tabs import select_studio_tab
from gradio_browser_lighthouse import await_walkbox_selection

START,GOAL,KEY="StartKai","GoalKajute","ItemSchluessel"
SOURCE_HASH="713d19068e9b64c348da76abd923ab7198d8334ad84af37c82b7f020335f0c21"
LAYOUT_HASH="f5fa5f02764ed731c9dd7f825589b16c6ee91cfa065e1c80e34dcc876a655040"
ACTOR_HASH="b0b360ae61de63b55f32f5acfccfc2661260c35c07f008c0034e22e4dd2bcf48"
ART_HASH="79ec99b0b78a1fcf6b0cdf841d3aed53b34fc37a99b2ad2ecf9a88e9ac279fef"
CORNERS={START:"10,111; 629,111; 629,141; 10,141",GOAL:"10,111; 309,111; 309,141; 10,141"}

def original_inputs(media,output):
    assert sha256(media.read_bytes()).hexdigest()==ART_HASH
    _,raw=parse_studio_project(media.read_text())
    old=parse_document(raw)
    harbor,cabin=(next(r for r in old.rooms if r.name==n) for n in ("Harbor","BoatCabin"))
    def image(room,pixels,size):
        im=Image.frombytes("P",size,bytes(pixels));im.putpalette(bytes(c for rgb in room.palette for c in rgb));return im.convert("RGB")
    harbor_art=image(harbor,harbor.pixels,(640,200))
    cabin_art=image(cabin,cabin.pixels,(640,200)).crop((0,0,320,200))
    key=next(h for h in harbor.hotspots if h.id=="WorkshopKey")
    key_art=image(harbor,key.sprite_pixels,(key.width,key.height))
    door=harbor_art.crop((56,96,72,112))
    files=[]
    for room,obj,state,im,label in ((START,None,1,harbor_art,"kai"),(GOAL,None,1,cabin_art,"kajute"),
         (START,KEY,1,key_art,"messingschluessel"),(START,"Door",1,door,"boot-geschlossen"),(START,"Door",2,door,"boot-offen")):
        stream=BytesIO();im.save(stream,format="PNG");data=stream.getvalue()
        path=output/f"original-{label}.png";path.write_bytes(data);files.append((ArtSource(room,data,obj,state),path))
    sound=output/"original-nachtwache.voc";sound.write_bytes(next(s.voc for s in old.sound_assets if s.id=="HarborWache"))
    return files,sound

def author(source,media,archive,output):
    output.mkdir(parents=True,exist_ok=True)
    digest=sha256(source.read_bytes()).hexdigest()
    assert digest in (SOURCE_HASH,ACTOR_HASH,LAYOUT_HASH)
    story,raw=parse_studio_project(source.read_text())
    files,sound=original_inputs(media,output)
    original=parse_document(raw)
    if digest==SOURCE_HASH:
        assert not original.costumes and not original.actors
    else:
        assert [c.name for c in original.costumes]==["MaraOriginal","FennaOriginal"]
        assert original.ego_costume=="MaraOriginal" and len(original.actors)==1
        actor=original.actors[0]
        assert (actor.id,actor.costume,actor.room,actor.x,actor.y,actor.direction,actor.talk_hotspot)==("SpeakerFenna","FennaOriginal",START,211,134,"W","Fenna" if digest==LAYOUT_HASH else None)
    rows=tuple(row for row in inspect_export(archive) if row.tag in ("COST","PALS"))
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel="chrome",headless=True,args=["--no-sandbox"])
        expect.set_options(timeout=90000);page=None
        def field(id_):return page.locator(f"#{id_} :is(input,textarea)").first
        def fill(id_,v):
            f=field(id_);f.fill(str(v));f.press("Tab")
        def click(id_):page.locator("#"+id_).click()
        def open_project(path,width=1440):
            nonlocal page
            if page is not None:page.context.close()
            page=browser.new_page(viewport={"width":width,"height":930},accept_downloads=True)
            page.goto("http://127.0.0.1:7860/",wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            expect(field("story-change-report")).to_have_value("Gemeinsames Studio-Projekt geladen")
            select_studio_tab(page,"Native Interaktionsabläufe")
        def room(name):
            select(page,"native-room",name);expect(field("native-workspace-context")).to_have_value(name)
        def checkpoint(name,want):
            path=output/name
            download(page,"studio-project-save","studio-project-download",path)
            ss,rr=parse_studio_project(path.read_text())
            assert ss==story and parse_document(rr)==parse_document(compose_story_project(ss,want))
            print("Actual fresh Studio checkpoint:",name,flush=True)
            return path,rr
        try:
            open_project(source);room(START)
            if digest==SOURCE_HASH:
                # Keep one indexed game package open while adopting both costumes.
                # Re-uploading the unchanged file races Gradio's source-change reset.
                src=page.locator("#linked-costume-archive")
                src.locator("input[type=file]").set_input_files(str(archive))
                expect(src).to_contain_text(archive.name)
                click("linked-costume-load")
                for name,number in (("MaraOriginal",1),("FennaOriginal",2)):
                    select(page,"linked-costume-choice",f"Kostüm {number} · abgelegt in Raum 3")
                    select(page,"linked-costume-palette","Raum 4");fill("linked-costume-name",name)
                    key=f"room-3/COST-{number}";colors="room-4/room/PALS-3"
                    _,summary,ticket=preview_linked_costume(raw,name,rows,key,colors)
                    click("linked-costume-preview")
                    expect(page.locator("#linked-costume-note")).to_contain_text(summary)
                    page.locator("#linked-costume-image").screenshot(path=str(output/f"original-figur-{name}.png"))
                    click("linked-costume-apply")
                    expect(field("native-project-report")).to_have_value("Actor-/Costume-Daten geändert und validiert")
                    raw=add_linked_costume(raw,name,rows,key,colors,ticket)
                    print("Recovered original costume through Studio:",name,flush=True)
                    _,raw=checkpoint(f"nachtwache-{name}-authoring.studio.json",raw)
                select(page,"native-costume-select","MaraOriginal");click("native-ego-save")
                expect(field("native-project-report")).to_have_value("Actor-/Costume-Daten geändert und validiert")
                raw=set_ego_costume(raw,"MaraOriginal")
                room(START);select(page,"native-costume-select","FennaOriginal")
                page.get_by_role("textbox",name="Actor-ID",exact=True).fill("SpeakerFenna")
                page.get_by_role("textbox",name="Anzeigename",exact=True).fill("Fenna")
                page.get_by_role("spinbutton",name="Position X",exact=True).fill("211")
                page.get_by_role("spinbutton",name="Position Y",exact=True).fill("134")
                page.get_by_role("combobox",name="Blickrichtung",exact=True).click()
                page.get_by_role("option",name="W",exact=True).click()
                page.get_by_role("button",name="Actor im gewählten Raum anlegen",exact=True).click()
                expect(field("native-project-report")).to_have_value("Actor-/Costume-Daten geändert und validiert")
                raw=add_actor(raw,"SpeakerFenna","FennaOriginal",START,211,134,"W","Fenna")
                path,raw=checkpoint("nachtwache-actors-placed.studio.json",raw);open_project(path);room(START)
            if digest!=LAYOUT_HASH:
                select(page,"native-action-actor","SpeakerFenna");select(page,"native-hotspot","Fenna")
                expect(field("native-project-report")).not_to_have_value("Actor-/Costume-Daten geändert und validiert")
                click("native-actor-talk-save")
                expect(field("native-project-report")).to_have_value("Actor-/Costume-Daten geändert und validiert")
                raw=set_actor_talk_target(raw,"SpeakerFenna",START,"Fenna")
                path,raw=checkpoint("nachtwache-bound-actors-authoring.studio.json",raw);open_project(path);room(START)
                select(page,"native-hotspot","Door")
                expect(field("native-arrival-target")).to_have_value(re.compile("^"+GOAL+": Raumstart "))
                click("native-position-reload");expect(field("native-position-context")).to_have_value("Entwurf geladen – StartKai / Door: 450,100")
                for id_,value in (("native-arrival-x",94),("native-arrival-y",125),("native-exit-x",56),("native-exit-y",96)):fill(id_,value)
                click("native-exit-save")
                expect(field("native-project-report")).to_have_value(f"Raumausgang Door für {START} gespeichert")
                raw=author_exit_position(raw,START,"Door",56,96,arrival_position=(94,125))
                click("native-camera-reload");expect(field("native-camera-context")).to_have_value(START)
                fill("native-camera-ego-x",65);fill("native-camera-ego-y",122);fill("native-camera-cues","")
                page.locator("#native-camera-stationary input[type=checkbox]").check();click("native-camera-add")
                expect(field("native-project-report")).to_have_value(re.compile("Ego-Weltstart und native Kamerafolge übernommen"))
                raw=author_room_camera_plan(raw,START,65,122,"",True)
                for name in (START,GOAL):
                    room(name);fill("native-walkbox-index",1);await_walkbox_selection(page,name,1)
                    fill("native-walkbox-corners",CORNERS[name]);click("native-walkbox-add")
                    expect(field("native-project-report")).to_have_value(re.compile(f"Walkbox 1 für {name} gespeichert"))
                    raw=author_room_walkbox(raw,name,1,CORNERS[name])
                path,raw=checkpoint("nachtwache-layout-authoring.studio.json",raw);open_project(path)
            else:
                start,goal=original.rooms
                assert (start.name,goal.name)==(START,GOAL)
                assert (start.ego_start_x,start.ego_start_y)==(65,122)
                assert tuple(start.walkboxes[0].corners)==((10,111),(629,111),(629,141),(10,141))
                assert tuple(goal.walkboxes[0].corners)==((10,111),(309,111),(309,141),(10,141))
                door=next(h for h in start.hotspots if h.id=="Door")
                assert (door.x,door.y,door.arrival_position)==(450,100,(94,125))
                select(page,"native-hotspot","Door")
                click("native-position-reload")
                expect(field("native-position-context")).to_have_value("Entwurf geladen – StartKai / Door: 450,100")
                fill("native-arrival-x",94);fill("native-arrival-y",125)
                fill("native-exit-x",56);fill("native-exit-y",96)
                for id_,value in (("native-exit-x",56),("native-exit-y",96),("native-arrival-x",94),("native-arrival-y",125)):
                    expect(field(id_)).to_have_value(str(value))
                click("native-exit-save")
                expect(field("native-project-report")).to_have_value(f"Raumausgang Door für {START} gespeichert")
                click("native-position-reload")
                expect(field("native-position-context")).to_have_value("Entwurf geladen – StartKai / Door: 56,96")
                raw=author_exit_position(raw,START,"Door",56,96,arrival_position=(94,125))
                path,raw=checkpoint("nachtwache-layout-complete-authoring.studio.json",raw);open_project(path)
            art=page.locator("#native-shared-art");art.locator("button").first.press("Enter")
            listing=art.locator("#native-shared-art-list textarea");captions=[]
            for asset,f in files:
                room(asset.room)
                if asset.object_id:select(page,"native-hotspot",asset.object_id)
                art.locator("#native-shared-art-kind").get_by_role("radio",name="Objektbild" if asset.object_id else "Hintergrund",exact=True).check()
                if asset.object_id:select(page,"native-shared-art-state",f"IM0{asset.state}")
                art.locator("#native-shared-art-source input[type=file]").set_input_files(str(f))
                expect(art.locator("#native-shared-art-source")).to_contain_text(f.name)
                click("native-shared-art-add")
                captions.append(f"{asset.room} / {asset.object_id or 'Hintergrund'}"+(f" IM0{asset.state}" if asset.object_id else ""))
                expect(listing).to_have_value("\n".join(captions))
            click("native-shared-art-review")
            expect(field("native-shared-art-status")).to_have_value(re.compile("5 Bilder, \\d+ gemeinsame Kunstfarbplätze"))
            art.locator("#native-shared-art-preview").screenshot(path=str(output/"nachtwache-originalgrafik.png"))
            click("native-shared-art-adopt");expect(field("native-shared-art-status")).to_have_value("Bilder übernommen.")
            raw=prepare_shared_artwork(raw,[asset for asset,_ in files]).project
            path,raw=checkpoint("nachtwache-art-authoring.studio.json",raw);open_project(path);room(START)
            fill("native-voc-id","OriginalWache");page.locator("#native-voc-file input[type=file]").set_input_files(str(sound))
            page.get_by_role("button",name="VOC dem Raum zuweisen",exact=True).click()
            expect(field("native-project-report")).to_have_value(re.compile(f"VOC OriginalWache für {START} gespeichert"))
            raw=import_room_sound(raw,START,"OriginalWache",str(sound))
            ambience=page.locator("#room-ambience");ambience.locator("button").first.press("Enter")
            click("room-ambience-load");expect(field("room-ambience-loaded")).to_have_value("Räume und Töne geladen.")
            select(page,"room-ambience-source",f"{START}: OriginalWache")
            picker=ambience.locator("#room-ambience-targets")
            for name in (START,GOAL):
                option=picker.get_by_role("option",name=name,exact=True)
                if not option.is_visible():picker.get_by_role("combobox").click()
                option.click()
            click("room-ambience-review");expect(field("room-ambience-summary")).to_have_value(re.compile(f"{START}: {START}Wache[\\s\\S]*{GOAL}: {GOAL}Wache"))
            click("room-ambience-adopt");expect(field("room-ambience-summary")).to_have_value("Raumkulisse gespeichert.")
            raw=prepare_room_ambience(raw,f"{START}|OriginalWache",[START,GOAL],"Wache","Nachtwache",False).project
            path,raw=checkpoint("nachtwache-media-authoring.studio.json",raw)
            print("Fresh Story, visible original characters, painted room art and continuous music saved.",flush=True)
            # Role voice and native export are the next acceptance stage. Keep the actual checkpoint.
        except BaseException:
            if page is not None:page.screenshot(path=str(output/"studio-failure.png"),timeout=20000)
            raise
        finally:browser.close()

if __name__=="__main__":author(*(Path(a) for a in sys.argv[1:]))
