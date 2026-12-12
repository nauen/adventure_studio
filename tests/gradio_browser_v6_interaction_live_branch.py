"""Author a live value decision through the normal object-interaction UI."""
import os
import re
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from adventure_studio.scumm_cue_condition import BRANCH_CUE_KIND, BranchCue
from adventure_studio.scumm_project import DelayStep, ObjectStateStep, SetGameVariableStep, parse_document
from adventure_studio.scumm_room_notice import DEBUG_CHECKPOINT_KIND
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    ROOM_CUE_START, append_sequence_step, compose_story_project, duplicate_sequence_variant, edit_room_cue_action,
    replace_sequence_step, save_room_cue, sequence_choices, set_sequence_condition, set_sequence_skippable,
)
from examples.build_station import EXAMPLE, author_project

ROOM, PANEL = "Service", "StatusPanel"
READY, RESULT, FINISHED = ("ConsoleReady", "ConsoleResult", "ConsoleFinished")
IDENTITY = f"{ROOM}|{PANEL}|Pull"
LABEL = f"{ROOM} / {PANEL} / Pull [sonst/immer]"
START, BRANCH, YES, NO = (
    "AS_INTERACT_" + label for label in ("START", "BRANCH", "READY", "NOTREADY"))
EARLY, LATE = "#8ab243", "#be843b"
LAMP = "StateLamp"
LAMP_LABEL = "Status lamp (StateLamp)"


def fixture(*, with_object=False):
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))

    if with_object:
        from adventure_studio.studio_service import add_room_item, change_position
        story = add_room_item(story, ROOM, LAMP, "Status lamp", "Live pressure result", "decoration").story_json
        story = change_position(story, LAMP, 130, 59).story_json
        raw = compose_story_project(story, raw)
        raw = append_sequence_step(raw, ROOM, PANEL, "Pull", "Objektzustand setzen", None, None, LAMP, 1)

    def append(project, verb, kind, name=None, amount=None, label=None):
        return append_sequence_step(project, ROOM, PANEL, verb, kind, None, None,
                                    "var:" + name if name else None, amount, subtitle=label)

    for name in (READY, RESULT, FINISHED):
        raw = append(raw, "Pull", "Spielvariable setzen", name, 0)
    raw = append(raw, "Pull", DEBUG_CHECKPOINT_KIND, label=START)
    raw = append(raw, "Pull", "Warten", amount=4)
    raw = append(raw, "Pull", DEBUG_CHECKPOINT_KIND, label=BRANCH)
    raw = append(raw, "Pull", "Warten", amount=3)
    raw = append(raw, "Pull", "Spielvariable setzen", FINISHED, 1)
    raw = set_sequence_skippable(raw, IDENTITY, True)
    # Native skippable interactions take over the player input. A room script
    # already running with the ordinary "during scenes" flag can change state.
    for verb, label, seconds, color in (("Close", "Drucksignal früh", 2, EARLY),
                                        ("Open", "Drucksignal spät", 6, LATE)):
        raw, cue = save_room_cue(raw, ROOM, None, label, continue_during_scene=True)
        for kind, fields in (("Raumfarbe setzen", {"amount": 9, "subtitle": "#27313e"}),
                             ("Warten", {"amount": seconds}),
                             ("Spielvariable setzen", {"target_id": "var:" + READY, "amount": 1}),
                             ("Raumfarbe setzen", {"amount": 9, "subtitle": color})):
            raw = edit_room_cue_action(raw, ROOM, cue, "steps", "append", kind=kind, **fields)
        raw = append_sequence_step(raw, ROOM, PANEL, verb, ROOM_CUE_START, None, None, cue, None)
    # Fetch two disjoint native result paths without exposing test UI in the authoring panel.
    look = f"{ROOM}|{PANEL}|LookAt"
    raw = append(raw, "LookAt", DEBUG_CHECKPOINT_KIND, label=YES)
    def condition(lamp_state):
        return {"additional_conditions": (("and", LAMP, "==", lamp_state),)} if with_object else {}
    raw = set_sequence_condition(raw, look, "var:" + RESULT, 10, second_target="var:" + FINISHED,
                                 second_value=1, **condition(0))
    ready = next(key for _, key in sequence_choices(raw) if key.startswith(look + "|var:" + RESULT + "|10"))
    raw = duplicate_sequence_variant(raw, ready, "var:" + RESULT, 20, second_target="var:" + FINISHED,
                                     second_value=1, **condition(1))
    no = next(key for _, key in sequence_choices(raw) if key.startswith(look + "|var:" + RESULT + "|20"))
    raw = replace_sequence_step(raw, no, 0, DEBUG_CHECKPOINT_KIND, None, None, None, None, subtitle=NO)
    return story, raw


def run(output, *, export=True, with_object=False):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import download, open_project, select

    output.mkdir(parents=True, exist_ok=True)
    source, saved = (output / name for name in ("source.studio.json", "saved.studio.json"))
    story, raw = fixture(with_object=with_object)
    source.write_text(canonical_studio_project(story, raw))
    root = "interaction-decision"
    heading = "Wenn ConsoleReady == 1 · dann / sonst"
    position = 6 + with_object
    with sync_playwright() as pw:
        launch = ({"executable_path": os.environ["CHROME_EXECUTABLE"]} if os.environ.get("CHROME_EXECUTABLE")
                  else {"channel": "chrome"})
        browser = pw.chromium.launch(**launch, headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, entry in ((1440, source), (430, saved)):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, entry, width == 430)
                select(page, "native-condition-sequence", LABEL)
                target = page.locator(f"#{root}-target").get_by_role("combobox")
                value = page.locator(f"#{root}-source").get_by_role("textbox")
                expect(target).to_be_visible()
                steps = page.locator("#native-action-steps textarea")
                if width == 1440:
                    select(page, root + "-target", READY)
                    value.fill("1")
                    page.locator(f"#{root}-add").click()
                    expect(steps).to_have_value(re.compile(re.escape(heading)))
                    for index in range(position + 3, position, -1):
                        select(page, root + "-step", f"{index} · {heading}")
                        page.locator(f"#{root}-up").click()
                        expect(page.locator(f"#{root}-step").get_by_role("combobox")).to_have_value("")
                    for side, amount in (("Dann", "10"), ("Sonst", "20")):
                        select(page, root + "-arm", f"{position} · {side}: ConsoleReady == 1")
                        select(page, root + "-kind", "Spielvariable ändern")
                        select(page, root + "-target", RESULT)
                        value.fill(amount)
                        page.locator(f"#{root}-add").click()
                        expect(value).to_have_value("")
                        if with_object:
                            select(page, root + "-kind", "Objektzustand setzen")
                            select(page, root + "-target", LAMP_LABEL)
                            value.fill("0" if side == "Dann" else "1")
                            page.locator(f"#{root}-add").click()
                            expect(value).to_have_value("")
                    download(page, "studio-project-save", "studio-project-download", saved)
                else:
                    select(page, root + "-arm", f"{position} · Sonst: ConsoleReady == 1")
                    step = page.locator(f"#{root}-step").get_by_role("combobox")
                    step.click()
                    page.locator(f"#{root}-step").get_by_role("option").nth(int(with_object)).click()
                    expect(value).to_have_value("1" if with_object else "20")
                    if with_object:
                        expect(target).to_have_value(LAMP_LABEL)
                    bounds = value.bounding_box()
                    assert bounds and 0 <= bounds["x"] < bounds["x"] + bounds["width"] <= width + 1
                    page.locator(f"#{root}-save").click()
                    mobile = output / "mobile.studio.json"
                    download(page, "studio-project-save", "studio-project-download", mobile)
                    assert saved.read_bytes() == mobile.read_bytes()
                if export:
                    download(page, "native-game-export-button", "native-game-export-file", output / f"{width}.zip")
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                (output / f"chrome-{width}-aria.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.context.close()
        browser.close()
    out_story, encoded = parse_studio_project(saved.read_text())
    assert out_story == story
    [sequence] = [row for row in parse_document(encoded).interaction_sequences
                  if (row.room, row.hotspot_id, row.verb) == (ROOM, PANEL, "Pull")]
    assert sequence.skippable and sequence.steps[position - 2] == DelayStep(4)
    yes = (SetGameVariableStep(RESULT, 10, relative=True),)
    no = (SetGameVariableStep(RESULT, 20, relative=True),)
    if with_object:
        yes += (ObjectStateStep(LAMP, 0),)
        no += (ObjectStateStep(LAMP, 1),)
    assert sequence.steps[position - 1] == BranchCue(READY, "==", 1, yes, no)
    assert sequence.steps[-1] == SetGameVariableStep(FINISHED, 1)
    if export:
        assert (output / "1440.zip").read_bytes() == (output / "430.zip").read_bytes()


if __name__ == "__main__":
    run(Path(sys.argv[1]), export=os.environ.get("CHECK_EDITOR_ONLY") != "1",
        with_object=os.environ.get("BRANCH_OBJECT_PROOF") == "1")
