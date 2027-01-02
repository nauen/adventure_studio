"""Correct the actual #1092 Leuchtturm playtest in the normal Studio browser.

Inputs are the exact accepted editable project and five original artwork cutouts.
The script never alters the source project, calls hidden callbacks or builds game files.
"""
from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile
import json,re,sys
from playwright.sync_api import expect,sync_playwright
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_sequences import author_room_walkbox,author_exit_position,compose_story_project
from adventure_studio.studio_walkbox_scaling import author_walkbox_scaling
from adventure_studio.studio_costume_size import resize_costume
from adventure_studio.studio_object_image_walk_point import set_object_image_walk_point
from adventure_studio.studio_full_object_artwork import prepare_full_object_artwork
from adventure_studio.studio_object_asset import bind_object_images
from adventure_studio.studio_painted_palette_cycle import prepare_painted_cycle
from adventure_studio.studio_scene_asset import approve_scene_image_edit
from gradio_browser_lighthouse import visible_preview,await_walkbox_selection
from author_lighthouse_chapter import select
from gradio_browser_v6_costume_preload import download
from studio_browser_tabs import select_studio_tab

SOURCE_SHA='0f3e3951cae80bcc28e1d223ef6ed805a044b30608d239b715a7716b154781d8'
SEA=[(310,80),(639,80),(639,112),(598,112),(560,110),(520,112),(478,105),(440,102),(390,106),(350,105),(326,105),(310,101)]
# Complete clickable artwork follows the actual painted doors; no fabricated geometry.
DOORS=(('Workshop','Back2',(104,48,48,72),(126,122),(244,123)),
       ('Workshop','Door2',(272,48,32,72),(286,122),(126,123)),
       ('MachineRoom','Back3',(112,56,32,64),(126,122),(286,122)),
       ('MachineRoom','Door3',(264,56,40,64),(285,123),(122,126)),
       ('LanternRoom','Back4',(104,88,40,40),(122,126),(285,123)),
       ('BoatCabin','BackRouteEnterBoatCabin',(80,32,40,80),(98,112),(60,122)))
ICONS=(('Harbor','WorkshopKey',200,(208,126)),('Harbor','HarborNote',120,(128,130)),
       ('Workshop','Wire',80,(88,130)),('Workshop','BrokenFuse',184,(192,138)),
       ('Workshop','RepairedFuse',248,(250,138)))
# Avoid crossing directly through the workshop bench; leave the mechanisms' old
# native floor scale in MachineRoom/LanternRoom so their fixed painted alignment
# is preserved. The boat room uses the front walking strip and painted threshold.
BOXES={
 'Harbor':(('24,118; 616,118; 616,145; 24,145',180),),
 'Workshop':(('20,122; 165,122; 165,143; 20,143',220),
             ('165,136; 260,136; 260,143; 165,143',220),
             ('260,122; 303,122; 303,143; 260,143',220)),
 'BoatCabin':(('10,124; 629,124; 629,141; 10,141',255),
              ('84,111; 114,111; 114,124; 84,124',255)),
}
POINTS={
 'Harbor':{'Door':(244,123),'DoorRouteEnterBoatCabin':(60,122),'ChannelChart':(165,126),'FerryLookout':(136,126),'HarborMaster':(196,134)},
 'Workshop':{'MaintenanceCard':(213,138),'DoorLocalRestorePower':(32,126)},
 'MachineRoom':{'StormBrake':(80,125)},
 'LanternRoom':{'LightSwitch':(232,134),'LampCover':(168,134),'SignalLever':(271,134)},
 'BoatCabin':{'OldTelescope':(230,128),'ChartDrawer':(320,128),'SignalCard':(332,128)},
}
ARRIVALS=(('Harbor','Door',(126,122)),('Harbor','DoorRouteEnterBoatCabin',(98,112)))

def author(source,assets,out):
    assert sha256(source.read_bytes()).hexdigest()==SOURCE_SHA
    story,raw=parse_studio_project(source.read_text());old=parse_document(raw)
    out.mkdir(parents=True,exist_ok=True)
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel='chrome',headless=True,args=['--no-sandbox'])
        expect.set_options(timeout=120000);p=None;current=None;path=source
        def field(id_):return p.locator(f'#{id_} :is(input,textarea)').first
        def fill(id_,v):
            f=field(id_);f.fill(str(v));f.press('Tab')
        def click(id_):p.locator('#'+id_).click()
        def accordion(id_,control):
            if not p.locator('#'+control).is_visible():p.locator('#'+id_+' button').first.press('Enter')
        def open_project(path,width=1440):
            nonlocal p,current
            if p is not None:p.context.close()
            p=browser.new_page(viewport={'width':width,'height':930},accept_downloads=True)
            p.goto('http://127.0.0.1:7860/',wait_until='domcontentloaded')
            p.locator('#studio-project-file input[type=file]').set_input_files(str(path))
            expect(field('story-change-report')).to_have_value('Gemeinsames Studio-Projekt geladen')
            current=None
            select_studio_tab(p,'Native Interaktionsabläufe')
        def room(name):
            nonlocal current
            if current!=name:select(p,'native-room',name);current=name
            expect(field('native-workspace-context')).to_have_value(name)
        def save(name):
            nonlocal path,raw
            path=out/(name+'.studio.json')
            download(p,'studio-project-save','studio-project-download',path)
            ss,rr=parse_studio_project(path.read_text());assert ss==story,name
            assert parse_document(rr)==parse_document(compose_story_project(story,raw)),name
            raw=rr
            print('Ordinary Studio checkpoint:',name,sha256(path.read_bytes()).hexdigest(),flush=True)
        def ready_room_image(id_,name,previous_src=None):
            # An updated src is not yet a decoded PNG. Wait for the full native
            # dimensions, including the 640-pixel rooms, before reviewing it.
            geometry=next(r.geometry for r in parse_document(raw).rooms if r.name==name)
            view=visible_preview(p,id_)
            p.wait_for_function('''([id,width,height,old]) => {
                const img=document.querySelector('#'+id+' img');
                return !!img && img.complete && img.naturalWidth===width && img.naturalHeight===height
                       && (!old || img.getAttribute('src')!==old);
            }''',arg=[id_,geometry.room_width,geometry.room_height,previous_src])
            return view
        def point(name,obj,pt):
            nonlocal raw
            room(name);select(p,'native-hotspot',obj);select(p,'native-object-walk-image','Bild 1')
            h=next(h for r in parse_document(raw).rooms if r.name==name for h in r.hotspots if h.id==obj)
            dx,dy=h.image_walk_offset(1)
            expect(field('native-object-walk-point')).to_have_value(f'Bild 1: {h.x+dx}, {h.y+dy}')
            ready_room_image('native-object-walk-preview',name)
            fill('native-object-walk-x',pt[0]);fill('native-object-walk-y',pt[1]);click('native-object-walk-exact')
            expect(field('native-project-report')).to_have_value('Anlaufpunkt übernommen.')
            expect(field('native-object-walk-point')).to_have_value(f'Bild 1: {pt[0]}, {pt[1]}')
            click('native-object-walk-all')
            expect(field('native-project-report')).to_have_value('Anlaufpunkt für alle Bildzustände übernommen.')
            raw=set_object_image_walk_point(raw,name,obj,1,pt,all_images=True)
        def arrival(name,obj,target):
            nonlocal raw
            room(name);select(p,'native-hotspot',obj);click('native-position-reload')
            expect(field('native-position-context')).to_have_value(re.compile(f'Entwurf geladen – {name} / {obj}:'))
            h=next(h for r in parse_document(raw).rooms if r.name==name for h in r.hotspots if h.id==obj)
            for id_,v in (('native-exit-x',h.x),('native-exit-y',h.y),('native-arrival-x',target[0]),('native-arrival-y',target[1])):fill(id_,v)
            click('native-exit-save');expect(field('native-project-report')).to_have_value(f'Raumausgang {obj} für {name} gespeichert')
            raw=author_exit_position(raw,name,obj,h.x,h.y,arrival_position=target)
        def object_art(name,obj,box,data,source_file=None):
            nonlocal raw,story
            room(name);select(p,'native-hotspot',obj);accordion('full-object-art','full-object-art-load');click('full-object-art-load')
            expect(field('full-object-art-context')).to_have_value(f'{name} / {obj}')
            for axis,v in zip(('x','y','width','height'),box):fill('full-object-art-'+axis,v)
            base=not bool(data);p.locator('#full-object-art-base input').set_checked(base)
            if source_file is not None:
                p.locator('#full-object-art-files input[type=file]').set_input_files(str(source_file))
                accordion('object-image-brief','object-image-crop');p.locator('#object-image-crop input[type=checkbox]').set_checked(False)
                p.locator('#object-image-bind input[type=checkbox]').set_checked(True)
                provenance='Original #1092 artwork: foreground palette indices isolated, original object pixels preserved'
                fill('object-image-origin',provenance)
            want=prepare_full_object_artwork(raw,name,obj,*box,base,data,False,'',0).project
            bound=bind_object_images(story,want,name,obj,data,provenance) if source_file is not None else story
            click('full-object-art-review');expect(field('full-object-art-status')).to_have_value(re.compile('^1 Bildzustände auf gemeinsamer Fläche geprüft'))
            p.locator('#full-object-art-preview').screenshot(path=str(out/f'{obj}-bildvorschau.png'))
            click('full-object-art-adopt');expect(field('full-object-art-status')).to_have_value('Bildfläche und Zustände übernommen.')
            raw,story=want,bound
        def scale_box(name,idx,scale):
            nonlocal raw
            block=p.locator('#native-box-scale-mode')
            if not block.is_visible():p.get_by_text('Maßstab der ausgewählten Walkbox',exact=True).click()
            expect(field('native-box-scale-info')).to_have_value(re.compile(f'{name} · Walkbox {idx}:'))
            p.locator('#native-box-scale-mode').get_by_text('Fester Maßstab',exact=True).click()
            fill('native-box-scale-fixed',scale);click('native-box-scale-save')
            expect(field('native-project-report')).to_have_value(f'Walkbox {idx}: Maßstab gespeichert.')
            raw=author_walkbox_scaling(raw,name,idx,'fixed',scale)
        def sea():
            nonlocal story,raw
            room('Harbor')
            # Painted-area controls are rendered inside the collapsed palette-cycle accordion.
            accordion('native-room-color-cycles','native-cycle-preview')
            expect(p.locator('#native-painted-cycle')).to_be_visible()
            accordion('native-painted-cycle','native-painted-cycle-load');click('native-painted-cycle-load')
            expect(field('native-painted-cycle-status')).to_have_value(re.compile('Umriss anklicken'))
            select(p,'native-painted-cycle-existing','Brandung')
            expect(field('native-painted-cycle-name')).to_have_value('Brandung')
            expect(field('native-painted-cycle-period')).to_have_value('7')
            expect(field('native-painted-cycle-phases')).to_have_value('8')
            expect(field('native-workspace-context')).to_have_value('Harbor')
            art=ready_room_image('native-painted-cycle-view','Harbor')
            def exact_paint(x,y):
                previous_src=art.get_attribute('src');assert previous_src
                fill('native-painted-cycle-x',x);fill('native-painted-cycle-y',y);click('native-painted-cycle-exact')
                ready_room_image('native-painted-cycle-view','Harbor',previous_src)
            p.locator('#native-painted-cycle-mode').get_by_role('radio',name='Umriss markieren').check()
            # The precision fields are the ordinary Studio alternative to
            # clicking a responsive image during its asynchronous redraw.
            for x,y in SEA:exact_paint(x,y)
            p.locator('#native-painted-cycle-mode').get_by_role('radio',name='Farbton aufnehmen').check()
            exact_paint(435,100)
            for id_,v in [('native-painted-cycle-tolerance',44),('native-painted-cycle-contrast',12)]:
                number=p.locator('#'+id_+' input[type=number]')
                number.fill(str(v));number.press('Tab')
            preview=prepare_painted_cycle(raw,'Harbor',SEA,(435,100),44,12,'Brandung',7,8,extend_name='Brandung')
            assert preview.selected_count==967
            click('native-painted-cycle-review');expect(field('native-painted-cycle-status')).to_have_value(re.compile('^967 ausgewählte Bildpixel, Palettenplätze 245–252.'))
            p.locator('#native-painted-cycle-mask').screenshot(path=str(out/'brandung-rechts-vorschau.png'))
            click('native-painted-cycle-adopt');expect(field('native-painted-cycle-status')).to_have_value(re.compile('Farbzyklus übernommen'))
            story=approve_scene_image_edit(story,raw,preview.project,'Harbor');raw=preview.project
        try:
            open_project(source);sea();save('01-beidseitige-brandung')
            for name,obj,x,pt in ICONS:
                open_project(path);f=assets/(obj+'.png');object_art(name,obj,(x,100,16,16),(f.read_bytes(),),f);point(name,obj,pt);save('02-inventar-'+obj)
            for name,boxes in BOXES.items():
                open_project(path);room(name)
                for i,(corners,scale) in enumerate(boxes,1):
                    fill('native-walkbox-index',i);await_walkbox_selection(p,name,i)
                    fill('native-walkbox-corners',corners);click('native-walkbox-add')
                    expect(field('native-project-report')).to_have_value(re.compile(f'Walkbox {i} für {name} gespeichert'))
                    raw=author_room_walkbox(raw,name,i,corners);scale_box(name,i,scale)
                p.locator('#native-walkbox-preview').screenshot(path=str(out/f'{name}-laufbereiche.png'));save('03-laufbereiche-'+name)
            for name,obj,box,pt,target in DOORS:
                open_project(path);object_art(name,obj,box,());point(name,obj,pt);arrival(name,obj,target);save('04-tuer-'+name+'-'+obj)
            for name,points in POINTS.items():
                open_project(path)
                for obj,pt in points.items():point(name,obj,pt)
                for src,obj,target in ARRIVALS:
                    if src==name:arrival(name,obj,target)
                save('05-anlaufpunkte-'+name)
            open_project(path)
            for name in ('MaraVoss','Fenna'):
                select(p,'native-costume-select',name);accordion('costume-size','costume-size-review');fill('costume-size-percent',150);click('costume-size-review')
                expect(field('costume-size-status')).to_have_value('Alle Bilder geprüft. Noch nicht übernommen.')
                p.locator('#costume-size-preview').screenshot(path=str(out/f'{name}-groessenvergleich.png'))
                click('costume-size-adopt');expect(field('costume-size-status')).to_have_value('Figurengröße übernommen.')
                raw=resize_costume(raw,name,150)
            save('06-figurenmassstab')
            final=out/'das-geheimnis-des-leuchtturms.studio.json';download(p,'studio-project-save','studio-project-download',final)
            ss,rr=parse_studio_project(final.read_text());new=parse_document(rr);assert ss==story
            assert old.actors==new.actors and old.interaction_sequences==new.interaction_sequences
            assert old.room_cues==new.room_cues and old.sound_assets==new.sound_assets
            assert old.dialogue_voice_cues==new.dialogue_voice_cues and old.dialogue_animation_cues==new.dialogue_animation_cues
            for name,obj,x,pt in ICONS:
                h=next(h for r in new.rooms if r.name==name for h in r.hotspots if h.id==obj)
                assert h.object_background_key==0 and 0 in h.sprite_pixels
            before=next(r for r in old.rooms if r.name=='Harbor');after=next(r for r in new.rooms if r.name=='Harbor')
            assert before.palette_cycles==after.palette_cycles
            assert sum(i in range(245,253) for i in before.pixels)==750
            assert sum(i in range(245,253) for i in after.pixels)==1717
            assert all(i==j for i,j in zip(before.pixels,after.pixels) if i in range(245,253))
            game=out/'das-geheimnis-des-leuchtturms.zip';mobile=out/'mobil.zip'
            download(p,'native-game-export-button','native-game-export-file',game)
            open_project(final,430);download(p,'studio-project-save','studio-project-download',out/'mobil.studio.json')
            assert (out/'mobil.studio.json').read_bytes()==final.read_bytes()
            download(p,'native-game-export-button','native-game-export-file',mobile);assert game.read_bytes()==mobile.read_bytes()
            with ZipFile(game) as z:assert parse_document(z.read('project.json').decode())==new
            (out/'lighthouse-feedback.json').write_text(json.dumps({'passed':True,'source_sha256':SOURCE_SHA,'project_sha256':sha256(final.read_bytes()).hexdigest(),'game_sha256':sha256(game.read_bytes()).hexdigest(),'right_foam_pixels':967,'left_foam_pixels_preserved':750,'transparent_original_icons':5,'desktop_mobile_zip_equal':True},indent=2))
        except BaseException:
            if p is not None:
                try:p.screenshot(path=str(out/'browser-failure.png'),timeout=5000)
                except Exception:pass
            raise
        finally:browser.close()

if __name__=='__main__':author(*(Path(x) for x in sys.argv[1:]))
