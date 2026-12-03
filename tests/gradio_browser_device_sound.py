"""One device-selected Station sound through the regular Studio authoring flow."""
from dataclasses import replace
from hashlib import sha256
import json
import os
from pathlib import Path
import re
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_device_sound_probe import make_device_sound_probe_variants
from adventure_studio.scumm_native_soun import pack_native_soun, scummvm_sound_resource
from adventure_studio.scumm_project import SoundEffectStep, parse_document
from adventure_studio.scumm_station_device_probe import ROOM, SOUND, TARGET, VERB
from adventure_studio.studio_project import parse_studio_project
from examples.build_station import EXAMPLE, author_project


def run(evidence: Path, compiler: Path):
    evidence.mkdir(parents=True, exist_ok=True)
    inputs = make_device_sound_probe_variants()
    paths = {}
    for track in inputs:
        paths[track.kind] = evidence / f"station-device-{track.kind}.mid"
        paths[track.kind].write_bytes(track.data)
    source = evidence / "station-device-baseline.studio.json"
    source.write_text(author_project(EXAMPLE.read_text(encoding="utf-8"), evidence / "assets"),
                      encoding="utf-8")
    story, raw = parse_studio_project(source.read_text(encoding="utf-8"))
    before = parse_document(raw)
    assert not any((s.room, s.hotspot_id, s.verb) == (ROOM, TARGET, VERB)
                   for s in before.interaction_sequences)

    def verify(native):
        after = parse_document(native)
        added, = [asset for asset in after.device_sound_assets if asset.id == SOUND]
        assert added.room == ROOM and added.soun == pack_native_soun(inputs)
        cue, = [s for s in after.interaction_sequences if (s.room, s.hotspot_id, s.verb) == (ROOM, TARGET, VERB)]
        assert cue.steps == (SoundEffectStep(SOUND, "start"),)
        expected = replace(after, device_sound_assets=tuple(a for a in after.device_sound_assets if a is not added),
                           interaction_sequences=tuple(s for s in after.interaction_sequences if s is not cue))
        assert expected == before
        return added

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

        def open_project(path):
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            page.get_by_role("tab", name="Native Interaktionsabläufe").click()
            expect(status).to_have_value(re.compile("Story, Actors, Costumes und Interaktionen gemeinsam geladen"),
                                         timeout=60000)

        def download(button, widget, path):
            page.locator(button).click()
            link = page.locator(widget + " a[download]").first
            expect(link).to_be_visible(timeout=180000)
            with page.expect_download(timeout=60000) as artifact:
                link.click()
            artifact.value.save_as(str(path))

        try:
            open_project(source)
            select("native-room", ROOM)
            panel = page.get_by_text("Gerätevarianten für einen Raumsound", exact=True)
            panel.click(no_wait_after=True)
            expect(page.locator("#native-soun-id")).to_be_visible(timeout=30000)
            page.locator("#native-soun-id textarea, #native-soun-id input").fill(SOUND)
            for kind, path in paths.items():
                page.locator(f"#native-soun-{kind} input[type=file]").set_input_files(str(path))
            accept = page.locator("#native-soun-adopt")
            expect(accept).to_be_disabled()
            page.locator("#native-soun-preview").click()
            preview = page.locator("#native-soun-status textarea, #native-soun-status input")
            expect(preview).to_have_value(
                f"{ROOM}: {SOUND}, 2 Tonvariante(n). Noch nicht übernommen.", timeout=30000)
            page.locator("#native-soun-variants").screenshot(path=str(evidence / "device-sound-preview.png"))
            accept.click()
            expect(status).to_have_value(f"Gerätesound {SOUND} in {ROOM} gespeichert.", timeout=30000)
            select("native-hotspot", TARGET)
            select("native-action-verb", VERB)
            select("native-action-kind", "Sound starten")
            select("native-action-target", f"Sound: {SOUND}")
            page.locator("#native-action-add").click()
            expected_steps = f"1. Sound {SOUND}: starten"
            expect(steps).to_have_value(expected_steps, timeout=30000)
            saved = evidence / "station-device-sound.studio.json"
            download("#studio-project-save", "#studio-project-download", saved)
            new_story, native = parse_studio_project(saved.read_text(encoding="utf-8"))
            assert new_story == story
            checked = verify(native)
            open_project(saved)
            select("native-condition-sequence", f"{ROOM} / {TARGET} / {VERB} [sonst/immer]")
            expect(steps).to_have_value(expected_steps, timeout=30000)
            page.get_by_text("Spielbares SCUMM-ZIP erzeugen (experimentell)", exact=True).click()
            page.locator("#studio-scummc-path textarea, #studio-scummc-path input").fill(str(compiler))
            linked = evidence / "adventure.zip"
            download("#native-game-export-button", "#native-game-export-file", linked)
            with ZipFile(linked) as game:
                assert verify(game.read("project.json").decode()) == checked
                runtime_sound = scummvm_sound_resource(checked.soun)
                assert runtime_sound in bytes(value ^ 0x69 for value in game.read("tentacle.001"))
                hashes = {name: sha256(game.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
            (evidence / "browser-device-sound.json").write_text(json.dumps({
                "passed": True, "sound_id": SOUND, "native_soun_sha256": sha256(checked.soun).hexdigest(),
                "linked_soun_sha256": sha256(runtime_sound).hexdigest(),
                "linked_sha256": hashes}, indent=2) + "\n")
        except Exception:
            page.screenshot(path=str(evidence / "browser-device-sound-failure.png"), full_page=True)
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    run(Path(os.environ["ADVENTURE_STUDIO_DEVICE_SOUND_EVIDENCE"]), Path(os.environ["ADVENTURE_STUDIO_SCUMMC"]))
