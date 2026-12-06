"""Author the two Station animation-marker branches in the normal Studio."""
from contextlib import suppress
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
from station_animation_marker_fixture import (
    ACTOR, VARIANTS, color_hex, expected_marker_conditions, source_project,
)


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    source = output / "station-existing.studio.json"
    source.write_text(source_project(), encoding="utf-8")
    story, raw = parse_studio_project(source.read_text())
    expected = expected_marker_conditions(raw)
    prefix = "Service / StatusPanel / Close"
    marker = "Signalgeber: Animationsmarker"
    saved = output / "station-animation-marker.studio.json"
    archive = output / "adventure.zip"

    with sync_playwright() as pw:
        expect.set_options(timeout=60000)
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
        page.set_default_timeout(60000)
        for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
            page.route(f"https://{host}/**", lambda route: route.abort())

        def control(selector, name=None, value=None, click=False, timeout=60):
            # Real pointer action on the currently painted control. Avoid
            # ElementHandles becoming stale during the Gradio form redraw.
            args = [selector, name, value, click]
            def inspect():
                return page.evaluate("""([selector, target, value, click]) => {
                    const nodes = [...document.querySelectorAll(selector)];
                    const n = nodes.find(n => n.getClientRects().length &&
                        getComputedStyle(n).visibility === 'visible' &&
                        (target === null || (n.getAttribute('aria-label') ||
                            [...(n.labels || [])].map(l => l.textContent).join(' ') ||
                            n.textContent).trim() === target));
                    if (!n) return {pass: false, candidates: nodes.length};
                    const current = n.getAttribute('aria-selected') ?? n.value ?? null;
                    if (!click) return {pass: value === null || current === value, current};
                    n.scrollIntoView({block: 'center', inline: 'nearest'});
                    const r = n.getBoundingClientRect();
                    const x = r.x + r.width / 2, y = r.y + r.height / 2;
                    const hit = document.elementFromPoint(x, y);
                    return {pass: !n.disabled && n.getAttribute('aria-disabled') !== 'true'
                        && n.contains(hit), x, y, hit: hit?.outerHTML.slice(0, 100)};
                }""", args)
            end = time.monotonic() + timeout
            while time.monotonic() < end:
                state = inspect()
                if state["pass"]:
                    if click:
                        page.mouse.click(state["x"], state["y"])
                    return state
                time.sleep(.075)
            raise AssertionError(f"{selector} {name!r} expecting {value!r} (click={click}): {state}")

        def click(id):
            control(f"#{id}", click=True)

        def observe_condition_request(request):
            if request.method != "POST" or "/queue/join" not in request.url:
                return
            body = request.post_data_json
            values = body.get("data", [])
            if (len(values) == 12 and isinstance(values[1], str)
                    and values[1].startswith("Service|StatusPanel|Close")):
                print(f"Condition editor submitted {values[1:4]}, room={values[5]}, "
                      f"value={values[6]}, comparison={values[7]}", flush=True)

        page.on("request", observe_condition_request)

        def field(id):
            return page.locator(f"#{id} textarea, #{id} input").first

        def select(id, name):
            print(f"{id}: {name}", flush=True)
            wrapper = f"#{id}"
            box = wrapper + " [role=combobox]"
            if control(box)["current"] != name:
                control(box, click=True)
                control(wrapper + " [role=option]", name, click=True)
            control(box, value=name)

        def step(color):
            expect(field("native-action-steps")).to_have_value(re.compile(re.escape(f"Raumfarbe: Platz 9 → {color}")))

        def value(id, label, content):
            f = field(id)
            expect(f).to_have_accessible_name(re.compile(re.escape(label)))
            control(f"#{id} textarea, #{id} input", click=True)
            page.keyboard.press("Control+a")
            page.keyboard.press("Backspace")
            page.keyboard.insert_text(str(content))
            page.keyboard.press("Tab")
            expect(f).to_have_value(str(content))

        def load(path):
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            expect(field("story-change-report")).to_have_value("Gemeinsames Studio-Projekt geladen")
            control("[role=tab]", "Native Interaktionsabläufe", click=True)
            control("[role=tab]", "Native Interaktionsabläufe", value="true")
            expect(field("native-project-report")).to_have_value(
                re.compile("Story, Actors, Costumes und Interaktionen gemeinsam geladen"))
            select("native-room", "Service")
            control("#native-hotspot [role=combobox]", value="AlarmPanel")

        def download(button, download_id, path):
            click(button)
            link = page.locator(f"#{download_id} a[download]").first
            expect(link).to_be_visible(timeout=240000)
            with page.expect_download() as downloaded:
                control(f"#{download_id} a[download]", click=True)
            downloaded.value.save_as(str(path))

        def color(hex_value):
            select("native-action-kind", "Raumfarbe setzen")
            value("native-action-amount", "Palettenplatz", 9)
            value("native-action-subtitle", "Neue Farbe als Hexwert", hex_value)

        def condition(operator, button):
            expect(field("native-condition-selection")).to_have_value(prefix)
            select("native-condition-object", marker)
            expect(field("native-condition-state")).to_have_accessible_name("Animationsmarker (Anzahl)")
            select("native-condition-operator", operator)
            value("native-condition-state", "Animationsmarker (Anzahl)", 2)
            expect(field("native-condition-object")).to_have_value(marker)
            expect(field("native-condition-operator")).to_have_value(operator)
            click(button)
            expect(field("native-condition-sequence")).to_have_value(identity(operator))

        def identity(operator):
            return f"{prefix} [wenn {ACTOR}: Animationsmarker {operator} 2]"

        try:
            load(source)
            select("native-hotspot", "StatusPanel")
            select("native-action-verb", "Close")
            first, second = (color_hex(rgb) for _, rgb in VARIANTS)
            color(first)
            click("native-action-add")
            step(first)
            select("native-condition-sequence", f"{prefix} [sonst/immer]")
            condition("<", "native-condition-save")
            condition(">=", "native-variant-add")
            select("native-condition-sequence", identity("<"))
            select("native-condition-sequence", identity(">="))
            expect(field("native-action-step-selection")).to_have_value(f"{prefix} / Schritt 1")
            step(first)
            color(second)
            click("native-action-replace")
            step(second)
            download("studio-project-save", "studio-project-download", saved)
            new_story, new_native = parse_studio_project(saved.read_text())
            assert new_story == story and parse_document(new_native) == expected

            load(saved)
            for operator, rgb in VARIANTS:
                select("native-condition-sequence", identity(operator))
                expect(field("native-condition-object")).to_have_value(marker)
                expect(field("native-condition-operator")).to_have_value(operator)
                expect(field("native-condition-state")).to_have_value("2")
                step(color_hex(rgb))
            download("native-game-export-button", "native-game-export-file", archive)
            with ZipFile(archive) as linked:
                assert parse_document(linked.read("project.json").decode()) == expected
                hashes = {n: sha256(linked.read(n)).hexdigest() for n in ("tentacle.000", "tentacle.001")}
            (output / "browser-animation-marker.json").write_text(json.dumps({
                "passed": True, "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
                "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
                "linked_sha256": hashes,
            }, indent=2) + "\n")
        except Exception:
            with suppress(BrowserError):
                page.screenshot(path=str(output / "chrome-last.png"), timeout=8000, animations="disabled")
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    run(Path(sys.argv[1]))
