"""Correct the actual stock-game presentation on the exact browser-authored chapter.

Run 53087598102 passed full normal Studio authoring, mobile reopen, binary
identity and two native routes. Stock ScummVM drew Archive's unaligned
LabPass image seven pixels left of its declared footprint. Its old purple on
blue classic command bar also remained. Align the three affected image
footprints with the normal artwork editor and author readable GUI colors
through the existing room cue editor. Reuse all previous assets and logic.
"""
from pathlib import Path
from hashlib import sha256
import os, re, sys
from playwright.sync_api import expect, sync_playwright
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_sequences import edit_room_cue_action, compose_story_project
from adventure_studio.studio_full_object_artwork import prepare_full_object_artwork
from author_professor_chapter import expected_result, ART, ROOMS, INK
from author_lighthouse_chapter import select
from gradio_browser_v6_costume_preload import download
from studio_browser_tabs import select_studio_tab

SOURCE_HASH="4e12a2831e05d35e85225f65fc23b05a448048ed44dc681b7f9c84c40fb56ee2"
CANDIDATE_HASH="f322629767bcbafa9892dc2b40fe5f007888f40572449fc14bcc8f69485a1044"
PLACEMENTS=(("ArchiveCard",96,96,24,16,False,"archivkarte.png",92),
            ("LabPass",216,92,24,16,False,"passierschein.png",215),
            ("DoorLocalCompareArchive",112,88,24,24,True,"aktenfragment.png",116))
CUE="Lesbare Sprechfarben"

def corrections(raw):
    for room in ROOMS:
        cue=next(c.id for c in parse_document(raw).room_cues if c.room==room and c.label==CUE)
        for index,color in INK[2:]:
            raw=edit_room_cue_action(raw,room,cue,"steps","append",kind="Raumfarbe setzen",amount=index,subtitle=color)
    for obj,x,y,w,h,base,file,old_x in PLACEMENTS:
        raw=prepare_full_object_artwork(raw,"Archive",obj,x,y,w,h,base,((ART/file).read_bytes(),)).project
    return raw

def author(source,candidate,output):
    output.mkdir(parents=True,exist_ok=True)
    assert sha256(source.read_bytes()).hexdigest()==SOURCE_HASH
    assert sha256(candidate.read_bytes()).hexdigest()==CANDIDATE_HASH
    old_story,old_raw=parse_studio_project(source.read_text())
    actual_story,actual_raw=parse_studio_project(candidate.read_text())
    expected_story,expected,_=expected_result(old_story,old_raw)
    original=parse_document(actual_raw)
    assert actual_story==expected_story
    # Verify that the exact corrections to the prior browser-created model
    # reproduce the independently reviewed full PF06-based authoring result.
    corrected=parse_document(compose_story_project(actual_story,corrections(actual_raw)))
    assert corrected==expected
    target=output/"der-verschwundene-professor.studio.json"
    desktop=output/"der-verschwundene-professor.zip"
    mobile=output/"mobil.zip"
    with sync_playwright() as pw:
        browser=pw.chromium.launch(**({'executable_path':os.environ['STUDIO_CHROMIUM']} if os.environ.get('STUDIO_CHROMIUM') else {'channel':'chrome'}),headless=True,args=['--no-sandbox'])
        expect.set_options(timeout=60000)
        for width,project,game in ((1440,candidate,desktop),(430,target,mobile)):
            p=browser.new_page(viewport={"width":width,"height":930},accept_downloads=True)
            p.goto("http://127.0.0.1:7860/",wait_until="domcontentloaded")
            p.locator("#studio-project-file input[type=file]").set_input_files(str(project))
            def field(id_):return p.locator(f"#{id_} :is(input,textarea)").first
            def fill(id_,value):
                f=field(id_); f.fill(str(value)); f.press("Tab")
            def click(id_):p.locator("#"+id_).click()
            def room(name):
                select(p,"native-room",name)
                expect(field("native-workspace-context")).to_have_value(name)
            expect(field("story-change-report")).to_have_value("Gemeinsames Studio-Projekt geladen")
            select_studio_tab(p,"Native Interaktionsabläufe")
            expect(field("native-ego-current")).to_have_value("IdaFalk")
            try:
                if width==1440:
                    for name in ROOMS:
                        room(name)
                        expect(field("room-cue-select")).to_have_value("")
                        select(p,"room-cue-select",CUE)
                        expect(field("room-cue-name")).to_have_value(CUE)
                        # Wait for the loaded existing action list, not the
                        # previous room's similarly named selector.
                        picker=p.locator("#room-cue-step input")
                        picker.click()
                        expect(p.locator("#room-cue-step").get_by_role("option",name=re.compile(r"^2\. Raumfarbe: Platz 15"))).to_be_visible()
                        p.keyboard.press("Escape")
                        for n,(index,color) in enumerate(INK[2:],3):
                            select(p,"room-cue-action","Raumfarbe setzen")
                            expect(p.locator("#room-cue-value")).to_contain_text("Palettenplatz")
                            expect(p.locator("#room-cue-color")).to_contain_text("Farbe (Hex)")
                            fill("room-cue-value",index);fill("room-cue-color",color)
                            expect(field("room-cue-value")).to_have_value(str(index))
                            expect(field("room-cue-color")).to_have_value(color)
                            click("room-cue-add")
                            expect(field("room-cue-status")).to_have_value(f"Aktionen gespeichert: {n} Schritte.")
                        print("Readable interface palette:",name,flush=True)
                    p.locator("#full-object-art button").first.press("Enter")
                    room("Archive")
                    for obj,x,y,w,h,base,file,old_x in PLACEMENTS:
                        select(p,"native-hotspot",obj)
                        click("full-object-art-load")
                        expect(field("full-object-art-context")).to_have_value(f"Archive / {obj}")
                        expect(field("full-object-art-x")).to_have_value(str(old_x))
                        for axis,value in (("x",x),("y",y),("width",w),("height",h)):
                            fill("full-object-art-"+axis,value)
                        p.locator("#full-object-art-base input[type=checkbox]").set_checked(base)
                        p.locator("#full-object-art-files input[type=file]").set_input_files(str(ART/file))
                        expect(p.locator("#full-object-art-files")).to_contain_text(file)
                        click("full-object-art-review")
                        expect(field("full-object-art-status")).to_have_value(re.compile(r"^"+str(1+int(base))+r" Bildzustände auf gemeinsamer Fläche geprüft"))
                        p.locator("#full-object-art-preview").screenshot(path=str(output/f"autoren-{obj}-streifengenau.png"))
                        click("full-object-art-adopt")
                        expect(field("full-object-art-status")).to_have_value("Bildfläche und Zustände übernommen.")
                        print("Strip-aligned footprint:",obj,x,y,flush=True)
                    download(p,"studio-project-save","studio-project-download",target)
                    stored_story,stored_raw=parse_studio_project(target.read_text())
                    assert stored_story==expected_story and parse_document(stored_raw)==expected
                    print("Full authored model matches reference after presentation corrections.",flush=True)
                download(p,"native-game-export-button","native-game-export-file",game)
            except Exception:
                p.screenshot(path=str(output/f"author-{width}-failure.png"),timeout=20000)
                raise
            finally:
                p.context.close()
        browser.close()
    assert desktop.read_bytes()==mobile.read_bytes()
    print("Desktop/mobile export SHA256:",sha256(desktop.read_bytes()).hexdigest(),flush=True)
    print("Studio project SHA256:",sha256(target.read_bytes()).hexdigest(),flush=True)

if __name__=="__main__": author(*map(Path,sys.argv[1:]))
