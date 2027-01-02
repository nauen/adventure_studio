"""Reopen the completed Lighthouse user-feedback authoring checkpoint in Studio.

The exact project was authored in the normal browser in run 53312854139,
job 165103905629, evidence artifact 18473991431. Its final repeated save
failed only because the unchanged download URL did not change. The new floor
polygons still require two explicit touching-box BOXM networks; author ONLY
these links in normal Studio, preserving every other field. Then reopen/save/
export once in fresh desktop and mobile contexts and run both native replays.
"""
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
from dataclasses import replace
import json,os,re,sys
from playwright.sync_api import expect,sync_playwright
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.scumm_project import parse_document
from adventure_studio.story_document import parse_story_document
from adventure_studio.studio_object_asset import object_asset,object_image_digest
from adventure_studio.studio_sequences import author_room_box_connections
from author_lighthouse_chapter import select
from gradio_browser_v6_costume_preload import download
from studio_browser_tabs import select_studio_tab

SOURCE_SHA='0f3e3951cae80bcc28e1d223ef6ed805a044b30608d239b715a7716b154781d8'
CHECKPOINT_SHA='621804c68bf7b9486b57f41cbcb2c4f258fada7dec859924845b387a3e9b3660'
ICONS=(('Harbor','WorkshopKey',200,(208,126)),('Harbor','HarborNote',120,(128,130)),
       ('Workshop','Wire',80,(88,130)),('Workshop','BrokenFuse',184,(192,138)),
       ('Workshop','RepairedFuse',248,(250,138)))
DOORS=(('Workshop','Back2',(104,48,48,72),(126,122),(244,123)),
       ('Workshop','Door2',(272,48,32,72),(286,122),(126,123)),
       ('MachineRoom','Back3',(112,56,32,64),(126,122),(286,122)),
       ('MachineRoom','Door3',(264,56,40,64),(285,123),(122,126)),
       ('LanternRoom','Back4',(104,88,40,40),(122,126),(285,123)),
       ('BoatCabin','BackRouteEnterBoatCabin',(80,32,40,80),(98,112),(60,122)))
BOXES={
 'Harbor':((((24,118),(616,118),(616,145),(24,145)),180),),
 'Workshop':((((20,122),(165,122),(165,143),(20,143)),220),
             (((165,136),(260,136),(260,143),(165,143)),220),
             (((260,122),(303,122),(303,143),(260,143)),220)),
 'BoatCabin':((((10,124),(629,124),(629,141),(10,141)),255),
              (((84,111),(114,111),(114,124),(84,124)),255)),
}
POINTS={
 'Harbor':{'Door':(244,123),'DoorRouteEnterBoatCabin':(60,122),'ChannelChart':(165,126),'FerryLookout':(136,126),'HarborMaster':(196,134)},
 'Workshop':{'MaintenanceCard':(213,138),'DoorLocalRestorePower':(32,126)},
 'MachineRoom':{'StormBrake':(80,125)},
 'LanternRoom':{'LightSwitch':(232,134),'LampCover':(168,134),'SignalLever':(271,134)},
 'BoatCabin':{'OldTelescope':(230,128),'ChartDrawer':(320,128),'SignalCard':(332,128)},
}
ARRIVALS=(('Harbor','Door',(126,122)),('Harbor','DoorRouteEnterBoatCabin',(98,112)))
ROUTES=(('Workshop','1-2; 2-3',((0,None,None,None),(None,1,2,2),(None,1,2,3),(None,2,2,3))),
        ('BoatCabin','1-2',((0,None,None),(None,1,2),(None,1,2))))

def digest(path):return sha256(path.read_bytes()).hexdigest()

def verify_models(original,checkpoint):
    assert digest(original)==SOURCE_SHA and digest(checkpoint)==CHECKPOINT_SHA
    old_story_raw,old_raw=parse_studio_project(original.read_text())
    story_raw,raw=parse_studio_project(checkpoint.read_text())
    old,model=parse_document(old_raw),parse_document(raw)
    old_story,story=parse_story_document(old_story_raw),parse_story_document(story_raw)
    # Author changes were only graphics and positions, not the existing story,
    # sound, voice roles, answer rules, choreography or puzzle conditions.
    assert replace(old_story,assets=story.assets)==story
    assert len(story.assets)==len(old_story.assets)+5
    assert old.actors==model.actors and old.interaction_sequences==model.interaction_sequences
    assert old.room_cues==model.room_cues and old.sound_assets==model.sound_assets
    assert old.dialogue_voice_cues==model.dialogue_voice_cues and old.dialogue_animation_cues==model.dialogue_animation_cues
    old_rooms={r.name:r for r in old.rooms};rooms={r.name:r for r in model.rooms}
    assert old_rooms.keys()==rooms.keys()
    for name,r in rooms.items():
        previous=old_rooms[name]
        assert r.talk_rules==previous.talk_rules and r.use_rules==previous.use_rules
        assert {h.id:h.exit_destination for h in r.hotspots}=={h.id:h.exit_destination for h in previous.hotspots}
        if name!='Harbor':assert r.pixels==previous.pixels and r.palette==previous.palette
        if name in BOXES:assert tuple((b.corners,b.scale) for b in r.walkboxes)==BOXES[name]
        else:assert r.walkboxes==previous.walkboxes
    def obj(name,identity):return next(h for h in rooms[name].hotspots if h.id==identity)
    def walk(h,target):
        for state,_ in h.image_states():
            ox,oy=h.image_walk_offset(state);assert (h.x+ox,h.y+oy)==target,(h.id,state,target)
    for name,identity,x,pt in ICONS:
        h=obj(name,identity);assert (h.x,h.y,h.width,h.height)==(x,100,16,16)
        assert h.object_background_key==0 and 0 in h.sprite_pixels
        ref=object_asset(story,rooms[name],identity)
        assert ref is not None and ref.digest==object_image_digest(rooms[name],h)
        walk(h,pt)
    for name,identity,box,pt,target in DOORS:
        h=obj(name,identity);assert (h.x,h.y,h.width,h.height)==box and h.arrival_position==target
        walk(h,pt)
    for name,points in POINTS.items():
        for identity,pt in points.items():walk(obj(name,identity),pt)
    for name,identity,target in ARRIVALS:assert obj(name,identity).arrival_position==target
    before,after=old_rooms['Harbor'],rooms['Harbor']
    assert before.palette_cycles==after.palette_cycles
    assert sum(i in range(245,253) for i in before.pixels)==750
    assert sum(i in range(245,253) for i in after.pixels)==1717
    assert all(i==j for i,j in zip(before.pixels,after.pixels) if i in range(245,253))
    for i,j in zip(old.costumes,model.costumes):
        assert i.name==j.name
        if i.name not in ('MaraVoss','Fenna'):assert i==j;continue
        assert i.palette==j.palette and i.animations==j.animations
        assert len(i.frames)==len(j.frames)
        for fi,fj in zip(i.frames,j.frames):
            assert fi.id==fj.id
            assert all(getattr(fj,k)==round(getattr(fi,k)*1.5) for k in ('width','height','offset_x','offset_y','advance_x','advance_y'))
    print('Exact original and completed normal-authoring checkpoint: source, 967 added foam pixels, original 750 preserved, five transparent pickups, actual authored door/arrival/walkbox/anchor changes and both scaled costumes validated.',flush=True)
    return model

def route_candidate(raw,room,links,matrix):
    before=parse_document(raw)
    current=next(r for r in before.rooms if r.name==room)
    assert not current.box_routes,(room,'expected original disconnected boxes')
    expected=replace(before,rooms=tuple(replace(r,box_routes=matrix) if r.name==room else r for r in before.rooms))
    result=author_room_box_connections(raw,room,links)
    assert parse_document(result)==expected,(room,'exact Next-Hop routes only')
    return result

def verify(original,checkpoint,out):
    verify_models(original,checkpoint)
    story,raw=parse_studio_project(checkpoint.read_text())
    out.mkdir(parents=True,exist_ok=True)
    last_project=checkpoint;expected_game=None;route_checkpoints=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(**({'executable_path':os.environ['STUDIO_CHROMIUM']} if os.environ.get('STUDIO_CHROMIUM') else {'channel':'chrome'}),headless=True,args=['--no-sandbox'])
        expect.set_options(timeout=120000)
        try:
            for room,links,matrix in ROUTES:
                p=browser.new_page(viewport={'width':1440,'height':930},accept_downloads=True)
                try:
                    p.goto('http://127.0.0.1:7860/',wait_until='domcontentloaded')
                    p.locator('#studio-project-file input[type=file]').set_input_files(str(last_project))
                    def field(id_):return p.locator('#'+id_+' :is(input,textarea)').first
                    expect(field('story-change-report')).to_have_value('Gemeinsames Studio-Projekt geladen')
                    select_studio_tab(p,'Native Interaktionsabläufe')
                    select(p,'native-room',room);expect(field('native-workspace-context')).to_have_value(room)
                    p.locator('#native-box-routes-load').click()
                    expect(field('native-box-routes-note')).to_have_value('Keine explizite BOXM-Matrix; Walkboxen sind beim Export getrennt.')
                    count=len(matrix)-1
                    expect(field('native-box-routes-draft-note')).to_have_value(f'{room}: {count} Walkboxen; Auswahl - / -; gültiger Entwurf: keine, noch nicht übernommen')
                    entry=field('native-box-routes-connections');entry.fill(links);entry.press('Tab')
                    expect(field('native-box-routes-draft-note')).to_have_value(f'{room}: {count} Walkboxen; Auswahl - / -; gültiger Entwurf: {links}, noch nicht übernommen')
                    p.locator('#native-box-routes-preview').screenshot(path=str(out/f'{room}-wege-entwurf.png'))
                    candidate=route_candidate(raw,room,links,matrix)
                    p.locator('#native-box-routes-add').click()
                    expect(field('native-project-report')).to_have_value(re.compile(re.escape(f'BOXM-Wege für {room} gespeichert: {links}; native Next-Hop-Matrix wird beim Export erzeugt.')))
                    expect(field('native-box-routes-note')).to_have_value('Gespeicherte BOXM-Matrix ist verlustfrei darstellbar.')
                    saved=out/f'07-wege-{room}.studio.json'
                    download(p,'studio-project-save','studio-project-download',saved)
                    ss,rr=parse_studio_project(saved.read_text())
                    assert ss==story and parse_document(rr)==parse_document(candidate),(room,'only BOXM changes')
                    raw=rr;last_project=saved;route_checkpoints.append({'room':room,'links':links,'sha256':digest(saved)})
                    print(f'{room}: normal Studio BOXM-application and save, exact model verified {digest(saved)}',flush=True)
                except BaseException:
                    p.screenshot(path=str(out/f'{room}-failure.png'),timeout=20000)
                    raise
                finally:p.context.close()
            expected=last_project.read_bytes();model=parse_document(raw);project_sha=digest(last_project)
            for name,width in [('desktop',1440),('mobil',430)]:
                p=browser.new_page(viewport={'width':width,'height':930},accept_downloads=True)
                try:
                    p.goto('http://127.0.0.1:7860/',wait_until='domcontentloaded')
                    p.locator('#studio-project-file input[type=file]').set_input_files(str(last_project))
                    expect(p.locator('#story-change-report :is(input,textarea)').first).to_have_value('Gemeinsames Studio-Projekt geladen')
                    saved=out/('das-geheimnis-des-leuchtturms.studio.json' if name=='desktop' else 'mobil.studio.json')
                    game=out/('das-geheimnis-des-leuchtturms.zip' if name=='desktop' else 'mobil.zip')
                    # No repeated save in a page: an identical file's link has
                    # the same href by design. Each fresh page calls save once.
                    download(p,'studio-project-save','studio-project-download',saved)
                    assert saved.read_bytes()==expected,(name,'canonical project',digest(saved))
                    select_studio_tab(p,'Native Interaktionsabläufe')
                    download(p,'native-game-export-button','native-game-export-file',game)
                    with ZipFile(game) as archive:assert parse_document(archive.read('project.json').decode())==model
                    if expected_game is None:expected_game=game.read_bytes()
                    else:assert game.read_bytes()==expected_game,(name,'desktop game differs',digest(game))
                    last_project=saved
                    p.locator('#native-game-export-file').screenshot(path=str(out/f'{name}-export.png'))
                    print(f'{name}: ordinary Studio load/save/reopen/export preserves exact authored checkpoint {project_sha}; game {digest(game)}',flush=True)
                except BaseException:
                    p.screenshot(path=str(out/f'{name}-failure.png'),timeout=20000)
                    raise
                finally:p.context.close()
        finally:browser.close()
    report={'passed':True,'source_sha256':SOURCE_SHA,'previous_author_checkpoint_sha256':CHECKPOINT_SHA,'project_sha256':project_sha,'game_sha256':sha256(expected_game).hexdigest(),'prior_normal_authoring':{'run_id':53312854139,'job_id':165103905629,'evidence_artifact_id':18473991431},'ordinary_desktop_save_and_exact_export':True,'ordinary_mobile_reopen_and_exact_export':True,'desktop_mobile_zip_equal':True,'right_foam_pixels':967,'left_foam_pixels_preserved':750,'transparent_original_icons':5,'only_new_authoring':'explicit shared-border BOXM links','route_checkpoints':route_checkpoints}
    (out/'lighthouse-feedback.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report),flush=True)

if __name__=='__main__':verify(*map(Path,sys.argv[1:]))
