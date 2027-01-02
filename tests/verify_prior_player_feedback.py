"""Bind installed release bytes to actual successful prior native playtests."""
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
from shutil import copyfile
import json, os, sys


def digest(path): return sha256(path.read_bytes()).hexdigest()


def load(path): return json.loads(path.read_text())


def verify(identity, filename, accepted, prior, qualification, project_sha, game_sha):
    p=accepted/f'{filename}.studio.json';z=accepted/f'{filename}.zip'
    manifest={'Leuchtturm':'lighthouse-feedback.json','Professor':'professor-feedback-evidence.json','Station7':'station-feedback.json','Sternzeichen':'sternzeichen-feedback-evidence.json'}[identity]
    for base in (accepted,prior):
        assert digest(base/p.name)==project_sha and digest(base/z.name)==game_sha
    assert (accepted/manifest).read_bytes()==(prior/manifest).read_bytes()
    author=load(prior/manifest)
    assert author['passed'] and author['project_sha256']==project_sha and author['game_sha256']==game_sha and author['desktop_mobile_zip_equal']
    if identity in ('Professor','Sternzeichen'): assert author['ordinary_reopen_equal']
    if identity=='Leuchtturm': assert author['ordinary_mobile_reopen_and_exact_export']
    if identity=='Station7': assert author['native_dual_deck_walkboxes']
    # Compare reports and the actual files extracted by each successful
    # stock ScummVM run to those in the delivered game.
    paths={
        'Leuchtturm':['native-feedback/playtest-feedback-native.json','native/completed.json'],
        'Professor':[f'native/{r}/completed.json' for r in ('archive','photo','notebook')],
        'Station7':['native/completed.json','native/normal/completed.json','native/escape/completed.json'],
        'Sternzeichen':['native/completed.json'],
    }[identity]
    reports={}
    for name in paths:
        report=load(prior/name);assert report['passed'],name
        reports[name]=report
    if identity=='Leuchtturm':
        focused,full=reports[paths[0]],reports[paths[1]]
        assert focused['animated_left_native_pixels']>0 and focused['animated_right_native_pixels']>0 and focused['scrolled_dialogue_origin']>0
        assert focused['all_three_rows_native_clicked'] and focused['transparent_key_native']
        assert full['ending']=='ferry answers' and full['classic_direct_dialogue_choice'] and full['german_voices_heard'] and full['tested_wrong_signal'] and full['portable_signal_clue']
    elif identity=='Professor':
        archive,photo,notebook=(reports[n] for n in paths)
        assert archive['native_save_both_endings'] and set(archive['endings'])=={'publish','protect'}
        assert photo['endings']==['ProtectResearch'] and notebook['endings']==['PublishResearch']
        assert all(r['engine']=='stock ScummVM' and r['original_hero'] and r['both_lab_npcs'] for r in (archive,photo,notebook))
        assert all('unbriefed-decision-blocked:blocked-hint' in r['player_feedback'] and 'one-briefing-blocked:blocked-hint' in r['player_feedback'] for r in (archive,photo,notebook))
        assert 'pass-without-knowledge:blocked-hint' in archive['player_feedback']
        assert 'witness-photo:next-action' in photo['player_feedback'] and 'witness-notebook:next-action' in notebook['player_feedback']
        assert archive['audio']['office_beyond_source_duration'] and all('room:'+r in archive['audio'] for r in ('Office','Archive','Cafe','Labor'))
    elif identity=='Station7':
        both,normal,escape=(reports[n] for n in paths)
        assert both['normal']['passed'] and both['escape']['passed'] and normal['overall_passed'] and escape['overall_passed']
        assert normal['actual_visible_stair_traversal'] and normal['native_ordered_repair_and_inventory'] and normal['actual_power_followup_caption'] and normal['actual_power_followup_voice']
        assert normal['checkpoint_sha256']==escape['checkpoint_sha256'] and normal['final_signature']==escape['final_signature']
        assert normal['native_window_expiry_retry_and_persistence'] and escape['native_window_expiry_retry_and_persistence']
        assert normal['scene_audio_passed'] and escape['scene_audio_passed']
    else:
        report=reports[paths[0]]
        assert report['first_chapter_completed_in_game'] and report['second_chapter_completed_in_game'] and report['third_chapter_completed_in_game']
        assert report['native_restart_inventory_and_rescued_state'] and report['native_save_sha256'] and report['reloaded_key_look_caption_pixels']>80
        assert all(report[k]>100 for k in ('wettersteg-links-animation_painted_pixels_changed','wettersteg-rechts-animation_painted_pixels_changed','funkfenster-animation_painted_pixels_changed','morgenlicht-animation_painted_pixels_changed'))
        assert all(report[k] for k in ('sternplatte-ist-kein-tuerwerkzeug_voice','funkgeraet-ohne-sicherung_voice','archivgang-falsches-werkzeug_voice','sicherung-hinweis_voice','sternplatte-ersetzt-keine-sicherung_voice','native_ending_clean'))
    game_dirs={
        'Leuchtturm':['native-feedback/game','native/game'],
        'Professor':[f'native/{r}/game' for r in ('archive','photo','notebook')],
        'Station7':['native/normal/game','native/escape/game'],
        'Sternzeichen':['native/game'],
    }[identity]
    with ZipFile(z) as archive:
        assert archive.testzip() is None
        tested_files=['tentacle.000','tentacle.001','project.json']+[n for n in ('tentacle.sou','monster.sou') if n in archive.namelist()]
        native_hashes={n:sha256(archive.read(n)).hexdigest() for n in tested_files}
        for folder in game_dirs:
            for name,expected in native_hashes.items():
                assert digest(prior/folder/name)==expected,(folder,name)
    # Actual current normal Studio installed-wheel output must be identical.
    epath=qualification/'release-evidence.json';e=load(epath)
    assert e['source_project_sha256']==project_sha and e['saved_project_sha256']==project_sha
    assert e['source_game_sha256']==game_sha and e['new_game_sha256']==game_sha
    assert e['normal_save_equivalent'] and e['normal_reopen_byte_identical'] and e['desktop_mobile_zip_equal'] and e['previous_zip_equal'] and e['previous_native_files_equal']
    assert digest(qualification/p.name)==project_sha and digest(qualification/z.name)==game_sha
    proof=qualification/'prior-native';proof.mkdir(exist_ok=True)
    copied={}
    for name in [manifest,*paths]:
        dest=proof/name;dest.parent.mkdir(parents=True,exist_ok=True);copyfile(prior/name,dest);copied[name]=digest(dest)
    e['native_qualification']='prior-actual-stock-ScummVM-byte-identical-to-current-installed-export'
    e['prior_native_acceptance']={
        'run_id':int(os.environ['PRIOR_RUN']),'job_id':int(os.environ['PRIOR_JOB']),
        'native_head_sha':os.environ['PRIOR_HEAD'],'game_artifact_id':int(os.environ['PRIOR_GAME_ARTIFACT_ID']),
        'evidence_artifact_id':int(os.environ['PRIOR_EVIDENCE_ARTIFACT_ID']),
        'game_artifact_sha256':os.environ['PRIOR_GAME_ARTIFACT_SHA'],'evidence_artifact_sha256':os.environ['PRIOR_EVIDENCE_ARTIFACT_SHA'],
        'game_sha256':game_sha,'project_sha256':project_sha,'game_file_sha256':native_hashes,
        'actual_passed_reports':copied,'native_game_directories':game_dirs,
    }
    if identity=='Sternzeichen':
        e['native_player_checkpoint_reloaded']=True;e['native_player_save_sha256']=report['native_save_sha256']
    epath.write_text(json.dumps(e,indent=2)+'\n')
    print(f'{identity}: current installed export exactly equals previously played native bytes; verified {len(paths)} successful native reports',flush=True)


if __name__=='__main__':
    identity,filename,accepted,prior,qualification,project_sha,game_sha=sys.argv[1:]
    verify(identity,filename,Path(accepted),Path(prior),Path(qualification),project_sha,game_sha)
