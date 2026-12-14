"""Author a live value decision through the normal object-interaction UI."""
import os
import re
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from adventure_studio.scumm_cue_condition import BRANCH_CUE_KIND, CONTINUE_CUE_KIND, BranchCue, ContinueCueIf
from adventure_studio.scumm_project import DelayStep, INVENTORY_GIVE_KIND, ObjectStateStep, SetGameVariableStep, parse_document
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
SWITCH, SWITCH_LABEL = "PressureSwitch", "Druckschalter"
DIRECT_SOURCE = "object-state:" + SWITCH
INVENTORY_SOURCE = "inventory-count:SpeakerRobot"
INVENTORY_LABEL = "Inventaranzahl: Wartungsroboter"
TRANSFER = "AS_NATIVE_BRANCH_TRANSFER"
EARLY_CUE = "Drucksignal früh"



def fixture(*, with_object=False, native_decision=False, timed=False):
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))

    if with_object:
        from adventure_studio.studio_service import add_room_item, change_position
        story = add_room_item(story, ROOM, LAMP, "Status lamp", "Live pressure result", "decoration").story_json
        story = change_position(story, LAMP, 130, 59).story_json
        raw = compose_story_project(story, raw)
        raw = append_sequence_step(raw, ROOM, PANEL, "Pull", "Objektzustand setzen", None, None, LAMP, 1)

    if native_decision:
        from adventure_studio.studio_service import add_room_item, change_position
        story = add_room_item(story, ROOM, SWITCH, SWITCH_LABEL, "Tatsächlicher Druckzustand", "decoration").story_json
        story = change_position(story, SWITCH, 130, 59).story_json
        raw = compose_story_project(story, raw)
        raw = append_sequence_step(raw, ROOM, PANEL, "Pull", "Objektzustand setzen", None, None, SWITCH, 0)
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
                             *((("Warten", {"amount": 1}),) if native_decision and verb == "Close" else ()),
                             ("Warten", {"amount": seconds}),
                             ("Objektzustand setzen" if native_decision else "Spielvariable setzen",
                              {"target_id": SWITCH if native_decision else "var:" + READY, "amount": 1}),
                             ("Raumfarbe setzen", {"amount": 9, "subtitle": color})):
            raw = edit_room_cue_action(raw, ROOM, cue, "steps", "append", kind=kind, **fields)
        if timed and verb == "Close":
            for kind, fields in (
                ("Warten", {"amount": 4}),
                ("Spielvariable setzen", {"target_id": "var:" + READY, "amount": 0}),
                (CONTINUE_CUE_KIND, {"target_id": "var:" + RESULT, "amount": 10, "comparison": "=="}),
                ("Raumfarbe setzen", {"amount": 9, "subtitle": LATE}),
            ):
                raw = edit_room_cue_action(raw, ROOM, cue, "steps", "append", kind=kind, **fields)
        raw = append_sequence_step(raw, ROOM, PANEL, verb, ROOM_CUE_START, None, None, cue, None)
    if native_decision:
        # The native replay changes the robot's actual inventory after the
        # four original decision paths, without changing a test game value.
        for kind, actor, item, marker in (
            ("Gegenstand aufnehmen", None, "Relay", None),
            (INVENTORY_GIVE_KIND, "SpeakerRobot", "Relay", None),
            (DEBUG_CHECKPOINT_KIND, None, None, TRANSFER),
        ):
            raw = append_sequence_step(raw, ROOM, "AlarmPanel", "Close", kind,
                                       actor, None, item, None, subtitle=marker)
    # Fetch two disjoint native result paths without exposing test UI in the authoring panel.
    look = f"{ROOM}|{PANEL}|LookAt"
    raw = append(raw, "LookAt", DEBUG_CHECKPOINT_KIND, label=YES)
    def condition(lamp_state):
        return {"additional_conditions": (("and", LAMP, "==", lamp_state),)} if with_object else {}
    raw = set_sequence_condition(raw, look, "var:" + RESULT, 11 if timed else 10, second_target="var:" + FINISHED,
                                 second_value=1, **condition(0))
    ready = next(key for _, key in sequence_choices(raw) if key.startswith(look + "|var:" + RESULT + ("|11" if timed else "|10")))
    raw = duplicate_sequence_variant(raw, ready, "var:" + RESULT, 20, second_target="var:" + FINISHED,
                                     second_value=1, **condition(1))
    no = next(key for _, key in sequence_choices(raw) if key.startswith(look + "|var:" + RESULT + "|20"))
    raw = replace_sequence_step(raw, no, 0, DEBUG_CHECKPOINT_KIND, None, None, None, None, subtitle=NO)
    return story, raw


def run(output, *, export=True, with_object=False, native_decision=False, timed=False):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_raw_pcm_sound import open_project
    from gradio_browser_v6_costume_preload import download, select

    output.mkdir(parents=True, exist_ok=True)
    source, saved = (output / name for name in ("source.studio.json", "saved.studio.json"))
    story, raw = fixture(with_object=with_object, native_decision=native_decision, timed=timed)
    source.write_text(canonical_studio_project(story, raw))
    root = "interaction-decision"
    source_name = DIRECT_SOURCE if native_decision else READY
    source_label = f"Objektzustand: {SWITCH_LABEL}" if native_decision else READY
    condition = f"Objektzustand {SWITCH} == 1" if native_decision else "ConsoleReady == 1"
    heading = f"Wenn {condition} · dann / sonst"
    position = 6 + with_object + native_decision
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
                open_project(page, entry, mobile=width == 430)
                if native_decision:
                    select(page, "native-room", ROOM)
                    select(page, "room-cue-select", EARLY_CUE)
                    page.locator("#room-cue-step [role=combobox]").click()
                    page.locator("#room-cue-step").get_by_role("option", name=re.compile(r"^2\. ")).click()
                    if width == 1440:
                        select(page, "room-cue-action", CONTINUE_CUE_KIND)
                        select(page, "room-cue-target", INVENTORY_LABEL)
                        value = page.locator("#room-cue-value input")
                        value.fill("0")
                        value.press("Tab")
                        page.locator("#room-cue-replace").click()
                        expect(page.locator("#room-cue-status textarea")).to_have_value("Aktionen gespeichert: 5 Schritte.")
                    else:
                        expect(page.locator("#room-cue-target [role=combobox]")).to_have_value(INVENTORY_LABEL)
                        expect(page.locator("#room-cue-value input")).to_have_value("0")
                select(page, "native-condition-sequence", LABEL)
                expect(page.locator("#interaction-decision-context")).to_contain_text(f"{ROOM} / {PANEL} / Pull")
                target = page.locator(f"#{root}-target").get_by_role("combobox")
                value = page.locator(f"#{root}-source").get_by_role("textbox")
                expect(target).to_be_visible()
                steps = page.locator("#native-action-steps textarea")
                if width == 1440:
                    select(page, root + "-target", source_label)
                    value.fill("1")
                    page.locator(f"#{root}-add").click()
                    expect(steps).to_have_value(re.compile(re.escape(heading)))
                    for index in range(position + 3, position, -1):
                        select(page, root + "-step", f"{index} · {heading}")
                        page.locator(f"#{root}-up").click()
                        expect(page.locator(f"#{root}-step").get_by_role("combobox")).to_have_value("")
                    for side, amount in (("Dann", "10"), ("Sonst", "20")):
                        select(page, root + "-arm", f"{position} · {side}: {condition}")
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
                    if timed:
                        select(page, root + "-arm", f"{position} · Dann: {condition}")
                        select(page, root + "-kind", "Warten")
                        expect(target).to_be_hidden()
                        expect(value).to_have_accessible_name("Sekunden")
                        value.fill("5")
                        page.locator(f"#{root}-add").click()
                        expect(value).to_have_value("")
                        select(page, root + "-kind", "Spielvariable ändern")
                        select(page, root + "-target", RESULT)
                        value.fill("1")
                        page.locator(f"#{root}-add").click()
                        expect(value).to_have_value("")
                    download(page, "studio-project-save", "studio-project-download", saved)
                else:
                    if timed:
                        select(page, root + "-arm", f"{position} · Dann: {condition}")
                        page.locator(f"#{root}-step").get_by_role("combobox").click()
                        page.locator(f"#{root}-step").get_by_role("option").nth(1).click()
                        expect(value).to_have_value("5")
                        expect(value).to_have_accessible_name("Sekunden")
                    select(page, root + "-arm", f"{position} · Sonst: {condition}")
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
    if timed:
        yes += (DelayStep(5), SetGameVariableStep(RESULT, 1, relative=True))
    if with_object:
        yes += (ObjectStateStep(LAMP, 0),)
        no += (ObjectStateStep(LAMP, 1),)
    assert sequence.steps[position - 1] == BranchCue(source_name, "==", 1, yes, no)
    assert sequence.steps[-1] == SetGameVariableStep(FINISHED, 1)
    if native_decision:
        cue = next(c for c in parse_document(encoded).room_cues if c.label == EARLY_CUE)
        assert cue.steps[1] == ContinueCueIf(INVENTORY_SOURCE, "==", 0)
    if export:
        assert (output / "1440.zip").read_bytes() == (output / "430.zip").read_bytes()


if __name__ == "__main__":
    run(Path(sys.argv[1]), export=os.environ.get("CHECK_EDITOR_ONLY") != "1",
        with_object=os.environ.get("BRANCH_OBJECT_PROOF") == "1",
        native_decision=os.environ.get("BRANCH_NATIVE_SOURCE_PROOF") == "1",
        timed=os.environ.get("BRANCH_TIMED_PROOF") == "1")
