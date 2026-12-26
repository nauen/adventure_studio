"""Edit the delivered chapter through the regular Studio authoring surface."""
from pathlib import Path
import re
import sys
import os

from playwright.sync_api import expect, sync_playwright
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project
from gradio_browser_v6_costume_preload import download
from studio_browser_tabs import select_studio_tab

PICKUP = "Die Sicherung ist durch. Mit Draht wird sie heil."
FAILURE = "Damit nicht. Ich brauche Kupferdraht."
CARD_FAILURE = "Damit kann ich die Dienstkarte nicht lesen."
ANSWER = "Gib mir Vaters Schluessel. Ich bringe Tobias sicher nach Hause."


def select(page, field, target):
    box = page.locator(f"#{field} input")
    if box.input_value() != target:
        box.click(no_wait_after=True)
        page.get_by_role("option", name=target, exact=True).click(no_wait_after=True)
        expect(box).to_have_value(target)


def author(source, output):
    output.mkdir(parents=True, exist_ok=True)
    target = output / "das-geheimnis-des-leuchtturms.studio.json"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            **({"executable_path": os.environ["STUDIO_CHROMIUM"]} if os.environ.get("STUDIO_CHROMIUM") else {"channel":"chrome"}),
            headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, path in ((1440, source), (430, target)):
            p = browser.new_page(viewport={"width": width, "height": 930}, accept_downloads=True)
            p.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            p.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            expect(p.locator("#story-change-report textarea")).to_have_value("Gemeinsames Studio-Projekt geladen")
            select_studio_tab(p, "Dialogzeilen")
            p.locator("#story-dialogue-answer-select input").click()
            p.get_by_role("option", name=re.compile("^AskKey:")).click()
            answer = p.locator("#story-dialogue-answer-text textarea, #story-dialogue-answer-text input")
            if width == 1440:
                expect(answer).to_have_value(re.compile("^Gib mir Vaters Schluessel"))
                answer.fill(ANSWER)
                p.locator("#story-dialogue-answer-save").click()
                expect(p.locator("#story-change-report textarea")).to_have_value(re.compile("VORSCHAU", re.S))
                p.get_by_role("button", name="Geprüfte Änderung jetzt übernehmen", exact=True).click()
                expect(p.locator("#story-change-report textarea")).to_have_value(re.compile("ÜBERNOMMEN:", re.S))
            else:
                expect(answer).to_have_value(ANSWER)
            select_studio_tab(p, "Native Interaktionsabläufe")
            if width == 1440:
                p.locator("#native-sync").click()
                expect(p.locator("#native-project-report textarea")).to_have_value(re.compile("Story-Räume übernommen", re.S))
                p.get_by_text("Ganze Rolle vertonen (lokal)", exact=True).click()
                select(p, "studio-voice-role", "Fenna (SpeakerHarborMaster)")
                select(p, "studio-voice-model", "de_DE-eva_k-x_low.onnx")
                p.locator("#studio-voice-replace input").check()
                p.locator("#studio-voice-load").click()
                expect(p.locator("#studio-voice-plan-status")).to_contain_text("15 Zeilen geladen. Vorhandene Stimmen ersetzen.")
                expect(p.locator("#studio-voice-plan").get_by_text("Tobias ist an Bord.", exact=True).first).to_be_visible()
                spoken = p.locator("#studio-voice-spoken textarea")
                expect(spoken).to_have_value("Da. Sie haelt auf Weiss zu.")
                spoken.fill("Da. Sie hält auf Weiß zu.")
                p.locator("#studio-voice-correct").click()
                expect(p.locator("#studio-voice-plan-status")).to_contain_text("Aussprachekorrektur gespeichert")
                expect(p.locator("#studio-voice-plan").get_by_text("Da. Sie hält auf Weiß zu.", exact=True)).to_be_visible()
                p.locator("#studio-voice-prepare").click()
                status = p.locator("#studio-voice-status")
                expect(status).to_contain_text(re.compile("15 Zeilen vorbereitet|Keine Aufnahme erstellt"), timeout=180000)
                expect(status).to_contain_text("15 Zeilen vorbereitet", timeout=1000)
                # Gradio renders its waveform and a separate hidden native player.
                waveform = p.get_by_test_id("waveform-Alle vorbereiteten Aufnahmen")
                expect(waveform).to_be_visible()
                expect(waveform.locator("audio[src]")).to_have_attribute("src", re.compile("^blob:"))
                # WaveSurfer's audio lives in an open shadow root. Its visible
                # duration is updated only when the actual audio has been decoded.
                # Use the normal waveform UI instead of document.querySelector,
                # which cannot reach that player.
                duration = waveform.locator("time#duration")
                expect(duration).to_have_text(re.compile(r"^(?!0:0[01]$)\d+:\d{2}(?::\d{2})?$"))
                expect(waveform.locator("button.play-pause-button")).to_be_enabled()
                p.locator("#studio-role-voice").screenshot(path=str(output / "authors-role-preview.png"))
                p.locator("#studio-voice-adopt").click()
                expect(p.locator("#studio-voice-status")).to_contain_text("15 Sprachzeilen gespeichert")

            select(p, "native-room", "Workshop")
            select(p, "native-hotspot", "BrokenFuse")
            p.get_by_text("Rückmeldungen zu diesem Gegenstand", exact=True).click()
            p.get_by_text("Story-Untertitel im Spielbild", exact=True).click()
            pickup = p.locator("#object-pickup-text textarea")
            miss = p.locator("#object-use-miss-text textarea")
            expect(pickup).to_be_visible(timeout=5000)
            expect(miss).to_be_visible(timeout=5000)
            if width == 1440:
                expect(pickup).to_have_value(re.compile("Die Sicherung ist durch"))
                expect(miss).to_have_value(re.compile("Kupferdraht"))
                pickup.fill(PICKUP)
                miss.fill(FAILURE)
                p.locator("#object-feedback-save").click()
                expect(p.locator("#native-project-report textarea")).to_have_value(re.compile("Objektrückmeldungen gespeichert"))
                alignment = p.locator("#room-story-subtitle-align input")
                expect(alignment).to_have_value("Zentriert")
                p.locator("#room-story-subtitle-y input").fill("20")
                p.locator("#room-story-subtitle-save").click()
                expect(p.locator("#native-project-report textarea")).to_have_value(re.compile("Story-Untertitel gespeichert"))
                expect(pickup).to_have_value(PICKUP)
                expect(miss).to_have_value(FAILURE)
                expect(p.locator("#room-story-subtitle-y input")).to_have_value("20")
                # Custom wrong-item feedback must also work on a decoration
                # with no positive Use rule.
                select(p, "native-hotspot", "MaintenanceCard")
                expect(pickup).to_be_disabled()
                expect(miss).to_have_value("")
                miss.fill(CARD_FAILURE)
                p.locator("#object-feedback-save").click()
                expect(p.locator("#native-project-report textarea")).to_have_value(re.compile("Objektrückmeldungen gespeichert"))
                expect(miss).to_have_value(CARD_FAILURE)
                download(p, "studio-project-save", "studio-project-download", target)
            else:
                # Independently reopen the saved whole project before checking both objects.
                expect(pickup).to_have_value(PICKUP)
                expect(miss).to_have_value(FAILURE)
                expect(p.locator("#room-story-subtitle-y input")).to_have_value("20")
                select(p, "native-hotspot", "MaintenanceCard")
                expect(pickup).to_be_disabled()
                expect(miss).to_have_value(CARD_FAILURE)
            p.screenshot(path=str(output / f"authors-{width}.png"))
            download(p, "native-game-export-button", "native-game-export-file",
                         output / ("das-geheimnis-des-leuchtturms.zip" if width == 1440 else "mobil.zip"))
            p.context.close()
        browser.close()
    old_story, old_native = parse_studio_project(source.read_text())
    new_story, new_native = parse_studio_project(target.read_text())
    from adventure_studio.story_document import parse_story_document
    from adventure_studio.studio_service import change_dialogue_choice
    choice = next(c for c in parse_story_document(old_story).dialogue_choices if c.id == "AskKey")
    assert change_dialogue_choice(old_story, choice.id, ANSWER, choice.next_node_id,
                                  choice.requires_inventory).story_json == new_story
    old, new = parse_document(old_native), parse_document(new_native)
    from dataclasses import replace
    from adventure_studio.studio_sequences import compose_story_project
    expected_sync = parse_document(compose_story_project(new_story, old_native))
    changed_harbor = next(r for r in new.rooms if r.name == "Harbor")
    previous_harbor = next(r for r in old.rooms if r.name == "Harbor")
    before = next(h for h in previous_harbor.hotspots if h.id == "AnswerHarborMaster3")
    after = next(h for h in changed_harbor.hotspots if h.id == before.id)
    assert before.sprite_pixels != after.sprite_pixels and after.description == ANSWER
    expected = replace(expected_sync, rooms=tuple(
        replace(room, story_subtitles=replace(room.story_subtitles, y=20), hotspots=tuple(
            replace(obj, pickup_text=PICKUP, use_miss_text=FAILURE) if obj.id == "BrokenFuse"
            else replace(obj, use_miss_text=CARD_FAILURE) if obj.id == "MaintenanceCard" else obj
            for obj in room.hotspots)) if room.name == "Workshop" else room for room in expected_sync.rooms))
    from adventure_studio.studio_role_voices import voice_targets
    recorded = {t.id:t for t in voice_targets(new_native)}
    before_voices = voice_targets(old_native)
    assert all(recorded[t.id].sound_id.startswith("Speech") for t in before_voices
               if t.role == "SpeakerHarborMaster")
    assert all(recorded[t.id] == t for t in before_voices if t.role != "SpeakerHarborMaster")
    assert all(s in new.sound_assets for s in old.sound_assets)
    # The entire role was re-recorded; only its base bindings and the new VOCs may differ.
    from adventure_studio.scumm_project import canonical_json
    new_cues = {c.line_id: c for c in new.dialogue_voice_cues}
    fenna_dialogue = {t.id for t in before_voices if t.role == "SpeakerHarborMaster" and t.sequence is None}
    expected_cues = tuple(new_cues[c.line_id] if c.line_id in fenna_dialogue else c
                          for c in expected.dialogue_voice_cues)
    fenna_steps = {(t.sequence,t.step) for t in before_voices
                   if t.role == "SpeakerHarborMaster" and t.sequence is not None}
    expected_sequences = tuple(replace(seq, steps=tuple(
        replace(step, sound_id=new.interaction_sequences[i].steps[j].sound_id, native_mouth_ticks=())
        if (i,j) in fenna_steps else step for j,step in enumerate(seq.steps)))
        if any(a==i for a,_ in fenna_steps) else seq
        for i,seq in enumerate(expected.interaction_sequences))
    expected = replace(expected, sound_assets=new.sound_assets,
                       dialogue_voice_cues=expected_cues, interaction_sequences=expected_sequences)
    assert new == expected, "Other room, art, voices, animation or puzzle content changed"
    assert (output/"das-geheimnis-des-leuchtturms.zip").read_bytes() == (output/"mobil.zip").read_bytes()


if __name__ == "__main__":
    author(*map(Path,sys.argv[1:]))
