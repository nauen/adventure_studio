"""Write, revise and reopen a speakerless message in the normal Studio."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_room_notice import MODAL_TEXT_KIND, RASTER_TEXT_KIND, ROOM_NOTICE_KIND
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, compose_story_project
from examples.build_station import EXAMPLE, author_project

ROOM, PANEL = "Service", "StatusPanel"
TEXT = "RELAY READY"


def run(output, *, raster=False, modal=False, raster_layout=False):
    first_kind = MODAL_TEXT_KIND if modal else RASTER_TEXT_KIND if raster else ROOM_NOTICE_KIND
    first_text = "CONFIRM 100% READY" if modal else "RASTER LABEL" if raster else TEXT
    first_x, first_y = ("", "") if modal else ("120", "54" if raster else "76")
    if raster_layout:
        first_text, first_x = "CONTROL PANEL READY", "150"
    first_verb = "Close" if modal else "Pull"
    second_text = "TERMINAL CONFIRMED" if modal else "ORDINARY NOTICE" if raster else TEXT
    second_x, second_y = ("120", "28") if modal or raster else ("", "")
    artifact_kind = "modal-message" if modal else "raster-text" if raster else "room-notice"
    report_name = f"browser-{artifact_kind}.json"
    output.mkdir(parents=True, exist_ok=True)
    source = output / "station-existing.studio.json"
    with TemporaryDirectory() as work:
        source.write_text(author_project(EXAMPLE.read_text(), Path(work)), encoding="utf-8")
    initial_story, initial_native = parse_studio_project(source.read_text())
    saved = output / f"station-{artifact_kind}.studio.json"
    archive = output / "adventure.zip"

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = None
        errors = []

        def control(id):
            return page.locator(f"#{id} input, #{id} textarea").first

        def choose(id, label):
            selection = page.locator(f"#{id} [role=combobox]")
            print(f"{id}: {label}", flush=True)
            if selection.input_value() != label:
                selection.click()
                page.locator(f"#{id}").get_by_role("option", name=label, exact=True).click()
            expect(selection).to_have_value(label, timeout=30000)

        def field(id, value):
            box = control(id)
            expect(box).to_be_visible(timeout=30000)
            box.fill(value)
            box.press("Tab")
            expect(box).to_have_value(value)

        def load(path, *, mobile=False):
            nonlocal page
            if page is not None:
                page.context.close()
            viewport = {"width": 430, "height": 840} if mobile else {"width": 1440, "height": 900}
            page = browser.new_page(viewport=viewport, accept_downloads=True)
            page.set_default_timeout(30000)
            if raster_layout:
                page.add_init_script(r"""(() => {
                    let current = null;
                    const stamp = () => performance.now().toFixed(0);
                    const out = (kind, data) => console.log("RASTER TRACE", stamp(), kind, JSON.stringify(data));
                    const fieldIds = ["native-notice-text", "native-action-kind", "native-raster-clip",
                        "native-raster-alignment", "native-action-steps", "native-condition-sequence", "native-action-step-pick"];
                    const selectors = fieldIds.map(id => "#" + id);
                    const originalFetch = window.fetch.bind(window);
                    window.fetch = async (...args) => {
                        const res = await originalFetch(...args);
                        if (new URL(res.url, location.href).pathname.endsWith('/queue/data') && res.body) {
                            const reader = res.clone().body.getReader(), decoder = new TextDecoder();
                            (async () => {
                                let buffer = "";
                                while (true) {
                                    const {value, done} = await reader.read();
                                    if (done) return;
                                    buffer += decoder.decode(value, {stream: true});
                                    let newline;
                                    while ((newline = buffer.indexOf("\n")) !== -1) {
                                        const line = buffer.slice(0, newline);
                                        buffer = buffer.slice(newline + 1);
                                        if (!line.startsWith('data:')) continue;
                                        const m = JSON.parse(line.slice(5));
                                        if (m.msg === 'process_completed' && m.event_id)
                                            out('completed', [m.event_id, m.success]);
                                    }
                                }
                            })().catch(() => {});
                        }
                        return res;
                    };
                    for (const event of ["pointerdown", "input", "change", "blur", "click"]) {
                        document.addEventListener(event, e => {
                            const part = e.target?.closest?.(selectors.join(',') + ',#native-action-replace,#native-action-add');
                            if (part)
                                out(event, [part.id, e.target.value, e.target.checked]);
                        }, true);
                    }
                    setInterval(() => {
                        const scalar = id => document.querySelector("#" + id + " :is(input,textarea)")?.value;
                        const snapshot = JSON.stringify([scalar(fieldIds[0]), scalar(fieldIds[2]),
                            document.querySelector("#native-raster-alignment input:checked")?.value]);
                        if (snapshot !== current) {
                            current = snapshot;
                            out('paint', JSON.parse(snapshot));
                        }
                    }, 125);
                })();""")
                page.on("console", lambda m: print(m.text, flush=True) if m.text.startswith("RASTER TRACE") else None)
                def trace_response(response):
                    if response.request.method != "POST":
                        return
                    join = "/queue/join" in response.url
                    if not join and "/run/" not in response.url and "/api/" not in response.url:
                        return
                    idx = (response.request.post_data_json or {}).get("fn_index")
                    if idx in {309, 411, 412, 588, 590}:
                        print("RASTER TRACE queued" if join else "RASTER TRACE direct", idx,
                              response.json().get("event_id") if join else response.status, flush=True)
                page.on("response", trace_response)
            page.on("pageerror", lambda error: errors.append(str(error)))
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            expect(control("story-change-report")).to_have_value("Gemeinsames Studio-Projekt geladen", timeout=60000)
            tab = page.get_by_role("tab", name="Native Interaktionsabläufe")
            tab.click()
            expect(tab).to_have_attribute("aria-selected", "true")
            expect(control("native-project-report")).to_have_value(
                re.compile("Story, Actors, Costumes und Interaktionen gemeinsam geladen"))
            workspace = "#native-room-workspace"
            if page.locator(f"{workspace} button.label-wrap.open").count():
                page.locator(f"{workspace} button.label-wrap.open").click()
            expect(page.locator(f"{workspace} [data-testid='accordion-content']").first).to_be_hidden()
            choose("native-room", ROOM)
            choose("native-hotspot", PANEL)

        def select_notice(verb):
            choose("native-condition-sequence", f"{ROOM} / {PANEL} / {verb} [sonst/immer]")
            expect(control("native-condition-selection")).to_have_value(f"{ROOM} / {PANEL} / {verb}")
            expect(control("native-notice-text")).to_be_visible()

        def add(verb, text, x="", y="", kind=ROOM_NOTICE_KIND):
            choose("native-hotspot", PANEL)
            choose("native-action-verb", verb)
            choose("native-action-kind", kind)
            field("native-notice-text", text)
            if kind == MODAL_TEXT_KIND:
                expect(control("native-notice-x")).to_be_hidden()
                expect(control("native-notice-y")).to_be_hidden()
            else:
                field("native-notice-x", x)
                field("native-notice-y", y)
            expect(page.locator("#native-action-actor")).to_be_hidden()
            expect(page.locator("#native-action-subtitle")).to_be_hidden()
            page.locator("#native-action-add").click()
            select_notice(verb)
            expect(control("native-action-steps")).to_have_value(re.compile(f"(Raummeldung|Bildtext|Bestätigung).*{re.escape(text)}"))

        def download(button, box, path):
            page.locator(f"#{button}").click()
            link = page.locator(f"#{box} a[download]").first
            expect(link).to_be_visible(timeout=240000)
            with page.expect_download() as downloaded:
                link.click()
            downloaded.value.save_as(str(path))

        try:
            load(source)
            add(first_verb, "PRELIMINARY", first_x, first_y, first_kind)
            if modal:
                expect(control("native-notice-x")).to_be_hidden()
            else:
                expect(control("native-notice-x")).to_have_value(first_x)
                expect(control("native-notice-y")).to_have_value(first_y)
            if raster_layout:
                expect(control("native-action-step-selection")).to_have_value(
                    f"{ROOM} / {PANEL} / {first_verb} / Schritt 1")
                expect(control("native-notice-text")).to_have_value("PRELIMINARY")
                def enter(id, value):
                    editor = control(id)
                    editor.click()
                    editor.press("ControlOrMeta+a")
                    editor.press_sequentially(value)
                    editor.press("Tab")
                    expect(editor).to_have_value(value)
                enter("native-notice-text", first_text)
                center = page.locator("#native-raster-alignment").get_by_role("radio", name="Zentriert")
                center.click()
                expect(center).to_be_checked()
                enter("native-raster-clip", "172")
            else:
                field("native-notice-text", first_text)
            if raster_layout:
                for key in ("native-notice-text", "native-notice-x", "native-notice-y", "native-raster-clip"):
                    print(f"before replace {key}: {control(key).input_value()}", flush=True)
                config = page.evaluate("window.gradio_config")
                components = {component["id"]: component["props"].get("elem_id")
                              for component in config["components"]}
                dep = next(dep for dep in config["dependencies"]
                           if any(components.get(element) == "native-action-replace" and event == "click"
                                  for element, event in dep["targets"]))
                page.evaluate("""() => {
                    document.querySelector("#native-action-replace").addEventListener("click", () => {
                        const fields = ["native-notice-text", "native-notice-x", "native-notice-y", "native-raster-clip"];
                        window.rasterAtReplaceClick = Object.fromEntries(fields.map(id =>
                            [id, document.querySelector("#" + id + " :is(input,textarea)")?.value]));
                        window.rasterAtReplaceClick.alignment =
                            document.querySelector("#native-raster-alignment input:checked")?.value;
                    }, {capture: true, once: true});
                }""")
                with page.expect_response(lambda r: "/queue/join" in r.url and r.request.method == "POST"
                                          and r.request.post_data_json.get("fn_index") == dep["id"]) as pending:
                    page.locator("#native-action-replace").click()
                req = pending.value.request.post_data_json
                fields = {components.get(key): val for key, val in zip(dep["inputs"], req["data"])
                          if components.get(key) in {"native-notice-text", "native-notice-x", "native-notice-y",
                                                     "native-raster-clip", "native-raster-alignment",
                                                     "native-action-kind", "native-condition-sequence",
                                                     "native-action-step-pick"}}
                print("actual DOM values on button click", page.evaluate("window.rasterAtReplaceClick"), flush=True)
                print(f"replace payload {fields}", flush=True)
            else:
                page.locator("#native-action-replace").click()
            expect(control("native-action-steps")).to_have_value(re.compile(re.escape(first_text)))
            add("Close", second_text, second_x, second_y)
            download("studio-project-save", "studio-project-download", saved)
            story, raw = parse_studio_project(saved.read_text())
            expected = initial_native
            rows = ((first_verb, first_kind, first_text, first_x, first_y),
                    ("Close", ROOM_NOTICE_KIND, second_text, second_x, second_y))
            for verb, kind, text, x, y in rows:
                custom_layout = raster_layout and kind == RASTER_TEXT_KIND
                expected = append_sequence_step(expected, ROOM, PANEL, verb, kind, None, None, None,
                                                172 if custom_layout else None, int(x) if x else None,
                                                int(y) if y else None, "center" if custom_layout else None,
                                                subtitle=text)
            assert story == initial_story and parse_document(raw) == parse_document(expected)
            load(saved, mobile=raster_layout)
            for verb, kind, text, x, y in rows:
                select_notice(verb)
                if modal:
                    caption = (f"1. Bestätigung: {text}" if kind == MODAL_TEXT_KIND else
                               f"2. Raummeldung (120, 28): {text}")
                    choose("native-action-step-pick", caption)
                expect(page.locator("#native-action-kind [role=combobox]")).to_have_value(kind)
                expect(control("native-notice-text")).to_have_value(text)
                if raster_layout and kind == RASTER_TEXT_KIND:
                    expect(page.locator("#native-raster-alignment").get_by_role("radio", name="Zentriert")).to_be_checked()
                    expect(control("native-raster-clip")).to_have_value("172")
                elif raster_layout:
                    expect(page.locator("#native-raster-alignment")).to_be_hidden()
                if kind == MODAL_TEXT_KIND:
                    expect(control("native-notice-x")).to_be_hidden()
                else:
                    expect(control("native-notice-x")).to_have_value(x)
                    expect(control("native-notice-y")).to_have_value(y)
            download("native-game-export-button", "native-game-export-file", archive)
            with ZipFile(archive) as linked:
                assert parse_document(linked.read("project.json").decode()) == parse_document(
                    compose_story_project(story, expected))
                hashes = {name: sha256(linked.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
            (output / report_name).write_text(json.dumps({
                "passed": True, "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
                "archive_sha256": sha256(archive.read_bytes()).hexdigest(), "linked_sha256": hashes,
                **({"centered_and_clipped_after_mobile_reopen": True} if raster_layout else {}),
            }, indent=2) + "\n")
        except Exception:
            (output / "chrome-errors.json").write_text(json.dumps(errors, indent=2))
            if page is not None:
                page.screenshot(path=str(output / "chrome-at-failure.png"), timeout=10000)
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    layout = "--raster-layout" in sys.argv[2:]
    run(Path(sys.argv[1]), raster=layout or "--raster" in sys.argv[2:],
        modal="--modal" in sys.argv[2:], raster_layout=layout)
