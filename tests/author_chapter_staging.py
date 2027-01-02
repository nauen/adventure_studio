"""Author both actual story milestones, original shots and new voices in ordinary Studio."""
from pathlib import Path
from hashlib import sha256
from dataclasses import replace
from zipfile import ZipFile
import json,sys,re
from playwright.sync_api import expect,sync_playwright
from adventure_studio.studio_project import parse_studio_project,canonical_studio_project
from adventure_studio.scumm_project import parse_document,VoiceLineStep,EndGameStep
from adventure_studio.studio_sequences import (stage_story_reward,story_reward_staging_choices,
    promote_story_finale,sequence_steps,sequence_choices)
from adventure_studio.studio_scene_block import build_staging_step,prepare_scene_block,EGO_SPEAKER
from adventure_studio.studio_screen_overlay import SCREEN_OVERLAY_KIND,ScreenOverlayStep
from adventure_studio.studio_role_voices import voice_targets,role_plan
from author_lighthouse_chapter import select
from gradio_browser_v6_costume_preload import download
from studio_browser_tabs import select_studio_tab

SOURCE_SHA='a33e4f0c21124965223f843a01df779d5ab478ee1c4d19c2b4a22f78431c2ed4'
FIRST='Die Funkzentrale liegt unter der Kuppel. Ich muss ihren Standort durchgeben.'
LAST='Sie sind in Sicherheit. Jetzt darf der Komet weiterziehen.'
MID='Kuppel|DoorLocalAimTelescope|Use|item:ItemStarDisc'
FINAL='SignalRoom|DoorLocalTallichtGoal|Use'

def author(source,assets,out):
    assert sha256(source.read_bytes()).hexdigest()==SOURCE_SHA
    story,raw=parse_studio_project(source.read_text());old=parse_document(raw)
    old_targets={x.id:x for x in voice_targets(raw)}
    out.mkdir(parents=True,exist_ok=True)
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel='chrome',headless=True,args=['--no-sandbox'])
        expect.set_options(timeout=120000);p=None;path=source
        def field(id_):return p.locator(f'#{id_} :is(input,textarea)').first
        def fill(id_,v):
            f=field(id_);f.fill(str(v));f.press('Tab')
        def click(id_):p.locator('#'+id_).click()
        def accordion(id_,control):
            if not p.locator('#'+control).is_visible():p.locator('#'+id_+' button').first.press('Enter')
        def open_project(path,width=1440):
            nonlocal p
            if p is not None:p.context.close()
            p=browser.new_page(viewport={'width':width,'height':930},accept_downloads=True)
            p.goto('http://127.0.0.1:7860/',wait_until='domcontentloaded')
            p.locator('#studio-project-file input[type=file]').set_input_files(str(path))
            expect(field('story-change-report')).to_have_value('Gemeinsames Studio-Projekt geladen')
            select_studio_tab(p,'Native Interaktionsabläufe')
        def save(name):
            nonlocal path,raw
            path=out/(name+'.studio.json')
            download(p,'studio-project-save','studio-project-download',path)
            ss,rr=parse_studio_project(path.read_text())
            assert ss==story and path.read_text()==canonical_studio_project(story,raw),name
            raw=rr
            print('Ordinary Studio checkpoint:',name,sha256(path.read_bytes()).hexdigest(),flush=True)
        def scene_block(identity,shot,seconds,voice=None):
            nonlocal raw
            accordion('studio-scene-block','scene-block-load')
            click('scene-block-load')
            label=next(l for l,k in sequence_choices(raw) if k==identity)
            expect(field('scene-block-loaded')).to_have_value(label)
            steps=sequence_steps(raw,identity)
            select(p,'scene-block-position',f'1. {steps[0]}')
            room=next(r for r in parse_document(raw).rooms if r.name==identity.split('|')[0])
            block=[]
            if voice:
                select(p,'scene-block-kind','Gesprochene Zeile')
                select(p,'scene-block-actor','Spielfigur (Ego – Sprechzeile)')
                fill('scene-block-subtitle',voice);click('scene-block-add')
                expect(field('scene-block-list')).to_have_value(re.compile(re.escape(voice)))
                block.append(build_staging_step('Gesprochene Zeile',EGO_SPEAKER,None,None,None,None,
                                               subtitle=voice,speech_placement=room.story_subtitles))
            select(p,'scene-block-kind',SCREEN_OVERLAY_KIND)
            fill('scene-block-duration',seconds)
            p.locator('#scene-block-overlay input[type=file]').set_input_files(str(assets/shot))
            click('scene-block-add');expect(field('scene-block-list')).to_have_value(re.compile(re.escape(shot)))
            block.append(build_staging_step(SCREEN_OVERLAY_KIND,None,None,None,None,seconds,
                                           overlay_path=assets/shot,shot_room=room))
            click('scene-block-review');expect(field('scene-block-status')).to_have_value(f'{len(block)} Regieschritte geprüft. Noch nicht eingefügt.')
            p.locator('#scene-block-shot-preview').scroll_into_view_if_needed()
            expect(p.locator('#scene-block-shot-preview img')).to_be_visible()
            p.locator('#scene-block-shot-preview').screenshot(path=str(out/(shot+'-vorschau.png')))
            click('scene-block-adopt');expect(field('scene-block-status')).to_have_value(re.compile('Regieblock eingefügt'))
            raw=prepare_scene_block(raw,identity,0,tuple(block)).candidate
        try:
            open_project(source);accordion('native-reward-staging','native-reward-stage-start')
            select(p,'native-reward-stage','Kuppel: Teleskop')
            info=next(l for l,k in story_reward_staging_choices(raw) if k==MID)
            expect(field('native-reward-stage-info')).to_have_value(info)
            assert 'Polaris-Okular' in info and 'Belichtete Sternplatte' in info
            fill('native-reward-stage-line',FIRST);click('native-reward-stage-start')
            expect(field('native-project-report')).to_have_value('Belohnungsregie geladen. Inventarbedingung und Übergabe bleiben erhalten.')
            raw,identity=stage_story_reward(raw,MID,FIRST);assert identity==MID
            save('01-kapitelregie')
            # Reopening and selecting the existing scene must preserve it.
            open_project(path);accordion('native-reward-staging','native-reward-stage-start')
            select(p,'native-reward-stage','Kuppel: Teleskop');expect(field('native-reward-stage-info')).to_have_value(info)
            click('native-reward-stage-start');expect(field('native-project-report')).to_have_value('Belohnungsregie geladen. Inventarbedingung und Übergabe bleiben erhalten.')
            scene_block(MID,'notsignal.png',4);save('02-notsignal')
            open_project(path);click('native-finale-promote');expect(field('native-project-report')).to_have_value('Story-Spielende als Schlussregie übernommen. Spielende bleibt letzter Schritt.')
            raw=promote_story_finale(raw)
            scene_block(FINAL,'rettung.png',5,LAST);save('03-rettungsregie')
            staged=parse_document(raw)
            open_project(path);accordion('studio-role-voice','studio-voice-load')
            plan=role_plan(raw,'Ego');assert {v[2] for v in plan}=={FIRST,LAST},plan
            select(p,'studio-voice-role','Spielfigur (Ego)');select(p,'studio-voice-model','de_DE-ramona-low.onnx')
            click('studio-voice-load');expect(p.locator('#studio-voice-plan-status')).to_contain_text('2 Zeilen geladen.')
            click('studio-voice-prepare');expect(p.locator('#studio-voice-status')).to_contain_text('2 Zeilen vorbereitet. Noch nicht zugeordnet.',timeout=240000)
            expect(p.get_by_test_id('waveform-Alle vorbereiteten Aufnahmen').locator('button.play-pause-button')).to_be_enabled()
            p.locator('#studio-role-voice').screenshot(path=str(out/'neue-stimmen.png'))
            click('studio-voice-adopt');expect(p.locator('#studio-voice-status')).to_contain_text('2 Sprachzeilen gespeichert.')
            final=out/'das-letzte-sternzeichen.studio.json'
            download(p,'studio-project-save','studio-project-download',final)
            ss,n=parse_studio_project(final.read_text());new=parse_document(n);assert ss==story
            voiced={t.id:t for t in voice_targets(n)}
            assert all(voiced[k]==t for k,t in old_targets.items())
            assert len(voiced)==len(old_targets)+2 and all(t.sound_id for t in voiced.values())
            assert all(a in new.sound_assets for a in old.sound_assets)
            assert new.rooms==old.rooms and new.actors==old.actors and new.costumes==old.costumes and new.room_cues==old.room_cues
            assert new.dialogue_animation_cues==old.dialogue_animation_cues and new.dialogue_voice_cues==old.dialogue_voice_cues
            stripped=tuple(replace(s,steps=tuple(replace(x,sound_id=None,native_mouth_ticks=None) if isinstance(x,VoiceLineStep) else x for x in s.steps)) for s in new.interaction_sequences)
            assert replace(new,sound_assets=staged.sound_assets,interaction_sequences=stripped)==staged
            game=out/'das-letzte-sternzeichen.zip';mobile=out/'mobil.zip'
            download(p,'native-game-export-button','native-game-export-file',game)
            open_project(final,430);download(p,'studio-project-save','studio-project-download',out/'mobil.studio.json')
            assert (out/'mobil.studio.json').read_bytes()==final.read_bytes()
            download(p,'native-game-export-button','native-game-export-file',mobile)
            assert game.read_bytes()==mobile.read_bytes()
            with ZipFile(game) as z:assert parse_document(z.read('project.json').decode())==new
            report={'passed':True,'source_sha256':SOURCE_SHA,'project_sha256':sha256(final.read_bytes()).hexdigest(),
                    'game_sha256':sha256(game.read_bytes()).hexdigest(),'desktop_mobile_zip_equal':True,
                    'prior_art_and_puzzle_rules_preserved':True,'two_original_shots':True,'new_voiced_lines':2}
            (out/'chapter-staging-evidence.json').write_text(json.dumps(report,indent=2));print(json.dumps(report),flush=True)
        except BaseException:
            if p is not None:
                try:p.screenshot(path=str(out/'browser-failure.png'),full_page=False,timeout=5000)
                except Exception:pass
            raise
        finally:browser.close()
if __name__=='__main__':author(*(Path(x) for x in sys.argv[1:]))
