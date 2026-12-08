"""Author two coordinate samples via the ordinary Studio action editor."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import ROOM_POSITION_VALUE_KIND, parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (append_selected_sequence_step, append_sequence_step,
                                               compose_story_project, set_sequence_condition)
from gradio_browser_v6_costume_preload import download, open_project, select
from test_native_object_script_running import source_fixture


ROOM, PANEL, KEY = "Service", "StatusPanel", "Service|StatusPanel|Open"
SOURCE_X = ("Wartungsroboter · X (Figur)", "actor:x:SpeakerRobot", "var:PositionX")
SOURCE_Y = ("Zum Reaktorraum · Y (Objekt-Anlaufpunkt)", "object:y:Door2", "var:PositionY")
OLD_X, NEW_X = "#8ab243", "#be843b"
OLD_Y, NEW_Y = "#89c0ed", "#b864a9"
SAMPLED, MOVED = "#f0d23d", "#55caba"


def fixture():
    story, raw = source_fixture()
    def step(verb, kind, value=None, *, actor=None, target=None, x=320, y=100, color=None):
        nonlocal raw
        raw = append_sequence_step(raw, ROOM, PANEL, verb, kind, actor, None, target, value,
                                   x, y, subtitle=color)
    step("Open", "Raumfarbe setzen", 9, color=SAMPLED)
    step("Close", "Actor versetzen", actor="SpeakerRobot", x=160, y=130)
    step("Close", "Objekt versetzen", target="Door2", x=296, y=64)
    step("Close", "Raumfarbe setzen", 9, color=MOVED)
    for verb, axis, threshold, high, low in (("LookAt", "X", 225, OLD_X, NEW_X),
                                           ("Pull", "Y", 90, OLD_Y, NEW_Y)):
        for compare, tint in ((">=", high), ("<", low)):
            step(verb, "Raumfarbe setzen", 9, color=tint)
            raw = set_sequence_condition(raw, f"{ROOM}|{PANEL}|{verb}", "var:Position" + axis,
                                         threshold, compare)
    return story, raw


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    story, raw = fixture()
    seed, saved, game = (output / name for name in ("seed.studio.json","saved.studio.json","adventure.zip"))
    seed.write_text(canonical_studio_project(story, raw))
    expected = raw
    for _, token, target in (SOURCE_X, SOURCE_Y):
        expected = append_selected_sequence_step(expected, KEY, ROOM_POSITION_VALUE_KIND,
                                                 token, None, target, None)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = None
        try:
            for width, file in ((1440, seed), (430, saved)):
                if page is not None:
                    page.context.close()
                page = browser.new_page(viewport={"width":width,"height":900},accept_downloads=True)
                page.set_default_timeout(60000)
                expect.set_options(timeout=60000)
                for host in ("fonts.googleapis.com","fonts.gstatic.com"):
                    page.route(f"https://{host}/**", lambda route: route.abort())
                open_project(page, file, width == 430)
                select(page, "native-hotspot", PANEL)
                select(page, "native-condition-sequence", "Service / StatusPanel / Open [sonst/immer]")
                expect(page.locator("#native-condition-selection :is(input,textarea)").first).to_have_value(
                    "Service / StatusPanel / Open")
                def steps():
                    return page.locator("#native-action-steps textarea")
                if width == 1440:
                    for label, token, target in (SOURCE_X, SOURCE_Y):
                        select(page, "native-action-kind", ROOM_POSITION_VALUE_KIND)
                        select(page, "native-action-actor", label)
                        select(page, "native-action-target", "Variable: " + target[4:])
                        page.locator("#native-action-add-selected").click()
                        expect(steps()).to_have_value(re.compile(re.escape(token.split(":")[2])+r".*"+target[4:]))
                    download(page, "studio-project-save", "studio-project-download", saved)
                    actual_story, actual = parse_studio_project(saved.read_text())
                    assert actual_story == story and parse_document(actual) == parse_document(expected)
                else:
                    for label, token, target in (SOURCE_X, SOURCE_Y):
                        actor = token.split(":")[2]
                        picker = page.locator("#native-action-step-pick")
                        box = picker.get_by_role("combobox")
                        if actor not in box.input_value():
                            box.click()
                            picker.get_by_role("option", name=re.compile(re.escape(actor)+r".*"+target[4:])).click()
                        expect(page.locator("#native-action-actor [role=combobox]")).to_have_value(label)
                        expect(page.locator("#native-action-target [role=combobox]")).to_have_value("Variable: " + target[4:])
                    download(page, "native-game-export-button", "native-game-export-file", game)
        except Exception:
            if page is not None:
                page.screenshot(path=str(output/"chrome-on-failure.png"),timeout=10000)
            raise
        finally:
            browser.close()
    with ZipFile(game) as linked:
        assert parse_document(linked.read("project.json").decode())==parse_document(compose_story_project(story,expected))
        files={name:sha256(linked.read(name)).hexdigest() for name in ("tentacle.000","tentacle.001")}
    (output/"chrome-position.json").write_text(json.dumps({
        "passed":True,"fresh_reopen_width":430,"saved_sha256":sha256(saved.read_bytes()).hexdigest(),
        "archive_sha256":sha256(game.read_bytes()).hexdigest(),"linked_sha256":files
    },indent=2)+"\n")


if __name__=="__main__":
    run(Path(sys.argv[1]))
