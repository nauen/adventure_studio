"""Correct the actual #1092 Professor Studio project through ordinary controls.

Input: accepted editable project, not a reconstruction. All changes below
are performed in the browser. Pure model calls calculate the expected state
for assertions only. The output game is the real Studio download.
Requires the common guarded WalkTo fallback fix in the current Studio.
"""
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
import json
import os
import re
import sys

from playwright.sync_api import expect, sync_playwright
from adventure_studio.scumm_project import OBJECT_FALLBACK_VERB, VoiceLineStep, canonical_json, parse_document
from adventure_studio.scumm_verb_presentation import ClassicPresentation
from adventure_studio.story_document import parse_story_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_service import change_puzzle
from adventure_studio.studio_sequences import (append_selected_sequence_step, append_sequence_step, compose_story_project,
    interaction_fallback_context, sequence_choices, sequence_steps, sequence_step_fields, set_interaction_fallback)
from adventure_studio.studio_role_voices import role_choices, role_plan, voice_targets
from adventure_studio.studio_original_audio import review_original_audio, adopt_original_audio
from author_lighthouse_chapter import select
from gradio_browser_v6_costume_preload import download
from studio_browser_tabs import select_studio_tab

SOURCE_SHA='d8d67c885bdee7385c8b108c3db4b36dd52c62ac95a52cbba0720b6e0147904c'
ENTRANCE_CHECKPOINT_SHA='359ba9412682650faca21949e1a4e583b54601c1ce1275fdfb687f0b71052661'
ROOMS=('Office','Archive','Cafe','Labor')
PROFILE=ClassicPresentation('mit','Ausgang','Hier geht es zurueck.',())
PORTALS=(('EnterArchive','Archiv','Die Tuer zum Archiv.'),('EnterCafe','Cafe','Die Tuer zum Cafe.'),
         ('EnterLabor','Diensttuere','Die Diensttuere in den Keller.'))
PORTAL_LABELS={'Door':'Archiv','Door2':'Cafe','Door3':'Diensttuere',
               'Back2':'Ausgang','Back3':'Ausgang','Back4':'Ausgang'}
CLUES=(('Cafe|Witness|Use|item:Office::Photo','SpeakerWitness',
        'Ich habe auch seinen Pass. Fragen Sie mich danach, bevor Sie nach hinten gehen.'),
       ('Cafe|Witness|Use|item:Office::Notebook','SpeakerWitness',
        '31-C? Die Nummer kenne ich. Kerns Pass ist noch bei mir.'))
DOOR_HINT='Die Diensttuere bleibt zu. Ich brauche eine Spur zum Labor und Kerns Passierschein. Die Zeugin oder das Archiv koennen helfen.'
DECISION_HINT='Beide muessen die Notizen kennen. Ich zeige ihnen das Notizbuch.'
FALLBACKS=(('Cafe','Door3',DOOR_HINT,'Cafe|Door3|WalkTo|var:LabLead|1'),
           ('Labor','PublishResearch',DECISION_HINT,'Labor|PublishResearch|Push|var:ProfessorBriefed|1|==|and|var:AssistantBriefed|==|1'),
           ('Labor','ProtectResearch',DECISION_HINT,'Labor|ProtectResearch|Push|var:ProfessorBriefed|1|==|and|var:AssistantBriefed|==|1'))
PRONUNCIATION={DOOR_HINT:'Die Diensttür bleibt zu. Ich brauche eine Spur zum Labor und Kerns Passierschein. Die Zeugin oder das Archiv können helfen.',
               DECISION_HINT:'Beide müssen die Notizen kennen. Ich zeige ihnen das Notizbuch.'}

def digest(path):return sha256(path.read_bytes()).hexdigest()

def expected_entrances(story,raw):
    first=parse_document(raw)
    raw=compose_story_project(story,canonical_json(replace(first,classic_presentation=PROFILE)))
    for identity,label,description in PORTALS:
        puzzle=next(x for x in parse_story_document(story).puzzles if x.id==identity)
        story=change_puzzle(story,identity,puzzle.title,puzzle.requires,label,description).story_json
        raw=compose_story_project(story,raw)
    return story,raw

def expected_authoring(story,raw,*,include_guard=True):
    story,raw=expected_entrances(story,raw)
    for identity,actor,text in CLUES:
        raw=append_selected_sequence_step(raw,identity,'Gesprochene Zeile',actor,None,None,None,160,18,'center',text,text_right=304)
    for room,hotspot,text,guard in FALLBACKS:
        raw=append_sequence_step(raw,room,hotspot,OBJECT_FALLBACK_VERB,'Gesprochene Zeile',None,None,None,None,160,18,'center',text,text_right=304)
        if include_guard:
            context=interaction_fallback_context(raw,guard);assert context and not context[-1],guard
            raw=set_interaction_fallback(raw,guard,True,context)
    return story,raw


def author(source,out,assets,models_file,resume_entrances=None):
    assert digest(source)==SOURCE_SHA
    out.mkdir(parents=True,exist_ok=True)
    models=json.loads(models_file.read_text())['roles']
    story,raw=parse_studio_project(source.read_text());old=parse_document(raw)
    original_targets={x.id:x for x in voice_targets(raw)}
    assert len(original_targets)==30 and all(x.sound_id for x in original_targets.values())
    expected_story,expected_authored=expected_authoring(story,raw)
    wanted_texts={x[2] for x in CLUES}|{x[2] for x in FALLBACKS}
    target=out/'der-verschwundene-professor.studio.json';game=out/'der-verschwundene-professor.zip'
    with sync_playwright() as pw:
        browser=pw.chromium.launch(**({'executable_path':os.environ['STUDIO_CHROMIUM']} if os.environ.get('STUDIO_CHROMIUM') else {'channel':'chrome'}),headless=True,args=['--no-sandbox'])
        expect.set_options(timeout=120000);p=None;current_room=None
        def open_project(path,width=1440):
            nonlocal p,current_room
            if p is not None:p.context.close()
            p=browser.new_page(viewport={'width':width,'height':930},accept_downloads=True)
            p.goto('http://127.0.0.1:7860/',wait_until='domcontentloaded')
            p.locator('#studio-project-file input[type=file]').set_input_files(str(path))
            expect(field('story-change-report')).to_have_value('Gemeinsames Studio-Projekt geladen')
            current_room=None
        def field(id_):return p.locator(f'#{id_} :is(input,textarea)').first
        def fill(id_,v):
            f=field(id_);f.fill(str(v));f.press('Tab')
        def click(id_):p.locator('#'+id_).click()
        def accordion(id_,control):
            if not p.locator('#'+control).is_visible():p.locator('#'+id_+' button').first.press('Enter')
        def room(name):
            nonlocal current_room
            if current_room!=name:select(p,'native-room',name);current_room=name
            expect(field('native-workspace-context')).to_have_value(name)
        def select_sequence(identity):
            label=next(l for l,i in sequence_choices(raw) if i==identity)
            select(p,'native-condition-sequence',label)
            steps=sequence_steps(raw,identity)
            # The sequence select publishes the complete loaded draft asynchronously.
            # The first stored action must finish loading before composing a new step.
            expect(field('native-action-steps')).to_have_value('\n'.join(f'{i+1}. {step}' for i,step in enumerate(steps)))
            if steps:
                expect(field('native-action-step-selection')).to_have_value(' / '.join(identity.split('|')[:3])+' / Schritt 1')
                expect(field('native-action-kind')).to_have_value(sequence_step_fields(raw,identity,0)[0])
        def speech(text,actor):
            select(p,'native-action-kind','Gesprochene Zeile')
            expect(field('native-action-kind')).to_have_value('Gesprochene Zeile')
            label='Spielfigur' if actor is None else next(a.display_name or a.id for a in parse_document(raw).actors if a.id==actor)
            select(p,'native-action-actor',label)
            expect(field('native-action-actor')).to_have_value(label)
            expect(field('native-action-kind')).to_have_value('Gesprochene Zeile')
            p.get_by_role('radio',name='Fest, zentriert',exact=True).check()
            expect(field('native-speech-x')).to_be_visible()
            fill('native-speech-x',160);fill('native-speech-y',18);fill('native-speech-right',304)
            fill('native-action-subtitle',text)
            expect(field('native-action-kind')).to_have_value('Gesprochene Zeile')
            expect(field('native-action-subtitle')).to_have_value(text)
        def save(path,wanted_story,wanted_native):
            download(p,'studio-project-save','studio-project-download',path)
            s,n=parse_studio_project(path.read_text());assert s==wanted_story
            assert parse_document(n)==parse_document(wanted_native),path.name
            print('Ordinary Studio checkpoint:',path.name,digest(path),flush=True)
            return n
        try:
            entrances=out/'01-ausgaenge.studio.json'
            if resume_entrances is not None:
                # Only the exact artifact of the successfully completed browser
                # stage of run 53307589843 is accepted. Recompute the full
                # reference and compare both Story and native document before reuse.
                assert digest(resume_entrances)==ENTRANCE_CHECKPOINT_SHA
                wanted_story,wanted_native=expected_entrances(story,raw)
                story,raw=parse_studio_project(resume_entrances.read_text())
                assert story==wanted_story and parse_document(raw)==parse_document(wanted_native)
                if entrances.resolve()!=resume_entrances.resolve():entrances.write_bytes(resume_entrances.read_bytes())
                assert digest(entrances)==ENTRANCE_CHECKPOINT_SHA
                print('Resume verified exact previously browser-authored checkpoint:',digest(entrances),flush=True)
            else:
                open_project(source);select_studio_tab(p,'Projektübersicht')
                accordion('studio-classic-presentation','studio-presentation-load')
                click('studio-presentation-load')
                expect(field('studio-presentation-status')).to_have_value('Gespeicherte Projektvorgaben geladen.')
                click('studio-presentation-german')
                expect(field('studio-presentation-with')).to_have_value('mit')
                fill('studio-presentation-back',PROFILE.return_label)
                fill('studio-presentation-back-description',PROFILE.return_description)
                expect(field('studio-presentation-colors-enabled')).not_to_be_checked()
                click('studio-presentation-save')
                expect(field('studio-presentation-status')).to_have_value(re.compile('Projektvorgaben gespeichert.*Lokale Farbabläufe unverändert'))
                raw=compose_story_project(story,canonical_json(replace(old,classic_presentation=PROFILE)))
                select_studio_tab(p,'Rätsel')
                for id_,label,desc in PORTALS:
                    puzzle=next(z for z in parse_story_document(story).puzzles if z.id==id_)
                    select(p,'story-puzzle-select',puzzle.title)
                    expect(field('story-puzzle-target-name')).to_have_value('')
                    fill('story-puzzle-target-name',label);fill('story-puzzle-target-description',desc)
                    p.get_by_role('button',name='Rätseländerung prüfen',exact=True).click()
                    expect(field('story-change-report')).to_have_value(re.compile('VORSCHAU'))
                    p.get_by_role('button',name='Geprüfte Änderung jetzt übernehmen',exact=True).click()
                    expect(field('story-change-report')).to_have_value(re.compile('ÜBERNOMMEN'))
                    story=change_puzzle(story,id_,puzzle.title,puzzle.requires,label,desc).story_json
                    raw=compose_story_project(story,raw)
                entrances=out/'01-ausgaenge.studio.json';raw=save(entrances,story,raw)
            open_project(entrances);select_studio_tab(p,'Native Interaktionsabläufe')
            for identity,actor,text in CLUES:
                room(identity.split('|')[0]);select_sequence(identity);speech(text,actor)
                click('native-action-add-selected')
                expect(field('native-project-report')).to_have_value('Interaktionsablauf geändert und validiert')
                expect(field('native-action-steps')).to_have_value(re.compile(re.escape(text)))
                raw=append_selected_sequence_step(raw,identity,'Gesprochene Zeile',actor,None,None,None,160,18,'center',text,text_right=304)
            for name,hotspot,text,guard in FALLBACKS:
                room(name);select(p,'native-hotspot',hotspot);select(p,'native-action-verb','Andere Objektaktionen')
                expect(field('native-action-verb')).to_have_value('Andere Objektaktionen')
                expect(field('native-hotspot')).to_have_value(hotspot)
                speech(text,None);click('native-action-add')
                expect(field('native-project-report')).to_have_value('Interaktionsablauf geändert und validiert')
                raw=append_sequence_step(raw,name,hotspot,OBJECT_FALLBACK_VERB,'Gesprochene Zeile',None,None,None,None,160,18,'center',text,text_right=304)
                select_sequence(guard)
                flag=p.locator('#native-unmatched-fallback input[type=checkbox]')
                expect(flag).to_be_visible();flag.check();click('native-unmatched-fallback-save')
                expect(field('native-project-report')).to_have_value('Interaktionsablauf geändert und validiert')
                expect(flag).to_be_checked()
                raw=set_interaction_fallback(raw,guard,True,interaction_fallback_context(raw,guard))
                p.locator('#native-unmatched-fallback').screenshot(path=str(out/f'{hotspot}-ersatzreaktion.png'))
            authored=out/'02-hinweise.studio.json';raw=save(authored,story,raw)
            assert story==expected_story and parse_document(raw)==parse_document(expected_authored)
            missing=[v for v in voice_targets(raw) if not v.sound_id]
            assert len(missing)==5 and {v.text for v in missing}==wanted_texts
            assert all(original_targets[k]==v for k,v in {v.id:v for v in voice_targets(raw) if v.id in original_targets}.items())
            open_project(authored);select_studio_tab(p,'Native Interaktionsabläufe')
            accordion('studio-role-voice','studio-voice-load')
            for role_label,role in role_choices(raw):
                plan=role_plan(raw,role)
                if not plan:continue
                assert role in ('Ego','SpeakerWitness') and role in models
                select(p,'studio-voice-role',role_label);select(p,'studio-voice-model',models[role]+'.onnx')
                click('studio-voice-load')
                expect(p.locator('#studio-voice-plan-status')).to_contain_text(f'{len(plan)} Zeilen geladen.')
                for j,(_,name,subtitle,_) in enumerate(plan,1):
                    spoken=PRONUNCIATION.get(subtitle)
                    if spoken is None:continue
                    select(p,'studio-voice-line',f'{j}. {name}: {subtitle}')
                    expect(field('studio-voice-spoken')).to_have_value(subtitle)
                    fill('studio-voice-spoken',spoken);click('studio-voice-correct')
                    expect(p.locator('#studio-voice-plan-status')).to_contain_text('Aussprachekorrektur gespeichert.')
                    expect(field('studio-voice-spoken')).to_have_value(spoken)
                click('studio-voice-prepare')
                expect(p.locator('#studio-voice-status')).to_contain_text(f'{len(plan)} Zeilen vorbereitet. Noch nicht zugeordnet.',timeout=240000)
                expect(p.get_by_test_id('waveform-Alle vorbereiteten Aufnahmen').locator('button.play-pause-button')).to_be_enabled()
                p.locator('#studio-role-voice').screenshot(path=str(out/f'hinweise-stimme-{role}.png'))
                click('studio-voice-adopt')
                expect(p.locator('#studio-voice-status')).to_contain_text(f'{len(plan)} Sprachzeilen gespeichert.')
            voiced=out/'03-vertont.studio.json';download(p,'studio-project-save','studio-project-download',voiced)
            vstory,vraw=parse_studio_project(voiced.read_text());assert vstory==story
            vmodel=parse_document(vraw);expected=parse_document(raw)
            targets={v.id:v for v in voice_targets(vraw)}
            assert len(targets)==35 and all(v.sound_id for v in targets.values())
            assert all(targets[k]==v for k,v in original_targets.items())
            assert all(x in vmodel.sound_assets for x in old.sound_assets)
            for actual,planned in zip(vmodel.interaction_sequences,expected.interaction_sequences,strict=True):
                assert replace(actual,steps=planned.steps)==planned
                for a,b in zip(actual.steps,planned.steps,strict=True):
                    if isinstance(b,VoiceLineStep) and not b.sound_id:
                        assert a.sound_id and replace(a,sound_id=b.sound_id,native_mouth_ticks=b.native_mouth_ticks)==b
                    else:assert a==b
            assert replace(vmodel,interaction_sequences=expected.interaction_sequences,sound_assets=expected.sound_assets)==expected
            raw=vraw;open_project(voiced);select_studio_tab(p,'Native Interaktionsabläufe')
            for name in ROOMS:
                room(name);accordion('original-audio','original-audio-load');click('original-audio-load')
                expect(field('original-audio-context')).to_have_value(name)
                sound=name+'Originalmusik';select(p,'original-audio-id',sound)
                wav=assets/(name+'-NeueOriginalmusik.wav');data=wav.read_bytes()
                upload=p.locator('#original-audio-file');clear=upload.get_by_role('button',name='Clear',exact=True)
                if clear.is_visible():clear.click()
                upload.locator('input[type=file]').set_input_files(str(wav))
                expect(upload).to_contain_text(wav.name)
                p.locator('#original-audio-replace input[type=checkbox]').check()
                ticket=review_original_audio(raw,name,sound,data,True)
                click('original-audio-review')
                expect(field('original-audio-summary')).to_have_value(ticket.description)
                expect(p.get_by_test_id('waveform-Tatsächliche native Tonfassung').locator('button.play-pause-button')).to_be_enabled()
                p.locator('#original-audio').screenshot(path=str(out/f'musik-vorschau-{name}.png'))
                click('original-audio-adopt')
                expect(field('native-project-report')).to_have_value(f'Originalton für {name} als {sound} gespeichert.')
                raw=adopt_original_audio(raw,name,sound,data,True,ticket)
            final_raw=save(target,story,raw);actual=parse_document(final_raw)
            assert actual.actors==old.actors and actual.costumes==old.costumes and actual.room_cues==old.room_cues
            for a,b in zip(actual.rooms,old.rooms,strict=True):
                assert a.name==b.name
                assert a.pixels==b.pixels and a.palette==b.palette and a.walkboxes==b.walkboxes
                assert [(h.id,h.label) for h in a.hotspots if h.exit_destination]==[(h.id,PORTAL_LABELS[h.id]) for h in b.hotspots if h.exit_destination]
                assert all(h==k for h,k in zip(a.hotspots,b.hotspots,strict=True) if not k.exit_destination)
            sounds={s.id:s for s in actual.sound_assets}
            assert all(sounds[a.id]==a for a in old.sound_assets if a.id not in {r+'Originalmusik' for r in ROOMS})
            assert all(sounds[id_].voc!=next(a.voc for a in old.sound_assets if a.id==id_) for id_ in (r+'Originalmusik' for r in ROOMS))
            download(p,'native-game-export-button','native-game-export-file',game)
            open_project(target,430);select_studio_tab(p,'Native Interaktionsabläufe')
            mobile_project=out/'mobil.studio.json';mobile=out/'mobil.zip'
            download(p,'studio-project-save','studio-project-download',mobile_project)
            assert mobile_project.read_bytes()==target.read_bytes()
            download(p,'native-game-export-button','native-game-export-file',mobile)
            assert game.read_bytes()==mobile.read_bytes()
            with ZipFile(game) as z:assert parse_document(z.read('project.json').decode())==actual
            report={'passed':True,'source_sha256':SOURCE_SHA,'project_sha256':digest(target),'game_sha256':digest(game),
                    'portal_labels':PORTAL_LABELS,'new_voiced_lines':5,'original_recordings_preserved':30,
                    'new_original_music':{name:digest(assets/(name+'-NeueOriginalmusik.wav')) for name in ROOMS},
                    'desktop_mobile_zip_equal':True,'ordinary_reopen_equal':True,
                    'resumed_prior_browser_checkpoint_sha256':ENTRANCE_CHECKPOINT_SHA if resume_entrances is not None else None}
            (out/'professor-feedback-evidence.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report),flush=True)
        except BaseException:
            if p is not None:p.screenshot(path=str(out/'browser-failure.png'),timeout=20000)
            raise
        finally:browser.close()

if __name__=='__main__':author(*map(Path,sys.argv[1:]))
