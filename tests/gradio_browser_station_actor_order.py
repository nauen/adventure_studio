"""Author the foreground change and reset in the normal interaction editor."""
from contextlib import suppress
from base64 import b64decode
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import time
from zipfile import ZipFile

from playwright.sync_api import Error as BrowserError, expect, sync_playwright

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project
from station_actor_draw_order_fixture import ACTOR, KIND, PANEL, ROOM, TARGETS, expected_native, input_project


def run(output, *, room_probe=False):
    output.mkdir(parents=True, exist_ok=True)
    source = output / "station-existing.studio.json"
    source.write_text(input_project(), encoding="utf-8")
    initial_story, initial_native = parse_studio_project(source.read_text())
    saved = output / "station-actor-order.studio.json"
    archive = output / "adventure.zip"

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = None
        tracing = browser.new_browser_cdp_session() if "--profile-room" in sys.argv[2:] else None
        trace_handles = []
        if tracing is not None:
            tracing.on("Tracing.tracingComplete", lambda event: trace_handles.append(event["stream"]))
            tracing.send("Tracing.start", {
                "transferMode": "ReturnAsStream",
                "traceConfig": {"includedCategories": [
                    "toplevel", "devtools.timeline", "disabled-by-default-v8.cpu_profiler",
                ]},
            })

        def finish_trace():
            if tracing is None:
                return
            tracing.send("Tracing.end")
            deadline = time.monotonic() + 10
            while not trace_handles and time.monotonic() < deadline:
                # The browser-level session can still drain even if the
                # renderer underneath a Page has stopped responding.
                tracing.send("Browser.getVersion")
                time.sleep(.10)
            if not trace_handles:
                (output / "chrome-trace-unavailable.txt").write_text("The CDP stream did not complete.")
                return
            handle = trace_handles[0]
            with (output / "chrome-renderer-trace.json").open("wb") as file:
                while True:
                    chunk = tracing.send("IO.read", {"handle": handle, "size": 1_000_000})
                    file.write(b64decode(chunk["data"]) if chunk.get("base64Encoded") else chunk["data"].encode())
                    if chunk["eof"]:
                        break
            tracing.send("IO.close", {"handle": handle})

        recent = []
        started = time.monotonic()
        routes = {}
        writers = {}
        replies = []
        watched = {"native-room", "native-hotspot", "native-condition-sequence", "native-action-kind"}

        def trace(request):
            if request.method != "POST" or "/gradio_api/" not in request.url:
                return
            with suppress(ValueError, BrowserError):
                body = json.loads(request.post_data or "{}")
                index = body.get("fn_index")
                if index in routes:
                    payload = dict(zip(routes[index], body.get("data", ())))
                    recent.append({"seconds": round(time.monotonic() - started, 3),
                                   "index": index, "url": request.url.split("/gradio_api/")[-1],
                                   "inputs": {name: data for name, data in payload.items()
                                              if name in watched and isinstance(data, str)}})

        def trace_reply(response):
            if response.request.method != "POST" or "/gradio_api/run/" not in response.url:
                return
            with suppress(ValueError, BrowserError):
                body = json.loads(response.request.post_data or "{}")
                index = body.get("fn_index")
                if index in writers:
                    replies.append((index, response))

        def click(selector, text=None):
            # Real pointer input, but wait for the control to be hit-testable
            # after Studio's reactive room previews change the layout.
            end = time.monotonic() + 30
            while time.monotonic() < end:
                point = page.evaluate("""([selector,label]) => {
                    const e = [...document.querySelectorAll(selector)].find(e =>
                        e.getClientRects().length && getComputedStyle(e).visibility === 'visible' &&
                        (label === null || (e.getAttribute('aria-label') ||
                        [...(e.labels || [])].map(l => l.textContent).join(' ') ||
                        e.textContent).trim() === label));
                    if (!e || e.disabled) return null;
                    e.scrollIntoView({block:'center'});
                    const r=e.getBoundingClientRect(), x=r.x+r.width/2, y=r.y+r.height/2;
                    return e.contains(document.elementFromPoint(x,y)) ? [x,y] : null;
                }""", [selector, text])
                if point:
                    page.mouse.click(*point)
                    return
                time.sleep(.075)
            raise AssertionError(f"Studio control was not clickable: {selector} {text or ''}")

        def field(id):
            return page.locator(f"#{id} input, #{id} textarea").first

        def load(path):
            nonlocal page
            if page is not None:
                page.context.close()
            page = browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
            config = page.request.get("http://127.0.0.1:7860/config").json()
            refs = {item["id"]: item["props"].get("elem_id") for item in config["components"]}
            routes.update({entry["id"]: [refs.get(item) for item in entry["inputs"]]
                           for entry in config["dependencies"]
                           if any(refs.get(item) in watched for item in entry["inputs"] + entry["outputs"])})
            writers.update({entry["id"]: {i: refs[item] for i, item in enumerate(entry["outputs"])
                                          if refs.get(item) in {"native-hotspot", "native-room"}}
                            for entry in config["dependencies"]
                            if any(refs.get(item) in {"native-hotspot", "native-room"} for item in entry["outputs"])})
            if "--dedup-status-probe" in sys.argv[2:]:
                from test_only_loading_status_probe import install_status_diagnostic
                install_status_diagnostic(page, lambda asset: recent.append({"diagnostic_asset": asset}))
            page.on("request", trace)
            page.on("response", trace_reply)
            page.on("pageerror", lambda error: recent.append({"page_error": str(error)}))
            page.on("console", lambda msg: recent.append({"console_error": msg.text})
                    if msg.type == "error" else None)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            expect(field("story-change-report")).to_have_value("Gemeinsames Studio-Projekt geladen", timeout=60000)
            tab = page.get_by_role("tab", name="Native Interaktionsabläufe")
            click("[role=tab]", "Native Interaktionsabläufe")
            expect(tab).to_have_attribute("aria-selected", "true", timeout=30000)
            expect(field("native-project-report")).to_have_value(
                re.compile("Story, Actors, Costumes und Interaktionen gemeinsam geladen"))
            workspace = "#native-room-workspace"
            if page.locator(f"{workspace} button.label-wrap.open").count():
                click(f"{workspace} button.label-wrap.open")
            expect(page.locator(f"{workspace} [data-testid='accordion-content']").first).to_be_hidden()
            choose("native-room", ROOM)
            # Selecting a room refreshes its interaction targets, not the
            # independent editor for an existing interaction's condition.
            if not room_probe:
                expect(page.locator("#native-hotspot [role=combobox]")).to_have_value("AlarmPanel", timeout=30000)

        def choose(id, label):
            control = page.locator(f"#{id} [role=combobox]")
            print(f"{id}: {label}", flush=True)
            if control.input_value() != label:
                click(f"#{id} [role=combobox]")
                click(f"#{id} [role=option]", label)
            expect(control).to_have_value(label, timeout=30000)

        def download(button, box, path):
            click(f"#{button}")
            link = page.locator(f"#{box} a[download]").first
            expect(link).to_be_visible(timeout=240000)
            with page.expect_download() as downloaded:
                link.click()
            downloaded.value.save_as(str(path))

        def assert_step(layer):
            expect(field("native-action-steps")).to_have_value(
                re.compile(rf"Zeichenreihenfolge.*{ACTOR}.*\b{layer}\b"), timeout=30000)

        try:
            load(source)
            if "--dedup-status-probe" in sys.argv[2:]:
                assert any("diagnostic_asset" in event for event in recent)
            if room_probe:
                hotspot = page.locator("#native-hotspot [role=combobox]")
                # Inspect the actual available options, not just the input caption.
                # This opens the ordinary picker; it does not dispatch a synthetic event.
                expect(hotspot).to_have_value("AlarmPanel", timeout=30000)
                click("#native-hotspot [role=combobox]")
                options = page.locator("#native-hotspot [role=option]")
                expect(options.first).to_be_visible(timeout=5000)
                data = {"displayed_hotspot": hotspot.input_value(),
                        "options": options.all_inner_texts()}
                (output / "room-visible-options.json").write_text(json.dumps(data, indent=2))
                click("#native-hotspot [role=option]", PANEL)
                expect(hotspot).to_have_value(PANEL)
                choose("native-condition-sequence", f"{ROOM} / {PANEL} / Open [sonst/immer]")
                expect(field("native-condition-selection")).to_have_value(f"{ROOM} / {PANEL} / Open")
                click("#native-room-workspace button.label-wrap")
                expect(field("native-workspace-context")).to_have_value(ROOM)
                (output / "room-probe.json").write_text(json.dumps({"passed": True, "reopened_preview": ROOM, **data}))
                return
            # Load the existing unguarded interaction of the target object;
            # a selected condition is also used by the regular Add form.
            choose("native-condition-sequence", f"{ROOM} / {PANEL} / Open [sonst/immer]")
            expect(field("native-condition-selection")).to_have_value(f"{ROOM} / {PANEL} / Open")
            for verb, layer in TARGETS.items():
                choose("native-hotspot", PANEL)
                choose("native-action-verb", verb)
                choose("native-action-kind", KIND)
                choose("native-action-actor", ACTOR)
                amount = field("native-action-amount")
                expect(amount).to_have_accessible_name(re.compile("Zeichenreihenfolge"))
                expect(page.locator("#native-action-face-direction")).to_be_hidden()
                click("#native-action-amount input")
                amount.press("Control+a")
                page.keyboard.insert_text(str(layer))
                amount.press("Tab")
                expect(amount).to_have_value(str(layer))
                click("#native-action-add")
                expect(page.locator("#native-condition-sequence [role=combobox]")).to_have_value(
                    f"{ROOM} / {PANEL} / {verb} [sonst/immer]", timeout=30000)
                assert_step(layer)
            download("studio-project-save", "studio-project-download", saved)
            story, raw = parse_studio_project(saved.read_text())
            expected = parse_document(expected_native(initial_native))
            assert story == initial_story and parse_document(raw) == expected

            load(saved)
            for verb, layer in TARGETS.items():
                choose("native-condition-sequence", f"{ROOM} / {PANEL} / {verb} [sonst/immer]")
                expect(page.locator("#native-condition-sequence [role=combobox]")).to_have_value(
                    f"{ROOM} / {PANEL} / {verb} [sonst/immer]", timeout=30000)
                assert_step(layer)
            download("native-game-export-button", "native-game-export-file", archive)
            with ZipFile(archive) as linked:
                assert parse_document(linked.read("project.json").decode()) == expected
                hashes = {name: sha256(linked.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
            (output / "browser-actor-order.json").write_text(json.dumps({
                "passed": True, "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
                "archive_sha256": sha256(archive.read_bytes()).hexdigest(), "linked_sha256": hashes,
            }, indent=2) + "\n")
        except Exception:
            (output / "chrome-selection-events.json").write_text(json.dumps(recent, indent=2))
            with suppress(ValueError, BrowserError):
                finish_trace()
            tracing = None
            if page is not None:
                with suppress(BrowserError):
                    (output / "native-room-options.json").write_text(json.dumps(
                        page.locator("#native-room").evaluate("""e => ({
                            parent: e.getAttribute('id'), comboboxes: [...e.querySelectorAll('[role=combobox]')].map(e => e.value),
                            visibleOptions: [...document.querySelectorAll('[role=option]')].filter(e => e.getClientRects().length)
                                .map(e => ({name: e.getAttribute('aria-label'), text: e.textContent, underRoom: !!e.closest('#native-room')}))
                        })"""), ensure_ascii=False))
                with suppress(BrowserError):
                    page.screenshot(path=str(output / "chrome-last.png"), timeout=5000)
            raise
        finally:
            with suppress(ValueError, BrowserError):
                finish_trace()
            summary = []
            for index, response in replies:
                record = {"index": index, "status": response.status, "timing": response.request.timing}
                with suppress(ValueError, BrowserError):
                    body = response.json()
                    if "data" in body:
                        record.update((name, body["data"][i]) for i, name in writers[index].items())
                    if body.get("error"):
                        record["error"] = body["error"]
                summary.append(record)
            (output / "chrome-room-predict-replies.json").write_text(json.dumps(summary, indent=2))
            browser.close()


if __name__ == "__main__":
    run(Path(sys.argv[1]), room_probe="--room-probe" in sys.argv[2:])
