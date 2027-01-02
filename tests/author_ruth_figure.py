"""Ordinary Studio: design Ruth from the selected role, then stage and voice her."""
from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile
from dataclasses import replace
import json,re,sys
from playwright.sync_api import expect,sync_playwright
from adventure_studio.studio_project import parse_studio_project,canonical_studio_project
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_ai_review import start_review,choices,check_selection
from adventure_studio.studio_sequences import compose_story_project,save_room_cue,edit_room_cue_action,dialogue_animation_lines,edit_dialogue_animation
from adventure_studio.studio_hero_sheet import prepare_hero_sheet
from adventure_studio.studio_actors import move_actor,set_actor_talk_target
from adventure_studio.studio_role_voices import voice_targets, role_choices, role_plan
from author_lighthouse_chapter import select
from gradio_browser_v6_costume_preload import download
from studio_browser_tabs import select_studio_tab

SOURCE_SHA="b1ba101fa30607ea197511f22a1d93acc38b845cdb4471a305aefc93618b6000"
A,M="ChartArchive","MeridianChamber"
ACTOR,COSTUME="SpeakerRuth","RuthOriginal"

def author(source,assets,out,calls,resume=None):
    assert sha256(source.read_bytes()).hexdigest()==SOURCE_SHA
    story,raw=parse_studio_project(source.read_text());old=parse_document(raw)
    old_targets={x.id:x for x in voice_targets(raw) if x.sound_id}
    models=json.loads((assets/"piper-models.json").read_text())["roles"]
    outline=(assets/"ruth-outline.json").read_text()
    draft,_=start_review(story,outline)
    labels=choices(draft)
    checked=check_selection(story,draft,[key for label,key in labels])
    new_story=checked.proposal.edit.story_json
    new_raw=compose_story_project(new_story,raw)
    out.mkdir(parents=True,exist_ok=True)
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel="chrome",headless=True,args=["--no-sandbox"])
        expect.set_options(timeout=120000);p=None;current=None;path=source
        def field(id_):return p.locator(f"#{id_} :is(input,textarea)").first
        def fill(id_,v):
            f=field(id_);f.fill(str(v));f.press("Tab")
        def click(id_):p.locator("#"+id_).click()
        def accordion(id_,control):
            if not p.locator("#"+control).is_visible():p.locator("#"+id_+" button").first.press("Enter")
        def open_project(path,width=1440):
            nonlocal p,current
            if p is not None:p.context.close()
            p=browser.new_page(viewport={"width":width,"height":930},accept_downloads=True)
            p.goto("http://127.0.0.1:7860/",wait_until="domcontentloaded")
            p.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            expect(field("story-change-report")).to_have_value("Gemeinsames Studio-Projekt geladen")
            current=None
        def room(name):
            nonlocal current
            if current!=name:select(p,"native-room",name);current=name
            expect(field("native-workspace-context")).to_have_value(name)
        def save(name):
            nonlocal path,raw
            path=out/(name+".studio.json")
            download(p,"studio-project-save","studio-project-download",path)
            ss,rr=parse_studio_project(path.read_text())
            expected=canonical_studio_project(story,raw)
            assert ss==story and path.read_text()==expected,name
            raw=rr
            print("Ordinary Studio checkpoint:",name,sha256(path.read_bytes()).hexdigest(),flush=True)
        try:
            if resume is not None:
                # The prior ordinary UI authored and saved these exact drafts and the actor's position.
                # Preserve the passed provider work; compare each saved document against the same rules.
                hashes={"ruth-story.studio.json":"cd0abd8da9f7d10e349a55a416e231b413aa6cf4ec2698212c87b8a945ffd528",
                        "provider-draft-not-applied.studio.json":"cd0abd8da9f7d10e349a55a416e231b413aa6cf4ec2698212c87b8a945ffd528",
                        "ruth-original-figure.studio.json":"8f4cba490896179618af31dcf658ee6217ccd39914107f8b99617dc3027500eb",
                        "ruth-actor-position.studio.json":"870befa359d620146e49b400e63870c6de07385a24391c58eb7e1b08e9641e00"}
                for name,digest in hashes.items():
                    assert sha256((resume/name).read_bytes()).hexdigest()==digest,name
                story,raw=new_story,new_raw
                assert (resume/"ruth-story.studio.json").read_text()==canonical_studio_project(story,raw)
                sf,rf=parse_studio_project((resume/"ruth-original-figure.studio.json").read_text())
                assert sf==story
                receipt=dict(next(c for c in parse_document(rf).costumes if c.name==COSTUME).source_sheets)
                wo,so=receipt["walk"],receipt["speech"]
                walk=(assets/"ruth-walk.png").read_bytes();talk=(assets/"ruth-talk.png").read_bytes()
                want=prepare_hero_sheet(raw,COSTUME,walk,talk,30,44,create_new=True,gesture_column=True,actor_id=ACTOR,
                                        source_sheets=(("walk",wo),("speech",so)))
                assert (resume/"ruth-original-figure.studio.json").read_text()==canonical_studio_project(story,want.project)
                raw=set_actor_talk_target(move_actor(want.project,ACTOR,M,292,132,"W"),ACTOR,M,"Ruth")
                path=resume/"ruth-actor-position.studio.json"
                assert path.read_text()==canonical_studio_project(story,raw)
                for name in (*hashes,"ruth-native-bewegung.png","provider-calls.jsonl"):
                    (out/name).write_bytes((resume/name).read_bytes())
                print("Verified exact saved Studio provider/figure/placement/dialogue checkpoints from 53246185157",flush=True)
            else:
                open_project(source)
                select_studio_tab(p,"KI-Story-Regie")
                p.get_by_text("Für andere KI-Anbieter: JSON-Operationen importieren",exact=True).click()
                p.get_by_role("textbox",name="Deklarative Operations-JSON").fill(outline)
                p.get_by_role("button",name="JSON-Vorschlag deterministisch prüfen").click()
                result=p.locator("#story-ai-result textarea")
                expect(result).to_have_value(re.compile("Noch nichts übernommen"))
                for label,key in labels:p.locator("#story-ai-selection").get_by_role("checkbox",name=label,exact=True).check()
                p.get_by_role("button",name="Auswahl prüfen",exact=True).click()
                expect(result).to_have_value(re.compile("NOCH NICHT ÜBERNOMMEN"))
                p.get_by_role("button",name="Geprüfte Auswahl übernehmen").click()
                expect(result).to_have_value("Auswahl übernommen.")
                select_studio_tab(p,"Native Interaktionsabläufe");click("native-sync")
                expect(field("native-project-report")).to_have_value(re.compile("Story-Räume übernommen"))
                story,raw=new_story,new_raw;save("ruth-story")
                open_project(path);select_studio_tab(p,"Native Interaktionsabläufe")

                room(M);accordion("hero-sheet","hero-sheet-load")
                p.locator("#hero-sheet-new input[type=checkbox]").check()
                fill("hero-sheet-new-name",COSTUME)
                select(p,"hero-sheet-new-target","Ruth (MeridianChamber)")
                click("hero-sheet-load");expect(field("hero-sheet-context")).to_have_value(f"{COSTUME} → {ACTOR}")
                p.locator("#hero-sheet-gesture input[type=checkbox]").check()
                accordion("hero-image-brief","hero-image-prepare")
                fill("hero-image-design","Ruth, Vaters Optikerin. Wollbrauner Mantel, petrolfarbener Schal, brauner Dutt; klare eigenständige Pixel-Art.")
                click("hero-image-prepare")
                expect(field("hero-image-walk-brief")).to_have_value(re.compile("RuthOriginal"))
                expect(field("hero-image-speech-brief")).to_have_value(re.compile("Signalpose"))
                p.locator("#hero-image-walk-confirm input[type=checkbox]").check()
                click("hero-image-walk-generate")
                expect(field("hero-image-status")).to_have_value(re.compile("Laufbogen erzeugt"))
                walk=(assets/"ruth-walk.png").read_bytes()
                talk=(assets/"ruth-talk.png").read_bytes()
                wo=field("hero-image-walk-origin").input_value()
                assert "kein Liveaufruf" in wo and wo.endswith(sha256(walk).hexdigest())
                p.locator("#hero-image-reference").scroll_into_view_if_needed()
                expect(p.locator("#hero-image-reference img")).to_be_visible()
                p.locator("#hero-image-speech-confirm input[type=checkbox]").check()
                click("hero-image-speech-generate")
                expect(field("hero-image-status")).to_have_value(re.compile("Beide Bildbögen bereit"))
                so=field("hero-image-speech-origin").input_value()
                assert "kein Liveaufruf" in so and so.endswith(sha256(talk).hexdigest()) and sha256(walk).hexdigest() in so
                download(p,"studio-project-save","studio-project-download",out/"provider-draft-not-applied.studio.json")
                assert (out/"provider-draft-not-applied.studio.json").read_text()==canonical_studio_project(story,raw)
                want=prepare_hero_sheet(raw,COSTUME,walk,talk,30,44,create_new=True,gesture_column=True,actor_id=ACTOR,
                                        source_sheets=(("walk",wo),("speech",so)))
                click("hero-sheet-review")
                expect(field("hero-sheet-summary")).to_have_value(f"28 Posen · vier Richtungen · {want.colors} deckende native Farben. Noch nicht übernommen.")
                p.locator("#hero-sheet-preview").screenshot(path=str(out/"ruth-native-bewegung.png"))
                click("hero-sheet-adopt");expect(field("hero-sheet-summary")).to_have_value("Nebenfigur übernommen.")
                raw=want.project;save("ruth-original-figure")
                open_project(path);select_studio_tab(p,"Native Interaktionsabläufe");room(M)
                select(p,"native-placement-actor",ACTOR)
                select(p,"native-placement-room",M)
                fill("native-placement-x",292);fill("native-placement-y",132);select(p,"native-placement-direction","W")
                click("native-placement-save");expect(field("native-project-report")).to_have_value("Actor-/Costume-Daten geändert und validiert")
                raw=move_actor(raw,ACTOR,M,292,132,"W")
                save("ruth-placement-only")
                # A fresh load avoids selecting a dialog against the prior actor-placement refresh
                # and gives this distinct edit its own post-click completion status.
                open_project(path);select_studio_tab(p,"Native Interaktionsabläufe");room(M)
                select(p,"native-hotspot","Ruth");select(p,"native-action-actor",ACTOR)
                expect(field("native-project-report")).not_to_have_value("Actor-/Costume-Daten geändert und validiert")
                click("native-actor-talk-save");expect(field("native-project-report")).to_have_value("Actor-/Costume-Daten geändert und validiert")
                raw=set_actor_talk_target(raw,ACTOR,M,"Ruth")
                save("ruth-actor-position")
            open_project(path);select_studio_tab(p,"Native Interaktionsabläufe");room(M)
            panel=p.locator("#room-cue-editor")
            panel.get_by_role("button",name="Neuer Ablauf",exact=True).click()
            expect(field("room-cue-status")).to_have_value("Neuer Ablauf bereit.")
            expect(field("room-cue-name")).to_have_value("")
            fill("room-cue-name","Ruth tritt aus dem Instrumentengang")
            p.locator("#room-cue-trigger").get_by_role("radio",name="Beim Betreten").check()
            expect(field("room-cue-name")).to_have_value("Ruth tritt aus dem Instrumentengang")
            click("room-cue-save");expect(field("room-cue-status")).to_have_value("Hintergrundablauf gespeichert.")
            raw,cid=save_room_cue(raw,M,None,"Ruth tritt aus dem Instrumentengang",start_on_entry=True)
            select(p,"room-cue-action","Actor laufen lassen")
            select(p,"room-cue-target","Ruth (SpeakerRuth)")
            fill("room-cue-extra-value",208)
            yy=panel.get_by_label("Ziel Y im Raum",exact=True);yy.fill("132");yy.press("Tab")
            click("room-cue-add");expect(field("room-cue-status")).to_have_value("Aktionen gespeichert: 1 Schritt.")
            raw=edit_room_cue_action(raw,M,cid,"steps","append",kind="Actor laufen lassen",target_id=ACTOR,x=208,y=132)
            select(p,"room-cue-action","Auf Actor warten")
            select(p,"room-cue-target","Ruth (SpeakerRuth)")
            click("room-cue-add");expect(field("room-cue-status")).to_have_value("Aktionen gespeichert: 2 Schritte.")
            raw=edit_room_cue_action(raw,M,cid,"steps","append",kind="Auf Actor warten",target_id=ACTOR)
            save("03-ruth-walk")
            field("room-cue-status").scroll_into_view_if_needed()
            p.screenshot(path=str(out/"ruth-native-laufregie.png"))
            open_project(path);select_studio_tab(p,"Native Interaktionsabläufe");room(M)
            matching=[(label,line) for label,line in dialogue_animation_lines(raw) if "SpeakerRuth" in label and "Genau das brauchen wir" in label]
            assert len(matching)==1,matching
            label,line=matching[0]
            select(p,"native-dialogue-line",label)
            select(p,"native-dialogue-animation","gesture")
            p.get_by_role("button",name="Sprechanimation zuweisen",exact=True).click()
            expect(field("native-project-report")).to_have_value(re.compile("Interaktionsablauf geändert und validiert|Sprechanimation.*gespeichert"))
            raw=edit_dialogue_animation(raw,line,"gesture",True)
            save("04-ruth-handover")
            staged=parse_document(raw)
            open_project(path);select_studio_tab(p,"Native Interaktionsabläufe");panel=p.locator("#studio-role-voice");panel.locator("button").first.press("Enter")
            for role_label,role in role_choices(raw):
                plan=role_plan(raw,role)
                if not plan:continue
                assert role in models,(role,models,plan)
                select(p,"studio-voice-role",role_label);select(p,"studio-voice-model",models[role]+".onnx")
                click("studio-voice-load")
                expect(p.locator("#studio-voice-plan-status")).to_contain_text(f"{len(plan)} Zeilen geladen.")
                for j,(_,name,subtitle,_) in enumerate(plan,1):
                    spoken=subtitle.replace("koennen","können").replace("huetet","hütet").replace("fuer","für").replace("koennte","könnte").replace("fuer","für").replace("laesst","lässt").replace("ueber","über").replace("oeffnen","öffnen")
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
            open_project(final,430);select_studio_tab(p,"Native Interaktionsabläufe")
            download(p,"native-game-export-button","native-game-export-file",mobile)
            assert game.read_bytes()==mobile.read_bytes()
            with ZipFile(game) as z:assert parse_document(z.read("project.json").decode())==new

            assert all(a in new.actors for a in old.actors) and all(c in new.costumes for c in old.costumes)
            assert all(c in new.room_cues for c in old.room_cues)
            assert all(r.pixels==next(s for s in new.rooms if s.name==r.name).pixels for r in old.rooms)
            assert next(c for c in new.costumes if c.name==COSTUME).source_sheets==(("walk",wo),("speech",so))
            logs=[json.loads(line) for line in calls.read_text().splitlines()]
            assert [x["identity"] for x in logs]==["walk","speech"] and logs[1]["reference_sha256"]==sha256(walk).hexdigest()
            report={"passed":True,"project_sha256":sha256(final.read_bytes()).hexdigest(),"game_sha256":sha256(game.read_bytes()).hexdigest(),
                    "source_sha256":SOURCE_SHA,"provider_calls":logs,"live_provider":False,"desktop_mobile_zip_equal":True,
                    "prior_assets_preserved":True,"new_voice_lines":len(voiced)-len(old_targets),"native_poses":28}
            (out/"ruth-evidence.json").write_text(json.dumps(report,indent=2)+"\n")
            print(json.dumps(report),flush=True)
        except BaseException:
            if p is not None:p.screenshot(path=str(out/"ruth-browser-failure.png"),timeout=20000)
            raise
        finally:browser.close()

if __name__=="__main__":
    author(*map(Path,sys.argv[1:]))


