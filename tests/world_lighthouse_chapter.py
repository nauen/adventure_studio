"""Author the real workshop door and an optional discoverable portable clue."""
from pathlib import Path
from dataclasses import fields
import os, re, sys
from playwright.sync_api import expect, sync_playwright
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_service import add_room_item, change_position, item_position
from adventure_studio.story_document import parse_story_document
from adventure_studio.studio_sequences import compose_story_project, author_object_parent, author_object_feedback, append_sequence_step
from adventure_studio.studio_full_object_artwork import prepare_full_object_artwork
from author_lighthouse_chapter import select
from gradio_browser_v6_costume_preload import download
from studio_browser_tabs import select_studio_tab

DRAWER = ("ChartDrawer", "Vaters Schublade", "Vater hat hier seine Lichtzeichen aufbewahrt.", "decoration", "Dekoration", 304, 56)
CARD = ("SignalCard", "Signalzettel", "Das rote Zeichen: einmal lang, einmal kurz. Weiss: kurz, lang. Ich kann die Karte oben noch einmal lesen.", "pickup", "Inventargegenstand", 320,40)
PICKUP = "Vaters Lichtzeichen. Die nehme ich mit hinauf."
ART = (("Harbor","Door",216,60,56,64,True,"werkstatttuer-offen-original.png"),
       ("BoatCabin","ChartDrawer",304,56,48,40,True,"schublade-offen-original.png"),
       ("BoatCabin","SignalCard",320,40,24,16,False,"signalzettel-original.png"))
ASSETS = Path(__file__).resolve().parents[1]/"examples/lighthouse_chapter"

def author(source, output):
    output.mkdir(parents=True,exist_ok=True)
    story, raw = parse_studio_project(source.read_text())
    original = parse_document(raw)
    expected_story=story
    for identity,name,desc,role,_,x,y in (DRAWER,CARD):
        expected_story=add_room_item(expected_story,"BoatCabin",identity,name,desc,role).story_json
        expected_story=change_position(expected_story,identity,x,y).story_json
    expected_raw=compose_story_project(expected_story,raw)
    for room,obj,x,y,w,h,base,path in ART:
        expected_raw=prepare_full_object_artwork(expected_raw,room,obj,x,y,w,h,base,((ASSETS/path).read_bytes(),)).project
    expected_raw=author_object_parent(expected_raw,"BoatCabin","SignalCard","ChartDrawer",2)
    expected_raw=author_object_feedback(expected_raw,"BoatCabin","SignalCard",PICKUP,None)
    for verb,state in (("Open",2),("Close",1)):
        expected_raw=append_sequence_step(expected_raw,"BoatCabin","ChartDrawer",verb,"Objektzustand setzen",None,None,"ChartDrawer",state)
    expected=parse_document(expected_raw)
    saved=output/"das-geheimnis-des-leuchtturms.studio.json"
    with sync_playwright() as pw:
        browser=pw.chromium.launch(**({'executable_path':os.environ['STUDIO_CHROMIUM']} if os.environ.get('STUDIO_CHROMIUM') else {'channel':'chrome'}),headless=True,args=['--no-sandbox'])
        expect.set_options(timeout=60000)
        for width,project in ((1440,source),(430,saved)):
            p=browser.new_page(viewport={'width':width,'height':930},accept_downloads=True)
            p.goto('http://127.0.0.1:7860/',wait_until='domcontentloaded')
            p.locator('#studio-project-file input[type=file]').set_input_files(str(project))
            report=p.locator('#story-change-report textarea')
            expect(report).to_have_value('Gemeinsames Studio-Projekt geladen')
            def confirm(control):
                p.locator('#'+control).click()
                expect(report).to_have_value(re.compile("^VORSCHAU"))
                p.get_by_role('button',name='Geprüfte Änderung jetzt übernehmen',exact=True).click()
                expect(report).to_have_value(re.compile("^ÜBERNOMMEN"))
            if width==1440:
                current_story=story
                for identity,name,desc,kind,role,x,y in (DRAWER,CARD):
                    select_studio_tab(p,"Szenen")
                    select(p,"story-scene-select","Fennas Hafenboot")
                    select_studio_tab(p,"Gegenstände")
                    for field,value in (("id",identity),("name",name),("description",desc)):
                        p.locator(f'#story-new-item-{field} :is(input,textarea)').fill(value)
                    select(p,"story-new-item-role",role)
                    confirm("story-new-item-preview")
                    current_story=add_room_item(current_story,"BoatCabin",identity,name,desc,kind).story_json
                    select_studio_tab(p,"Szenen")
                    select(p,"story-scene-select","Fennas Hafenboot")
                    select(p,"story-position-item",name)
                    # Selecting a Story object queues a separate position-field
                    # load. Wait for its actual initial coordinates before edits.
                    for axis,value in zip(("x","y"),item_position(current_story,identity)):
                        expect(p.locator(f'#story-position-{axis} input')).to_have_value(str(value))
                    for axis,value in (("x",x),("y",y)):
                        p.locator(f'#story-position-{axis} input').fill(str(value))
                    confirm("story-position-save")
                    current_story=change_position(current_story,identity,x,y).story_json
                    # Reopen the accepted placement through the normal selector.
                    select(p,"story-scene-select","Fennas Hafenboot")
                    select(p,"story-position-item",name)
                    for axis,value in (("x",x),("y",y)):
                        expect(p.locator(f'#story-position-{axis} input')).to_have_value(str(value))
            select_studio_tab(p,"Native Interaktionsabläufe")
            native_report=p.locator('#native-project-report :is(input,textarea)').first
            if width==1440:
                p.locator('#native-sync').click()
                expect(native_report).to_have_value(re.compile("Story-Räume übernommen"))
            p.get_by_text("Objektbildfläche und Zustände gemeinsam gestalten",exact=True).click()
            for room,obj,x,y,w,h,base,path in ART:
                select(p,"native-room",room)
                expect(p.locator('#native-workspace-context :is(input,textarea)').first).to_have_value(room)
                select(p,"native-hotspot",obj)
                p.locator('#full-object-art-load').click()
                expect(p.locator('#full-object-art-context :is(input,textarea)')).to_have_value(f"{room} / {obj}")
                if width==1440:
                    for field,value in (("x",x),("y",y),("width",w),("height",h)):
                        p.locator(f'#full-object-art-{field} input').fill(str(value))
                    p.locator('#full-object-art-base input').set_checked(base)
                    p.locator('#full-object-art-files input[type=file]').set_input_files(str(ASSETS/path))
                    p.locator('#full-object-art-review').click()
                    expect(p.locator('#full-object-art-status :is(input,textarea)')).to_have_value(re.compile(f"^{2 if base else 1} Bildzustände auf gemeinsamer Fläche geprüft"))
                    p.locator('#full-object-art-preview').screenshot(path=str(output/f"autoren-{obj}-zustaende.png"))
                    p.locator('#full-object-art-adopt').click()
                    expect(p.locator('#full-object-art-status :is(input,textarea)')).to_have_value("Bildfläche und Zustände übernommen.")
                    expect(native_report).to_have_value("Bildfläche und Zustände übernommen.")
                else:
                    for field,value in (("x",x),("y",y),("width",w),("height",h)):
                        expect(p.locator(f'#full-object-art-{field} input')).to_have_value(str(value))
            # The note is only revealed by the drawer's open state.
            if width==1440:
                select(p,"object-visibility-parent","Vaters Schublade")
                select(p,"object-visibility-state","2")
                p.locator('#object-visibility-save').click()
                expect(native_report).to_have_value("Objektsichtbarkeit gespeichert.")
                p.get_by_text("Rückmeldungen zu diesem Gegenstand",exact=True).click()
                p.locator('#object-pickup-text textarea').fill(PICKUP)
                p.locator('#object-feedback-save').click()
                expect(native_report).to_have_value(re.compile("Objektrückmeldungen gespeichert"))
                select(p,"native-hotspot","ChartDrawer")
                for verb,state in (("Open",2),("Close",1)):
                    select(p,"native-action-verb",verb)
                    select(p,"native-action-kind","Objektzustand setzen")
                    select(p,"native-action-target","Objekt: ChartDrawer")
                    p.locator('#native-action-amount input').fill(str(state))
                    p.locator('#native-action-add').click()
                    expect(p.locator("#native-condition-selection :is(input,textarea)").first).to_have_value(f"BoatCabin / ChartDrawer / {verb}")
                    expect(p.locator("#native-action-steps :is(input,textarea)").first).to_have_value(re.compile(f"ChartDrawer: Zustand {state}"))
                download(p,"studio-project-save","studio-project-download",saved)
            else:
                expect(p.locator('#object-visibility-parent input')).to_have_value("Vaters Schublade")
                expect(p.locator('#object-visibility-state input')).to_have_value("2")
            download(p,"native-game-export-button","native-game-export-file",output/("das-geheimnis-des-leuchtturms.zip" if width==1440 else "mobil.zip"))
            p.context.close()
        browser.close()
    s,n=parse_studio_project(saved.read_text())
    final=parse_document(n)
    if s!=expected_story or final!=expected:
        # Preserve the exact ordinary Studio save whenever a discrepancy
        # occurs. Identify the changed fields without printing embedded art.
        (output/"world-authoring-diagnostic.studio.json").write_bytes(saved.read_bytes())
        got_story,want_story=parse_story_document(s),parse_story_document(expected_story)
        print("Story differences:",[f.name for f in fields(got_story) if getattr(got_story,f.name)!=getattr(want_story,f.name)],flush=True)
        print("Actual placements:",[(p.item_id,p.x,p.y) for p in got_story.placements],flush=True)
        print("Expected placements:",[(p.item_id,p.x,p.y) for p in want_story.placements],flush=True)
        print("Native differences:",[f.name for f in fields(final) if getattr(final,f.name)!=getattr(expected,f.name)],flush=True)
        for actual,wanted in zip(final.rooms,expected.rooms):
            if actual!=wanted:
                print(actual.name,[f.name for f in fields(actual) if getattr(actual,f.name)!=getattr(wanted,f.name)],flush=True)
                for a,w in zip(actual.hotspots,wanted.hotspots):
                    if a!=w:
                        print(a.id,w.id,[f.name for f in fields(a) if getattr(a,f.name)!=getattr(w,f.name)],flush=True)
        raise AssertionError("Normal Studio project diverged from reviewed authoring changes")
    assert final.costumes==original.costumes and final.actors==original.actors and final.sound_assets==original.sound_assets
    assert final.room_cues==original.room_cues
    assert all(r==next(o for o in original.rooms if o.name==r.name) for r in final.rooms if r.name not in {"Harbor","BoatCabin"})
    assert (output/"das-geheimnis-des-leuchtturms.zip").read_bytes()==(output/"mobil.zip").read_bytes()

if __name__=="__main__": author(*map(Path,sys.argv[1:]))
