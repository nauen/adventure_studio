"""Repair actual long native dialogue placement through the ordinary Studio.

The input is the complete, previously Studio-authored voiced/musical project.
Only position changes; keep every recording, actor, cue and game state intact.
"""
from pathlib import Path
from dataclasses import replace
import json, os, re, sys
from zipfile import ZipFile
from playwright.sync_api import expect, sync_playwright
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.scumm_project import parse_document, VoiceLineStep
from adventure_studio.studio_sequences import sequence_steps, sequence_step_fields, replace_sequence_step
from author_lighthouse_chapter import select
from gradio_browser_v6_costume_preload import download
from studio_browser_tabs import select_studio_tab


def author(source,output,assets):
    output.mkdir(parents=True,exist_ok=True)
    story,raw=parse_studio_project(source.read_text())
    original=parse_document(raw)
    expected=raw
    rooms={r.name:r for r in original.rooms}
    rows=json.loads((assets/"story-authoring-manifest.json").read_text())["steps"]
    assert sum(isinstance(step,VoiceLineStep) for seq in original.interaction_sequences for step in seq.steps)==len(rows)==12
    saved=output/"der-verschwundene-professor.studio.json"
    desktop=output/"der-verschwundene-professor.zip"
    mobile=output/"mobil.zip"
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel="chrome",headless=True,args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width,path in ((1440,source),(430,saved)):
            p=browser.new_page(viewport={"width":width,"height":930},accept_downloads=True)
            def field(id_):return p.locator(f"#{id_} :is(input,textarea)").first
            def fill(id_,v):
                f=field(id_);f.fill(str(v));f.press("Tab")
            try:
                p.goto("http://127.0.0.1:7860/",wait_until="domcontentloaded")
                p.locator("#studio-project-file input[type=file]").set_input_files(str(path))
                expect(field("story-change-report")).to_have_value("Gemeinsames Studio-Projekt geladen")
                select_studio_tab(p,"Native Interaktionsabläufe")
                if width==1440:
                    for row in rows:
                        identity=row["identity"]; n=row["step"]; room=identity.split("|")[0]
                        placement=rooms[room].story_subtitles
                        assert placement and placement.alignment=="center"
                        fields=sequence_step_fields(expected,identity,n)
                        assert fields[0]=="Gesprochene Zeile" and fields[3] and fields[8]==row["text"]
                        select(p,"native-room",room)
                        expect(field("native-workspace-context")).to_have_value(room)
                        select(p,"native-condition-sequence",row["label"])
                        select(p,"native-action-step-pick",f"{n+1}. {sequence_steps(expected,identity)[n]}")
                        expect(field("native-action-step-selection")).to_have_value(re.compile(rf" / Schritt {n+1}$"))
                        expect(field("native-action-subtitle")).to_have_value(row["text"])
                        expect(p.get_by_role("radio",name="Bei der Figur",exact=True)).to_be_checked()
                        p.get_by_role("radio",name="Fest, zentriert",exact=True).check()
                        expect(field("native-speech-x")).to_be_visible()
                        fill("native-speech-x",placement.x);fill("native-speech-y",placement.y)
                        fill("native-speech-right",placement.clip_right)
                        p.locator("#native-action-replace").click()
                        expect(field("native-project-report")).to_have_value("Interaktionsablauf geändert und validiert")
                        expect(field("native-action-steps")).to_have_value(re.compile(rf"bei \({placement.x}, {placement.y}\).*{re.escape(row['text'])}"))
                        expected=replace_sequence_step(expected,identity,n,fields[0],fields[1],fields[2],fields[3],fields[4],
                            placement.x,placement.y,placement.alignment,fields[8],text_right=placement.clip_right)
                        print("Positioned real native speech:",identity,n,flush=True)
                    download(p,"studio-project-save","studio-project-download",saved)
                    saved_story,saved_native=parse_studio_project(saved.read_text())
                    assert saved_story==story and parse_document(saved_native)==parse_document(expected)
                    # Compare all saved voice and sound data, plus every
                    # native step except the explicitly edited placement.
                    final=parse_document(saved_native)
                    assert final.sound_assets==original.sound_assets
                    assert final.dialogue_voice_cues==original.dialogue_voice_cues
                    assert len(final.interaction_sequences)==len(original.interaction_sequences)
                    restored=replace(final,interaction_sequences=tuple(
                        replace(got,steps=tuple(replace(g,placement=w.placement)
                            if isinstance(g,VoiceLineStep) else g for g,w in zip(got.steps,want.steps,strict=True)))
                        for got,want in zip(final.interaction_sequences,original.interaction_sequences,strict=True)))
                    assert restored==original
                    p.screenshot(path=str(output/"studio-speech-placement.png"))
                else:
                    # Reopen the real longest line at mobile width.
                    row=max(rows,key=lambda r:len(r["text"]));room=row["identity"].split("|")[0];n=row["step"]
                    select(p,"native-room",room)
                    expect(field("native-workspace-context")).to_have_value(room)
                    select(p,"native-condition-sequence",row["label"])
                    select(p,"native-action-step-pick",f"{n+1}. {sequence_steps(expected,row['identity'])[n]}")
                    expect(p.get_by_role("radio",name="Fest, zentriert",exact=True)).to_be_checked()
                    expect(field("native-speech-x")).to_have_value("160")
                    expect(field("native-speech-y")).to_have_value("18")
                    expect(field("native-speech-right")).to_have_value("304")
                download(p,"native-game-export-button","native-game-export-file",desktop if width==1440 else mobile)
            except Exception:
                p.screenshot(path=str(output/f"speech-placement-{width}-failure.png"))
                raise
            finally:p.context.close()
        browser.close()
    assert desktop.read_bytes()==mobile.read_bytes()
    with ZipFile(desktop) as bundle:
        assert parse_document(bundle.read("project.json").decode())==parse_document(expected)
    print("All 12 native speech positions, 20 identical recordings and four unchanged room tracks verified.",flush=True)

if __name__=="__main__":author(*map(Path,sys.argv[1:]))
