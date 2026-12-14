"""Set one specific and one general inventory trigger in ordinary Studio."""

from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import time

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    append_sequence_step, duplicate_sequence_variant, edit_room_cue_action, replace_sequence_step,
    save_room_cue, set_sequence_condition,
)
from examples.build_station import EXAMPLE, author_project

ROOM, NAME = "Service", "Inventar am Statuspult"
FILTERED = "Nur Werkzeug"
TOOL = "Control::Tool"
LABEL = "Bei einer Inventaraktion"
VALUE = "var:Inventarsignale"
MATCHES = "var:WerkzeugSignale"
READ = "Service|StatusPanel|LookAt"
TEXT = ("INVENTAR NULL WERKZEUG NULL", "INVENTAR EINS WERKZEUG NULL", "INVENTAR ZWEI WERKZEUG EINS")
ROWS = (28, 54, 76)


def seed():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    for name, value in ((NAME, VALUE), (FILTERED, MATCHES)):
        raw, cue = save_room_cue(raw, ROOM, None, name, scope="game")
        raw = edit_room_cue_action(raw, ROOM, cue, "steps", "append", kind="Spielvariable ändern",
                                   target_id=value, amount=1)
    raw = append_sequence_step(raw, ROOM, "StatusPanel", "LookAt", "Raummeldung anzeigen",
                               None, None, None, None, 120, ROWS[0], subtitle=TEXT[0])
    raw = set_sequence_condition(raw, READ, VALUE, 0, second_target=MATCHES, second_value=0)
    def ref(model, any_count, matching):
        from adventure_studio.studio_sequences import sequence_choices
        [key] = [key for _, key in sequence_choices(model)
                 if key.startswith(f"{READ}|{VALUE}|{any_count}|") and f"|{MATCHES}|==|{matching}|" in key + "|"]
        return key
    for count, matches in ((1, 0), (2, 1)):
        raw = duplicate_sequence_variant(raw, ref(raw, 0, 0), VALUE, count,
                                         second_target=MATCHES, second_value=matches)
        raw = replace_sequence_step(raw, ref(raw, count, matches), 0, "Raummeldung anzeigen",
                                    None, None, None, None, 120, ROWS[count], "S", TEXT[count])
    return story, raw


def browser(output):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import download, open_project, select

    output.mkdir(parents=True, exist_ok=True)
    story, raw = seed()
    source, saved, mobile = (output / name for name in ("source.studio.json", "saved.studio.json", "mobile.studio.json"))
    source.write_text(canonical_studio_project(story, raw))
    with sync_playwright() as pw:
        launch = ({"executable_path": os.environ["CHROME_EXECUTABLE"]} if os.environ.get("CHROME_EXECUTABLE")
                  else {"channel": "chrome"})
        engine = pw.chromium.launch(**launch, headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, entry in ((1440, source), (430, saved)):
            page = engine.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, entry, mobile=width == 430)
                expect(page.locator("#native-room [role=combobox]")).to_have_value(ROOM)
                item_box = page.locator("#room-cue-inventory-item [role=combobox]")
                control = page.locator("#room-cue-trigger").get_by_role("radio", name=LABEL, exact=True)
                for name, name_in_picker in ((NAME, "Jeder Gegenstand"), (FILTERED, "Werkzeug (Control)")):
                    select(page, "room-cue-select", name)
                    if width == 1440:
                        expect(page.locator("#room-cue-name textarea, #room-cue-name input")).to_have_value(name)
                        expect(page.locator("#room-cue-trigger").get_by_role(
                            "radio", name="Durch eine Interaktion")).to_be_checked()
                        page.locator("#room-cue-trigger label").filter(has_text=LABEL).click()
                        expect(control).to_be_checked()
                        expect(item_box).to_be_visible()
                        select(page, "room-cue-inventory-item", name_in_picker)
                        page.locator("#room-cue-save").click()
                        expect(page.locator("#room-cue-status textarea, #room-cue-status input")).to_have_value(
                            "Hintergrundablauf gespeichert.")
                    expect(control).to_be_checked()
                    expect(item_box).to_have_value(name_in_picker)
                requested = saved if width == 1440 else mobile
                download(page, "studio-project-save", "studio-project-download", requested)
                stored_story, stored_raw = parse_studio_project(requested.read_text())
                cues = {cue.label: cue for cue in parse_document(stored_raw).room_cues}
                assert stored_story == story
                assert set(cues) == {NAME, FILTERED}
                for name, target in ((NAME, None), (FILTERED, TOOL)):
                    cue = cues[name]
                    assert cue.scope == "game" and cue.start_on_inventory_update
                    assert cue.inventory_update_item == target
                    assert not any((cue.start_on_game, cue.start_on_entry, cue.start_on_exit))
                if os.environ.get("CHECK_EDITOR_ONLY") != "1":
                    download(page, "native-game-export-button", "native-game-export-file", output / f"{width}.zip")
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                (output / f"chrome-{width}-aria.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.context.close()
        engine.close()
    assert saved.read_bytes() == mobile.read_bytes()


def native(output):
    from PIL import ImageGrab
    from adventure_studio.scumm_dialogue_probe import _click, _run, _walk_click
    from adventure_studio.scumm_station_probe import ITEMS, PANELS, in_room, observation, run
    from check_v6_named_native_inspection import extract

    def witness(folder, process):
        def frame():
            assert process.poll() is None, "Original interpreter stopped"
            return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

        def wait(label, condition):
            deadline = time.monotonic() + 10
            while time.monotonic() < deadline:
                image = frame()
                image.save(folder / f"scummvm-{label}.png")
                if result := condition(image, observation(folder, label)):
                    return result
                time.sleep(.075)
            raise AssertionError(f"Native event not observed: {label}")

        def read(label, expected):
            baseline = frame()
            _run(["xdotool", "mousemove", *map(str, PANELS["status"][2]), "sleep", ".2", "click", "3",
                  "sleep", ".25", "mousemove", "10", "10"], timeout=5)

            def notice(image, _):
                counts = []
                for y in ROWS:
                    box = (428, 184 + 2*y - 5, 720, 184 + 2*y + 28)
                    glyph = (65, 129, 189)
                    counts.append(sum(a != glyph and b == glyph for a, b in
                                      zip(baseline.crop(box).getdata(), image.crop(box).getdata())))
                hits = [i for i, count in enumerate(counts) if count >= 75]
                if not hits:
                    return None
                assert hits == [expected], (label, counts)
                return counts

            counts = wait(label, notice)
            time.sleep(2.1)
            return counts

        def pickup(room, key):
            before = observation_for_pickup(key + "-before")
            assert in_room(before, room) and before["pickups"][key] >= 40 and before["inventory"][key] < 10
            _click(328, 506)
            time.sleep(.2)
            _click(*ITEMS[key][2])
            return wait(key + "-picked", lambda _, seen: seen["inventory"][key]
                        if in_room(seen, room) and seen["pickups"][key] < 10 and seen["inventory"][key] >= 40 else None)

        def observation_for_pickup(label):
            frame().save(folder / f"scummvm-{label}.png")
            return observation(folder, label)

        def enter(room, target):
            _walk_click(*target)
            wait("enter-" + room, lambda _, seen: in_room(seen, room))
            time.sleep(.9)

        idle = read("no-ownership-notification", 0)
        relay = pickup("service", "relay")
        first = read("after-relay", 1)
        enter("control", (240, 400))
        enter("service", (768, 400))
        reentry = read("crossing-without-pickup", 1)
        enter("control", (240, 400))
        tool = pickup("control", "tool")
        enter("service", (768, 400))
        second = read("after-tool-in-different-room", 2)
        return {"unfiltered_counter_sequence": [0, 1, 1, 2], "tool_counter_sequence": [0, 0, 0, 1], "notice_ink": [idle, first, reentry, second],
                "pickup_pixels": {"relay": relay, "tool": tool}}

    archive = output / "430.zip"
    assert archive.read_bytes() == (output / "1440.zip").read_bytes()
    game = extract(archive, output / "linked")
    observed = run(game, output / "ownership", game / "project.json", service_observer=witness, service_check_only=True)
    assert observed["service_check_passed"]
    reference = run(game, output / "reference", game / "project.json")
    assert reference["passed"] and reference["native_both_endings_same_visible_consequence"]
    assert reference["native_checkpoint_unchanged"]
    (output / "inventory-item-reaction.json").write_text(json.dumps({
        **observed["service_observation"], "both_endings_passed": True, "checkpoint_unchanged": True,
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
        "linked_sha256": {p.name: sha256(p.read_bytes()).hexdigest() for p in game.glob("tentacle.00?")},
    }, indent=2) + "\n")


if __name__ == "__main__":
    {"browser": browser, "native": native}[sys.argv[1]](Path(sys.argv[2]))
