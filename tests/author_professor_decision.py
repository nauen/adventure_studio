"""Actual Professor case through normal reviewed Story scene blocks and local voice roles."""
from pathlib import Path
from dataclasses import replace
from hashlib import sha256
from zipfile import ZipFile
import re, json,sys
from playwright.sync_api import expect,sync_playwright
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_sequences import sequence_choices,sequence_steps
from adventure_studio.studio_scene_block import (build_staging_step,selected_scene,
    prepare_scene_block,describe_block)
from adventure_studio.studio_screen_overlay import SCREEN_OVERLAY_KIND
from adventure_studio.studio_role_voices import role_choices,role_plan,voice_targets
from author_lighthouse_chapter import select
from gradio_browser_v6_costume_preload import download
from studio_browser_tabs import select_studio_tab

SOURCE_SHA="c64bcf4f1edfd3dc1a9b52b4f1feafca393b3a1d7fff54d6445551debe244092"

def make_steps(raw,block,assets):
    doc,scene=selected_scene(raw,block["identity"])
    room=next(r for r in doc.rooms if r.name==scene.room)
    return tuple(build_staging_step(s["kind"],s.get("actor"),None,None,s.get("direction"),s.get("seconds"),
        subtitle=s.get("text"),speech_placement=room.story_subtitles,overlay_path=assets/s["source"] if "source" in s else None,shot_room=room)
        for s in block["steps"])

def author(source,assets,models_path,out):
    assert sha256(source.read_bytes()).hexdigest()==SOURCE_SHA
    manifest=json.loads((assets/"decision-authoring-plan.json").read_text())
    for name,h in manifest["sources"].items():assert sha256((assets/name).read_bytes()).hexdigest()==h
    new_lines={row["text"]:row["spoken"] for block in manifest["blocks"] for row in block["steps"] if row["kind"]=="Gesprochene Zeile"}
    assert len(new_lines)==10
    models=json.loads(models_path.read_text())["roles"]
    story,raw=parse_studio_project(source.read_text());old=parse_document(raw)
    old_targets={x.id:x for x in voice_targets(raw)}
    assert len(old_targets)==20 and all(t.sound_id for t in old_targets.values())
    out.mkdir(parents=True,exist_ok=True)
    path=source;current=raw
    final=out/"der-verschwundene-professor.studio.json";game=out/"der-verschwundene-professor.zip";mobile=out/"mobil.zip"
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
        try:
            open_project(source)
            for block in manifest["blocks"]:
                identity=block["identity"]
                scene=selected_scene(current,identity)[1]
                pos=block["position"]
                label=next(l for l,i in sequence_choices(current) if i==identity)
                steps=make_steps(current,block,assets)
                wanted=prepare_scene_block(current,identity,pos,steps)
                select(p,"native-room",scene.room)
                expect(field("native-workspace-context")).to_have_value(scene.room)
                select(p,"native-condition-sequence",label)
                panel=p.locator("#studio-scene-block")
                if not p.locator("#scene-block-load").is_visible():panel.locator("button").first.press("Enter")
                click("scene-block-load")
                expect(field("scene-block-loaded")).to_have_value(label)
                positions=sequence_steps(current,identity)
                select(p,"scene-block-position",f"{pos+1}. {positions[pos]}" if pos<len(positions) else "Am Ende")
                for i,row in enumerate(block["steps"]):
                    select(p,"scene-block-kind",row["kind"])
                    if row.get("actor"):
                        select(p,"scene-block-actor","Spielfigur (Ego – Sprechzeile)" if row["actor"]=="__ego_speech__" else row["actor"])
                    if row.get("direction"):select(p,"scene-block-direction",{"W":"West","E":"Ost"}[row["direction"]])
                    if "seconds" in row:fill("scene-block-duration",row["seconds"])
                    if row["kind"]=="Gesprochene Zeile":fill("scene-block-subtitle",row["text"])
                    if row["kind"]==SCREEN_OVERLAY_KIND:
                        original=assets/row["source"]
                        p.locator("#scene-block-overlay input[type=file]").set_input_files(str(original))
                        expect(p.locator("#scene-block-overlay")).to_contain_text(original.name)
                    click("scene-block-add")
                    expect(field("scene-block-list")).to_have_value(describe_block(steps[:i+1]))
                    if row["kind"]==SCREEN_OVERLAY_KIND:
                        expect(p.locator("#scene-block-overlay input[type=file]")).to_be_attached()
                click("scene-block-review")
                expect(field("scene-block-status")).to_have_value(f"{len(steps)} Regieschritte geprüft. Noch nicht eingefügt.")
                if block["sequence"]==1:
                    untouched=out/"vor-uebernahme-unveraendert.studio.json"
                    download(p,"studio-project-save","studio-project-download",untouched)
                    assert untouched.read_bytes()==source.read_bytes()
                if any(step["kind"]==SCREEN_OVERLAY_KIND for step in block["steps"]):
                    expect(p.locator("#scene-block-shot-preview img")).to_be_visible()
                    p.locator("#scene-block-shot-preview").screenshot(path=str(out/f"native-einstellung-{block['sequence']}.png"))
                panel.screenshot(path=str(out/f"regieblock-{block['sequence']}.png"))
                click("scene-block-adopt")
                expect(field("scene-block-status")).to_have_value("Regieblock eingefügt. Für einen weiteren Block bitte Interaktion erneut laden.")
                current=wanted.candidate
                print("Normal reviewed original scene adopted:",identity,"steps",len(steps),flush=True)
            staged=out/"professor-regie.studio.json"
            download(p,"studio-project-save","studio-project-download",staged)
            ss,rr=parse_studio_project(staged.read_text())
            assert ss==story and parse_document(rr)==parse_document(current)
            target={x.id:x for x in voice_targets(rr)}
            assert all(target[k]==v for k,v in old_targets.items())
            assert {v.text for v in target.values() if not v.sound_id}==set(new_lines)
            assert len(target)==30
            open_project(staged)
            panel=p.locator("#studio-role-voice");panel.locator("button").first.press("Enter")
            for role_label,role in role_choices(rr):
                plan=role_plan(rr,role)
                if not plan:continue
                assert role in models and all(x[2] in new_lines for x in plan)
                select(p,"studio-voice-role",role_label);select(p,"studio-voice-model",models[role]+".onnx")
                click("studio-voice-load")
                expect(p.locator("#studio-voice-plan-status")).to_contain_text(f"{len(plan)} Zeilen geladen.")
                for j,(_,room,subtitle,_) in enumerate(plan,1):
                    spoken=new_lines[subtitle]
                    if spoken==subtitle:continue
                    select(p,"studio-voice-line",f"{j}. {room}: {subtitle}")
                    fill("studio-voice-spoken",spoken);click("studio-voice-correct")
                    expect(p.locator("#studio-voice-plan-status")).to_contain_text("Aussprachekorrektur gespeichert.")
                click("studio-voice-prepare")
                expect(p.locator("#studio-voice-status")).to_contain_text(f"{len(plan)} Zeilen vorbereitet. Noch nicht zugeordnet.",timeout=240000)
                expect(p.get_by_test_id("waveform-Alle vorbereiteten Aufnahmen").locator("button.play-pause-button")).to_be_enabled()
                panel.screenshot(path=str(out/f"neue-stimmen-{role}.png"))
                click("studio-voice-adopt")
                expect(p.locator("#studio-voice-status")).to_contain_text(f"{len(plan)} Sprachzeilen gespeichert.")
                print("New lines voiced locally; original recordings kept:",role,len(plan),flush=True)
            download(p,"studio-project-save","studio-project-download",final)
            s,n=parse_studio_project(final.read_text());new=parse_document(n);expected=parse_document(rr)
            assert s==story
            voiced={x.id:x for x in voice_targets(n)}
            assert all(voiced[k]==v for k,v in old_targets.items())
            assert len(voiced)==30 and all(t.sound_id for t in voiced.values())
            assert set(v.text for k,v in voiced.items() if k not in old_targets)==set(new_lines)
            assert all(x in new.sound_assets for x in old.sound_assets)
            for actual,planned in zip(new.interaction_sequences,expected.interaction_sequences,strict=True):
                assert replace(actual,steps=planned.steps)==planned
                for a,b in zip(actual.steps,planned.steps,strict=True):
                    if getattr(b,"text",None) in new_lines:
                        assert a.sound_id and replace(a,sound_id=b.sound_id,native_mouth_ticks=b.native_mouth_ticks)==b
                    else:assert a==b
            assert replace(new,interaction_sequences=expected.interaction_sequences,sound_assets=expected.sound_assets)==expected
            download(p,"native-game-export-button","native-game-export-file",game)
            open_project(final,430)
            select(p,"native-room","Labor")
            label=next(l for l,i in sequence_choices(n) if i==manifest["blocks"][-1]["identity"])
            select(p,"native-condition-sequence",label)
            expect(field("native-action-steps")).to_have_value(re.compile("protect-original.png"))
            download(p,"native-game-export-button","native-game-export-file",mobile)
            assert game.read_bytes()==mobile.read_bytes()
            with ZipFile(game) as z:assert parse_document(z.read("project.json").decode())==new
            print("Seven ordinary scene blocks, ten new local recordings, two full-screen original shots, original art/voices/rules unchanged, mobile-identical export.",flush=True)
        except BaseException:
            if p is not None:p.screenshot(path=str(out/"studio-failure.png"),timeout=20000)
            raise
        finally:browser.close()

if __name__=="__main__":author(*map(Path,sys.argv[1:]))
