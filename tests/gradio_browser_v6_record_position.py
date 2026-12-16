"""Author two coordinate samples via the ordinary Studio action editor."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import ROOM_POINT_DISTANCE_KIND, ROOM_POSITION_VALUE_KIND, SAVED_ACTOR_POSITION_KIND, WALK_TO_SAVED_POSITION_KIND, parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (append_selected_sequence_step, append_sequence_step,
                                               compose_story_project, set_sequence_condition, set_sequence_skippable)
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



RETURN_PENDING = "#c75d99"


def return_fixture():
    story, raw = source_fixture()
    def step(obj, verb, kind, value=None, *, source=None, target=None, x=320, y=100, color=None):
        nonlocal raw
        raw = append_sequence_step(raw, ROOM, obj, verb, kind, source, None, target, value,
                                   x, y, subtitle=color)

    step(PANEL, "Open", ROOM_POSITION_VALUE_KIND, source="actor:x:SpeakerRobot", target="var:SavedX")
    step(PANEL, "Open", ROOM_POSITION_VALUE_KIND, source="actor:y:SpeakerRobot", target="var:SavedY")
    step(PANEL, "Open", "Raumfarbe setzen", 9, color=SAMPLED)
    step(PANEL, "Close", "Actor versetzen", source="SpeakerRobot", x=220, y=116)
    step(PANEL, "Close", "Raumfarbe setzen", 9, color=MOVED)
    step(PANEL, "LookAt", "Spielvariable setzen", -1, target="var:SavedX")
    step(PANEL, "LookAt", "Raumfarbe setzen", 9, color=OLD_Y)
    step("AlarmPanel", "Open", "Actor versetzen", source="SpeakerRobot", x=100, y=96)
    step("AlarmPanel", "Open", "Raumfarbe setzen", 9, color=NEW_X)
    step(PANEL, "Pull", "Raumfarbe setzen", 9, color=RETURN_PENDING)
    step(PANEL, "Pull", "Warten", 4)
    return story, set_sequence_skippable(raw, "Service|StatusPanel|Pull", True)


def distance_fixture():
    story, raw = source_fixture()

    def step(obj, verb, kind, value=None, *, target=None, tint=None):
        nonlocal raw
        raw = append_sequence_step(raw, ROOM, obj, verb, kind, None, None, target, value,
                                   subtitle=tint)

    # For (220,100), these prove both axes: max(40,26)=40 and max(14,55)=55.
    for verb, x, y, tint in (("Close", 260, 126, MOVED), ("Open", 234, 155, SAMPLED),
                            ("LookAt", -1, 100, NEW_Y)):
        step(PANEL, verb, "Spielvariable setzen", x, target="var:SavedX")
        step(PANEL, verb, "Spielvariable setzen", y, target="var:SavedY")
        step(PANEL, verb, "Raumfarbe setzen", 9, tint=tint)
    for value, tint in ((40, OLD_X), (55, OLD_Y)):
        step("AlarmPanel", "Close", "Raumfarbe setzen", 9, tint=tint)
        raw = set_sequence_condition(raw, f"{ROOM}|AlarmPanel|Close", "var:Distance", value)
    step("AlarmPanel", "Close", "Raumfarbe setzen", 9, tint=NEW_X)
    step(PANEL, "Pull", "Raumfarbe setzen", 9, tint=RETURN_PENDING)
    step(PANEL, "Pull", "Warten", 4)
    return story, set_sequence_skippable(raw, f"{ROOM}|{PANEL}|Pull", True)


GEOMETRY_SOURCES = (
    ("Zum Reaktorraum · Bildkante links", "object-image:x:Door2", "var:ImageLeft"),
    ("Zum Reaktorraum · Bildkante oben", "object-image:y:Door2", "var:ImageTop"),
    ("Ersatzrelais · Bildbreite", "object-image:width:Relay", "var:ImageWidth"),
    ("Ersatzrelais · Bildhöhe", "object-image:height:Relay", "var:ImageHeight"),
)
GEOMETRY_MOVED_X, GEOMETRY_MOVED_Y = 280, 64
GEOMETRY_RETAINED = "#a076d5"


def image_geometry_fixture():
    story, raw = source_fixture()

    def step(obj, verb, kind, value=None, *, target=None, tint=None, x=320, y=100):
        nonlocal raw
        raw = append_sequence_step(raw, ROOM, obj, verb, kind, None, None, target, value,
                                   x=x, y=y, subtitle=tint)

    step(PANEL, "Open", "Raumfarbe setzen", 9, tint=SAMPLED)
    step(PANEL, "Close", "Objekt versetzen", target="Door2", x=GEOMETRY_MOVED_X, y=GEOMETRY_MOVED_Y)
    step(PANEL, "Close", "Raumfarbe setzen", 9, tint=MOVED)
    for x, y, tint in ((296, 100, OLD_X), (GEOMETRY_MOVED_X, GEOMETRY_MOVED_Y, NEW_X)):
        step(PANEL, "LookAt", "Raumfarbe setzen", 9, tint=tint)
        raw = set_sequence_condition(raw, f"{ROOM}|{PANEL}|LookAt", "var:ImageLeft", x,
                                     second_target="var:ImageTop", second_value=y)
    step(PANEL, "LookAt", "Raumfarbe setzen", 9, tint=NEW_Y)
    for w, h, tint in ((16, 16, OLD_Y), (67, 71, GEOMETRY_RETAINED)):
        step(PANEL, "Pull", "Raumfarbe setzen", 9, tint=tint)
        raw = set_sequence_condition(raw, f"{ROOM}|{PANEL}|Pull", "var:ImageWidth", w,
                                     second_target="var:ImageHeight", second_value=h)
    step(PANEL, "Pull", "Raumfarbe setzen", 9, tint=NEW_Y)
    for name, value in (("ImageWidth", 67), ("ImageHeight", 71)):
        step("AlarmPanel", "Open", "Spielvariable setzen", value, target=f"var:{name}")
    step("AlarmPanel", "Open", "Raumfarbe setzen", 9, tint=MOVED)
    return story, raw


def run(output, restore=False, walk=False, distance=False, geometry=False):
    output.mkdir(parents=True, exist_ok=True)
    restore = restore or walk
    story, raw = (image_geometry_fixture() if geometry else distance_fixture() if distance
                  else return_fixture() if restore else fixture())
    sources = GEOMETRY_SOURCES if geometry else (SOURCE_X, SOURCE_Y)
    position_kind = WALK_TO_SAVED_POSITION_KIND if walk else SAVED_ACTOR_POSITION_KIND
    verb = "Pull" if restore or distance else "Open"
    identity = f"{ROOM}|{PANEL}|{verb}"
    action = f"{ROOM} / {PANEL} / {verb}"
    seed, saved, game = (output / name for name in ("seed.studio.json","saved.studio.json","adventure.zip"))
    seed.write_text(canonical_studio_project(story, raw))
    expected = raw
    if distance:
        expected = append_selected_sequence_step(raw, identity, ROOM_POINT_DISTANCE_KIND,
                                                 "var:SavedX", "var:SavedY", "var:Distance", None, x=220, y=100)
    elif restore:
        expected = append_selected_sequence_step(raw, identity, position_kind,
                                                 "SpeakerRobot", "var:SavedY", "var:SavedX", None)
        if walk:
            expected = append_selected_sequence_step(expected, identity, "Auf Actor warten",
                                                     "SpeakerRobot", None, None, None)
    else:
        for _, token, target in sources:
            expected = append_selected_sequence_step(expected, identity, ROOM_POSITION_VALUE_KIND,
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
                select(page, "native-condition-sequence", action + " [sonst/immer]")
                expect(page.locator("#native-condition-selection :is(input,textarea)").first).to_have_value(
                    action)
                def steps():
                    return page.locator("#native-action-steps textarea")
                if width == 1440:
                    if distance:
                        select(page, "native-action-kind", ROOM_POINT_DISTANCE_KIND)
                        select(page, "native-action-actor", "Variable: SavedX")
                        select(page, "native-action-animation", "Variable: SavedY")
                        select(page, "native-action-target", "Variable: Distance")
                        for axis, value in (("x", "220"), ("y", "100")):
                            field = page.locator(f"#native-action-{axis} input")
                            field.fill(value)
                            field.press("Tab")
                        page.locator("#native-action-add-selected").click()
                        expect(steps()).to_have_value(re.compile(r"Abstand:.*SavedX, SavedY.*220, 100.*Distance"))
                    elif restore:
                        select(page, "native-action-kind", position_kind)
                        select(page, "native-action-actor", "SpeakerRobot")
                        select(page, "native-action-target", "Variable: SavedX")
                        select(page, "native-action-animation", "Variable: SavedY")
                        page.locator("#native-action-add-selected").click()
                        expect(steps()).to_have_value(re.compile(r"SpeakerRobot.*SavedX, SavedY"))
                        if walk:
                            select(page, "native-action-kind", "Auf Actor warten")
                            select(page, "native-action-actor", "SpeakerRobot")
                            page.locator("#native-action-add-selected").click()
                            expect(steps()).to_have_value(re.compile(r"warten.*SpeakerRobot|SpeakerRobot.*warten",re.I))
                    else:
                        for label, token, target in sources:
                            select(page, "native-action-kind", ROOM_POSITION_VALUE_KIND)
                            select(page, "native-action-actor", label)
                            select(page, "native-action-target", "Variable: " + target[4:])
                            page.locator("#native-action-add-selected").click()
                            expect(steps()).to_have_value(re.compile(re.escape(token.split(":")[2])+r".*"+target[4:]))
                    download(page, "studio-project-save", "studio-project-download", saved)
                    actual_story, actual = parse_studio_project(saved.read_text())
                    assert actual_story == story and parse_document(actual) == parse_document(expected)
                else:
                    if distance:
                        picker = page.locator("#native-action-step-pick")
                        picker.get_by_role("combobox").click()
                        picker.get_by_role("option", name=re.compile(r"Abstand:.*SavedX, SavedY.*220, 100.*Distance")).click()
                        expect(page.locator("#native-action-kind [role=combobox]")).to_have_value(ROOM_POINT_DISTANCE_KIND)
                        for field, value in (("actor", "SavedX"), ("animation", "SavedY"), ("target", "Distance")):
                            expect(page.locator(f"#native-action-{field} [role=combobox]")).to_have_value("Variable: " + value)
                        expect(page.locator("#native-action-x input")).to_have_value("220")
                        expect(page.locator("#native-action-y input")).to_have_value("100")
                    elif restore:
                        picker = page.locator("#native-action-step-pick")
                        box = picker.get_by_role("combobox")
                        if "SavedX, SavedY" not in box.input_value():
                            box.click()
                            picker.get_by_role("option", name=re.compile(r"SpeakerRobot.*SavedX, SavedY")).click()
                        expect(page.locator("#native-action-kind [role=combobox]")).to_have_value(position_kind)
                        expect(page.locator("#native-action-actor [role=combobox]")).to_have_value("SpeakerRobot")
                        expect(page.locator("#native-action-target [role=combobox]")).to_have_value("Variable: SavedX")
                        expect(page.locator("#native-action-animation [role=combobox]")).to_have_value("Variable: SavedY")
                    else:
                        for label, token, target in sources:
                            actor = token.split(":")[2]
                            picker = page.locator("#native-action-step-pick")
                            box = picker.get_by_role("combobox")
                            pattern = re.compile(re.escape(actor) + r".*" + target[4:])
                            if not pattern.search(box.input_value()):
                                box.click()
                                picker.get_by_role("option", name=pattern).click()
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
    run(Path(sys.argv[1]), "--restore" in sys.argv[2:], "--walk" in sys.argv[2:], "--distance" in sys.argv[2:],
        "--geometry" in sys.argv[2:])
