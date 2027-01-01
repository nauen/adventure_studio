"""Re-author the accepted Professor's actual four-room world in ordinary Studio."""
from dataclasses import fields, replace
from pathlib import Path
import os, re, sys

from playwright.sync_api import expect, sync_playwright
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.story_document import parse_story_document
from adventure_studio.scumm_project import parse_document, canonical_json
from adventure_studio.studio_service import change_position, change_dialogue_answer_list, item_position
from adventure_studio.studio_sequences import (compose_story_project, author_room_camera_plan,
    author_room_walkbox, author_story_subtitles, author_exit_position, author_hotspot_position,
    save_room_cue, edit_room_cue_action)
from adventure_studio.scumm_speech_placement import SpeechPlacement
from adventure_studio.scumm_verb_presentation import GERMAN_CLASSIC_ACTION_NAMES, CLASSIC_ACTION_NAMES
from adventure_studio.studio_shared_artwork import ArtSource,prepare_shared_artwork
from adventure_studio.studio_hero_sheet import prepare_hero_sheet
from adventure_studio.studio_standing_npc import prepare_standing_npc
from adventure_studio.studio_full_object_artwork import prepare_full_object_artwork
from author_lighthouse_chapter import select
from gradio_browser_v6_costume_preload import download
from studio_browser_tabs import select_studio_tab
from gradio_browser_lighthouse import await_walkbox_selection

ART=Path(__file__).resolve().parents[1]/"examples/professor_chapter"
ROOMS={"Office":"Buero","Archive":"Archiv","Cafe":"Cafe","Labor":"Labor"}
PAINTS=(("Office","buero.png"),("Archive","archiv.png"),("Cafe","cafe.png"),("Labor","labor.png"))
COSTUMES=("AssistantCoat","ArchivistCoat","WitnessCoat","ProfessorCoat")
PICKUPS=(("Office","Notebook","Notizbuch",104,80,24,16,"notizbuch.png"),
         ("Office","Photo","Foto",64,80,24,16,"foto.png"),
         ("Archive","ArchiveFragment","Aktenfragment",64,96,24,16,"aktenfragment.png"),
         ("Archive","ArchiveCard","Archivkarte",92,96,24,16,"archivkarte.png"),
         ("Archive","LabPass","Passierschein",215,92,24,16,"passierschein.png"))
EXITS=(
 ("Office","Door","Archive",280,112,264,40,48,80,(48,130)),
 ("Archive","Back2","Office",20,120,0,40,48,96,(278,130)),
 ("Archive","Door2","Cafe",287,120,272,40,48,88,(45,130)),
 ("Cafe","Back3","Archive",20,120,0,40,48,96,(278,130)),
 ("Cafe","Door3","Labor",287,120,272,40,48,96,(45,130)),
 ("Labor","Back4","Cafe",20,120,0,40,48,96,(278,130)))
DECISIONS=(("Labor","PublishResearch","Forschung veroeffentlichen",196,76,176,48,40,40,"sender-inaktiv.png"),
           ("Labor","ProtectResearch","Forschung schuetzen",276,76,256,48,40,40,"tresor-inaktiv.png"))
CORNERS="10,125; 309,125; 309,141; 10,141"
INK=((7,"#f6dab4"),(15,"#d4eadb"),(0,"#2b251e"),(6,"#f6dab4"),(11,"#ffe2a6"))
ART_X={"ArchiveCard":96,"LabPass":216}
ORDER=("Give","PickUp","Use","Open","LookAt","Push","Close","TalkTo","Pull","WalkTo")
LABELS=tuple((verb,GERMAN_CLASSIC_ACTION_NAMES[verb]) for verb in ORDER)

def expected_result(story,raw):
    # Reference outcome only: the delivered project is downloaded from Studio.
    for room,obj,name,x,y,w,h,filename in PICKUPS:
        story=change_position(story,obj,x,y).story_json
    for room,obj,name,ox,oy,x,y,w,h,filename in DECISIONS:
        story=change_position(story,obj,ox,oy).story_json
    story=change_dialogue_answer_list(story,"Greeting",True).story_json
    raw=compose_story_project(story,raw)
    raw=canonical_json(replace(parse_document(raw),classic_action_labels=LABELS))
    sources=[ArtSource(room,(ART/file).read_bytes(),fit_background=True) for room,file in PAINTS]
    reviewed=prepare_shared_artwork(raw,sources)
    raw=reviewed.project
    hero=prepare_hero_sheet(raw,"IdaFalk",(ART/"ida-laufbogen.png").read_bytes(),
                            (ART/"ida-sprechbogen.png").read_bytes(),30,44,create_new=True)
    raw=hero.project
    for index,name in enumerate(COSTUMES,1):
        raw=prepare_standing_npc(raw,name,(ART/"nebenfiguren.png").read_bytes(),index,4,index==1).project
    for room in ROOMS:
        raw=author_room_camera_plan(raw,room,60,130,"follow_ego",True)
        raw=author_room_walkbox(raw,room,1,CORNERS)
        raw=author_story_subtitles(raw,room,SpeechPlacement(160,18,"center",304))
        raw,cue=save_room_cue(raw,room,None,"Lesbare Sprechfarben",start_on_entry=True,scope="room")
        for index,color in INK:
            raw=edit_room_cue_action(raw,room,cue,"steps","append",kind="Raumfarbe setzen",amount=index,subtitle=color)
    for room,obj,name,x,y,w,h,file in PICKUPS:
        raw=prepare_full_object_artwork(raw,room,obj,ART_X.get(obj,x),y,w,h,False,((ART/file).read_bytes(),)).project
    for room,obj,destination,ox,oy,x,y,w,h,arrival in EXITS:
        raw=author_exit_position(raw,room,obj,ox,oy,arrival_position=arrival)
        raw=prepare_full_object_artwork(raw,room,obj,x,y,w,h,True,()).project
    raw=author_hotspot_position(raw,"Archive","DoorLocalCompareArchive",123,100)
    raw=prepare_full_object_artwork(raw,"Archive","DoorLocalCompareArchive",112,88,24,24,True,
                                      ((ART/"aktenfragment.png").read_bytes(),)).project
    for room,obj,name,ox,oy,x,y,w,h,file in DECISIONS:
        raw=prepare_full_object_artwork(raw,room,obj,x,y,w,h,False,((ART/file).read_bytes(),)).project
    # Standard combined-project save reconciles Story-generated native parts.
    return story,parse_document(compose_story_project(story,raw)),hero.colors

def author(source,output):
    output.mkdir(parents=True,exist_ok=True)
    old_story,old_raw=parse_studio_project(source.read_text())
    original=parse_document(old_raw)
    expected_story,expected,hero_colors=expected_result(old_story,old_raw)
    saved=output/"der-verschwundene-professor.studio.json"
    with sync_playwright() as pw:
        browser=pw.chromium.launch(**({'executable_path':os.environ['STUDIO_CHROMIUM']} if os.environ.get('STUDIO_CHROMIUM') else {'channel':'chrome'}),headless=True,args=['--no-sandbox'])
        expect.set_options(timeout=60000)
        for width,project in ((1440,source),(430,saved)):
            p=browser.new_page(viewport={'width':width,'height':930},accept_downloads=True)
            p.goto("http://127.0.0.1:7860/",wait_until="domcontentloaded")
            p.locator("#studio-project-file input[type=file]").set_input_files(str(project))
            def field(control):return p.locator(f"#{control} :is(input,textarea)").first
            def fill(control,value):
                f=field(control);f.fill(str(value));f.press("Tab")
            def click(control):p.locator("#"+control).click()
            def accordion(control):p.locator("#"+control).locator("button").first.press("Enter")
            def upload(control,file):
                p.locator(f"#{control} input[type=file]").set_input_files(str(ART/file))
                expect(p.locator("#"+control)).to_contain_text(file)
            report=field("native-project-report")
            story_report=field("story-change-report")
            expect(story_report).to_have_value("Gemeinsames Studio-Projekt geladen")
            def room(name):
                select(p,"native-room",name)
                expect(field("native-workspace-context")).to_have_value(name)
            def confirm(control,detail=None):
                click(control)
                expect(story_report).to_have_value(re.compile("^VORSCHAU"+(r"[\s\S]*"+re.escape(detail) if detail else "")))
                p.get_by_role("button",name="Geprüfte Änderung jetzt übernehmen",exact=True).click()
                expect(story_report).to_have_value(re.compile("^ÜBERNOMMEN"))
            if width==1440:
                current=old_story
                select_studio_tab(p,"Szenen")
                for room_id,obj,name,x,y in [(r,o,n,x,y) for r,o,n,x,y,*_ in PICKUPS]+[(r,o,n,ox,oy) for r,o,n,ox,oy,*_ in DECISIONS]:
                    try:
                        select(p,"story-scene-select",ROOMS[room_id])
                        select(p,"story-position-item",name)
                        oldx,oldy=item_position(current,obj)
                        expect(field("story-position-context")).to_have_value(f"{obj}: {oldx},{oldy}")
                        click("story-position-reload")
                        expect(field("story-position-context")).to_have_value(f"Entwurf geladen – {obj}: {oldx},{oldy}")
                        for axis,value in (("x",oldx),("y",oldy)):
                            expect(field("story-position-"+axis)).to_have_value(str(value))
                        field("story-position-x").fill(str(x))
                        field("story-position-x").press("Tab")
                        expect(field("story-position-x")).to_have_value(str(x))
                        field("story-position-y").fill(str(y))
                        field("story-position-y").press("Tab")
                        expect(field("story-position-x")).to_have_value(str(x))
                        expect(field("story-position-y")).to_have_value(str(y))
                        confirm("story-position-save",f"placement {obj} bei ({x}, {y})")
                        current=change_position(current,obj,x,y).story_json
                        print(f"Story position confirmed: {room_id}/{obj} ({x},{y})", flush=True)
                        # Re-read the stored position through the ordinary form.
                        select(p,"story-scene-select",ROOMS[room_id])
                        select(p,"story-position-item",name)
                        expect(field("story-position-context")).to_have_value(f"{obj}: {x},{y}")
                        click("story-position-reload")
                        expect(field("story-position-context")).to_have_value(f"Entwurf geladen – {obj}: {x},{y}")
                        expect(field("story-position-x")).to_have_value(str(x))
                        expect(field("story-position-y")).to_have_value(str(y))
                    except Exception:
                        p.screenshot(path=str(output/f"position-{obj}-failure.png"),full_page=True)
                        raise
                select_studio_tab(p,"Dialogzeilen")
                select(p,"story-dialogue-line-select","Assistant: Was kann ich fuer Sie tun?")
                p.locator("#story-dialogue-answer-list input[type=checkbox]").check()
                confirm("story-dialogue-answer-list-save")
                select_studio_tab(p,"Native Interaktionsabläufe")
                click("native-sync")
                expect(report).to_have_value(re.compile("Story-Räume übernommen"))
                select_studio_tab(p,"Projektübersicht")
                panel=p.locator("#studio-classic-actions")
                panel.locator("button").first.press("Enter")
                panel.get_by_role("button",name="Gespeicherte Beschriftungen laden").click()
                expect(field("studio-classic-status")).to_have_value("Gespeicherte Beschriftungen geladen.")
                panel.get_by_role("button",name="Deutsche Kurzbeschriftungen").click()
                expect(field("studio-classic-status")).to_have_value("Vorlage geladen. Noch nicht gespeichert.")
                panel.get_by_role("button",name="Startbeschriftungen übernehmen").click()
                expect(field("studio-classic-status")).to_have_value("Startbeschriftungen gespeichert.")
                select_studio_tab(p,"Native Interaktionsabläufe")
                accordion("native-shared-art");captions=[]
                for name,file in PAINTS:
                    room(name)
                    p.locator("#native-shared-art-kind").get_by_role("radio",name="Hintergrund",exact=True).check()
                    p.locator("#native-shared-art-fit input[type=checkbox]").check()
                    upload("native-shared-art-source",file)
                    click("native-shared-art-add");captions.append(name+" / Hintergrund")
                    expect(field("native-shared-art-list")).to_have_value("\n".join(captions))
                    expect(p.locator("#native-shared-art-source input[type=file]")).to_be_attached()
                click("native-shared-art-review")
                expect(field("native-shared-art-status")).to_have_value(re.compile("4 Bilder, \\d+ gemeinsame Kunstfarbplätze"))
                p.locator("#native-shared-art-preview").screenshot(path=str(output/"autoren-originalkulissen.png"))
                click("native-shared-art-adopt")
                expect(field("native-shared-art-status")).to_have_value("Bilder übernommen.")
                accordion("hero-sheet")
                p.locator("#hero-sheet-new input[type=checkbox]").check()
                fill("hero-sheet-new-name","IdaFalk")
                click("hero-sheet-load")
                expect(field("hero-sheet-context")).to_have_value("IdaFalk")
                expect(field("hero-sheet-width")).to_have_value("30")
                expect(field("hero-sheet-height")).to_have_value("44")
                upload("hero-sheet-walk","ida-laufbogen.png")
                upload("hero-sheet-talk","ida-sprechbogen.png")
                click("hero-sheet-review")
                expect(field("hero-sheet-summary")).to_have_value(f"24 Posen · vier Richtungen · {hero_colors} deckende native Farben. Noch nicht übernommen.")
                p.locator("#hero-sheet-preview").screenshot(path=str(output/"autoren-ida.png"))
                click("hero-sheet-adopt")
                expect(field("hero-sheet-summary")).to_have_value("Spielfigur übernommen.")
                expect(field("native-ego-current")).to_have_value("IdaFalk")
                accordion("standing-npc")
                for index,name in enumerate(COSTUMES,1):
                    select(p,"native-costume-select",name)
                    click("standing-npc-load")
                    expect(field("standing-npc-context")).to_have_value(name)
                    upload("standing-npc-source","nebenfiguren.png")
                    fill("standing-npc-rows",4);fill("standing-npc-row",index)
                    p.locator("#standing-npc-mirror input[type=checkbox]").set_checked(index==1)
                    click("standing-npc-review")
                    expect(field("standing-npc-summary")).to_have_value(re.compile("Vier native Posen · \\d+ deckende Farben"))
                    p.locator("#standing-npc-preview").screenshot(path=str(output/f"autoren-{name}.png"))
                    click("standing-npc-adopt")
                    expect(field("standing-npc-summary")).to_have_value("Nebenfigur übernommen.")
                accordion("room-story-subtitles")
                for name in ROOMS:
                    room(name)
                    click("native-camera-reload")
                    expect(field("native-camera-context")).to_have_value(name)
                    fill("native-camera-ego-x",60);fill("native-camera-ego-y",130);fill("native-camera-cues","follow_ego")
                    p.locator("#native-camera-stationary input[type=checkbox]").check()
                    click("native-camera-add")
                    expect(report).to_have_value(re.compile("Ego-Weltstart und native Kamerafolge übernommen"))
                    fill("native-walkbox-index",1)
                    await_walkbox_selection(p,name,1)
                    fill("native-walkbox-corners",CORNERS)
                    click("native-walkbox-add")
                    expect(report).to_have_value(re.compile(f"Walkbox 1 für {name} gespeichert"))
                    select(p,"room-story-subtitle-align","Zentriert")
                    for id_,value in (("x",160),("y",18),("right",304)):fill("room-story-subtitle-"+id_,value)
                    click("room-story-subtitle-save")
                    expect(report).to_have_value("Story-Untertitel gespeichert.")
                    # Slots 7 (Road hero) and 15 (NPC initActor) are unused by
                    # the original paintings and painted props; old technical
                    # colors were magenta or dark brown/black on dark scenery.
                    try:
                        p.locator("#room-cue-editor").get_by_role("button",name="Neuer Ablauf",exact=True).click()
                        expect(field("room-cue-select")).to_have_value("")
                        expect(field("room-cue-name")).to_have_value("")
                        fill("room-cue-name","Lesbare Sprechfarben")
                        entry = p.locator("#room-cue-trigger").get_by_role("radio",name="Beim Betreten")
                        entry.check()
                        click("room-cue-save")
                        expect(field("room-cue-status")).to_have_value("Hintergrundablauf gespeichert.")
                        expect(field("room-cue-select")).to_have_value("Lesbare Sprechfarben")
                        expect(entry).to_be_checked()
                        for number,(index,color) in enumerate(INK,1):
                            select(p,"room-cue-action","Raumfarbe setzen")
                            expect(p.locator("#room-cue-value")).to_contain_text("Palettenplatz")
                            expect(p.locator("#room-cue-color")).to_contain_text("Farbe (Hex)")
                            fill("room-cue-value",index);fill("room-cue-color",color)
                            expect(field("room-cue-value")).to_have_value(str(index))
                            expect(field("room-cue-color")).to_have_value(color)
                            expect(field("room-cue-select")).to_have_value("Lesbare Sprechfarben")
                            click("room-cue-add")
                            expect(field("room-cue-status")).to_have_value(f"Aktionen gespeichert: {number} {'Schritt' if number==1 else 'Schritte'}.")
                        print(f"Room entry colors confirmed: {name}",flush=True)
                    except Exception:
                        p.locator("#room-cue-editor").screenshot(path=str(output/f"room-cue-{name}-failure.png"))
                        raise
                accordion("full-object-art")
                def object_art(name,obj,x,y,w,h,base,file=None):
                    room(name);select(p,"native-hotspot",obj)
                    click("full-object-art-load")
                    expect(field("full-object-art-context")).to_have_value(f"{name} / {obj}")
                    for axis,value in (("x",x),("y",y),("width",w),("height",h)):fill("full-object-art-"+axis,value)
                    p.locator("#full-object-art-base input[type=checkbox]").set_checked(base)
                    if file:upload("full-object-art-files",file)
                    click("full-object-art-review")
                    expect(field("full-object-art-status")).to_have_value(re.compile(f"^{int(base)+int(bool(file))} Bildzustände auf gemeinsamer Fläche geprüft"))
                    p.locator("#full-object-art-preview").screenshot(path=str(output/f"autoren-{obj}-bildfläche.png"))
                    click("full-object-art-adopt")
                    expect(field("full-object-art-status")).to_have_value("Bildfläche und Zustände übernommen.")
                for name,obj,label,x,y,w,h,file in PICKUPS:object_art(name,obj,ART_X.get(obj,x),y,w,h,False,file)
                for name,obj,destination,ox,oy,x,y,w,h,arrival in EXITS:
                    room(name);select(p,"native-hotspot",obj)
                    expect(field("native-arrival-target")).to_have_value(re.compile("^"+destination+": (Raumstart|Ankunft) "))
                    for control,value in (("native-exit-x",ox),("native-exit-y",oy),("native-arrival-x",arrival[0]),("native-arrival-y",arrival[1])):fill(control,value)
                    click("native-exit-save")
                    expect(report).to_have_value(f"Raumausgang {obj} für {name} gespeichert")
                    expect(field("native-arrival-target")).to_have_value(f"{destination}: Ankunft {arrival[0]},{arrival[1]}")
                    object_art(name,obj,x,y,w,h,True)
                room("Archive");select(p,"native-hotspot","DoorLocalCompareArchive")
                click("native-position-reload")
                expect(field("native-position-context")).to_have_value(re.compile(r"^Entwurf geladen – Archive / DoorLocalCompareArchive: "))
                fill("native-exit-x",123);fill("native-exit-y",100)
                expect(field("native-exit-x")).to_have_value("123")
                expect(field("native-exit-y")).to_have_value("100")
                click("native-hotspot-save")
                expect(report).to_have_value("Hotspot DoorLocalCompareArchive für Archive gespeichert")
                expect(field("native-position-context")).to_have_value("Archive / DoorLocalCompareArchive: 123,100")
                object_art("Archive","DoorLocalCompareArchive",112,88,24,24,True,"aktenfragment.png")
                for name,obj,label,ox,oy,x,y,w,h,file in DECISIONS:object_art(name,obj,x,y,w,h,False,file)
                download(p,"studio-project-save","studio-project-download",saved)
            else:
                select_studio_tab(p,"Native Interaktionsabläufe")
                expect(field("native-ego-current")).to_have_value("IdaFalk")
                for name in ROOMS:
                    room(name)
                    p.locator("#native-room-workspace").locator("#native-workspace-image").screenshot(path=str(output/f"autoren-{name}-mobil.png"))
            download(p,"native-game-export-button","native-game-export-file",output/("der-verschwundene-professor.zip" if width==1440 else "mobil.zip"))
            p.context.close()
        browser.close()
    s,n=parse_studio_project(saved.read_text())
    actual=parse_document(n)
    if s!=expected_story or actual!=expected:
        (output/"professor-authoring-diagnostic.studio.json").write_bytes(saved.read_bytes())
        got,want=parse_story_document(s),parse_story_document(expected_story)
        print("Story differences:",[f.name for f in fields(got) if getattr(got,f.name)!=getattr(want,f.name)],flush=True)
        print("Native differences:",[f.name for f in fields(actual) if getattr(actual,f.name)!=getattr(expected,f.name)],flush=True)
        for a,w in zip(actual.rooms,expected.rooms):
            if a!=w:
                print(a.name,[f.name for f in fields(a) if getattr(a,f.name)!=getattr(w,f.name)],flush=True)
                for h,k in zip(a.hotspots,w.hotspots):
                    if h!=k:print(h.id,k.id,[f.name for f in fields(h) if getattr(h,f.name)!=getattr(k,f.name)],flush=True)
        raise AssertionError("Normal Studio project diverged from reviewed authoring changes")
    assert actual.actors==original.actors and actual.interaction_sequences==original.interaction_sequences
    assert (output/"der-verschwundene-professor.zip").read_bytes()==(output/"mobil.zip").read_bytes()

if __name__=="__main__":author(*map(Path,sys.argv[1:]))
