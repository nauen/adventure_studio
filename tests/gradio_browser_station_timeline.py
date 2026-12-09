"""Edit camera, actor, tone and hold by clicking the real scene cards."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.scumm_voc_fixture import original_voc_effect
from adventure_studio.studio_sequences import compose_story_project, sequence_choices
from examples.build_station import EXAMPLE, author_project
from station_st06_actor_tone_contract import compare_full_projects

TONE = "AlternateEvacuationSignal"
IDENTITY = "Airlock|EvacuationPanel|Push|var:AirlockOpened|1|==|and|var:EvacuationReady|==|0"


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    source = output / "station-existing.studio.json"
    with TemporaryDirectory() as work:
        source.write_text(author_project(EXAMPLE.read_text(), Path(work)))
    tone = output / "alternate-signal.voc"
    tone.write_bytes(original_voc_effect(frequency=1250, duration_ms=5000))
    _, raw = parse_studio_project(source.read_text())
    label = next(name for name, value in sequence_choices(raw) if value == IDENTITY)
    expect.set_options(timeout=120000)
    with sync_playwright() as pw:
        exe = os.environ.get("ADVENTURE_STUDIO_TEST_CHROME")
        browser = pw.chromium.launch(headless=True, args=["--no-sandbox"],
                                     **({"executable_path": exe} if exe else {"channel": "chrome"}))

        def select(page, element, text):
            dropdown = page.locator("#" + element)
            box = dropdown.locator("input").first
            try:
                expect(box).to_be_visible(timeout=60000)
                if box.input_value() != text:
                    box.click(no_wait_after=True)
                    # Use the visible search field to keep a long list from
                    # hiding the chosen row below the browser scroll viewport.
                    box.fill(text)
                    option = dropdown.get_by_role("option", name=text, exact=True)
                    expect(option).to_be_visible(timeout=60000)
                    option.click(timeout=60000, no_wait_after=True)
                expect(box).to_have_value(text)
            except Exception:
                print(element, dropdown.evaluate("el => el.outerHTML") if dropdown.count() else "missing wrapper",
                      flush=True)
                page.screenshot(path=str(output / f"station-{element}-failure.png"))
                raise

        def open_timeline(project, width, select_scene=True):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(120000)
            page.route("https://fonts.googleapis.com/**", lambda route: route.abort())
            page.route("https://fonts.gstatic.com/**", lambda route: route.abort())
            print(f"Opening Station 7 at {width}px", flush=True)
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(project))
            expect(page.locator("#story-change-report textarea")).to_have_value("Gemeinsames Studio-Projekt geladen")
            name = "Native Interaktionsabläufe"
            tab = page.get_by_role("tab", name=name, exact=True)
            more = page.get_by_role("button", name="More tabs", exact=True)
            try:
                # The stock Gradio nav collapses later tabs on narrow screens.
                expect(tab.or_(more).first).to_be_visible(timeout=60000)
                if tab.is_visible():
                    tab.click(timeout=60000, no_wait_after=True)
                else:
                    more.click(timeout=60000, no_wait_after=True)
                    page.get_by_role("button", name=name, exact=True).click(timeout=60000, no_wait_after=True)
                expect(tab).to_have_attribute("aria-selected", "true", timeout=60000)
            except Exception:
                print(page.get_by_role("tablist").all_text_contents(), flush=True)
                page.screenshot(path=str(output / f"station-navigation-{width}-failure.png"),
                                timeout=20000, animations="disabled")
                raise
            if select_scene:
                select(page, "native-condition-sequence", label)
                print("Station evacuation sequence selected", flush=True)
            return page, page.locator("#native-scene-timeline")

        def edit(page, timeline, cue, kind, before, after, *, number_control=None, value=None, sound=None):
            print(f"Editing cue {cue}: {before} → {after}", flush=True)
            row = timeline.locator(f'li[value="{cue}"]')
            expect(row).to_contain_text(before)
            row.get_by_role("button").click(timeout=90000, no_wait_after=True)
            expect(page.locator("#native-action-step-selection textarea, #native-action-step-selection input")
                   ).to_have_value(f"Airlock / EvacuationPanel / Push / Schritt {cue}")
            kind_box = page.locator("#native-action-kind input").first
            try:
                expect(kind_box).to_have_value(kind, timeout=15000)
            except AssertionError:
                print(f"Actual action input: {kind_box.input_value(timeout=1000)!r}", flush=True)
                page.screenshot(path=str(output / f"station-cue-{cue}-failure.png"),
                                timeout=20000, animations="disabled")
                raise
            if number_control:
                field = page.locator(f"#{number_control} input")
                field.fill(str(value), timeout=90000)
                field.press("Tab")
                expect(field).to_have_value(str(value))
            if sound:
                select(page, "native-action-target", f"Sound: {sound}")
            page.locator("#native-action-replace").click(timeout=90000, no_wait_after=True)
            expect(row).to_contain_text(after)
            expect(row).not_to_contain_text(before)

        def download(page, button, wrapper, path):
            page.locator("#" + button).click(timeout=90000, no_wait_after=True)
            link = page.locator(f"#{wrapper} a[download]").first
            expect(link).to_be_visible(timeout=240000)
            with page.expect_download(timeout=60000) as downloaded:
                link.click(timeout=90000, no_wait_after=True)
            downloaded.value.save_as(str(path))

        def download_project(page, path):
            download(page, "studio-project-save", "studio-project-download", path)


        def export(page, project, name):
            page.get_by_text("Spielbares SCUMM-ZIP erzeugen (experimentell)", exact=True).click(no_wait_after=True)
            page.locator("#studio-scummc-path textarea, #studio-scummc-path input").fill(compiler)
            linked = output / name
            download(page, "native-game-export-button", "native-game-export-file", linked)
            story, raw = parse_studio_project(project.read_text())
            with ZipFile(linked) as bundle:
                assert bundle.read("story.json").decode() == story
                assert parse_document(bundle.read("project.json").decode()) == parse_document(compose_story_project(story, raw))
                return {name: sha256(bundle.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}

        compiler = os.environ.get("ADVENTURE_STUDIO_SCUMMC")
        saved = output / "station-timeline.studio.json"
        page, timeline = open_timeline(source, 1440, select_scene=False)
        select(page, "native-room", "Airlock")
        field = page.get_by_role("textbox", name="Sound-ID", exact=True)
        expect(field).to_be_editable()
        field.fill(TONE)
        page.locator("#native-voc-file input[type=file]").set_input_files(str(tone))
        page.get_by_role("button", name="VOC dem Raum zuweisen").click(timeout=90000, no_wait_after=True)
        expect(page.locator("#native-project-report textarea, #native-project-report input")
               ).to_have_value(re.compile(f"VOC {TONE} für Airlock gespeichert"))
        select(page, "native-condition-sequence", label)
        expect(timeline.get_by_role("button")).to_have_count(21)
        expect(timeline.locator('li[value="9"]')).to_contain_text("Auf Kamera warten")
        # Select a camera card, then inspect an unrelated interaction at
        # the same list position. Returning must reload the scene's own
        # card and draft without changing either sequence.
        alarm = "Service|StatusPanel|Push|var:Alarm|1"
        alarm_label = next(name for name, value in sequence_choices(raw) if value == alarm)
        step_selection = page.locator("#native-action-step-selection textarea, #native-action-step-selection input")
        camera_card = timeline.locator('li[value="8"]').get_by_role("button")
        camera_card.click()
        expect(step_selection).to_have_value("Airlock / EvacuationPanel / Push / Schritt 8")
        select(page, "native-condition-sequence", alarm_label)
        expect(timeline.get_by_role("button")).to_have_count(2)
        expect(step_selection).to_have_value("Service / StatusPanel / Push / Schritt 1")
        expect(camera_card).to_have_count(0)
        select(page, "native-condition-sequence", label)
        expect(timeline.get_by_role("button")).to_have_count(21)
        expect(step_selection).to_have_value("Airlock / EvacuationPanel / Push / Schritt 1")
        edit(page, timeline, 8, "Kamera schwenken", "Kamera zu X=480", "Kamera zu X=472",
             number_control="native-action-x", value=472)
        edit(page, timeline, 12, "Warten", re.compile(r"Warten:\s*6\s*s"), re.compile(r"Warten:\s*9\s*s"),
             number_control="native-action-amount", value=9)
        edit(page, timeline, 4, "Actor laufen lassen", "(504, 132)", "(500, 132)",
             number_control="native-action-x", value=500)
        edit(page, timeline, 2, "Sound starten", "Sound EvacuationSignal: starten",
             f"Sound {TONE}: starten", sound=TONE)
        edit(page, timeline, 6, "Sound stoppen", "Sound EvacuationSignal: stoppen",
             f"Sound {TONE}: stoppen", sound=TONE)
        download_project(page, saved)
        page.close()
        page, timeline = open_timeline(saved, 390)
        expect(timeline.locator("li")).to_have_count(21)
        expect(timeline.locator('li[value="8"]')).to_contain_text("Kamera zu X=472")
        expect(timeline.locator('li[value="12"]')).to_contain_text(re.compile(r"Warten:\s*9\s*s"))
        expect(timeline.locator('li[value="4"]')).to_contain_text("(500, 132)")
        expect(timeline.locator('li[value="2"]')).to_contain_text(TONE)
        expect(timeline.locator('li[value="6"]')).to_contain_text(TONE)
        assert timeline.evaluate("e => e.scrollWidth <= e.clientWidth")
        # Real tap-sized controls, not text styled like buttons.
        assert timeline.get_by_role("button").first.evaluate("e => e.getBoundingClientRect().height >= 44")
        reopened = output / "station-reopened.studio.json"
        download_project(page, reopened)
        compare_full_projects(source, saved, reopened, TONE, tone.read_bytes())
        if compiler:
            hashes = export(page, reopened, "adventure.zip")
            page.close()
            page, _ = open_timeline(source, 1440, select_scene=False)
            control_hashes = export(page, source, "control.zip")
            assert hashes != control_hashes, "The edited camera and hold compiled to the unchanged game"
            (output / "browser-station-timeline.json").write_text(json.dumps({
                "passed": True, "reopened_sha256": sha256(reopened.read_bytes()).hexdigest(),
                "linked_sha256": hashes, "control_sha256": control_hashes,
            }, indent=2) + "\n")
        browser.close()


if __name__ == "__main__":
    run(Path(sys.argv[1]))
