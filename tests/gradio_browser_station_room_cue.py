"""Author Station's normal warning cue through Chrome, then save/reopen/export."""
from dataclasses import replace
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys
import time
from shutil import copyfile
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from playwright.sync_api import sync_playwright

from adventure_studio.scumm_project import DelayStep, RoomCueStep, SetGameVariableStep, SoundEffectStep, parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    append_sequence_step, duplicate_sequence_variant, replace_sequence_step, sequence_choices, set_sequence_condition,
)
from examples.build_station import EXAMPLE, author_project

from station_room_entry_fixture import (
    ARRIVAL_ID, ARRIVAL_COLOR, CEILING_INDEX, COMPLETED_COLOR, IDLE_COLOR, prepare_sound,
    verify_service_fixture,
)


PUZZLE_STATE = "var:Diagnose"


def puzzle_witness(project, verb="Pull", *, game_start=False, room_exit=False):
    story, raw = parse_studio_project(project)
    identity = f"Service|StatusPanel|{verb}"
    raw = append_sequence_step(raw, "Service", "StatusPanel", verb, "Raummeldung anzeigen",
                               None, None, None, None, 120, 28,
                               subtitle=("SYSTEM BEREIT" if game_start else
                                         "PRUEFVERMERK EINS" if room_exit else "DIAGNOSE LAEUFT"))
    raw = set_sequence_condition(raw, identity, PUZZLE_STATE, 1)
    outcomes = ((2, "DOPPELTER START", 54),) if game_start else (
        (2, "PRUEFVERMERK ZWEI", 54),) if room_exit else (
        (2, "BEFUND VERFUEGBAR", 54), (-1, "DIAGNOSE ABGEBROCHEN", 76),
    )
    for result, text, y in outcomes:
        origin, = [key for _, key in sequence_choices(raw) if key == identity + "|var:Diagnose|1"]
        raw = duplicate_sequence_variant(raw, origin, PUZZLE_STATE, result)
        branch, = [key for _, key in sequence_choices(raw) if key == identity + f"|var:Diagnose|{result}"]
        raw = replace_sequence_step(raw, branch, 0, "Raummeldung anzeigen",
                                    None, None, None, None, 120, y, "S", text)
    return canonical_studio_project(story, raw)


def rgb_hex(color):
    return "#{:02x}{:02x}{:02x}".format(*color)


def run(output, *, author_only=False, authored=None, entry=False, puzzle=False, gamewide=False,
        game_start=False, room_exit=False, mobile=False):
    if sum((entry, puzzle, gamewide, game_start, room_exit)) > 1:
        raise ValueError("Each cue lifecycle is verified in its own project.")
    output.mkdir(parents=True, exist_ok=True)
    source = output / "station-existing.studio.json"
    if authored is None:
        with TemporaryDirectory() as work:
            project = author_project(EXAMPLE.read_text(), Path(work))
        source.write_text(puzzle_witness(project, "LookAt" if gamewide or game_start or room_exit else "Pull",
                                         game_start=game_start, room_exit=room_exit)
                          if puzzle or gamewide or game_start or room_exit else project, encoding="utf-8")
    else:
        copyfile(authored / source.name, source)
    initial_story, original = parse_studio_project(source.read_text())
    if entry:
        verify_service_fixture(parse_document(original))
        entry_sound = prepare_sound(output)

    with sync_playwright() as pw:
        exe = os.environ.get("ADVENTURE_STUDIO_TEST_CHROME")
        browser = pw.chromium.launch(headless=True, args=["--no-sandbox"],
                                     **({"executable_path": exe} if exe else {"channel": "chrome"}))
        page = browser.new_page(viewport={"width": 390 if mobile else 1440, "height": 844 if mobile else 900},
                                accept_downloads=True)
        page.set_default_timeout(60000)
        for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
            page.route(f"https://{host}/**", lambda route: route.abort())

        def field(id):
            return f"#{id} textarea, #{id} input"

        def visible(selector, name=None, *, action="read", expected=None, timeout=15):
            # Keep checks in the live DOM rather than resolving a second
            # Locator/ElementHandle while Gradio redraws the native editor.
            # Pointer actions still use the real, unobstructed browser target.
            def matcher(value):
                return [value.pattern, True] if isinstance(value, re.Pattern) else [value, False]
            args = [selector, matcher(name), action, matcher(expected)]
            deadline = time.monotonic() + timeout
            state = None
            def read():
                return page.evaluate("""([selector, target, action, expected]) => {
                    const test = (value, matcher) => matcher[0] === null ||
                        (matcher[1] ? new RegExp(matcher[0]).test(value) : value === matcher[0]);
                    const label = node => (node.getAttribute('aria-label') ||
                        [...(node.labels || [])].map(item => item.textContent).join(' ') ||
                        node.textContent).trim();
                    const nodes = [...document.querySelectorAll(selector)];
                    const shown = el => el.getClientRects().length > 0 &&
                        getComputedStyle(el).visibility === 'visible';
                    const node = nodes.find(el => shown(el) && test(label(el), target));
                    if (!node) return {matches: false, candidates: nodes.slice(0, 5)
                        .map(el => ({label: label(el), shown: shown(el), html: el.outerHTML.slice(0, 260)}))};
                    const current = node.getAttribute('aria-selected') ??
                        (node.type === 'radio' ? String(node.checked) : node.value) ?? '';
                    if (action !== 'click') return {current, matches: test(current, expected)};
                    node.scrollIntoView({block: 'center', inline: 'nearest'});
                    const rect = node.getBoundingClientRect();
                    const x = rect.x + rect.width / 2, y = rect.y + rect.height / 2;
                    const hit = document.elementFromPoint(x, y);
                    return {x, y, matches: !node.disabled && node.getAttribute('aria-disabled') !== 'true'
                            && node.contains(hit), hit: hit?.outerHTML.slice(0, 250)};
                }""", args)
            def finish(state):
                if action == "click":
                    page.mouse.click(state["x"], state["y"])
                return state
            while time.monotonic() < deadline:
                state = read()
                if state["matches"]:
                    return finish(state)
                time.sleep(.075)
            # Headless Chrome can commit a queued UI repaint while taking a
            # screenshot. Recheck the actually rendered control once, rather
            # than treating the pre-frame polling result as its final state.
            try:
                page.screenshot(path=str(output / "browser-failure.png"), timeout=3000)
            except Exception:
                pass
            painted = read()
            if painted["matches"]:
                return finish(painted)
            raise AssertionError(f"{action} {selector} {name!r} expected {expected!r}; "
                                 f"before repaint: {state}; after repaint: {painted}")

        def click(id):
            visible("#" + id, action="click")

        def select(id, name, *, label=None):
            # Wait for the new action's operand rather than opening the old
            # picker while its queued redraw is still in flight.
            root = "#" + id
            box = root + " [role=combobox]"
            if label is not None:
                # The visible component caption is the readiness signal; a
                # remounted input need not retain the old accessible label.
                visible(root, re.compile("^" + re.escape(label) + r"(?:\s|$)"))
            current = visible(box)["current"]
            already_selected = name.search(current) is not None if isinstance(name, re.Pattern) else current == name
            if not already_selected:
                visible(box, action="click")
                visible(root + " [role=option]", name, action="click")
            visible(box, expected=name)
            return not already_selected

        def download(button, wrapper, file):
            click(button)
            link = f"#{wrapper} a[download]"
            visible(link, timeout=240)
            with page.expect_download() as downloaded:
                visible(link, action="click")
            downloaded.value.save_as(str(file))

        def load(path):
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            visible(field("story-change-report"), expected="Gemeinsames Studio-Projekt geladen", timeout=60)
            if mobile:
                page.get_by_role("button", name="More tabs", exact=True).click()
                page.get_by_role("button", name="Native Interaktionsabläufe", exact=True).click()
            else:
                visible("[role=tab]", "Native Interaktionsabläufe", action="click")
            visible("[role=tab]", "Native Interaktionsabläufe", expected="true")
            select("native-room", "Service")

        def section(name):
            # Gradio's radio labels wrap the native input. Click the visible
            # label and use the persisted step list to verify the section.
            visible("#room-cue-section label", name, action="click")

        def choose_warning():
            visible("#native-action-cue label", "Warnsignal", action="click")
            visible("#native-action-cue input[type=radio]", "Warnsignal", expected="true")

        def value(id, data, *, label=None):
            box = field(id)
            visible(box, label, action="click")
            page.keyboard.press("Control+a")
            page.keyboard.press("Backspace")
            page.keyboard.insert_text(str(data))
            page.keyboard.press("Tab")
            visible(box, label, expected=str(data))

        def append(kind, rendered_label, number=None, target=None, color=None):
            select("room-cue-action", kind)
            if target:
                caption = {"Objektzustand setzen": "Objekt", "Spielvariable setzen": "Spielwert wählen oder Namen eingeben",
                           "Spielvariable ändern": "Spielwert wählen oder Namen eingeben"}
                select("room-cue-target", target, label=caption.get(kind, "Ton"))
            if number is not None:
                value("room-cue-value", number, label={
                    "Objektzustand setzen": "Objektzustand", "Warten": "Sekunden",
                    "Raumfarbe setzen": "Palettenplatz", "Spielvariable setzen": "Neuer Wert",
                    "Spielvariable ändern": "Änderung um",
                }[kind])
            if color:
                value("room-cue-color", color, label="Farbe (Hex)")
            click("room-cue-add")
            count = int(rendered_label[0])
            visible(field("room-cue-status"),
                    expected=f"Aktionen gespeichert: {count} {'Schritt' if count == 1 else 'Schritte'}.")
            visible("#room-cue-step [role=combobox]", action="click")
            visible("#room-cue-step [role=option]", re.compile(rendered_label))
            page.keyboard.press("Escape")

        proof = ("arrival" if entry else "shared-diagnosis" if gamewide
                 else "start-event" if game_start else "exit-event" if room_exit else "warning")
        event_label = "Nachbereitung" if room_exit else "Systembereitschaft"
        event_trigger = "Beim Verlassen" if room_exit else "Beim Spielstart"
        saved = output / f"station-{proof}.studio.json"
        if authored is None:
            load(source)
        if entry and authored is None:
            page.locator("#native-voc-file input[type=file]").set_input_files(str(entry_sound))
            value("native-voc-id", ARRIVAL_ID)
            visible("button", "VOC dem Raum zuweisen", action="click")
            visible(field("native-project-report"), expected=re.compile(f"VOC {ARRIVAL_ID} für Service gespeichert"))
            value("room-cue-name", "Ankunftssignal")
            start_on_entry = page.locator("#room-cue-trigger").get_by_role("radio", name="Beim Betreten")
            start_on_entry.check()
            visible("#room-cue-trigger input[type=radio]", "Beim Betreten", expected="true")
            click("room-cue-save")
            visible(field("room-cue-status"), expected="Hintergrundablauf gespeichert.")
            visible("#room-cue-trigger input[type=radio]", "Beim Betreten", expected="true")
            append("Raumfarbe setzen", r"1[.] Raumfarbe: Platz 9", number=CEILING_INDEX, color=rgb_hex(ARRIVAL_COLOR))
            append("Sound starten", rf"2[.] Sound {ARRIVAL_ID}: starten", target=ARRIVAL_ID)
            append("Warten", r"3[.] Warten: 3 s", number=3)
            append("Sound stoppen", rf"4[.] Sound {ARRIVAL_ID}: stoppen", target=ARRIVAL_ID)
            append("Raumfarbe setzen", r"5[.] Raumfarbe: Platz 9", number=CEILING_INDEX, color=rgb_hex(COMPLETED_COLOR))
            section("Beim Stoppen")
            append("Sound stoppen", rf"1[.] Sound {ARRIVAL_ID}: stoppen", target=ARRIVAL_ID)
            append("Raumfarbe setzen", r"2[.] Raumfarbe: Platz 9", number=CEILING_INDEX, color=rgb_hex(IDLE_COLOR))
            download("studio-project-save", "studio-project-download", saved)
        elif (game_start or room_exit) and authored is None:
            value("room-cue-name", event_label)
            visible("#room-cue-scope label", "Spielweit", action="click")
            visible("#room-cue-trigger label", event_trigger, action="click")
            visible("#room-cue-trigger input[type=radio]", event_trigger, expected="true")
            click("room-cue-save")
            visible(field("room-cue-status"), expected="Hintergrundablauf gespeichert.")
            if room_exit:
                append("Warten", r"1[.] Warten: 3 s", number=3)
            append("Spielvariable ändern",
                   rf"{2 if room_exit else 1}[.] Spielvariable Diagnose: Änderung [+]1", number=1, target="Diagnose")
            download("studio-project-save", "studio-project-download", saved)
        elif gamewide and authored is None:
            value("room-cue-name", "Wartungsdiagnose")
            visible("#room-cue-scope label", "Spielweit", action="click")
            visible("#room-cue-scope input[type=radio]", "Spielweit", expected="true")
            click("room-cue-save")
            visible(field("room-cue-status"), expected="Hintergrundablauf gespeichert.")
            append("Spielvariable setzen", r"1[.] Spielvariable Diagnose = 1", number=1, target="Diagnose")
            append("Warten", r"2[.] Warten: 8 s", number=8)
            append("Spielvariable setzen", r"3[.] Spielvariable Diagnose = 2", number=2, target="Diagnose")
            section("Beim Stoppen")
            append("Spielvariable setzen", r"1[.] Spielvariable Diagnose = -1", number=-1, target="Diagnose")
            for room, target, verb, op in (("Service", "StatusPanel", "Pull", "starten"),
                                          ("Service", "StatusPanel", "Close", "stoppen"),
                                          ("Control", "Door", "Push", "starten"),
                                          ("Control", "Door", "Pull", "stoppen")):
                select("native-room", room)
                select("native-hotspot", target)
                select("native-action-verb", verb)
                select("native-action-kind", f"Hintergrundablauf {op}")
                visible("#native-action-cue label", "Wartungsdiagnose (spielweit)", action="click")
                visible("#native-action-cue input[type=radio]", "Wartungsdiagnose (spielweit)", expected="true")
                click("native-action-add")
                visible(field("native-action-steps"), expected=re.compile(f"Hintergrundablauf {op}: Wartungsdiagnose"))
            download("studio-project-save", "studio-project-download", saved)
        elif authored is None:
            value("room-cue-name", "Warnsignal")
            click("room-cue-save")
            visible(field("room-cue-status"), expected="Hintergrundablauf gespeichert.")
            visible(field("room-cue-select"), expected="Warnsignal")
            offset = int(puzzle)
            if puzzle:
                append("Spielvariable setzen", r"1[.] Spielvariable Diagnose = 1", number=1, target="Diagnose")
            append("Sound starten", rf"{1+offset}[.] Sound StationSiren: starten", target="StationSiren")
            append("Warten", rf"{2+offset}[.] Warten: 3 s", number=3)
            append("Sound stoppen", rf"{3+offset}[.] Sound StationSiren: stoppen", target="StationSiren")
            append("Objektzustand setzen", rf"{4+offset}[.] .*AlarmPanel.*", number=1, target="Alarm ausloesen (AlarmPanel)")
            append("Raumfarbe setzen", rf"{5+offset}[.] Raumfarbe: Platz 9", number=9, color="#de50aa")
            if puzzle:
                append("Spielvariable setzen", r"7[.] Spielvariable Diagnose = 2", number=2, target="Diagnose")
            section("Beim Stoppen")
            append("Sound stoppen", r"1[.] Sound StationSiren: stoppen", target="StationSiren")
            append("Objektzustand setzen", r"2[.] .*AlarmPanel.*", number=1, target="Alarm ausloesen (AlarmPanel)")
            if puzzle:
                append("Spielvariable setzen", r"3[.] Spielvariable Diagnose = -1", number=-1, target="Diagnose")

            if select("native-condition-sequence", re.compile("^Service / AlarmPanel / Push")):
                visible(field("native-action-step-selection"), expected="Service / AlarmPanel / Push / Schritt 1")
            visible("[role=combobox]", "Schritt auswählen", action="click")
            visible("[role=option]", "3. Sound StationSiren: starten", action="click")
            visible(field("native-action-step-selection"), expected="Service / AlarmPanel / Push / Schritt 3")
            select("native-action-kind", "Hintergrundablauf starten")
            choose_warning()
            visible("[role=combobox]", "Schritt auswählen", expected="3. Sound StationSiren: starten")
            visible(field("native-action-step-selection"), expected="Service / AlarmPanel / Push / Schritt 3")
            click("native-action-replace")
            visible(field("native-action-steps"), expected=re.compile("3[.] Hintergrundablauf starten: Warnsignal"))

            if select("native-condition-sequence", re.compile("^Service / StatusPanel / Push")):
                visible(field("native-action-step-selection"), expected="Service / StatusPanel / Push / Schritt 1")
            select("native-action-kind", "Hintergrundablauf stoppen")
            choose_warning()
            click("native-action-add-selected")
            visible(field("native-action-steps"), expected=re.compile("Hintergrundablauf stoppen: Warnsignal"))

            download("studio-project-save", "studio-project-download", saved)
        else:
            copyfile(authored / saved.name, saved)
        print(f"Verified input Studio save: {sha256(saved.read_bytes()).hexdigest()}", flush=True)
        story, native = parse_studio_project(saved.read_text())
        assert story == initial_story
        doc = parse_document(native)
        cue, = doc.room_cues
        original = parse_document(original)
        if entry:
            assert cue.room == "Service" and cue.label == "Ankunftssignal" and cue.start_on_entry
            assert isinstance(cue.steps[2], DelayStep) and cue.steps[2].seconds == 3
            asset, = (item for item in doc.sound_assets if item.id == ARRIVAL_ID and item.room == "Service")
            assert asset.voc == entry_sound.read_bytes()
            assert doc == replace(original, room_cues=(cue,), sound_assets=doc.sound_assets)
            assert tuple(item for item in doc.sound_assets if item != asset) == original.sound_assets
        elif game_start or room_exit:
            assert cue.room == "Service" and cue.scope == "game" and cue.label == event_label
            assert cue.start_on_game == game_start and cue.start_on_exit == room_exit and not cue.start_on_entry
            expected_steps = (DelayStep(3),) if room_exit else ()
            assert cue.steps == (*expected_steps, SetGameVariableStep("Diagnose", 1, relative=True))
            assert not cue.on_cancel and doc == replace(original, room_cues=(cue,))
        elif gamewide:
            assert cue.room == "Service" and cue.scope == "game" and cue.label == "Wartungsdiagnose"
            assert cue.steps == (SetGameVariableStep("Diagnose", 1), DelayStep(8), SetGameVariableStep("Diagnose", 2))
            assert cue.on_cancel == (SetGameVariableStep("Diagnose", -1),)
            linked_steps = {(seq.room, seq.hotspot_id, seq.verb, step.operation)
                            for seq in doc.interaction_sequences for step in seq.steps
                            if isinstance(step, RoomCueStep) and step.cue_id == cue.id}
            assert linked_steps == {("Service", "StatusPanel", "Pull", "start"), ("Service", "StatusPanel", "Close", "stop"),
                                    ("Control", "Door", "Push", "start"), ("Control", "Door", "Pull", "stop")}
            assert all(item in doc.interaction_sequences for item in original.interaction_sequences)
        else:
            assert cue.room == "Service" and cue.label == "Warnsignal"
            wait = cue.steps[1 + int(puzzle)]
            assert isinstance(wait, DelayStep) and wait.seconds == 3
            assert len(cue.steps) == 5 + 2 * puzzle and len(cue.on_cancel) == 2 + puzzle
            if puzzle:
                assert cue.steps[0] == SetGameVariableStep("Diagnose", 1)
                assert cue.steps[-1] == SetGameVariableStep("Diagnose", 2)
                assert cue.on_cancel[-1] == SetGameVariableStep("Diagnose", -1)
            expected = []
            for sequence in original.interaction_sequences:
                scope = sequence.room, sequence.hotspot_id, sequence.verb
                if scope == ("Service", "AlarmPanel", "Push"):
                    assert sequence.steps[2] == SoundEffectStep("StationSiren", "start")
                    sequence = replace(sequence, steps=(*sequence.steps[:2], RoomCueStep(cue.id, "start"),
                                                        *sequence.steps[3:]))
                if scope == ("Service", "StatusPanel", "Push"):
                    sequence = replace(sequence, steps=(*sequence.steps, RoomCueStep(cue.id, "stop")))
                expected.append(sequence)
            assert doc == replace(original, room_cues=(cue,), interaction_sequences=tuple(expected))

        print("Open saved Studio project in the browser", flush=True)
        load(saved)
        if entry:
            select("room-cue-select", "Ankunftssignal")
            visible("#room-cue-trigger input[type=radio]", "Beim Betreten", expected="true")
            section("Ablauf")
            select("room-cue-step", "3. Warten: 3 s")
            visible(field("room-cue-value"), "Sekunden", expected="3")
        elif game_start or room_exit:
            select("room-cue-select", event_label)
            visible("#room-cue-scope input[type=radio]", "Spielweit", expected="true")
            visible("#room-cue-trigger input[type=radio]", event_trigger, expected="true")
            if room_exit:
                select("room-cue-step", "1. Warten: 3 s")
                visible(field("room-cue-value"), "Sekunden", expected="3")
            select("room-cue-step", re.compile(rf"{2 if room_exit else 1}[.] Spielvariable Diagnose: Änderung [+]1"))
            visible(field("room-cue-value"), "Änderung um", expected="1")
            if mobile:
                trigger = page.locator("#room-cue-trigger")
                trigger.scroll_into_view_if_needed()
                rect = trigger.bounding_box()
                assert rect and rect["x"] >= 0 and rect["x"] + rect["width"] <= 391, rect
                page.screenshot(path=str(output / f"mobile-{proof}-trigger.png"))
        elif gamewide:
            select("room-cue-select", "Wartungsdiagnose")
            visible("#room-cue-scope input[type=radio]", "Spielweit", expected="true")
            section("Ablauf")
            select("room-cue-step", "2. Warten: 8 s")
            visible(field("room-cue-value"), "Sekunden", expected="8")
            if mobile:
                scope = page.locator("#room-cue-scope")
                scope.scroll_into_view_if_needed()
                rect = scope.bounding_box()
                assert rect and rect["x"] >= 0 and rect["x"] + rect["width"] <= 391, rect
                page.screenshot(path=str(output / "mobile-game-wide-scope.png"))
            for label, action in (("Control / Door / Push [sonst/immer]", "starten"),
                                  ("Service / StatusPanel / Close [sonst/immer]", "stoppen")):
                select("native-condition-sequence", label)
                visible(field("native-action-steps"), expected=re.compile(f"Hintergrundablauf {action}: Wartungsdiagnose"))
        else:
            print("Check the reopened warning and its stored duration", flush=True)
            select("room-cue-select", "Warnsignal")
            section("Ablauf")
            select("room-cue-step", f"{2+int(puzzle)}. Warten: 3 s")
            visible(field("room-cue-value"), "Sekunden", expected="3")
            if puzzle:
                select("room-cue-step", "7. Spielvariable Diagnose = 2")
                visible(field("room-cue-value"), "Neuer Wert", expected="2")
                section("Beim Stoppen")
                select("room-cue-step", "3. Spielvariable Diagnose = -1")
                visible(field("room-cue-value"), "Neuer Wert", expected="-1")
            select("native-condition-sequence", re.compile("^Service / StatusPanel / Push"))
            visible(field("native-action-steps"), expected=re.compile("Hintergrundablauf stoppen: Warnsignal"))

        if author_only:
            (output / "browser-authoring.json").write_text(json.dumps({
                "passed": True, "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
            }, indent=2) + "\n")
            browser.close()
            return

        print("Export the reopened project through the visible Studio controls", flush=True)
        # The configured compiler path is shared with the native export in this tab.
        linked = output / f"station-{proof}.zip"
        download("native-game-export-button", "native-game-export-file", linked)
        with ZipFile(linked) as bundle:
            assert parse_document(bundle.read("project.json").decode()) == doc
            hashes = {name: sha256(bundle.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
        (output / "browser-room-cue.json").write_text(json.dumps({
            "passed": True, **({"mode": "game-start"} if game_start else {"mode": "game-wide"} if gamewide
                               else {"mode": "room-exit"} if room_exit else {"mode": "puzzle-state"} if puzzle else {}),
            "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
            "archive_sha256": sha256(linked.read_bytes()).hexdigest(), "linked_sha256": hashes,
        }, indent=2) + "\n")
        browser.close()


if __name__ == "__main__":
    args = sys.argv[2:]
    authored = Path(args[args.index("--reopen-existing") + 1]) if "--reopen-existing" in args else None
    run(Path(sys.argv[1]), author_only="--author-only" in args, authored=authored,
        entry="--entry" in args, puzzle="--puzzle-state" in args, gamewide="--game-wide" in args,
        game_start="--game-start" in args, room_exit="--room-exit" in args, mobile="--mobile" in args)
