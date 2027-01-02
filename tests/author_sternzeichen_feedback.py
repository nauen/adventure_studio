"""Correct the actual #1092 Sternzeichen through the ordinary Studio UI.

The played project is never assembled with the reference calculations.
Every edit goes through browser controls, save/reopen, then native export.
"""
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
import json,os,re,sys
from playwright.sync_api import expect,sync_playwright
from adventure_studio.studio_project import parse_studio_project,canonical_studio_project
from adventure_studio.story_document import parse_story_document
from adventure_studio.scumm_project import parse_document,VoiceLineStep
from adventure_studio.studio_service import change_puzzle
from adventure_studio.studio_sequences import (compose_story_project,author_room_scale_curve,author_use_consumption,author_object_feedback,
    sequence_choices,sequence_steps,stage_story_reward,story_reward_staging_choices)
from adventure_studio.studio_scene_block import build_staging_step,prepare_scene_block,EGO_SPEAKER
from adventure_studio.studio_role_voices import voice_targets,role_choices,role_plan
from adventure_studio.studio_object_image_walk_point import set_object_image_walk_point
from adventure_studio.studio_costume_size import resize_costume
from adventure_studio.studio_painted_palette_cycle import prepare_painted_cycle
from adventure_studio.studio_scene_asset import approve_scene_image_edit
from gradio_browser_lighthouse import click_image_pixel,visible_preview
from author_lighthouse_chapter import select
from gradio_browser_v6_costume_preload import download
from studio_browser_tabs import select_studio_tab

SOURCE_SHA='460db86983ef8e1190c851b0d8196658ecba3071e9aa404be76de5f221ca3d52'
PUZZLES=(('TallichtEntrance','Ich drehe die Kurbel. Die Funkluke ist offen.',('ItemCrank','TallichtEvidence'),'Funkluke',
          'Die Funkluke hat eine Kurbelaufnahme. Mit der Sternplatte kenne ich jetzt den Standort der Gondel; ich muss funken.','Kurbel (Werkraum)'),
         ('TallichtGoal','Die Sicherung sitzt. Ich funke die Position der Gondel durch.',('ItemRelayFuse','TallichtEvidence'),'Funkgeraet',
          'Die Sicherung fehlt. Eine Ersatzsicherung liegt im Maschinenraum. Setze sie hier ein; dann kann Mara die Position der Gondel melden.','Ersatzsicherung (Maschinenraum)'))
TEL_STAGE='Kuppel|DoorLocalAimTelescope|Use|item:ItemStarDisc'
RESCUE_STAGE='SignalRoom|DoorLocalTallichtGoal|Use|item:RelayRoom::ItemRelayFuse'
NEXT_HINT='Wir muessen zur Funkzentrale. Mit der Kurbel oeffne ich die Funkluke.'
POINTS=(('Werkraum','DoorRouteOpenDome',(558,132)),('ChartArchive','DoorRouteMeridianRoute',(104,132)),
        ('Kuppel','DoorRouteTallichtEntrance',(288,132)),('Kuppel','DoorLocalAimTelescope',(180,132)),
        ('WeatherDeck','DoorLocalReadWeather',(520,133)),('SignalRoom','DoorLocalTallichtGoal',(216,132)),
        ('RelayRoom','DoorRouteVermaechtnisEntrance',(468,132)),('DawnArchive','DoorLocalVermaechtnisGoal',(200,132)))
FEEDBACK=(('Werkraum','DoorRouteOpenDome',None,'Die Kuppeltuer ist versperrt. Mit der Kurbel kann ich das Schloss oeffnen.'),
          ('ChartArchive','DoorRouteMeridianRoute',None,'Die Kurbel passt in das Sternrad am Schrank.'),
          ('Kuppel','DoorRouteTallichtEntrance',None,'Die Luke hat eine Kurbelaufnahme. Erst den Standort der Gondel auf der Sternplatte finden.'),
          ('SignalRoom','DoorLocalTallichtGoal',None,'Ohne Sicherung kein Funk. Im Maschinenraum liegt Ersatz. Setze die Sicherung hier ein.'),
          ('RelayRoom','ItemRelayFuse','Das ist die Ersatzsicherung. Zurueck ins Funkzimmer; dort setze ich sie in das Funkgeraet ein.',None),
          ('RelayRoom','DoorRouteVermaechtnisEntrance',None,'Hier passt keine Kurbel. Das Schloss hat die Form eines Sterns. Ich brauche den Archivschluessel.'))
COSTUMES=('MaraOriginal','FennaLeuchtturm','JonasOriginal','RuthOriginal')
CYCLES=(('WeatherDeck',((82,0),(639,0),(639,76),(82,76)),(150,16),30,4,'RegenSilber',6,6,5075,248,253),
        ('SignalRoom',((76,7),(131,7),(131,76),(76,76)),(116,37),40,4,'FunkFenster',12,4,978,251,254),
        ('DawnArchive',((209,0),(303,0),(303,62),(209,62)),(266,15),40,4,'Morgenlicht',12,4,1110,251,254))

def digest(p):return sha256(p.read_bytes()).hexdigest()

def spoken_spelling(text):
    # The native v6 text charset keeps authored ASCII spelling. Only the
    # separate local voice input gets any natural pronunciation correction.
    corrections={'muessen':'müssen','oeffne':'öffne','Zurueck':'Zurück','Funkgeraet':'Funkgerät','Archivschluessel':'Archivschlüssel','Schluessel':'Schlüssel','Tuere':'Türe','Tuer':'Tür'}
    for old,new in corrections.items():text=text.replace(old,new)
    return text

def author(source,out,resume=None):
    assert digest(source)==SOURCE_SHA
    story,raw=parse_studio_project(source.read_text());old=parse_document(raw)
    old_targets={x.id:x for x in voice_targets(raw) if x.sound_id}
    old_sequences=old.interaction_sequences
    assert len(old.rooms)==8 and all(x.sound_id for x in old_targets.values())
    out.mkdir(exist_ok=True,parents=True)
    target=out/'das-letzte-sternzeichen.studio.json';game=out/'das-letzte-sternzeichen.zip'
    with sync_playwright() as pw:
        browser=pw.chromium.launch(**({'executable_path':os.environ['STUDIO_CHROMIUM']} if os.environ.get('STUDIO_CHROMIUM') else {'channel':'chrome'}),headless=True,args=['--no-sandbox'])
        expect.set_options(timeout=120000);p=None;current_room=None;path=source
        def field(id_):return p.locator(f'#{id_} :is(input,textarea)').first
        def fill(id_,v):
            f=field(id_);f.fill(str(v));f.press('Tab')
        def number(id_,v):
            f=p.locator(f'#{id_} input[type=number]');f.fill(str(v));f.press('Tab')
        def click(id_):p.locator('#'+id_).click()
        def accordion(id_,control):
            if not p.locator('#'+control).is_visible():p.locator('#'+id_+' button').first.press('Enter')
        def open_project(path,width=1440):
            nonlocal p,current_room
            if p is not None:p.context.close()
            p=browser.new_page(viewport={'width':width,'height':930},accept_downloads=True)
            p.goto('http://127.0.0.1:7860/',wait_until='domcontentloaded')
            p.locator('#studio-project-file input[type=file]').set_input_files(str(path))
            expect(field('story-change-report')).to_have_value('Gemeinsames Studio-Projekt geladen')
            current_room=None
        def room(name):
            nonlocal current_room
            if current_room!=name:select(p,'native-room',name);current_room=name
            expect(field('native-workspace-context')).to_have_value(name)
        def confirm(expected):
            nonlocal story
            expect(field('story-change-report')).to_have_value(re.compile('VORSCHAU'))
            p.get_by_role('button',name='Geprüfte Änderung jetzt übernehmen',exact=True).click()
            expect(field('story-change-report')).to_have_value(re.compile('ÜBERNOMMEN'));story=expected
        def save(name):
            nonlocal path,raw
            path=out/(name+'.studio.json')
            download(p,'studio-project-save','studio-project-download',path)
            ss,rr=parse_studio_project(path.read_text());assert ss==story,(name,'Story')
            assert path.read_text()==canonical_studio_project(story,raw),(name,'Native')
            raw=rr;print('Ordinary Studio checkpoint:',name,digest(path),flush=True)
        def spoken_block(identity,text):
            nonlocal raw
            accordion('studio-scene-block','scene-block-load');click('scene-block-load')
            label=next(l for l,k in sequence_choices(raw) if k==identity)
            expect(field('scene-block-loaded')).to_have_value(label)
            steps=sequence_steps(raw,identity);select(p,'scene-block-position','Am Ende')
            select(p,'scene-block-kind','Gesprochene Zeile');select(p,'scene-block-actor','Spielfigur (Ego – Sprechzeile)')
            fill('scene-block-subtitle',text);click('scene-block-add')
            expect(field('scene-block-list')).to_have_value(re.compile(re.escape(text)))
            click('scene-block-review');expect(field('scene-block-status')).to_have_value('1 Regieschritte geprüft. Noch nicht eingefügt.')
            click('scene-block-adopt');expect(field('scene-block-status')).to_have_value(re.compile('Regieblock eingefügt'))
            r=next(r for r in parse_document(raw).rooms if r.name==identity.split('|')[0])
            step=build_staging_step('Gesprochene Zeile',EGO_SPEAKER,None,None,None,None,subtitle=text,speech_placement=r.story_subtitles)
            raw=prepare_scene_block(raw,identity,len(steps),(step,)).candidate
        def painted_cycle(row):
            nonlocal story,raw
            name,polygon,sample,tol,contrast,label,period,phases,count,first,last=row
            room(name);accordion('native-room-color-cycles','native-cycle-preview')
            expect(p.locator('#native-painted-cycle')).to_be_visible()
            accordion('native-painted-cycle','native-painted-cycle-load');click('native-painted-cycle-load')
            expect(field('native-painted-cycle-status')).to_have_value('Umriss anklicken und Farbton aufnehmen.')
            art=visible_preview(p,'native-painted-cycle-view')
            width=next(r.geometry.room_width for r in parse_document(raw).rooms if r.name==name)
            p.wait_for_function("(width) => document.querySelector('#native-painted-cycle-view img')?.naturalWidth === width",arg=width)
            p.locator('#native-painted-cycle-mode').get_by_role('radio',name='Umriss markieren').check()
            for x,y in polygon:
                before=art.get_attribute('src');number('native-painted-cycle-x',x);number('native-painted-cycle-y',y);click('native-painted-cycle-exact');expect(art).not_to_have_attribute('src',before)
            p.locator('#native-painted-cycle-mode').get_by_role('radio',name='Farbton aufnehmen').check()
            before=art.get_attribute('src');number('native-painted-cycle-x',sample[0]);number('native-painted-cycle-y',sample[1]);click('native-painted-cycle-exact');expect(art).not_to_have_attribute('src',before)
            number('native-painted-cycle-tolerance',tol);number('native-painted-cycle-contrast',contrast)
            fill('native-painted-cycle-name',label);number('native-painted-cycle-period',period);number('native-painted-cycle-phases',phases)
            preview=prepare_painted_cycle(raw,name,polygon,sample,tol,contrast,label,period,phases=phases)
            assert (preview.selected_count,preview.first,preview.last)==(count,first,last),(name,preview.selected_count,preview.first,preview.last)
            click('native-painted-cycle-review')
            expect(field('native-painted-cycle-status')).to_have_value(f'{count} ausgewählte Bildpixel, Palettenplätze {first}–{last}. Noch nicht übernommen.')
            expect(p.locator('#native-painted-cycle-mask img')).to_be_visible()
            p.locator('#native-painted-cycle').screenshot(path=str(out/f'{name}-gemalte-animation.png'))
            click('native-painted-cycle-adopt');expect(field('native-painted-cycle-status')).to_have_value(re.compile('Farbzyklus übernommen'))
            story=approve_scene_image_edit(story,raw,preview.project,name);raw=preview.project
        try:
            if resume is None:
                open_project(source);select_studio_tab(p,'Rätsel')
                for pid,title,requires,label,desc,primary in PUZZLES:
                    puzzle=next(z for z in parse_story_document(story).puzzles if z.id==pid)
                    select(p,'story-puzzle-select',puzzle.title)
                    expect(p.get_by_role('textbox',name='Rätseltitel',exact=True)).to_have_value(puzzle.title)
                    select(p,'story-puzzle-key',primary)
                    carried=p.locator('#story-puzzle-carried');carried.get_by_role('combobox').click()
                    carried.get_by_role('option',name='Belichtete Sternplatte (Sternkuppel)',exact=True).click()
                    p.get_by_role('textbox',name='Rätseltitel',exact=True).fill(title)
                    fill('story-puzzle-target-name',label);fill('story-puzzle-target-description',desc)
                    p.get_by_role('button',name='Rätseländerung prüfen',exact=True).click()
                    candidate=change_puzzle(story,pid,title,requires,label,desc).story_json
                    confirm(candidate);raw=compose_story_project(story,raw)
                select_studio_tab(p,'Native Interaktionsabläufe');click('native-sync')
                expect(field('native-project-report')).to_have_value(re.compile('Story-Räume übernommen'))
                assert any(k==RESCUE_STAGE for _,k in sequence_choices(raw))
                rescued=next(seq for seq in parse_document(raw).interaction_sequences if seq.hotspot_id=='DoorLocalTallichtGoal')
                assert rescued.steps==next(seq for seq in old_sequences if seq.hotspot_id=='DoorLocalTallichtGoal').steps
                save('01-logische-raetsel')
                open_project(path);select_studio_tab(p,'Native Interaktionsabläufe')
                room('SignalRoom');select(p,'native-hotspot','DoorLocalTallichtGoal');select(p,'native-use-source','RelayRoom: Ersatzsicherung')
                click('native-use-consume');expect(field('native-project-report')).to_have_value('RelayRoom::ItemRelayFuse bei erfolgreichem Use mit DoorLocalTallichtGoal: verbrauchen')
                raw=author_use_consumption(raw,'SignalRoom','DoorLocalTallichtGoal',True,item_id='RelayRoom::ItemRelayFuse')
                save('02-sicherung-einsetzen')
            else:
                assert digest(resume) in ('3c85882ab692b4dea61f4640cb3a026a7d8f1358d7156facd6437d44758e688b','bc2817a59b939cfda412520d179491a103a2f739b93893053654f9c9b0a89620')
                path=resume;story,raw=parse_studio_project(path.read_text())
                assert path.read_text()==canonical_studio_project(story,raw)
                rescued=next(seq for seq in parse_document(raw).interaction_sequences if seq.hotspot_id=='DoorLocalTallichtGoal')
                assert rescued.steps==next(seq for seq in old_sequences if seq.hotspot_id=='DoorLocalTallichtGoal').steps
                rules=next(r for r in parse_document(raw).rooms if r.name=='SignalRoom').use_rules
                assert any(u.item_id=='RelayRoom::ItemRelayFuse' and u.consume_item and u.target_id=='DoorLocalTallichtGoal' for u in rules)
                print("Resuming exact accepted browser checkpoint",digest(path),flush=True)
            if resume is None or digest(resume) != 'bc2817a59b939cfda412520d179491a103a2f739b93893053654f9c9b0a89620':
                open_project(path);select_studio_tab(p,'Native Interaktionsabläufe')
                for name,obj,pick,miss in FEEDBACK:
                    room(name);select(p,'native-hotspot',obj);accordion('object-feedback','object-feedback-load')
                    click('object-feedback-load');expect(field('object-feedback-context')).to_have_value(f'{name} / {obj}')
                    expect(p.locator('#object-feedback-save')).to_be_enabled()
                    if pick is not None:
                        expect(field('object-pickup-text')).to_be_enabled();fill('object-pickup-text',pick)
                    expect(field('object-use-miss-text')).to_be_enabled();fill('object-use-miss-text',miss or '')
                    click('object-feedback-save');expect(field('native-project-report')).to_have_value('Objektrückmeldungen gespeichert.')
                    raw=author_object_feedback(raw,name,obj,pick,miss)
                save('03-spielerhinweise')
                open_project(path);select_studio_tab(p,'Native Interaktionsabläufe')
                accordion('native-reward-staging','native-reward-stage-start')
                info=next(l for l,k in story_reward_staging_choices(raw) if k==TEL_STAGE)
                select(p,'native-reward-stage',info.split(' – ',1)[0]);expect(field('native-reward-stage-info')).to_have_value(info)
                click('native-reward-stage-start');expect(field('native-project-report')).to_have_value('Belohnungsregie geladen. Inventarbedingung und Übergabe bleiben erhalten.')
                raw,identity=stage_story_reward(raw,TEL_STAGE,'');assert identity==TEL_STAGE
                spoken_block(TEL_STAGE,NEXT_HINT);save('04-naechster-schritt')
            else:
                expected_story,expected_raw=parse_studio_project(source.read_text())
                for pid,title,requires,label,desc,_ in PUZZLES:
                    expected_story=change_puzzle(expected_story,pid,title,requires,label,desc).story_json
                    expected_raw=compose_story_project(expected_story,expected_raw)
                expected_raw=author_use_consumption(expected_raw,'SignalRoom','DoorLocalTallichtGoal',True,item_id='RelayRoom::ItemRelayFuse')
                for args in FEEDBACK: expected_raw=author_object_feedback(expected_raw,*args)
                expected_raw,identity=stage_story_reward(expected_raw,TEL_STAGE,'')
                r=next(r for r in parse_document(expected_raw).rooms if r.name=='Kuppel')
                step=build_staging_step('Gesprochene Zeile',EGO_SPEAKER,None,None,None,None,subtitle=NEXT_HINT,speech_placement=r.story_subtitles)
                expected_raw=prepare_scene_block(expected_raw,identity,len(sequence_steps(expected_raw,identity)),(step,)).candidate
                assert path.read_text()==canonical_studio_project(expected_story,expected_raw)
            open_project(path);select_studio_tab(p,'Native Interaktionsabläufe')
            for name,obj,point in POINTS:
                room(name);select(p,'native-hotspot',obj);select(p,'native-object-walk-image','Bild 1')
                view=visible_preview(p,'native-object-walk-preview')
                width=next(r.geometry.room_width for r in parse_document(raw).rooms if r.name==name)
                p.wait_for_function("(width) => document.querySelector('#native-object-walk-preview img')?.naturalWidth === width",arg=width)
                number('native-object-walk-x',point[0]);number('native-object-walk-y',point[1]);click('native-object-walk-exact')
                expect(field('native-object-walk-point')).to_have_value(f'Bild 1: {point[0]}, {point[1]}')
                click('native-object-walk-all');expect(field('native-project-report')).to_have_value('Anlaufpunkt für alle Bildzustände übernommen.')
                raw=set_object_image_walk_point(raw,name,obj,1,point,all_images=True)
                select(p,'native-object-walk-image','Bild 2');expect(field('native-object-walk-point')).to_have_value(f'Bild 2: {point[0]}, {point[1]}')
            save('05-korrekte-anlaufpunkte')
            open_project(path);select_studio_tab(p,'Native Interaktionsabläufe')
            for costume in COSTUMES:
                select(p,'native-costume-select',costume);accordion('costume-size','costume-size-review')
                fill('costume-size-percent',136);click('costume-size-review')
                expect(field('costume-size-status')).to_have_value('Alle Bilder geprüft. Noch nicht übernommen.')
                click('costume-size-adopt');expect(field('costume-size-status')).to_have_value('Figurengröße übernommen.')
                raw=resize_costume(raw,costume,136)
            save('06-figurengroesse')
            open_project(path);select_studio_tab(p,'Native Interaktionsabläufe')
            for name in (r.name for r in old.rooms):
                room(name);r=next(r for r in parse_document(raw).rooms if r.name==name)
                y1=min(y for x,y in r.walkboxes[0].corners)
                for id_,value in (('native-scal-slot',1),('native-scal-scale1',210),('native-scal-y1',y1),('native-scal-scale2',255),('native-scal-y2',132),('native-scal-boxes','1')):fill(id_,value)
                click('native-scal-add');expect(field('native-project-report')).to_have_value(re.compile('SCAL-Kurve 1 für '+name+' gespeichert'))
                raw=author_room_scale_curve(raw,name,1,210,y1,255,132,'1')
            save('07-raum-perspektive')
            for i,row in enumerate(CYCLES):
                open_project(path);select_studio_tab(p,'Native Interaktionsabläufe');painted_cycle(row);save(f'08-animation-{i+1}')
            staged=parse_document(raw)
            open_project(path);select_studio_tab(p,'Native Interaktionsabläufe');accordion('studio-role-voice','studio-voice-load')
            missing=[v for v in voice_targets(raw,include_feedback=True) if not v.sound_id]
            assert missing and any(v.text==NEXT_HINT for v in missing)
            for role_label,role in role_choices(raw):
                planned=role_plan(raw,role,False,include_feedback=True)
                if not planned:continue
                assert role=='Ego',(role,planned)
                select(p,'studio-voice-role',role_label);p.locator('#studio-voice-feedback input[type=checkbox]').check();select(p,'studio-voice-model','de_DE-ramona-low.onnx')
                click('studio-voice-load');expect(p.locator('#studio-voice-plan-status')).to_contain_text(f'{len(planned)} Zeilen geladen.')
                for j,(_,name,subtitle,_) in enumerate(planned,1):
                    voiced=spoken_spelling(subtitle)
                    if voiced==subtitle:continue
                    select(p,'studio-voice-line',f'{j}. {name}: {subtitle}')
                    expect(field('studio-voice-spoken')).to_have_value(subtitle)
                    fill('studio-voice-spoken',voiced);click('studio-voice-correct')
                    expect(p.locator('#studio-voice-plan-status')).to_contain_text('Aussprachekorrektur gespeichert.')
                    expect(field('studio-voice-spoken')).to_have_value(voiced)
                click('studio-voice-prepare');expect(p.locator('#studio-voice-status')).to_contain_text(f'{len(planned)} Zeilen vorbereitet. Noch nicht zugeordnet.',timeout=360000)
                expect(p.get_by_test_id('waveform-Alle vorbereiteten Aufnahmen').locator('button.play-pause-button')).to_be_enabled()
                click('studio-voice-adopt');expect(p.locator('#studio-voice-status')).to_contain_text(f'{len(planned)} Sprachzeilen gespeichert.')
            download(p,'studio-project-save','studio-project-download',target)
            final_story,n=parse_studio_project(target.read_text());new=parse_document(n);assert final_story==story
            voiced={v.id:v for v in voice_targets(n,include_feedback=True)};assert all(v.sound_id for v in voiced.values())
            assert all(voiced[k]==v for k,v in old_targets.items())
            assert all(s in new.sound_assets for s in old.sound_assets)
            assert all(a in new.actors for a in old.actors) and new.dialogue_animation_cues==old.dialogue_animation_cues
            for seq in old_sequences:
                now=next(x for x in new.interaction_sequences if (x.room,x.hotspot_id,x.verb)==(seq.room,seq.hotspot_id,seq.verb))
                if seq.hotspot_id=='DoorLocalAimTelescope':assert now.steps[:len(seq.steps)]==seq.steps and now.steps[-1].text==NEXT_HINT
                else:assert now.steps==seq.steps
            assert all(next(c for c in new.costumes if c.name==name).frames[0].height==60 for name in COSTUMES)
            for before,after in zip(staged.rooms,new.rooms,strict=True):
                assert before.name==after.name and before.pixels==after.pixels and before.palette==after.palette and before.walkboxes==after.walkboxes and before.palette_cycles==after.palette_cycles
            assert len(parse_story_document(final_story).chapters)==3 and len(new.rooms)==8
            download(p,'native-game-export-button','native-game-export-file',game)
            open_project(target,430);select_studio_tab(p,'Native Interaktionsabläufe')
            mobile_project=out/'mobil.studio.json';mobile=out/'mobil.zip'
            download(p,'studio-project-save','studio-project-download',mobile_project);assert mobile_project.read_bytes()==target.read_bytes()
            download(p,'native-game-export-button','native-game-export-file',mobile);assert game.read_bytes()==mobile.read_bytes()
            with ZipFile(game) as z:assert parse_document(z.read('project.json').decode())==new
            report={'passed':True,'source_sha256':SOURCE_SHA,'project_sha256':digest(target),'game_sha256':digest(game),
                    'all_existing_recordings_preserved':True,'new_voiced_lines':len(missing),'corrected_shared_points':len(POINTS),
                    'costumes_resized':list(COSTUMES),'perspective_rooms':8,'painted_regions':[(x[0],x[5],x[8]) for x in CYCLES],
                    'three_chapters_retained':True,'desktop_mobile_zip_equal':True,'ordinary_reopen_equal':True}
            (out/'sternzeichen-feedback-evidence.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report),flush=True)
        except BaseException:
            if p is not None:p.screenshot(path=str(out/'browser-failure.png'),timeout=20000)
            raise
        finally:browser.close()

if __name__=='__main__':author(*map(Path,sys.argv[1:]))
