"""Recover the verified #1093 distribution without rerendering any accepted game.

The 53325612496 wheel and all four Ubuntu installed-Studio qualifications
passed. Only the Mac launcher loopback self-check failed. Verify original
artifact identities, outer bytes, input manifests and completed report bytes;
replace only the launcher and its manifest, and require a new real Mac report.
"""
import hashlib,json,os,subprocess,sys
from pathlib import Path
from shutil import copyfile
from zipfile import ZipFile

RUN=53325612496
WHEEL_SOURCE='498e750cdfc357db155097675e3ece492a161465'
WHEEL_SHA='c4a3ac71a5a54b3e5aa8aefc2f4e0dcaa479861e33bfbb113467083de12e9e81'
OLD_LAUNCHER='2ddab61d7ac298e24d3d368c9bc381b3a56ef597b21a85038e68fda6e898b90a'
NEW_LAUNCHER='cffbb7c574f51d2d533a016e5d63cc48ffa853f3c14e28510c2f4f48c736a29b'
# These are the installed wheel and actual installed-Studio artifact outputs,
# not earlier original-game downloads or later regenerated projects.
INPUTS={
 'wheel':(165144132222,18477175905,'d4e09084eb7ca9f7d58738637941e28a67afaed37aa5abb558b187376b9018bb','Studio Releasekandidat Wheel und Compiler-Setup'),
 'Leuchtturm':(165144357739,18476459793,'0337b0f0ec83a05320af7c1355ba536c36c5378ae780ef19bf93f4a5d0e2bb2b','Release Originalspiel Leuchtturm'),
 'Professor':(165144357744,18477330810,'4ace2fb44f854df52261710a2a8fcb41638a91a3081b025f0a6ddb2ee886d975','Release Originalspiel Professor'),
 'Station7':(165144357686,18476323105,'a7330a828e459de277b1c9c0039e1bbb12d2938b9b96b019b94694d43ed25aaa','Release Originalspiel Station7'),
 'Sternzeichen':(165144357712,18476413577,'fda861c189832eaa45587edfe1161fb035ff747e07559bf1efcc1a90453792f3','Release Originalspiel Sternzeichen'),
}
GAMES={
 'Leuchtturm':('das-geheimnis-des-leuchtturms','112732a5f654f9ebfc6684cfeac43bc45fd6983fcd33ee7a294693f9995d0914','d15d2f3b9b38946e5c93719ccd80435094b2d0d0a8c02eccf0544f53e555242c'),
 'Professor':('der-verschwundene-professor','52319086d2e8c00170110bf78a01434335cc6d608a1879b565dd033ef1222d98','b0a6695e5216c2d7db0340cef97adeaae0f6bf8cdab5e47c27029b6d4c5d6c4f'),
 'Station7':('notfall-station-7','563f5d96468a998198542c7240426a592325fa063520e6106a0a26a956199640','345abf212fa0a761600b828a56efaedf967d0de3752cffb7f3f7da12abb65a00'),
 'Sternzeichen':('das-letzte-sternzeichen','e3a66a7f3a3a903fd117d7f01278c3d9502ed3ce975dc0daa4498fd81dc6ce6b','a5ea55b1a978745476e3a44563ac70947cf8a4ef8c988fac033159b7b34441d4'),
}


def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def load(path): return json.loads(path.read_text())
def dump(path,value): path.write_text(json.dumps(value,indent=2,ensure_ascii=False)+'\n')


def artifact_records():
    return {k:{'run_id':RUN,'job_id':job,'artifact_id':aid,'artifact_sha256':checksum,'name':name} for k,(job,aid,checksum,name) in INPUTS.items()}


def github_get(path):
    return json.loads(subprocess.check_output(['gh','api',f'repos/{os.environ["GITHUB_REPOSITORY"]}/{path}']))


def fetch_input(key,dest,cache):
    job_id,artifact_id,expected,name=INPUTS[key]
    job=github_get(f'actions/jobs/{job_id}')
    a=github_get(f'actions/artifacts/{artifact_id}')
    assert job['id']==job_id and job['run_id']==RUN and job['head_sha']==WHEEL_SOURCE and job['conclusion']=='success'
    assert a['id']==artifact_id and a['name']==name and not a['expired'] and a['digest']=='sha256:'+expected
    assert a['workflow_run']['id']==RUN and a['workflow_run']['head_sha']==WHEEL_SOURCE
    raw=cache/f'{artifact_id}.zip'
    # Curl strips the authorization header on cross-host redirects; never
    # use --location-trusted. The actual downloaded archive must match the
    # pinned outer artifact SHA, not merely metadata or a warning.
    subprocess.run(['curl','-fsSL','--retry','2','--max-time','120','-H',f'Authorization: Bearer {os.environ["GH_TOKEN"]}',
                    '-H','Accept: application/vnd.github+json','-o',str(raw),
                    f'https://api.github.com/repos/{os.environ["GITHUB_REPOSITORY"]}/actions/artifacts/{artifact_id}/zip'],check=True)
    assert digest(raw)==expected,(key,digest(raw),expected)
    with ZipFile(raw) as z:
        assert z.testzip() is None
        assert all(not Path(n).is_absolute() and '..' not in Path(n).parts for n in z.namelist())
        dest.mkdir(parents=True,exist_ok=True);z.extractall(dest)
    print('Exact successful previous artifact verified:',key,artifact_id,expected,flush=True)


def verify_manifest(root,manifest):
    for row in (root/manifest).read_text().splitlines():
        expected,name=row.split(maxsplit=1);p=(root/name).resolve()
        assert p.is_relative_to(root.resolve()) and digest(p)==expected,(manifest,name)


def verify_games(root):
    game_root=root/'Originalspiele'
    assert {p.name for p in game_root.iterdir()}=={'Release Originalspiel '+name for name in GAMES}
    report_hashes={}
    for id_,(filename,project_sha,game_sha) in GAMES.items():
        r=game_root/('Release Originalspiel '+id_);report=r/'release-evidence.json';e=load(report)
        assert e['source_snapshot']==WHEEL_SOURCE and e['wheel_sha256']==WHEEL_SHA
        assert e['normal_save_equivalent'] and e['normal_reopen_byte_identical'] and e['desktop_mobile_zip_equal'] and e['previous_zip_equal'] and e['previous_native_files_equal']
        assert e['native_qualification']=='prior-actual-stock-ScummVM-byte-identical-to-current-installed-export'
        assert e['saved_project_sha256']==project_sha==digest(r/f'{filename}.studio.json')
        assert e['new_game_sha256']==game_sha==digest(r/f'{filename}.zip')
        prior=e['prior_native_acceptance'];assert prior['game_sha256']==game_sha and prior['project_sha256']==project_sha and prior['actual_passed_reports']
        for name,checksum in prior['actual_passed_reports'].items(): assert digest(r/'prior-native'/name)==checksum
        with ZipFile(r/f'{filename}.zip') as z:
            assert z.testzip() is None
            assert all(hashlib.sha256(z.read(name)).hexdigest()==checksum for name,checksum in prior['game_file_sha256'].items())
        report_hashes[id_]=digest(report)
    return report_hashes


def prepare(root):
    input_root=root/'input';games=root/'games';cache=root/'verified-artifacts';cache.mkdir(parents=True,exist_ok=True)
    fetch_input('wheel',input_root,cache)
    for key in GAMES:fetch_input(key,games/'Originalspiele'/INPUTS[key][3],cache)
    verify_manifest(input_root,'SHA256SUMS')
    wheel=next(input_root.glob('*.whl'));assert digest(wheel)==WHEEL_SHA
    assert (input_root/'source-snapshot.txt').read_text().strip()==WHEEL_SOURCE
    assert digest(input_root/'Start-Studio.sh')==OLD_LAUNCHER
    old_manifest=digest(input_root/'SHA256SUMS');old_lines=(input_root/'SHA256SUMS').read_text().splitlines()
    launcher=Path('scripts/start-studio-release.sh');assert digest(launcher)==NEW_LAUNCHER
    subprocess.run(['bash','-n',str(launcher)],check=True)
    copyfile(launcher,input_root/'Start-Studio.sh')
    reports=verify_games(games)
    # Every unchanged file in the exact recovered game artifacts is preserved,
    # including the previous successful native/installed proof reports.
    game_manifest=games/'qualified-games-SHA256SUMS'
    game_manifest.write_text(''.join(f'{digest(p)}  {p.relative_to(games)}\n' for p in sorted((games/'Originalspiele').rglob('*')) if p.is_file()))
    provenance={'wheel_source_snapshot':WHEEL_SOURCE,'wheel_sha256':WHEEL_SHA,
        'original_input_manifest_sha256':old_manifest,'original_launcher_sha256':OLD_LAUNCHER,
        'launcher_source_snapshot':os.environ['GITHUB_SHA'],'corrected_launcher_sha256':NEW_LAUNCHER,
        'qualified_input_artifacts':artifact_records(),'prior_game_release_report_sha256':reports,
        'qualified_games_manifest_sha256':digest(game_manifest),
        'scope':'Only the private loopback launcher and its input manifest changed. Wheel, compiler inputs, games and previous successful game reports are unchanged.'}
    dump(input_root/'launcher-provenance.json',provenance)
    lines=[f'{NEW_LAUNCHER}  Start-Studio.sh' if row.split(maxsplit=1)[1]=='Start-Studio.sh' else row for row in old_lines]
    assert sum(a!=b for a,b in zip(lines,old_lines))==1
    lines.append(f'{digest(input_root/"launcher-provenance.json")}  launcher-provenance.json')
    (input_root/'SHA256SUMS').write_text('\n'.join(lines)+'\n')
    verify_manifest(input_root,'SHA256SUMS');verify_manifest(games,'qualified-games-SHA256SUMS')
    print('Recovered unchanged wheel/games and corrected, hash-bound private-loopback launcher.',flush=True)


def verify(root):
    verify_manifest(root,'SHA256SUMS');verify_manifest(root,'qualified-games-SHA256SUMS')
    prov=load(root/'launcher-provenance.json');assert prov['wheel_source_snapshot']==WHEEL_SOURCE and prov['wheel_sha256']==WHEEL_SHA
    assert prov['launcher_source_snapshot']==os.environ['GITHUB_SHA'] and prov['corrected_launcher_sha256']==NEW_LAUNCHER
    assert prov['qualified_input_artifacts']==artifact_records() and prov['prior_game_release_report_sha256']==verify_games(root)
    assert prov['qualified_games_manifest_sha256']==digest(root/'qualified-games-SHA256SUMS')
    assert digest(root/'Start-Studio.sh')==NEW_LAUNCHER and digest(next(root.glob('*.whl')))==WHEEL_SHA
    assert (root/'source-snapshot.txt').read_text().strip()==WHEEL_SOURCE
    mac=load(root/'Apple-Silicon-Nachweis.json');stern=load(root/'Originalspiele'/'Release Originalspiel Sternzeichen'/'release-evidence.json')
    assert mac['platform']=='macOS 15 Apple Silicon' and mac['mac_authored_edit_reopened_and_exported']
    assert mac['normal_reopen_byte_identical'] and mac['desktop_mobile_zip_equal'] and mac['previous_zip_equal'] and mac['previous_native_files_equal']
    assert mac['source_snapshot']==WHEEL_SOURCE and mac['wheel_sha256']==WHEEL_SHA
    assert mac['launcher_source_snapshot']==prov['launcher_source_snapshot'] and mac['launcher_sha256']==NEW_LAUNCHER
    assert mac['launcher_provenance_sha256']==digest(root/'launcher-provenance.json')
    assert len(mac['managed_compiler_architectures'])==3 and all('arm64' in line and 'Mach-O' in line for line in mac['managed_compiler_architectures'])
    assert stern['native_player_checkpoint_reloaded'] and stern['native_player_save_sha256']
    for key in ('new_game_sha256','new_native_files','saved_project_sha256'):assert mac[key]==stern[key],key
    print('Final common package: same four successful installed/native game outputs, original wheel, verified corrected private launcher and actual Mac author/export proof.',flush=True)


if __name__=='__main__':
    mode,root=sys.argv[1:];{'prepare':prepare,'verify':verify}[mode](Path(root))
