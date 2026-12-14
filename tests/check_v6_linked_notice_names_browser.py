"""Author and reopen the same live-name hints through the normal editor."""
from dataclasses import replace
from functools import partial
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys

from adventure_studio.scumm_project import DelayStep, canonical_json, parse_document
from adventure_studio.scumm_room_notice import NoticePart, ROOM_NOTICE_KIND
from adventure_studio.studio_notice_composer import notice_name_choices, part_label
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import sequence_choices
from check_v6_linked_notice_names import fixture, CASES, PANEL, POSITION, ROOM, base_seed


def target(sequence):
    return (sequence.room, sequence.hotspot_id, sequence.verb) == (ROOM, PANEL, "Pull")


def game_oracle():
    # The pinned stock bootstrap names Ego "Beasty". The game comparison
    # requires the selected actor's real name, in addition to the live
    # action and the object whose name changes after each interaction.
    doc = parse_document(fixture())
    sequences = []
    for item in doc.interaction_sequences:
        if target(item):
            notice, = item.steps
            notice = replace(notice, parts=(*notice.parts, NoticePart("text", " / "),
                                            NoticePart("actor-name", "Ego")))
            item = replace(item, steps=(notice,))
        elif (item.room, item.hotspot_id, item.verb) == (ROOM, PANEL, "LookAt"):
            notice, = item.steps
            item = replace(item, steps=(replace(notice, text=notice.text + " / Beasty"),))
        sequences.append(item)
    return replace(doc, interaction_sequences=tuple(sequences))


def browser(output, *, export=True):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import download, open_project, select

    output.mkdir(parents=True, exist_ok=True)
    story, _ = base_seed()
    oracle = game_oracle()
    base = replace(oracle, interaction_sequences=tuple(
        replace(item, steps=(DelayStep(1),)) if target(item) else item
        for item in oracle.interaction_sequences))
    raw = canonical_json(base)
    choices = [label for label, identity in sequence_choices(raw)
               if identity.split("|")[:3] == [ROOM, PANEL, "Pull"]]
    expected = [item.steps[0] for item in oracle.interaction_sequences if target(item)]
    assert len(choices) == len(expected) == 2
    labels = {value: label for label, value in notice_name_choices(raw, ROOM)}
    initial, saved, desktop, mobile = (output / name for name in (
        "seed.studio.json", "saved.studio.json", "desktop-reopened.studio.json", "mobile.studio.json"))
    initial.write_text(canonical_studio_project(story, raw))
    with sync_playwright() as pw:
        app = pw.chromium.launch(
            **({"executable_path": os.environ["STUDIO_TEST_CHROMIUM"]} if "STUDIO_TEST_CHROMIUM" in os.environ
               else {"channel": "chrome"}), headless=True, args=["--no-sandbox", "--disable-dev-shm-usage"])
        expect.set_options(timeout=60000)
        for width, entry, result in ((1440, initial, saved), (1440, saved, desktop), (430, saved, mobile)):
            page = app.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, entry, width == 430)
                select(page, "native-hotspot", PANEL)
                for choice, notice in zip(choices, expected, strict=True):
                    select(page, "native-condition-sequence", choice)
                    picker = page.locator("#native-action-step-pick")
                    picker.get_by_role("combobox").click()
                    preview = page.locator("#room-notice-part-preview textarea")
                    display = "".join(part_label(part, labels) for part in notice.parts)
                    if entry == initial:
                        picker.get_by_role("option", name=re.compile(r"Warten: 1 s")).click()
                        action = page.locator("#native-action-kind").get_by_role("combobox")
                        expect(action).to_have_value("Warten")
                        action.click()
                        # Search the actual dropdown: its unfiltered list is
                        # capped before the message action on current Gradio.
                        action.press("Control+a")
                        action.press_sequentially(ROOM_NOTICE_KIND, delay=18)
                        page.locator("#native-action-kind").get_by_role(
                            "option", name=ROOM_NOTICE_KIND, exact=True).click()
                        expect(action).to_have_value(ROOM_NOTICE_KIND)
                        for axis, value in zip(("x", "y"), POSITION, strict=True):
                            page.locator(f"#native-notice-{axis} input").fill(str(value))
                        current = ""
                        for part in notice.parts:
                            if part.kind == "text":
                                page.locator("#room-notice-part-text textarea").fill(part.value)
                                page.locator("#room-notice-part-add-text").click()
                            else:
                                select(page, "room-notice-part-value", labels[f"{part.kind}:{part.value}"])
                                page.locator("#room-notice-part-add-value").click()
                            current += part_label(part, labels)
                            expect(preview).to_have_value(current)
                        page.locator("#native-action-replace").click()
                    else:
                        picker.get_by_role("option", name=re.compile(r"Raummeldung")).click()
                    expect(page.locator("#native-action-steps textarea")).to_have_value(re.compile("Raummeldung"))
                    expect(preview).to_have_value(display)
                if width == 430:
                    bounds = page.locator("#room-notice-part-add-value").bounding_box()
                    assert bounds and 0 <= bounds["x"] and bounds["x"] + bounds["width"] <= width + 1
                download(page, "studio-project-save", "studio-project-download", result)
                _, written = parse_studio_project(result.read_text())
                verify(written)
                if export and entry != initial:
                    download(page, "native-game-export-button", "native-game-export-file", output / f"{width}.zip")
            except Exception:
                page.screenshot(path=str(output / f"failure-{width}.png"), timeout=10000)
                (output / f"failure-{width}.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.context.close()
        app.close()
    assert saved.read_bytes() == desktop.read_bytes() == mobile.read_bytes()
    if export:
        a, b = output / "1440.zip", output / "430.zip"
        assert a.read_bytes() == b.read_bytes()
        print("Desktop/430 export matches:", sha256(a.read_bytes()).hexdigest())


def verify(raw):
    actual = [item for item in parse_document(raw).interaction_sequences if target(item)]
    expected = [item for item in game_oracle().interaction_sequences if target(item)]
    assert len(actual) == 2 and actual == expected, actual


def native(output):
    from adventure_studio.scumm_station_probe import run as play_station
    from check_v6_named_native_inspection import extract
    from replay_station_v6_live_state_notice import observe_live_state_notice

    archive = output / "430.zip"
    assert archive.read_bytes() == (output / "1440.zip").read_bytes()
    game = extract(archive, output / "linked")
    project = game / "project.json"
    verify(project.read_text())
    observed = play_station(game, output / "observed", project, service_check_only=True,
                            service_observer=partial(observe_live_state_notice,
                                                     cases=tuple((verb, name) for verb, name, *_ in CASES)))
    ref = play_station(game, output / "reference", project)
    assert observed["service_check_passed"]
    assert ref["passed"] and ref["native_both_endings_same_visible_consequence"] and ref["native_checkpoint_unchanged"]
    (output / "native-name-proof.json").write_text(json.dumps({
        **{label + "_matches_literal": observed["service_observation"][label + "_matches_literal"]
           for _, label, *_ in CASES},
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
        "both_endings_passed": True, "checkpoint_unchanged": True}, indent=2) + "\n")


if __name__ == "__main__":
    mode, folder = sys.argv[1:]
    (native if mode == "native" else browser)(Path(folder))
