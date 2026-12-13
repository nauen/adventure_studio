"""Play the exact export of a table with two variable coordinates."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
import time

from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_room_notice import DEBUG_CHECKPOINT_KIND
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    append_sequence_step, duplicate_sequence_variant, replace_sequence_step,
    save_state_grid, sequence_choices, set_sequence_condition,
)
from examples.build_station import EXAMPLE, author_project
from test_native_scripted_checkpoint import LOAD, SAVE

ROOM, STATUS, ALARM = "Service", "StatusPanel", "AlarmPanel"
TABLE = "Schaltbrett"
ADDRESS = f"Wertetabelle: {TABLE} · Zeile aus BoardRow, Spalte aus BoardColumn"
ROW, COL, READ = "BoardRow", "BoardColumn", "BoardRead"
HIT, MISS, PASS, MUTATED = "AS_GRID_HIT", "AS_GRID_MISS", "AS_GRID_BOARD", "AS_GRID_ERASED"
SLOT = 9
AXES = (
    (STATUS, "status", "Close", 1, 3, HIT),
    (STATUS, "status", "Push", 2, 1, HIT),
    (STATUS, "status", "Pull", 0, 1, MISS),
    (ALARM, "alarm", "Pull", 1, 4, MISS),
    ("Back2", "return", "Close", 3, 1, MISS),
    ("Relay", "relay", "Close", 1, 0, MISS),
)


def axes_marker(row, column):
    return f"AS_AXES_R{row}_C{column}"


def seed():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    raw, key = save_state_grid(raw, None, TABLE, [[0, 5, 0], [0, 7, 11]])

    def add(target, verb, kind, value=None, amount=None, label=None):
        nonlocal raw
        raw = append_sequence_step(raw, ROOM, target, verb, kind, None, None, value, amount, subtitle=label)

    for target, _, verb, row, column, _ in AXES:
        for name, value in ((ROW, row), (COL, column)):
            add(target, verb, "Spielvariable setzen", "var:" + name, value)
        add(target, verb, DEBUG_CHECKPOINT_KIND, label=axes_marker(row, column))
    add(STATUS, "Open", "Spielvariable setzen", "var:" + READ, 77)
    add(STATUS, "LookAt", DEBUG_CHECKPOINT_KIND, label=MISS)
    raw = duplicate_sequence_variant(raw, f"{ROOM}|{STATUS}|LookAt", "var:" + READ, 513)
    guard = next(k for _, k in sequence_choices(raw) if k.startswith(f"{ROOM}|{STATUS}|LookAt|var:{READ}"))
    raw = replace_sequence_step(raw, guard, 0, DEBUG_CHECKPOINT_KIND, None, None, None, None, subtitle=HIT)

    add(ALARM, "Open", SAVE, amount=SLOT)
    add(ALARM, "Close", "Spielvariable setzen", f"var:grid:{key}:1:3", 0)
    add(ALARM, "Close", DEBUG_CHECKPOINT_KIND, label=MUTATED)
    add(ALARM, "Close", LOAD, amount=SLOT)
    add(ALARM, "LookAt", DEBUG_CHECKPOINT_KIND, label=PASS)
    raw = set_sequence_condition(raw, f"{ROOM}|{ALARM}|LookAt", f"var:grid:{key}:1:3", 513,
                                 second_target=f"var:grid:{key}:2:1", second_value=513,
                                 additional_conditions=(("and", f"var:grid:{key}:1:1", "==", 0),
                                                        ("and", f"var:grid:{key}:1:2", "==", 5),
                                                        ("and", f"var:grid:{key}:2:2", "==", 7),
                                                        ("and", f"var:grid:{key}:2:3", "==", 11)))
    return story, raw, key


def browser(output):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_raw_pcm_sound import open_project
    from gradio_browser_v6_costume_preload import download

    output.mkdir(parents=True, exist_ok=True)
    story, raw, key = seed()
    source, saved = (output / name for name in ("source.studio.json", "saved.studio.json"))
    source.write_text(canonical_studio_project(story, raw))
    guarded = f"{ROOM} / {STATUS} / LookAt [wenn Variable {READ} == 513]"
    active = f"gridvar:{key}:{ROW}:{COL}"
    with sync_playwright() as pw:
        app = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, entry in ((1440, source), (430, saved)):
            page = app.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())

            def pick(widget, label):
                control = page.locator(f"#{widget}").get_by_role("combobox")
                if control.input_value() != label:
                    control.click()
                    option = page.locator(f"#{widget}").get_by_role("option", name=label, exact=True)
                    if not option.count():
                        control.fill(label)
                    option.click()
                expect(control).to_have_value(label)

            def field(widget, value):
                control = page.locator(f"#{widget} input")
                control.fill(str(value))
                control.press("Tab")
                expect(control).to_have_value(str(value))

            def click(widget):
                page.locator(f"#{widget}").click()

            def current(widget):
                return page.locator(f"#{widget}").get_by_role("combobox")

            try:
                open_project(page, entry, mobile=width == 430)
                pick("native-room", ROOM)
                pick("native-hotspot", STATUS)
                if width == 1440:
                    pick("native-action-verb", "Open")
                    pick("native-action-kind", "Spielvariable setzen")
                    pick("grid-address-table", TABLE)
                    pick("grid-address-row", f"Spielwert: {ROW}")
                    pick("grid-address-column", f"Spielwert: {COL}")
                    click("grid-address-target")
                    expect(current("native-action-target")).to_have_value(ADDRESS)
                    field("native-action-amount", 513)
                    click("native-action-add")
                    steps = page.locator("#native-action-steps textarea")
                    expect(steps).to_have_value(re.compile("Spalte aus BoardColumn = 513"))
                    pick("native-action-kind", "Wert übernehmen")
                    expect(current("grid-address-row")).to_have_value(f"Spielwert: {ROW}")
                    expect(current("grid-address-column")).to_have_value(f"Spielwert: {COL}")
                    click("grid-address-source")
                    expect(current("native-action-actor")).to_have_value(ADDRESS)
                    pick("native-action-target", f"Variable: {READ}")
                    click("native-action-add")
                    expect(steps).to_have_value(re.compile("Wert aus Schaltbrett.*Spalte aus BoardColumn übernehmen"))
                    pick("native-condition-sequence", guarded)
                    expect(page.locator("#native-condition-selection input, #native-condition-selection textarea")).to_have_value(f"{ROOM} / {STATUS} / LookAt")
                    expect(current("native-condition-object")).to_have_value(f"Variable: {READ}")
                    click("grid-address-condition")
                    expect(current("native-condition-object")).to_have_value(ADDRESS)
                    pick("native-condition-operator", "!=")
                    field("native-condition-state", 0)
                    pick("native-second-target", f"Variable: {READ}")
                    field("native-second-value", 513)
                    expect(current("native-condition-object")).to_have_value(ADDRESS)
                    click("native-condition-save")
                    expect(current("native-condition-sequence")).to_have_value(re.compile("Spalte aus BoardColumn"))
                    path = saved
                else:
                    options = current("native-condition-sequence")
                    options.click()
                    page.locator("#native-condition-sequence").get_by_role("option").filter(
                        has_text="Spalte aus BoardColumn").click()
                    expect(current("native-condition-object")).to_have_value(ADDRESS)
                    expect(current("native-condition-operator")).to_have_value("!=")
                    expect(current("native-second-target")).to_have_value(f"Variable: {READ}")
                    path = output / "mobile.studio.json"
                download(page, "studio-project-save", "studio-project-download", path)
                saved_story, authored = parse_studio_project(path.read_text())
                doc = parse_document(authored)
                assert saved_story == story
                writer = next(s for s in doc.interaction_sequences if (s.room, s.hotspot_id, s.verb) == (ROOM, STATUS, "Open"))
                assert [(s.name, s.value) for s in writer.steps] == [(READ, 77), (active, 513), (READ, active)]
                match = next(s for s in doc.interaction_sequences if s.condition_variable == active)
                assert (match.condition_operator, match.condition_state, match.condition_second_target,
                        match.condition_second_value) == ("!=", 0, "var:" + READ, 513)
                download(page, "native-game-export-button", "native-game-export-file", output / f"{width}.zip")
            except Exception:
                page.screenshot(path=str(output / f"failure-{width}.png"), timeout=10000)
                (output / f"failure-{width}.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.context.close()
        app.close()
    assert saved.read_bytes() == (output / "mobile.studio.json").read_bytes()


def stock(output):
    from PIL import ImageGrab
    from adventure_studio.scumm_binary import _descendants, parse_chunks
    from adventure_studio.scumm_dialogue_probe import _click, _run
    from adventure_studio.scumm_station_probe import ITEMS, PANELS, run
    from check_v6_named_native_inspection import extract
    from replay_station_cue_capture import VERBS

    def witness(folder, process):
        log = folder / "scummvm.log"
        saves = Path(next(arg.split("=", 1)[1] for arg in process.args if arg.startswith("--savepath=")))
        checkpoint = saves / f"tentacle.c{SLOT:02d}"
        observed = []

        commands = {"Open": 4, "LookAt": 5, "Push": 6, "Close": 7, "Pull": 9}
        centers = {name: panel[2] for name, panel in PANELS.items()}
        centers.update({"return": (240, 400), "relay": ITEMS["relay"][2]})

        def read_log(offset=0):
            with log.open("rb") as stream:
                stream.seek(offset)
                return stream.read().decode(errors="replace")

        def press(verb, name="status", *, completes=True, marker=None):
            point = (420, 534) if verb == "Push" else VERBS[verb]
            event = re.compile(r"Area=1 cmd=(\d+) button=")
            for attempt in range(3):
                offset = log.stat().st_size
                if verb == "LookAt" and attempt:
                    _run(["xdotool", "key", "l"], timeout=5)
                else:
                    _click(*point)
                until = time.monotonic() + 1.1
                chosen = []
                while time.monotonic() < until and process.poll() is None:
                    chosen = [int(value) for value in event.findall(read_log(offset))]
                    if chosen:
                        break
                    time.sleep(.06)
                if commands[verb] in chosen:
                    offset = log.stat().st_size
                    _click(*centers[name])
                    # Selecting the verb is not the action: the native
                    # sentence script first walks the actor to the panel.
                    script = rf"Script {object_ids[name]}, offset [^:]+:"
                    opcode = r" \[[0-9a-fA-F]+\] o6_stopObjectCode\(\)" if completes else ""
                    expires = time.monotonic() + 16
                    while time.monotonic() < expires and process.poll() is None:
                        recent = read_log(offset)
                        if re.search(script + opcode, recent):
                            assert marker is None or f"DEBUG: {marker}" in recent, (verb, name, marker)
                            return
                        time.sleep(.07)
                    ImageGrab.grab().save(folder / f"unfinished-{name}-{verb}.png")
                    raise AssertionError((verb, name, read_log(offset).splitlines()[-25:]))
                # cmd=0 is an ignored click, not a failed puzzle result.
                # Never repeat a dispatched action after clicking its object.
                if any(chosen):
                    break
                ImageGrab.grab().save(folder / f"ignored-{verb}-{attempt}.png")
                time.sleep(.55)
            ImageGrab.grab().save(folder / f"could-not-select-{verb}.png")
            raise AssertionError((verb, name, chosen, read_log(offset)))

        def wait(*markers):
            observed.extend(markers)
            limit = time.monotonic() + 8
            while time.monotonic() < limit and process.poll() is None:
                actual = re.findall(r"DEBUG: (AS_GRID_[A-Z]+)", log.read_text(errors="replace"))
                assert actual == observed[:len(actual)], (actual, observed)
                if actual == observed:
                    return
                time.sleep(.08)
            ImageGrab.grab().save(folder / f"missing-grid-marker-{len(observed)}.png")
            raise AssertionError((markers, observed, read_log().splitlines()[-24:]))

        for _, name, verb, row, column, result in AXES:
            press(verb, name, marker=axes_marker(row, column))
            press("Open")
            press("LookAt")
            wait(result)
        press("LookAt", "alarm")
        wait(PASS)
        assert not checkpoint.exists()
        press("Open", "alarm")
        limit = time.monotonic() + 6
        while not checkpoint.is_file() and time.monotonic() < limit:
            time.sleep(.1)
        checkpoint_hash = sha256(checkpoint.read_bytes()).hexdigest()
        press("Close", "alarm", completes=False)  # Loading can replace the calling script.
        wait(MUTATED)
        time.sleep(1.0)
        press("LookAt", "alarm")
        wait(PASS)
        assert sha256(checkpoint.read_bytes()).hexdigest() == checkpoint_hash
        return {"paths": observed, "axes": [[row, column] for _, _, _, row, column, _ in AXES],
                "checkpoint_sha256": checkpoint_hash}

    archive = output / "430.zip"
    assert archive.read_bytes() == (output / "1440.zip").read_bytes()
    game = extract(archive, output / "linked")
    linked = bytes(byte ^ 0x69 for byte in (game / "tentacle.001").read_bytes())
    objects = [chunk for chunk in _descendants(parse_chunks(linked)) if chunk.tag == "OBCD"]
    object_ids = {}
    for panel, marker in (("status", HIT), ("alarm", PASS), ("return", axes_marker(3, 1)),
                          ("relay", axes_marker(1, 0))):
        block, = (chunk for chunk in objects if marker.encode() in linked[chunk.offset:chunk.end])
        header, = block.find("CDHD")
        object_ids[panel] = int.from_bytes(linked[header.offset + 8:header.offset + 10], "little")
    assert len(set(object_ids.values())) == len(object_ids)
    observed = run(game, output / "observed", game / "project.json", service_observer=witness,
                   service_check_only=True, engine_debug=9)
    reference = run(game, output / "reference", game / "project.json")
    assert observed["service_check_passed"]
    assert reference["passed"] and reference["native_both_endings_same_visible_consequence"]
    assert reference["native_checkpoint_unchanged"]
    (output / "dynamic-grid.json").write_text(json.dumps({
        **observed["service_observation"], "both_endings_passed": True,
        "reference_checkpoint_unchanged": True, "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


if __name__ == "__main__":
    {"browser": browser, "native": stock}[sys.argv[1]](Path(sys.argv[2]))
