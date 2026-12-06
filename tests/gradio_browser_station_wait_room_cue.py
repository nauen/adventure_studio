"""Author an awaited room cue in the normal Station 7 Studio form."""
from contextlib import suppress
from hashlib import sha256
import argparse
import json
from pathlib import Path
import re
import time
from zipfile import ZipFile

from playwright.sync_api import Error as BrowserError, expect, sync_playwright

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import (
    ROOM_CUE_WAIT, replace_sequence_step, sequence_steps, set_sequence_skippable,
)
from station_wait_room_cue_fixture import CONTINUED, PANEL, ROOM, WARNING, input_project

CASES = (("Pull", 7, True), ("Close", 2, False))


def expected_project(raw):
    cue = next(row.id for row in parse_document(raw).room_cues if row.room == ROOM and row.label == WARNING)
    for verb, limit, skip in CASES:
        identity = f"{ROOM}|{PANEL}|{verb}"
        raw = replace_sequence_step(raw, identity, 1, ROOM_CUE_WAIT, None, None, cue, limit)
        if skip:
            raw = set_sequence_skippable(raw, identity, True)
    return raw


def run(output, previous=None):
    output.mkdir(parents=True, exist_ok=True)
    source = output / "station-existing.studio.json"
    source.write_text(input_project(fixed_delay=True), encoding="utf-8")
    initial_story, initial_native = parse_studio_project(source.read_text())
    expected = parse_document(expected_project(initial_native))
    saved = output / "station-cue-waits.studio.json"
    archive = output / "adventure.zip"

    with sync_playwright() as pw:
        expect.set_options(timeout=60000)
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        recent_events = []
        direct_responses = []
        selection_response_fields = {}

        def start_session():
            # Reopening is a new Studio session: the saved file must be
            # sufficient, without the prior page's Gradio queue or draft state.
            page = browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
            page.on("pageerror", lambda error: print(f"Chrome exception: {error}", flush=True))
            page.on("requestfailed", lambda request: print(
                f"Studio request failed: {request.method} {request.url.split('?')[0]} {request.failure}", flush=True))
            config = page.request.get("http://127.0.0.1:7860/config").json()
            refs = {entry["id"]: entry["props"].get("elem_id") for entry in config["components"]}
            tracked = {"native-condition-sequence", "native-room", "native-condition-selection"}
            callbacks = {entry["id"]: [refs.get(item) for item in entry["inputs"]]
                         for entry in config["dependencies"]
                         if any(refs.get(item) in tracked for item, _ in entry["targets"])
                         or any(refs.get(item) == "native-condition-selection" for item in entry["outputs"])}

            def queue_event(request):
                if request.method != "POST" or "/gradio_api/" not in request.url:
                    return
                record = {"endpoint": request.url.split("?")[0].split("/gradio_api/")[-1]}
                with suppress(ValueError, BrowserError):
                    payload = json.loads(request.post_data or "")
                    if isinstance(payload, dict) and "fn_index" in payload:
                        record["fn_index"] = payload["fn_index"]
                        record.update((name, value) for name, value in
                                      zip(callbacks.get(payload["fn_index"], ()), payload.get("data", ()))
                                      if name in tracked and isinstance(value, str))
                recent_events.append(record)

            fields = {"native-condition-selection", "native-action-steps", "native-action-step-selection"}
            for entry in config["dependencies"]:
                outputs = {i: refs.get(item) for i, item in enumerate(entry["outputs"]) if refs.get(item) in fields}
                if "native-condition-selection" in outputs.values():
                    selection_response_fields[entry["id"]] = outputs

            def remember_selection_response(response):
                if response.request.method != "POST" or "/gradio_api/run/" not in response.url:
                    return
                with suppress(ValueError, BrowserError):
                    body = json.loads(response.request.post_data or "{}")
                    if body.get("fn_index") in selection_response_fields:
                        direct_responses.append((body["fn_index"], response))

            page.on("request", queue_event)
            page.on("response", remember_selection_response)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            return page

        page = start_session()

        def ui(selector, target=None, value=None, click=False):
            args = [selector, target, value, click]
            end = time.monotonic() + 40
            while time.monotonic() < end:
                state = page.evaluate("""([selector,label,value,click]) => {
                    const e = [...document.querySelectorAll(selector)].find(e =>
                        e.getClientRects().length && getComputedStyle(e).visibility === 'visible' &&
                        (label === null || (e.getAttribute('aria-label') ||
                        [...(e.labels || [])].map(l => l.textContent).join(' ') ||
                        e.textContent).trim() === label));
                    if (!e) return {ok:false};
                    const current = e.getAttribute('aria-selected') ??
                        (e.type === 'checkbox' ? String(e.checked) : e.value);
                    if (!click) return {ok:value === null || current === value,current};
                    e.scrollIntoView({block:'center'});
                    const r=e.getBoundingClientRect(), x=r.x+r.width/2, y=r.y+r.height/2;
                    return {ok:!e.disabled && e.contains(document.elementFromPoint(x,y)),x,y};
                }""", args)
                if state["ok"]:
                    if click:
                        page.mouse.click(state["x"], state["y"])
                    return state
                time.sleep(.075)
            raise AssertionError(f"{selector} target={target!r} expect={value!r} click={click}: {state}")

        def field(id):
            return f"#{id} textarea, #{id} input"

        def choose(id, label):
            print(f"{id}: {label}", flush=True)
            box = f"#{id} [role=combobox]"
            if ui(box)["current"] != label:
                ui(box, click=True)
                ui(f"#{id} [role=option]", label, click=True)
            ui(box, value=label)

        def enter(id, label, value):
            box = field(id)
            expect(page.locator(box).first).to_have_accessible_name(re.compile(re.escape(label)))
            ui(box, click=True)
            page.keyboard.press("Control+a")
            page.keyboard.press("Backspace")
            page.keyboard.insert_text(str(value))
            page.keyboard.press("Tab")
            ui(box, value=str(value))

        def load(path):
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            ui(field("story-change-report"), value="Gemeinsames Studio-Projekt geladen")
            ui("[role=tab]", "Native Interaktionsabläufe", click=True)
            ui("[role=tab]", "Native Interaktionsabläufe", value="true")
            expect(page.locator(field("native-project-report")).first).to_have_value(
                re.compile("Story, Actors, Costumes und Interaktionen gemeinsam geladen"))
            # This acceptance edits an interaction, not the room drawing.
            # Fold the unrelated live preview as a Studio author can do.
            workspace = "#native-room-workspace"
            if page.locator(f"{workspace} button.label-wrap.open").count():
                ui(f"{workspace} button.label-wrap.open", "Visueller Raumeditor", click=True)
            expect(page.locator(f"{workspace} [data-testid='accordion-content']").first).to_be_hidden()
            choose("native-room", "Service")
            # Room selection repopulates and selects the first interaction.
            # Don't use its newly painted choices until the loaded form agrees.
            ui(field("native-condition-selection"), value="Service / AlarmPanel / Push")

        def download(button, wrapper, file):
            ui(f"#{button}", click=True)
            selector = f"#{wrapper} a[download]"
            expect(page.locator(selector).first).to_be_visible(timeout=240000)
            with page.expect_download() as downloaded:
                ui(selector, click=True)
            downloaded.value.save_as(str(file))

        def identity(verb):
            return f"Service / StatusPanel / {verb}"

        def select(verb, *, pristine=False):
            choose("native-condition-sequence", identity(verb) + " [sonst/immer]")
            ui(field("native-condition-selection"), value=identity(verb))
            original = sequence_steps(initial_native, f"{ROOM}|{PANEL}|{verb}")
            if pristine:
                expect(steps()).to_have_value("\n".join(f"{i}. {item}" for i, item in enumerate(original, 1)))
            else:
                expect(steps()).to_have_value(re.compile(r"^1\. " + re.escape(original[0])))

        def steps():
            return page.locator(field("native-action-steps")).first

        try:
            if previous is not None:
                saved.write_bytes(previous.read_bytes())
            else:
                load(source)
                for verb, seconds, skip in CASES:
                    select(verb, pristine=True)
                    ui("[role=combobox]", "Schritt auswählen", click=True)
                    ui("[role=option]", "2. Warten: 1 s", click=True)
                    ui(field("native-action-step-selection"), value=identity(verb) + " / Schritt 2")
                    choose("native-action-kind", ROOM_CUE_WAIT)
                    ui("#native-action-cue label", WARNING, click=True)
                    radio = page.locator("#native-action-cue").get_by_role("radio", name=WARNING, exact=True)
                    expect(radio).to_be_checked()
                    enter("native-action-amount", "Maximale Wartezeit (Sekunden)", seconds)
                    expect(radio).to_be_checked()
                    ui("#native-action-replace", click=True)
                    expect(steps()).to_have_value(re.compile(rf"Auf Hintergrundablauf warten: {WARNING}, höchstens {seconds} s"))
                    expect(steps()).to_have_value(re.compile(re.escape(CONTINUED)))
                    if skip:
                        ui("input[type=checkbox]", "Mit Escape überspringbar", click=True)
                        ui("input[type=checkbox]", "Mit Escape überspringbar", value="true")
                        ui("button", "Skip-Einstellung speichern", click=True)
                        ui(field("native-project-report"), value="Escape-Überspringen gespeichert")
                download("studio-project-save", "studio-project-download", saved)
            story, raw = parse_studio_project(saved.read_text())
            assert story == initial_story and parse_document(raw) == expected
            print("Reopen the saved project in a new browser session", flush=True)
            page.context.close()
            page = start_session()
            load(saved)
            for verb, seconds, skip in CASES:
                select(verb)
                expect(steps()).to_have_value(re.compile(rf"{WARNING}, höchstens {seconds} s"))
                expect(steps()).to_have_value(re.compile(re.escape(CONTINUED)))
                ui("input[type=checkbox]", "Mit Escape überspringbar", value=str(skip).lower())
            download("native-game-export-button", "native-game-export-file", archive)
            with ZipFile(archive) as linked:
                assert parse_document(linked.read("project.json").decode()) == expected
                hashes = {name: sha256(linked.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
            (output / "browser-cue-waits.json").write_text(json.dumps({
                "passed": True, "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
                "continued_from_chrome_download": previous is not None,
                "archive_sha256": sha256(archive.read_bytes()).hexdigest(), "linked_sha256": hashes,
            }, indent=2) + "\n")
        except Exception:
            (output / "chrome-queue-events.json").write_text(json.dumps(recent_events, indent=2))
            selection_results = []
            for fn, response in direct_responses:
                result = {"fn_index": fn, "status": response.status}
                with suppress(ValueError, BrowserError):
                    data = response.json()
                    if "data" in data:
                        result.update((name, data["data"][i]) for i, name in selection_response_fields[fn].items())
                    elif "error" in data:
                        result["error"] = data["error"]
                selection_results.append(result)
            (output / "chrome-selection-results.json").write_text(json.dumps(selection_results, indent=2))
            with suppress(BrowserError):
                page.screenshot(path=str(output / "chrome-last.png"), timeout=8000, animations="disabled")
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--previous-download", type=Path)
    args = parser.parse_args()
    run(args.output, args.previous_download)
