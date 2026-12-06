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

from adventure_studio.scumm_project import DelayStep, RoomCueStep, SoundEffectStep, parse_document
from adventure_studio.studio_project import parse_studio_project
from examples.build_station import EXAMPLE, author_project


def run(output, *, author_only=False, authored=None):
    output.mkdir(parents=True, exist_ok=True)
    source = output / "station-existing.studio.json"
    if authored is None:
        with TemporaryDirectory() as work:
            source.write_text(author_project(EXAMPLE.read_text(), Path(work)), encoding="utf-8")
    else:
        copyfile(authored / source.name, source)
    initial_story, original = parse_studio_project(source.read_text())

    with sync_playwright() as pw:
        exe = os.environ.get("ADVENTURE_STUDIO_TEST_CHROME")
        browser = pw.chromium.launch(headless=True, args=["--no-sandbox"],
                                     **({"executable_path": exe} if exe else {"channel": "chrome"}))
        page = browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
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
                select("room-cue-target", target, label="Objekt" if kind == "Objektzustand setzen" else "Ton")
            if number is not None:
                value("room-cue-value", number, label={
                    "Objektzustand setzen": "Objektzustand", "Warten": "Sekunden",
                    "Raumfarbe setzen": "Palettenplatz",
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

        saved = output / "station-warning.studio.json"
        if authored is None:
            load(source)
            value("room-cue-name", "Warnsignal")
            click("room-cue-save")
            visible(field("room-cue-status"), expected="Hintergrundablauf gespeichert.")
            visible(field("room-cue-select"), expected="Warnsignal")
            append("Sound starten", r"1[.] Sound StationSiren: starten", target="StationSiren")
            append("Warten", r"2[.] Warten: 3 s", number=3)
            append("Sound stoppen", r"3[.] Sound StationSiren: stoppen", target="StationSiren")
            append("Objektzustand setzen", r"4[.] .*AlarmPanel.*", number=1, target="Alarm ausloesen (AlarmPanel)")
            append("Raumfarbe setzen", r"5[.] Raumfarbe: Platz 9", number=9, color="#de50aa")
            section("Beim Stoppen")
            append("Sound stoppen", r"1[.] Sound StationSiren: stoppen", target="StationSiren")
            append("Objektzustand setzen", r"2[.] .*AlarmPanel.*", number=1, target="Alarm ausloesen (AlarmPanel)")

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
        assert cue.room == "Service" and cue.label == "Warnsignal"
        assert isinstance(cue.steps[1], DelayStep) and cue.steps[1].seconds == 3
        assert len(cue.steps) == 5 and len(cue.on_cancel) == 2
        original = parse_document(original)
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
        print("Check the reopened warning and its stored duration", flush=True)
        select("room-cue-select", "Warnsignal")
        section("Ablauf")
        select("room-cue-step", "2. Warten: 3 s")
        visible(field("room-cue-value"), "Sekunden", expected="3")
        select("native-condition-sequence", re.compile("^Service / StatusPanel / Push"))
        visible(field("native-action-steps"), expected=re.compile("Hintergrundablauf stoppen: Warnsignal"))

        if author_only:
            (output / "browser-authoring.json").write_text(json.dumps({
                "passed": True, "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
            }, indent=2) + "\n")
            browser.close()
            return

        print("Export the reopened project through the visible Studio controls", flush=True)
        visible("button", "Spielbares SCUMM-ZIP erzeugen (experimentell)", action="click")
        value("studio-scummc-path", os.environ["ADVENTURE_STUDIO_SCUMMC"])
        linked = output / "station-warning.zip"
        download("native-game-export-button", "native-game-export-file", linked)
        with ZipFile(linked) as bundle:
            assert parse_document(bundle.read("project.json").decode()) == doc
            hashes = {name: sha256(bundle.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
        (output / "browser-room-cue.json").write_text(json.dumps({
            "passed": True, "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
            "archive_sha256": sha256(linked.read_bytes()).hexdigest(), "linked_sha256": hashes,
        }, indent=2) + "\n")
        browser.close()


if __name__ == "__main__":
    args = sys.argv[2:]
    authored = Path(args[args.index("--reopen-existing") + 1]) if "--reopen-existing" in args else None
    run(Path(sys.argv[1]), author_only="--author-only" in args, authored=authored)
