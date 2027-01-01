"""Use unprocessed original PNGs in the normal story object workflow, then export."""
from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile
from dataclasses import replace
import re,sys
from playwright.sync_api import expect,sync_playwright
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.scumm_project import parse_document
from adventure_studio.story_document import parse_story_document
from adventure_studio.studio_full_object_artwork import prepare_full_object_artwork
from adventure_studio.studio_object_asset import object_image_request, bind_object_images
from gradio_browser_v6_costume_preload import download
from author_lighthouse_chapter import select
from studio_browser_tabs import select_studio_tab

SOURCE_SHA="09bd665bbd5452141876645ad9aababc9f9b5c267c71c984e77f9cdff240f365"
ROOM="Kuppel"
DISC="ItemStarDisc"
MASK="4,76; 15,76; 15,91; 4,91\n77,4; 96,4; 96,16; 77,16"

def author(source,assets,out):
    assert sha256(source.read_bytes()).hexdigest()==SOURCE_SHA
    story,raw=parse_studio_project(source.read_text())
    old=parse_document(raw);room=next(r for r in old.rooms if r.name==ROOM)
    scope=next(rule.target_id for rule in room.use_rules if rule.item_id==DISC)
    out.mkdir(parents=True,exist_ok=True)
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
        path=source
        try:
            for identity,fname,crop,mask in ((DISC,"star-disc-original.png",True,""),(scope,"telescope-state-generated.png",False,MASK)):
                h=next(h for h in room.hotspots if h.id==identity)
                bounds=(h.x,h.y,h.width,h.height);image=assets/fname;data=image.read_bytes()
                origin="OpenAI ImageGen / Sternzeichen / unverändertes Original-PNG"
                use_base=not h.pickup
                want=prepare_full_object_artwork(raw,ROOM,identity,*bounds,use_base,(data,),crop,mask,0).project
                expected=bind_object_images(story,want,ROOM,identity,(data,),origin)
                ref=parse_story_document(expected).assets[-1]
                open_project(path);select(p,"native-room",ROOM);select(p,"native-hotspot",identity)
                p.locator("#full-object-art button").first.press("Enter");click("full-object-art-load")
                expect(field("full-object-art-context")).to_have_value(f"{ROOM} / {identity}")
                p.locator("#object-image-brief button").first.press("Enter");click("object-image-request-load")
                expect(field("object-image-request")).to_have_value(object_image_request(story,raw,ROOM,identity,bounds))
                p.locator("#object-image-reference").scroll_into_view_if_needed()
                expect(p.locator("#object-image-reference img")).to_be_visible()
                p.locator("#object-image-reference").screenshot(path=str(out/f"{identity}-raumreferenz.png"))
                p.locator("#object-image-crop input[type=checkbox]").set_checked(crop)
                if mask:fill("object-image-polygons",mask)
                p.locator("#object-image-bind input[type=checkbox]").check();fill("object-image-origin",origin)
                p.locator("#full-object-art-files input[type=file]").set_input_files(str(image))
                click("full-object-art-review")
                expect(field("full-object-art-status")).to_have_value(re.compile("^"+str(int(use_base)+1)+" Bildzustände auf gemeinsamer Fläche geprüft"))
                expect(field("object-image-approval")).to_have_value(re.compile("NOCH NICHT ÜBERNOMMEN[\\s\\S]*"+ref.digest))
                p.locator("#full-object-art-preview").screenshot(path=str(out/f"{identity}-native-vorschau.png"))
                untouched=out/f"{identity}-vorschau-unveraendert.studio.json"
                download(p,"studio-project-save","studio-project-download",untouched)
                assert untouched.read_bytes()==path.read_bytes()
                click("full-object-art-adopt")
                expect(field("full-object-art-status")).to_have_value("Bildfläche und Zustände übernommen.")
                path=out/f"{identity}-originalbild.studio.json"
                download(p,"studio-project-save","studio-project-download",path)
                story,raw=parse_studio_project(path.read_text())
                assert story==expected and parse_document(raw)==parse_document(want)
                print("Normal reviewed original image adopted, exact approval:",identity,ref.digest,flush=True)
            final=out/"das-letzte-sternzeichen.studio.json";game=out/"das-letzte-sternzeichen.zip";mobile=out/"mobil.zip"
            open_project(path);download(p,"studio-project-save","studio-project-download",final)
            assert final.read_bytes()==path.read_bytes()
            new=parse_document(raw);updated=next(r for r in new.rooms if r.name==ROOM)
            assert new.rooms[0]==old.rooms[0] and updated.pixels==room.pixels and updated.palette==room.palette
            assert tuple(h for h in updated.hotspots if h.id not in (DISC,scope))==tuple(h for h in room.hotspots if h.id not in (DISC,scope))
            assert replace(new,rooms=old.rooms)==old
            h=next(h for h in updated.hotspots if h.id==scope)
            base=h.image_state(1).pixels;solved=h.image_state(2).pixels
            assert all(a==b for i,(a,b) in enumerate(zip(base,solved)) if not ((4<=i%128<=15 and 76<=i//128<=91) or (77<=i%128<=96 and 4<=i//128<=16)))
            download(p,"native-game-export-button","native-game-export-file",game)
            open_project(final,430)
            select(p,"native-room",ROOM);select(p,"native-hotspot",scope)
            p.locator("#full-object-art button").first.press("Enter");click("full-object-art-load")
            p.locator("#object-image-brief button").first.press("Enter")
            expect(field("object-image-approval")).to_have_value(re.compile(parse_story_document(story).assets[-1].digest))
            download(p,"native-game-export-button","native-game-export-file",mobile)
            assert game.read_bytes()==mobile.read_bytes()
            with ZipFile(game) as z:assert parse_document(z.read("project.json").decode())==new
            print("Original project unchanged before every approval; exact paintings and existing narrative/media; reopened and byte-identical desktop/mobile export.",flush=True)
        except BaseException:
            if p is not None:p.screenshot(path=str(out/"studio-failure.png"),timeout=20000)
            raise
        finally:browser.close()

if __name__=="__main__":author(*map(Path,sys.argv[1:]))
