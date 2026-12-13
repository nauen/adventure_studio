"""Import raw PCM in the existing Station 7 authoring flow and link the native VOC."""
import hashlib
import json
from math import pi, sin
import os
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright
from gradio_browser_v6_script_cache import choose_action

from adventure_studio.scumm_project import SoundEffectStep, parse_document
from adventure_studio.scumm_raw_pcm_voc import encode_raw_pcm
from adventure_studio.studio_project import parse_studio_project
from examples.build_station import EXAMPLE, author_project


ROOM, TARGET, SOUND = "Airlock", "EvacuationPanel", "RawSignal"
VERB = "Open"
RATE = 8000
SAMPLES = RATE * 2


def open_project(page, path, *, mobile=False):
    page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
    page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
    expect(page.locator("#story-change-report textarea")).to_have_value(
        "Gemeinsames Studio-Projekt geladen", timeout=60000)
    tab = page.get_by_role("tab", name="Native Interaktionsabläufe", exact=True)
    if mobile:
        page.get_by_role("button", name="More tabs", exact=True).click()
        page.get_by_role("button", name="Native Interaktionsabläufe", exact=True).click()
    else:
        tab.click()
    expect(tab).to_have_attribute("aria-selected", "true")
    expect(page.locator("#native-project-report textarea, #native-project-report input")).to_have_value(
        re.compile("Story, Actors, Costumes und Interaktionen gemeinsam geladen"), timeout=60000)


def mobile_roundtrip(browser, evidence, compiler):
    from gradio_browser_v6_costume_preload import download, select

    page = browser.new_page(viewport={"width": 430, "height": 900}, accept_downloads=True)
    page.set_default_timeout(60000)
    try:
        open_project(page, evidence / "station-raw-pcm.studio.json", mobile=True)
        select(page, "native-condition-sequence", "Airlock / EvacuationPanel / Open [sonst/immer]")
        expect(page.locator("#native-action-steps textarea")).to_have_value(
            "1. Sound RawSignal: starten", timeout=30000)
        target = page.locator("#native-action-target").get_by_role("combobox")
        expect(target).to_have_value(f"Sound: {SOUND}", timeout=30000)
        target.scroll_into_view_if_needed()
        bounds = target.bounding_box()
        assert bounds and 0 <= bounds["x"] < bounds["x"] + bounds["width"] <= 431
        page.get_by_text("Spielbares SCUMM-ZIP erzeugen (experimentell)", exact=True).click()
        page.locator("#studio-scummc-path textarea, #studio-scummc-path input").fill(str(compiler))
        phone = evidence / "adventure-430.zip"
        download(page, "native-game-export-button", "native-game-export-file", phone)
        desktop = evidence / "adventure.zip"
        assert phone.read_bytes() == desktop.read_bytes()
        (evidence / "mobile-raw-pcm.json").write_text(json.dumps({
            "width": 430, "selection": f"Sound: {SOUND}",
            "archive_sha256": hashlib.sha256(phone.read_bytes()).hexdigest(),
        }, indent=2) + "\n")
    except Exception:
        page.screenshot(path=str(evidence / "mobile-raw-pcm-failure.png"), timeout=10000)
        (evidence / "mobile-raw-pcm-aria.txt").write_text(page.locator("body").aria_snapshot())
        raise
    finally:
        page.context.close()


def run(evidence: Path, compiler: Path) -> None:
    evidence.mkdir(parents=True, exist_ok=True)
    samples = bytes(round(128 + 90 * sin(2 * pi * 731 * i / RATE)) for i in range(SAMPLES))
    pcm = evidence / "station-raw-signal.pcm"
    pcm.write_bytes(samples)
    source = evidence / "station-raw-pcm-baseline.studio.json"
    source.write_text(author_project(EXAMPLE.read_text(encoding="utf-8"), evidence / "assets"),
                      encoding="utf-8")
    story, raw = parse_studio_project(source.read_text(encoding="utf-8"))
    before = parse_document(raw)
    native_voc = encode_raw_pcm(samples, RATE).data
    assert not any((s.room, s.hotspot_id, s.verb) == (ROOM, TARGET, VERB)
                   for s in before.interaction_sequences)

    def verify(native):
        after = parse_document(native)
        added, = [asset for asset in after.sound_assets if asset.id == SOUND]
        assert added.room == ROOM and added.voc == native_voc
        assert tuple(s for s in after.sound_assets if s is not added) == before.sound_assets
        cue, = [s for s in after.interaction_sequences if (s.room, s.hotspot_id, s.verb) == (ROOM, TARGET, VERB)]
        assert cue.steps == (SoundEffectStep(SOUND, "start"),)
        assert tuple(s for s in after.interaction_sequences if s is not cue) == before.interaction_sequences
        assert after.rooms == before.rooms

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
        status = page.locator("#native-project-report textarea, #native-project-report input")
        steps = page.locator("#native-action-steps textarea, #native-action-steps input")

        def select(control, label):
            field = page.locator(f"#{control} input")
            if field.input_value() != label:
                field.press("ArrowDown")
                option = page.locator(f"#{control}").get_by_role("option", name=label, exact=True)
                expect(option).to_be_visible(timeout=30000)
                option.click()
            expect(field).to_have_value(label, timeout=30000)


        def download(button, selector, target):
            button.click()
            link = page.locator(f"#{selector} a[download]").first
            expect(link).to_be_visible(timeout=180000)
            with page.expect_download(timeout=60000) as artifact:
                link.click()
            artifact.value.save_as(str(target))

        try:
            open_project(page, source)
            select("native-room", ROOM)
            page.get_by_text("Rohes 8-Bit-Mono-PCM als VOC importieren", exact=True).click()
            page.locator("#native-raw-pcm-file input[type=file]").set_input_files(str(pcm))
            page.locator("#native-raw-pcm-id textarea, #native-raw-pcm-id input").fill(SOUND)
            page.locator("#native-raw-pcm-rate input").fill(str(RATE))
            apply = page.locator("#native-raw-pcm-apply")
            expect(apply).to_be_disabled()
            page.locator("#native-raw-pcm-preview").click()
            expect(page.locator("#native-raw-pcm-info textarea, #native-raw-pcm-info input")).to_have_value(
                re.compile(r"Airlock: RawSignal, 16000 Samples\. Gewählt 8000 Hz, kodiert 8000 Hz"), timeout=30000)
            apply.click()
            expect(status).to_have_value("PCM für Airlock als VOC unter RawSignal gespeichert.", timeout=30000)
            select("native-hotspot", TARGET)
            select("native-action-verb", VERB)
            choose_action(page, "Sound starten")
            select("native-action-target", f"Sound: {SOUND}")
            page.locator("#native-action-add").click()
            expect(steps).to_have_value("1. Sound RawSignal: starten", timeout=30000)
            saved = evidence / "station-raw-pcm.studio.json"
            download(page.locator("#studio-project-save"), "studio-project-download", saved)
            new_story, native = parse_studio_project(saved.read_text(encoding="utf-8"))
            assert new_story == story
            verify(native)
            open_project(page, saved)
            select("native-condition-sequence", "Airlock / EvacuationPanel / Open [sonst/immer]")
            expect(steps).to_have_value("1. Sound RawSignal: starten", timeout=30000)
            page.get_by_text("Spielbares SCUMM-ZIP erzeugen (experimentell)", exact=True).click()
            page.locator("#studio-scummc-path textarea, #studio-scummc-path input").fill(str(compiler))
            linked = evidence / "adventure.zip"
            download(page.locator("#native-game-export-button"), "native-game-export-file", linked)
            with ZipFile(linked) as bundle:
                verify(bundle.read("project.json").decode("utf-8"))
                hashes = {name: hashlib.sha256(bundle.read(name)).hexdigest()
                          for name in ("tentacle.000", "tentacle.001")}
            if os.environ.get("CHECK_MOBILE_ROUNDTRIP") == "1":
                mobile_roundtrip(browser, evidence, compiler)
            (evidence / "browser-raw-pcm.json").write_text(json.dumps(
                {"passed": True, "sound_id": SOUND, "native_hz": RATE,
                 "pcm_sha256": hashlib.sha256(samples).hexdigest(),
                 "voc_sha256": hashlib.sha256(native_voc).hexdigest(), "linked_sha256": hashes}, indent=2) + "\n",
                encoding="utf-8")
        except Exception:
            page.screenshot(path=str(evidence / "browser-raw-pcm-failure.png"), full_page=True)
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    evidence = Path(os.environ["ADVENTURE_STUDIO_RAW_PCM_EVIDENCE"])
    compiler = Path(os.environ["ADVENTURE_STUDIO_SCUMMC"])
    if sys.argv[1:] == ["--reopen-existing"]:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
            try:
                mobile_roundtrip(browser, evidence, compiler)
            finally:
                browser.close()
    else:
        run(evidence, compiler)
