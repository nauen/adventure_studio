"""Re-use an inspector download as one ordinary room sound, then play the exact export."""
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_export_inspection import inspect_export
from adventure_studio.scumm_native_soun import scummvm_sound_resource, unpack_linked_sound
from adventure_studio.scumm_project import SoundEffectStep, parse_document
from adventure_studio.scumm_station_device_probe import ROOM, SOUND, TARGET, VERB
from adventure_studio.studio_project import parse_studio_project
from gradio_browser_v6_costume_preload import download, select
from gradio_browser_v6_export_audio_recovery import SOURCE_SHA

REUSED = "RecoveredConsoleSignal"
IDENTITY = f"{ROOM} / {TARGET} / {VERB} [sonst/immer]"
EXPECTED = f"1. Sound {REUSED}: starten"


def run(reference, evidence, compiler):
    evidence.mkdir(parents=True, exist_ok=True)
    assert sha256(reference.read_bytes()).hexdigest() == SOURCE_SHA
    source = evidence / "known-export.zip"
    initial = evidence / "initial.studio.json"
    saved = evidence / "reused.studio.json"
    block = evidence / "recovered.soun"
    with ZipFile(reference) as proof:
        source.write_bytes(proof.read("adventure.zip"))
        initial.write_bytes(proof.read("station-device-sound.studio.json"))
    story, raw = parse_studio_project(initial.read_text())
    before = parse_document(raw)
    prior = next(a for a in before.device_sound_assets if a.id == SOUND)
    original = next(a.data for a in inspect_export(source) if a.key == "room-3/SOUN-1")

    def verify(raw):
        doc = parse_document(raw)
        reused, = [a for a in doc.device_sound_assets if a.id == REUSED]
        assert reused == replace(prior, id=REUSED)
        assert reused.soun == prior.soun
        cue, = [s for s in doc.interaction_sequences if
                (s.room, s.hotspot_id, s.verb) == (ROOM, TARGET, VERB)]
        assert cue.steps == (SoundEffectStep(REUSED, "start"),)
        assert replace(doc, device_sound_assets=tuple(a for a in doc.device_sound_assets if a is not reused),
                       interaction_sequences=tuple(replace(s, steps=(SoundEffectStep(SOUND, "start"),))
                                                   if s is cue else s for s in doc.interaction_sequences)) == before
        return reused

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width in (1440, 430):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())

            def field(selector):
                return page.locator(f"#{selector} :is(input,textarea)").first

            def visit(project):
                page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
                page.locator("#studio-project-file input[type=file]").set_input_files(str(project))
                expect(field("story-change-report")).to_have_value("Gemeinsames Studio-Projekt geladen")
                native = page.get_by_role("tab", name="Native Interaktionsabläufe", exact=True)
                more = page.get_by_role("button", name="More tabs", exact=True)
                expect(native.or_(more).first).to_be_visible()
                if native.is_visible():
                    native.click()
                else:
                    more.click()
                    page.get_by_role("button", name="Native Interaktionsabläufe", exact=True).click()
                expect(native).to_have_attribute("aria-selected", "true")

            try:
                if width == 1440:
                    visit(initial)
                    page.locator("#native-export-inspect-source input[type=file]").set_input_files(str(source))
                    page.locator("#native-export-inspect").click()
                    expect(field("native-export-inspect-status")).to_have_value(re.compile(r"\d+ Räume, \d+ Ressourcen\."))
                    select(page, "native-export-inspect-kind", "SOUN")
                    select(page, "native-export-inspect-entry", "Raum 3 · SOUN · ID 1")
                    download(page, "native-export-inspect-one", "native-export-inspect-download", block)
                    assert block.read_bytes() == original
                    select(page, "native-room", ROOM)
                    page.get_by_text("Gerätevarianten für einen Raumsound", exact=True).click()
                    field("native-soun-id").fill(REUSED)
                    uploader = page.locator("#native-soun-block")
                    uploader.locator("input[type=file]").set_input_files(str(block))
                    expect(uploader.get_by_text(block.name, exact=False).first).to_be_visible()
                    expect(page.locator("#native-soun-adopt")).to_be_disabled()
                    page.locator("#native-soun-preview").click()
                    expect(field("native-soun-status")).to_have_value(
                        f"{ROOM}: {REUSED}, 2 Tonvariante(n). Noch nicht übernommen.")
                    table = page.locator("#native-soun-variants")
                    expect(table.locator("span").get_by_text("General MIDI", exact=True)).to_be_visible()
                    expect(table.locator("span").get_by_text("AdLib", exact=True)).to_be_visible()
                    page.locator("#native-soun-adopt").click()
                    expect(field("native-project-report")).to_have_value(f"Gerätesound {REUSED} in {ROOM} gespeichert.")
                    select(page, "native-condition-sequence", IDENTITY)
                    select(page, "native-action-step-pick", f"1. Sound {SOUND}: starten")
                    expect(field("native-action-target")).to_have_value(f"Sound: {SOUND}")
                    select(page, "native-action-target", f"Sound: {REUSED}")
                    page.locator("#native-action-replace").click()
                    expect(field("native-action-steps")).to_have_value(EXPECTED)
                    download(page, "studio-project-save", "studio-project-download", saved)
                    actual_story, native = parse_studio_project(saved.read_text())
                    assert actual_story == story
                    verify(native)
                visit(saved)
                select(page, "native-condition-sequence", IDENTITY)
                expect(field("native-action-steps")).to_have_value(EXPECTED)
                section = page.get_by_text("Spielbares SCUMM-ZIP erzeugen (experimentell)", exact=True)
                if not field("studio-scummc-path").is_visible():
                    section.click()
                field("studio-scummc-path").fill(str(compiler))
                path = evidence / ("adventure.zip" if width == 1440 else "adventure-430.zip")
                download(page, "native-game-export-button", "native-game-export-file", path)
            except Exception:
                page.screenshot(path=str(evidence / f"failure-{width}.png"), full_page=True, timeout=10000)
                raise
            finally:
                page.context.close()
        browser.close()

    desktop, mobile = evidence / "adventure.zip", evidence / "adventure-430.zip"
    assert desktop.read_bytes() == mobile.read_bytes()
    with ZipFile(desktop) as game:
        actual = verify(game.read("project.json").decode())
        runtime = scummvm_sound_resource(actual.soun)
        assert unpack_linked_sound(original) == unpack_linked_sound(runtime)
        resources = bytes(value ^ 0x69 for value in game.read("tentacle.001"))
        assert resources.count(runtime) >= 2
        hashes = {name: sha256(game.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
    (evidence / "browser-device-sound.json").write_text(json.dumps({
        "passed": True, "sound_id": REUSED, "native_soun_sha256": sha256(actual.soun).hexdigest(),
        "linked_soun_sha256": sha256(runtime).hexdigest(), "linked_sha256": hashes,
        "archive_sha256": sha256(desktop.read_bytes()).hexdigest(),
        "mobile_export_identical": True, "inspector_block_sha256": sha256(original).hexdigest(),
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:4]))
