"""Ordinary Studio authoring of ambience, independent NPC acting and local voices."""
from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile
from dataclasses import replace
import re, json, sys
from playwright.sync_api import expect, sync_playwright
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_sequences import (import_room_sound,save_room_cue,edit_room_cue_action,
                                                dialogue_animation_lines,edit_dialogue_animation)
from adventure_studio.studio_room_ambience import prepare_room_ambience
from adventure_studio.studio_role_voices import voice_targets, role_choices, role_plan
from gradio_browser_v6_costume_preload import download
from author_lighthouse_chapter import select
from studio_browser_tabs import select_studio_tab

A,D="ChartArchive","WeatherDeck"
ACTOR="SpeakerJonas"

def author(source,expected_sha,assets,out):
    assert sha256(source.read_bytes()).hexdigest()==expected_sha
    story,raw=parse_studio_project(source.read_text());old=parse_document(raw)
    old_targets={x.id:x for x in voice_targets(raw) if x.sound_id}
    models=json.loads((assets/"piper-models.json").read_text())["roles"]
    storm=assets/"weather-deck-ambience.voc"
    assert sha256(storm.read_bytes()).hexdigest()=="f44987606c4489060ef127575ad823376a10c9f6e52cc488e88b88e4eb0612f4"
    out.mkdir(parents=True,exist_ok=True)
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel="chrome",headless=True,args=["--no-sandbox"])
        expect.set_options(timeout=90000);p=None;path=source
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
        def room(name):
            select(p,"native-room",name)
            expect(field("native-workspace-context")).to_have_value(name)
        def save(name):
            nonlocal path,raw
            path=out/(name+".studio.json")
            download(p,"studio-project-save","studio-project-download",path)
            ss,rr=parse_studio_project(path.read_text())
            assert ss==story and parse_document(rr)==parse_document(raw),name
            raw=rr
            print("Ordinary Studio checkpoint:",name,sha256(path.read_bytes()).hexdigest(),flush=True)
        def ambience(source_room,sound_id,target,suffix,title):
            nonlocal raw
            panel=p.locator("#room-ambience")
            if not p.locator("#room-ambience-load").is_visible():panel.locator("button").first.press("Enter")
            click("room-ambience-load");expect(field("room-ambience-loaded")).to_have_value("Räume und Töne geladen.")
            select(p,"room-ambience-source",f"{source_room}: {sound_id}")
            picker=panel.locator("#room-ambience-targets");picker.get_by_role("combobox").click()
            picker.get_by_role("option",name=target,exact=True).click()
            fill("room-ambience-suffix",suffix);fill("room-ambience-name",title)
            click("room-ambience-review");expect(field("room-ambience-summary")).to_have_value(re.compile(f"{target}: {target+suffix}"))
            panel.screenshot(path=str(out/f"{target}-raumton.png"))
            click("room-ambience-adopt");expect(field("room-ambience-summary")).to_have_value("Raumkulisse gespeichert.")
            raw=prepare_room_ambience(raw,f"{source_room}|{sound_id}",[target],suffix,title,False).project
        try:
            if expected_sha=="a043f5e9aa558f76c060a00f34e5f3e90628bd9eae1693c55fbc0baf212e7f7e":
                # Actual saved, compared ordinary Studio walk cue and both ambiences.
                assert any(c.room==A and c.label=="Jonas geht zur Sternkarte" and len(c.steps)==2 for c in old.room_cues)
                assert any(a.id=="WeatherDeckStorm" and a.room==D and a.voc==storm.read_bytes() for a in old.sound_assets)
            else:
                if expected_sha=="34636542de7da5136d2127b1248f491bcf9c005cce95d1005db3aaf048806cfa":
                    # Resume actual, exact saved archive and storm audio; no regenerated project.
                    assert any(a.id=="ChartArchiveScore" and a.room==A for a in old.sound_assets)
                    assert any(a.id=="WeatherDeckStorm" and a.room==D and a.voc==storm.read_bytes() for a in old.sound_assets)
                else:
                    if expected_sha=="c49b760b39faa949112c187e973d68a15e34194756347d3ab736f85670b981be":
                        assert any(a.id=="ChartArchiveScore" and a.room==A for a in old.sound_assets)
                    else:
                        open_project(source);room(A);ambience("Werkraum","WerkraumScore",A,"Score","Kartenarchiv bei Nacht");save("01-archive-score")
                    open_project(path);room(D);fill("native-voc-id","WeatherDeckStorm")
                    p.locator("#native-voc-file input[type=file]").set_input_files(str(storm))
                    p.get_by_role("button",name="VOC dem Raum zuweisen",exact=True).click()
                    expect(field("native-project-report")).to_have_value(re.compile("VOC WeatherDeckStorm für WeatherDeck gespeichert"))
                    raw=import_room_sound(raw,D,"WeatherDeckStorm",str(storm))
                    ambience(D,"WeatherDeckStorm",D,"Storm","Sturm auf dem Wettersteg");save("02-outside-ambience")
                open_project(path);room(A)
                panel=p.locator("#room-cue-editor")
                panel.get_by_role("button",name="Neuer Ablauf",exact=True).click()
                expect(field("room-cue-name")).to_have_value("")
                fill("room-cue-name","Jonas geht zur Sternkarte")
                p.locator("#room-cue-trigger").get_by_role("radio",name="Beim Betreten").check()
                click("room-cue-save");expect(field("room-cue-status")).to_have_value("Hintergrundablauf gespeichert.")
                raw,cid=save_room_cue(raw,A,None,"Jonas geht zur Sternkarte",start_on_entry=True)
                select(p,"room-cue-action","Actor laufen lassen")
                select(p,"room-cue-target","Jonas (SpeakerJonas)")
                fill("room-cue-extra-value",208)
                yy=panel.get_by_label("Ziel Y im Raum",exact=True);yy.fill("132");yy.press("Tab")
                click("room-cue-add");expect(field("room-cue-status")).to_have_value("Aktionen gespeichert: 1 Schritt.")
                raw=edit_room_cue_action(raw,A,cid,"steps","append",kind="Actor laufen lassen",target_id=ACTOR,x=208,y=132)
                select(p,"room-cue-action","Auf Actor warten")
                select(p,"room-cue-target","Jonas (SpeakerJonas)")
                click("room-cue-add");expect(field("room-cue-status")).to_have_value("Aktionen gespeichert: 2 Schritte.")
                raw=edit_room_cue_action(raw,A,cid,"steps","append",kind="Auf Actor warten",target_id=ACTOR)
                save("03-jonas-walk")
                field("room-cue-status").scroll_into_view_if_needed()
                p.screenshot(path=str(out/"jonas-native-laufregie.png"))
            open_project(path);room(A)
            matching=[(label,line) for label,line in dialogue_animation_lines(raw) if "SpeakerJonas" in label and "Zwei Striche" in label]
            assert len(matching)==1,matching
            label,line=matching[0]
            select(p,"native-dialogue-line",label)
            select(p,"native-dialogue-animation","gesture")
            p.get_by_role("button",name="Sprechanimation zuweisen",exact=True).click()
            expect(field("native-project-report")).to_have_value(re.compile("Interaktionsablauf geändert und validiert|Sprechanimation.*gespeichert"))
            raw=edit_dialogue_animation(raw,line,"gesture",True)
            save("04-jonas-handover")
            staged=parse_document(raw)
            open_project(path);panel=p.locator("#studio-role-voice");panel.locator("button").first.press("Enter")
            for role_label,role in role_choices(raw):
                plan=role_plan(raw,role)
                if not plan:continue
                assert role in models,(role,models,plan)
                select(p,"studio-voice-role",role_label);select(p,"studio-voice-model",models[role]+".onnx")
                click("studio-voice-load")
                expect(p.locator("#studio-voice-plan-status")).to_contain_text(f"{len(plan)} Zeilen geladen.")
                for j,(_,name,subtitle,_) in enumerate(plan,1):
                    spoken=subtitle.replace("Registriergeraet","Registriergerät").replace("koennte","könnte").replace("fuer","für").replace("laesst","lässt").replace("ueber","über").replace("oeffnen","öffnen")
                    if spoken!=subtitle:
                        select(p,"studio-voice-line",f"{j}. {name}: {subtitle}")
                        fill("studio-voice-spoken",spoken);click("studio-voice-correct")
                        expect(p.locator("#studio-voice-plan-status")).to_contain_text("Aussprachekorrektur gespeichert.")
                click("studio-voice-prepare")
                expect(p.locator("#studio-voice-status")).to_contain_text(f"{len(plan)} Zeilen vorbereitet. Noch nicht zugeordnet.",timeout=240000)
                expect(p.get_by_test_id("waveform-Alle vorbereiteten Aufnahmen").locator("button.play-pause-button")).to_be_enabled()
                panel.screenshot(path=str(out/f"neue-stimmen-{role}.png"))
                click("studio-voice-adopt")
                expect(p.locator("#studio-voice-status")).to_contain_text(f"{len(plan)} Sprachzeilen gespeichert.")
                print("New lines voiced locally:",role,len(plan),flush=True)
            final=out/"das-letzte-sternzeichen.studio.json"
            download(p,"studio-project-save","studio-project-download",final)
            ss,n=parse_studio_project(final.read_text());new=parse_document(n)
            assert ss==story
            voiced={x.id:x for x in voice_targets(n)}
            assert all(voiced[k]==v for k,v in old_targets.items())
            assert all(t.sound_id for t in voiced.values()) and len(voiced)>len(old_targets)
            assert all(x in new.sound_assets for x in staged.sound_assets)
            assert replace(new,sound_assets=staged.sound_assets,dialogue_voice_cues=staged.dialogue_voice_cues)==staged
            game=out/"das-letzte-sternzeichen.zip";mobile=out/"mobil.zip"
            download(p,"native-game-export-button","native-game-export-file",game)
            open_project(final,430)
            download(p,"native-game-export-button","native-game-export-file",mobile)
            assert game.read_bytes()==mobile.read_bytes()
            with ZipFile(game) as z:assert parse_document(z.read("project.json").decode())==new
            print("Original indoor score, outdoor storm, native Jonas motion/gesture, all local dialogue roles, save/reopen and byte-identical desktop/mobile export.",len(voiced),flush=True)
        except BaseException:
            if p is not None:p.screenshot(path=str(out/"studio-failure.png"),timeout=20000)
            raise
        finally:browser.close()

if __name__=="__main__":author(Path(sys.argv[1]),sys.argv[2],Path(sys.argv[3]),Path(sys.argv[4]))