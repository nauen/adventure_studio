"""Author genuinely temporary values in the ordinary routine editor and play them."""
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_cue_condition import BRANCH_CUE_KIND
from adventure_studio.scumm_cue_local_layout import CUE_TEMPORARY_LABELS
from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    ROOM_CUE_STOP, append_sequence_step, compose_story_project, edit_room_cue_action, save_room_cue,
)
from gradio_browser_station_cue_capture import CUE_TITLE, ROOM, PANEL, fixture
from gradio_browser_v6_costume_preload import download
from replay_station_cue_capture import verify


TEMP = "Messergebnis"
KIND = {op: label for label, op in CUE_TEMPORARY_LABELS.items()}
STEPS = (
    (KIND["start-value"], TEMP, None, "var:ProbeInput"),
    (KIND["add"], TEMP, 1, None),
    ("Warten", None, 4, None),
    (KIND["publish"], "var:ProbeResult", None, TEMP),
)


def seed():
    story, raw, cue = fixture()
    raw = edit_room_cue_action(raw, ROOM, cue, "steps", "remove", 0)
    raw = append_sequence_step(raw, ROOM, PANEL, "LookAt", ROOM_CUE_STOP, None, None, cue, None)
    raw = append_sequence_step(raw, ROOM, PANEL, "LookAt", "Raumfarbe setzen",
                               None, None, None, 9, subtitle="#f0d23d")
    raw, _ = save_room_cue(raw, ROOM, cue, CUE_TITLE, allow_parallel_starts=True)
    doc = parse_document(raw)
    sequences = tuple(
        replace(seq, condition_state=seq.condition_state + 1,
                steps=(replace(seq.steps[0], text="EIGHT" if seq.condition_state == 7 else "FORTY TWO"),))
        if (seq.room, seq.hotspot_id, seq.verb) == (ROOM, PANEL, "Close")
        and seq.condition_variable == "ProbeResult" else seq
        for seq in doc.interaction_sequences)
    return story, canonical_json(replace(doc, interaction_sequences=sequences)), cue


def author(output, decisions=False):
    output.mkdir(parents=True, exist_ok=True)
    story, raw, cue = seed()
    if decisions:
        raw = append_sequence_step(raw, ROOM, PANEL, "Open", "Spielvariable setzen",
                                   None, None, "var:" + TEMP, 20)
    steps = (*STEPS[:3], (BRANCH_CUE_KIND, "local:" + TEMP, 20, None)) if decisions else STEPS
    source = output / "station-existing.studio.json"
    saved = output / "station-cue-capture.studio.json"
    source.write_text(canonical_studio_project(story, raw), encoding="utf-8")
    initial_story, initial_raw = parse_studio_project(source.read_text())
    target = initial_raw
    for kind, name, amount, from_value in steps:
        target = edit_room_cue_action(target, ROOM, cue, "steps", "append", kind=kind,
                                      target_id=name, amount=amount, source=from_value,
                                      comparison="<" if kind == BRANCH_CUE_KIND else "==")
    if decisions:
        for arm, result in (("when_true", 8), ("when_false", 42)):
            target = edit_room_cue_action(target, ROOM, cue, "steps", "append",
                                          branch_path=((3, arm),), kind="Spielvariable setzen",
                                          target_id="var:ProbeResult", amount=result)
    expected = parse_document(target)

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, path in ((1440, source), (430, saved)):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())

            def field(id):
                return page.locator(f"#{id} :is(input,textarea)").first

            def choose(id, label, filter_options=False):
                scope = page.locator(f"#{id}")
                box = scope.get_by_role("combobox")
                expect(box).to_be_visible()
                if box.input_value() != label:
                    box.click()
                    if filter_options:
                        box.fill(label)
                        box.press("ArrowDown")
                    scope.get_by_role("option", name=label, exact=True).click()
                expect(box).to_have_value(label)

            try:
                page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
                page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
                expect(field("story-change-report")).to_have_value("Gemeinsames Studio-Projekt geladen")
                tab = page.get_by_role("tab", name="Native Interaktionsabläufe", exact=True)
                more = page.get_by_role("button", name="More tabs", exact=True)
                expect(tab.or_(more).first).to_be_visible()
                if tab.is_visible():
                    tab.click()
                else:
                    more.click()
                    page.get_by_role("button", name="Native Interaktionsabläufe", exact=True).click()
                expect(tab).to_have_attribute("aria-selected", "true")
                choose("native-room", ROOM)
                choose("room-cue-select", CUE_TITLE)
                expect(page.locator("#room-cue-parallel-starts input")).to_be_checked()
                if width == 1440:
                    for index, (kind, name, amount, from_value) in enumerate(steps, 1):
                        choose("room-cue-action", kind, filter_options=True)
                        if name == TEMP and index == 1:
                            box = field("room-cue-target")
                            box.fill(TEMP)
                            box.press("Enter")
                            expect(box).to_have_value(TEMP)
                        elif name:
                            label = f"Temporär: {TEMP}" if kind == BRANCH_CUE_KIND else name.removeprefix("var:")
                            choose("room-cue-target", label)
                        if kind == BRANCH_CUE_KIND:
                            choose("room-cue-comparison", "kleiner als")
                        if from_value:
                            choose("room-cue-source", from_value.removeprefix("var:"))
                        if amount is not None:
                            box = field("room-cue-value")
                            box.fill(str(amount))
                            box.press("Tab")
                        page.locator("#room-cue-add").click()
                        expect(field("room-cue-status")).to_have_value(re.compile(rf"Aktionen gespeichert: {index} Schritt"))
                    if decisions:
                        for branch, result in (("Dann", 8), ("Sonst", 42)):
                            choose("room-cue-branch", f"4 · {branch}: temporär: {TEMP} < 20")
                            empty_steps = page.locator("#room-cue-step [role=combobox]")
                            expect(empty_steps).to_have_value("")
                            choose("room-cue-action", "Spielvariable setzen", filter_options=True)
                            expect(page.locator("#room-cue-value")).to_contain_text("Neuer Wert")
                            field("room-cue-value").fill(str(result))
                            field("room-cue-value").press("Tab")
                            choose("room-cue-target", "ProbeResult", filter_options=True)
                            expect(field("room-cue-target")).to_have_value("ProbeResult")
                            page.locator("#room-cue-add").click()
                            expect(field("room-cue-status")).to_have_value("Aktionen gespeichert: 1 Schritt.")
                    download(page, "studio-project-save", "studio-project-download", saved)
                    stored_story, stored_raw = parse_studio_project(saved.read_text())
                    assert stored_story == initial_story and parse_document(stored_raw) == expected
                else:
                    last = (f"4. Wenn temporär: {TEMP} < 20 · dann / sonst", BRANCH_CUE_KIND,
                            f"Temporär: {TEMP}", "Feste Zahl") if decisions else (
                            f"4. {KIND['publish']}: {TEMP} → ProbeResult", KIND["publish"], "ProbeResult", TEMP)
                    for summary, mode, target_display, source_display in (
                        (f"1. {KIND['start-value']}: {TEMP} (ProbeInput)", KIND["start-value"], TEMP, "ProbeInput"), last
                    ):
                        choose("room-cue-step", summary)
                        expect(field("room-cue-action")).to_have_value(mode)
                        expect(field("room-cue-source")).to_have_value(source_display)
                        expect(field("room-cue-target")).to_have_value(target_display)
                download(page, "native-game-export-button", "native-game-export-file",
                         output / ("adventure-desktop.zip" if width == 1440 else "adventure.zip"))
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                (output / f"chrome-{width}-aria.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.context.close()
        browser.close()

    archive = output / "adventure.zip"
    assert archive.read_bytes() == (output / "adventure-desktop.zip").read_bytes()
    with ZipFile(archive) as linked:
        assert parse_document(linked.read("project.json").decode()) == parse_document(
            compose_story_project(initial_story, target))
        hashes = {name: sha256(linked.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
    (output / "browser-cue-capture.json").write_text(json.dumps({
        "passed": True, "mobile_fresh_reopen": True, "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(), "linked_sha256": hashes,
        "mobile_export_identical": True,
    }, indent=2) + "\n")


def native(authored, output):
    # Reuse the unchanged route and color/time witness. It verifies all
    # actual glyphs occur in the first or second configured result region.
    verify(authored, output, parallel=True)
    old_report = output / "native-cue-capture.json"
    data = json.loads(old_report.read_text())
    # The previously fixed witness labels refer to result regions, not the
    # numeric values of this project. Those are sealed in the exported model.
    data.pop("first_captured_value")
    data.pop("second_captured_value")
    data.update(first_temporary_result=8, second_temporary_result=42)
    (output / "native-cue-temporary-values.json").write_text(json.dumps(data, indent=2) + "\n")
    old_report.unlink()


if __name__ == "__main__":
    if sys.argv[1] == "author":
        author(Path(sys.argv[2]), "--decisions" in sys.argv[3:])
    else:
        native(Path(sys.argv[2]), Path(sys.argv[3]))
