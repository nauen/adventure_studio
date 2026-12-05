"""Real Chrome: add, selectively consume and reopen two Use rules on one target."""
import json
import os
from pathlib import Path
import re
import time

from playwright.sync_api import TimeoutError as PlaywrightTimeout, expect, sync_playwright
from adventure_studio.story_document import canonical_story_json
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import compose_story_project, author_use_rule, append_sequence_step
from adventure_studio.scumm_project import parse_document, DelayStep
from test_multiple_use_rules import use_story


def run(evidence, bound=False, exercise_bind=False):
    evidence.mkdir(parents=True, exist_ok=True)
    story = canonical_story_json(use_story())
    initial = author_use_rule(compose_story_project(story), "Workshop", "Console",
                              "TokenA", "First token accepted.")
    existing_bindings = bound and not exercise_bind
    if existing_bindings:
        # This smoke checks the Use form, not the unrelated action-kind picker.
        # Use the known persisted shape with two distinguishable bindings.
        initial = author_use_rule(initial, "Workshop", "Console", "TokenB", "Ready to revise.",
                                  source_item_id="TokenB")
        for item, seconds in (("TokenA", 1), ("TokenB", 2)):
            initial = append_sequence_step(initial, "Workshop", "Console", "Use", "Warten",
                                           None, None, None, seconds, use_item_id=item)
    fixture = evidence / "initial.studio.json"
    fixture.write_text(canonical_studio_project(story, initial), encoding="utf-8")
    report = {"passed": False}
    with sync_playwright() as playwright:
        exe = os.environ.get("ADVENTURE_STUDIO_TEST_CHROME")
        browser = playwright.chromium.launch(headless=True, args=["--no-sandbox"],
                                             **({"executable_path": exe} if exe else {"channel": "chrome"}))
        page = browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
        page.route("https://fonts.googleapis.com/**", lambda route: route.abort())
        page.route("https://fonts.gstatic.com/**", lambda route: route.abort())
        status = page.locator("#native-project-report textarea, #native-project-report input")
        link = page.locator("#studio-project-download a[download]").first
        room_picker = page.locator("#native-room").get_by_role("combobox")
        hotspot_picker = page.locator("#native-hotspot").get_by_role("combobox")
        response = page.locator("#native-use-response textarea, #native-use-response input")

        def record_queue(request):
            if request.method != "POST" or not any(path in request.url for path in ("/queue/join", "/run/")):
                return
            body = request.post_data_json
            event = report.get("mutation_handlers", {}).get(body.get("fn_index"))
            if event:
                data = body.get("data") or []
                report.setdefault("mutation_requests", []).append(
                    {"event": event, "room": data[1] if len(data) > 1 else None,
                     "target": data[2] if len(data) > 2 else None,
                     "source": data[3] if len(data) > 3 else None}
                )
            if body.get("fn_index") in report.get("use_handler_ids", []):
                report.setdefault("actual_use_queue", []).append(body["data"][:3])

        page.on("request", record_queue)

        def record_direct_answer(reply):
            if "/run/" not in reply.url:
                return
            body = reply.request.post_data_json
            if body.get("fn_index") in report.get("use_handler_ids", []):
                contents = reply.json()
                report.setdefault("direct_use_answers", []).append(
                    {"status": reply.status, "source": body["data"][2],
                     "answer": contents.get("data", [None])[0], "error": contents.get("error")}
                )

        page.on("response", record_direct_answer)
        page.on("pageerror", lambda error: report.setdefault("page_errors", []).append(str(error)))
        page.on("console", lambda message: report.setdefault("console_errors", []).append(message.text)
                if message.type in ("error", "warning") else None)
        page.add_init_script("""(() => {
            window.inventoryTextWrites = [];
            window.inventoryMouseEvents = [];
            for (const type of ['pointerdown', 'pointerup', 'click']) {
                document.addEventListener(type, event => {
                    const el = event.target.closest('button');
                    if (!el || !/native-use-(save|consume|keep|remove)/.test(el.id)) return;
                    window.inventoryMouseEvents.push({
                        type, id: el.id, trusted: event.isTrusted, time: performance.now(),
                        disabled: el.disabled, pressed: el.getAttribute('aria-busy')});
                }, true);
            }
            const proto = HTMLTextAreaElement.prototype;
            const descriptor = Object.getOwnPropertyDescriptor(proto, 'value');
            Object.defineProperty(proto, 'value', {
                ...descriptor,
                set(next) {
                    if (this.closest('#native-use-response')) {
                        window.inventoryTextWrites.push([performance.now(), descriptor.get.call(this), next]);
                    }
                    descriptor.set.call(this, next);
                },
            });
        })();""")
        summary = "#native-use-consumptions textarea, #native-use-consumptions input"
        status_selector = "#native-project-report textarea, #native-project-report input"

        def load(path):
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded", timeout=30000)
            assert page.evaluate("Array.isArray(window.inventoryTextWrites)"), "Textbox diagnostic did not install"
            config = page.request.get("http://127.0.0.1:7860/config").json()
            controls = {row["id"]: row["props"].get("elem_id") for row in config["components"]
                        if row["props"].get("elem_id") in {
                            "native-use-save", "native-use-consume", "native-use-keep", "native-use-remove"}}
            report["mutation_handlers"] = {row["id"]: controls[key] for row in config["dependencies"]
                                            for key, event in row["targets"]
                                            if key in controls and event == "click"}
            state_ids = {row["id"] for row in config["components"]
                         if row["props"].get("elem_id") in ("native-use-response", "native-use-source")}
            report["use_handler_ids"] = [row["id"] for row in config["dependencies"]
                                         if any(arg[0] in state_ids and arg[1] == "input"
                                                for arg in row["targets"])]
            page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            expect(page.locator("#story-change-report textarea")).to_have_value(
                "Gemeinsames Studio-Projekt geladen", timeout=60000)
            tab = page.get_by_role("tab", name="Native Interaktionsabläufe", exact=True)
            tab.click(no_wait_after=True)
            expect(tab).to_have_attribute("aria-selected", "true", timeout=30000)
            expect(status).to_have_value(re.compile("Story, Actors, Costumes und Interaktionen gemeinsam geladen"), timeout=60000)
            # This is a combined Studio project. It already contains the
            # authored native rules; conversion from a Story-only file is
            # a different workflow. This fixture opens on the actual
            # target of both rules, so don't reopen its selected dropdown.
            expect(room_picker).to_have_value("Workshop", timeout=30000)
            expect(hotspot_picker).to_have_value("Console", timeout=30000)
            # Project-ready and derived Use-form-ready are separate callbacks.
            expect(response).to_have_value(re.compile(r"^(First|Second) token accepted\.$"), timeout=30000)
            expect(page.locator("#native-use-source").get_by_role("combobox")).to_have_value(
                re.compile(r"^Workshop: Token[AB]$"), timeout=30000)

        def click_control(control, selector, option=None):
            # Follow the same real hit target and keyboard path as an author.
            target = [control, selector, option]
            find_target = """([control, selector, option]) => {
                const container = document.getElementById(control);
                const node = option === null
                    ? (container?.matches(selector) ? container : container?.querySelector(selector))
                    : [...(container?.querySelectorAll('[role=option]') ?? [])]
                        .find(node => node.getAttribute('aria-label') === option);
                if (!node) return null;
                node.scrollIntoView({block: option === null ? 'center' : 'nearest', inline: 'nearest'});
                const rect = node.getBoundingClientRect();
                const x = rect.x + rect.width / 2, y = rect.y + rect.height / 2;
                const hit = document.elementFromPoint(x, y);
                return {x, y, enabled: !node.disabled && node.getAttribute('aria-disabled') !== 'true',
                        editable: !node.readOnly, hits: node.contains(hit),
                        covering: hit?.outerHTML.slice(0, 300)};
            }"""
            geometry = None
            deadline = time.monotonic() + 10
            while time.monotonic() < deadline:
                geometry = page.evaluate(find_target, target)
                if geometry and geometry["enabled"] and geometry["hits"]:
                    if control in {"native-use-save", "native-use-consume", "native-use-keep", "native-use-remove"}:
                        report.setdefault("button_hit_tests", []).append({"control": control, **geometry})
                    page.mouse.click(geometry["x"], geometry["y"])
                    return geometry
                time.sleep(.1)
            report["control_geometry"] = geometry
            raise AssertionError(f"Native control cannot be clicked: {control}, {option}")

        def click_picker(control, option=None):
            return click_control(control, "input[role=combobox]", option)

        def edit_control(control, selector, text):
            assert click_control(control, selector)["editable"], f"{control} is not editable"
            assert page.evaluate("""([id, selector]) =>
                document.getElementById(id)?.querySelector(selector) === document.activeElement""",
                                 [control, selector]), f"{control} did not receive focus"
            page.keyboard.press("Control+a")
            page.keyboard.press("Backspace")
            page.keyboard.type(text)
            expect_value(f"#{control} {selector}", text)

        def visible_control_value(selector):
            return page.evaluate("""s => {
                const control = document.querySelector(s);
                return control?.checkVisibility() ? control.value : null;
            }""", selector)

        def select(control, label):
            selector = f"#{control} input[role=combobox]"
            if visible_control_value(selector) == label:
                return
            report["last_picker"] = {"control": control, "expected": label, "stage": "open"}
            click_picker(control)
            report["last_picker"]["stage"] = "choose"
            click_picker(control, label)
            report["last_picker"]["stage"] = "selected"
            expect_value(selector, label)

        def expect_value(selector, expected):
            # Observe the final DOM on Chrome's frame cycle, not round trips
            # that can miss Svelte's commit until the subsequent screenshot.
            pattern = expected.pattern if isinstance(expected, re.Pattern) else None
            # The picker may sit at the bottom of the viewport, with its
            # updated answer below the fold. Read what an author can see,
            # after bringing that control into view without changing it.
            page.evaluate("s => document.querySelector(s)?.scrollIntoView({block: 'nearest'})", selector)
            started = time.monotonic()
            try:
                value = page.wait_for_function("""([selector, exact, pattern, flags]) => {
                    const control = document.querySelector(selector);
                    if (!control?.checkVisibility()) return false;
                    const actual = control.value;
                    const matches = pattern === null ? actual === exact : new RegExp(pattern, flags).test(actual);
                    return matches ? {actual} : false;
                }""", arg=[selector, expected if pattern is None else None, pattern,
                             "s" if isinstance(expected, re.Pattern) and expected.flags & re.S else ""],
                    timeout=30000).json_value()["actual"]
            except PlaywrightTimeout:
                # The frame poll can time out at a Gradio rerender. Check the
                # same, actually visible control once in the current DOM.
                value = visible_control_value(selector)
                matches = (expected.search(value) if value is not None and pattern is not None
                           else value == expected)
                if not matches:
                    raise
                report.setdefault("frame_poll_rechecks", []).append(selector)
            return value, round(1000 * (time.monotonic() - started))

        def expect_answer(expected):
            answer, elapsed = expect_value("#native-use-response textarea, #native-use-response input", expected)
            report.setdefault("visible_answers", []).append({"answer": answer, "milliseconds": elapsed})

        def save(path):
            previous = link.get_attribute("href") if link.count() else None
            click_control("studio-project-save", "button")
            expect(link).to_be_visible(timeout=60000)
            if previous:
                expect(link).not_to_have_attribute("href", previous, timeout=60000)
            with page.expect_download(timeout=60000) as download:
                link.click()
            download.value.save_as(str(path))
            return parse_studio_project(path.read_text(encoding="utf-8"))

        try:
            load(fixture)
            expect_answer("First token accepted.")
            report["initial_native_answer_loaded"] = True
            if bound and exercise_bind:
                select("native-action-verb", "Use")
                select("native-action-kind", "Warten")
                edit_control("native-action-amount", "input", "1")
                click_control("native-action-add", "button")
                expect_value(status_selector, "Interaktionsablauf geändert und validiert")
                click_control("native-bind-use", "button")
                expect_value(status_selector, "Interaktionsablauf geändert und validiert")
            select("native-use-source", "Workshop: TokenB")
            expect_answer("Ready to revise." if existing_bindings else "")
            edit_control("native-use-response", "textarea", "Second token accepted.")
            click_control("native-use-save", "button")
            expect_value(status_selector, "Use-Regel gespeichert")
            expect_value(summary, re.compile("TokenA.*behalten.*TokenB.*behalten", re.S))
            select("native-use-source", "Workshop: TokenB")
            expect_answer("Second token accepted.")
            click_control("native-use-consume", "button")
            expect_value(summary, re.compile("TokenA.*behalten.*TokenB.*verbrauchen", re.S))
            if bound and exercise_bind:
                select("native-use-source", "Workshop: TokenB")
                select("native-action-verb", "Use")
                select("native-action-kind", "Warten")
                edit_control("native-action-amount", "input", "2")
                click_control("native-action-add", "button")
                expect_value(status_selector, "Interaktionsablauf geändert und validiert")
            saved = evidence / "multiple-use.studio.json"
            raw, native = save(saved)
            assert raw == story
            rules = [r for r in parse_document(native).rooms[0].use_rules if r.target_id == "Console"]
            assert [(r.item_id, r.response, r.consume_item) for r in rules] == [
                ("TokenA", "First token accepted.", False),
                ("TokenB", "Second token accepted.", True),
            ]
            report["selective_consumption"] = True
            if bound:
                sequences = [s for s in parse_document(native).interaction_sequences
                             if s.hotspot_id == "Console" and s.verb == "Use"]
                assert [(s.use_item_id, s.steps) for s in sequences] == [
                    ("TokenA", (DelayStep(1),)), ("TokenB", (DelayStep(2),))]

            load(saved)
            expect_value(summary, re.compile("TokenA.*behalten.*TokenB.*verbrauchen", re.S))
            report["reopened_use_form_ready"] = True
            select("native-use-source", "Workshop: TokenA")
            expect_answer("First token accepted.")
            select("native-use-source", "Workshop: TokenB")
            expect_answer("Second token accepted.")
            source_picker = page.locator("#native-use-source").get_by_role("combobox")
            click_picker("native-use-source")
            expect(source_picker).to_be_focused()
            # Gradio filters from keyboard text; Home isn't an option-list
            # reset and can leave the list closed on a previously chosen value.
            page.keyboard.press("Control+a")
            page.keyboard.type("TokenA")
            token_a = page.locator('#native-use-source [role=option][aria-label="Workshop: TokenA"]')
            expect(token_a).to_be_visible(timeout=10000)
            expect(page.locator("#native-use-source [role=option]")).to_have_count(1)
            page.keyboard.press("ArrowDown")
            page.keyboard.press("Enter")
            expect_value("#native-use-source input[role=combobox]", "Workshop: TokenA")
            expect_answer("First token accepted.")
            select("native-use-source", "Workshop: TokenB")
            expect_answer("Second token accepted.")
            if bound:
                select("native-condition-sequence", "Workshop / Console / Use [sonst/immer] [Quelle: TokenB]")
                assert save(evidence / "reopened.studio.json") == (raw, native)
                report.update(passed=True, reopened=True, explicit_source_binding=True)
                return
            click_control("native-use-remove", "button")
            # The locally updated summary, not the distant global report,
            # witnesses exactly which operand was removed.
            expect_value(summary, re.compile(r"^(?![\s\S]*TokenB)[\s\S]*TokenA.*behalten", re.S))
            expect_answer("First token accepted.")
            _, removed = save(evidence / "removed.studio.json")
            remaining = [r for r in parse_document(removed).rooms[0].use_rules if r.target_id == "Console"]
            assert [(r.item_id, r.response, r.consume_item) for r in remaining] == [
                ("TokenA", "First token accepted.", False)]
            report.update(passed=True, reopened=True, selective_removal=True)
        finally:
            try:
                report["text_writes"] = page.evaluate("window.inventoryTextWrites")
                report["actual_mouse_events"] = page.evaluate("window.inventoryMouseEvents")
                report["visible_answer_on_exit"] = visible_control_value(
                    "#native-use-response textarea, #native-use-response input")
                report["visible_status_on_exit"] = visible_control_value(status_selector)
                report["visible_summary_on_exit"] = visible_control_value(summary)
                report["gradio_alerts_on_exit"] = page.get_by_role("alert").all_text_contents()
            except Exception:
                pass
            (evidence / "browser-report.json").write_text(json.dumps(report, indent=2) + "\n")
            if not report["passed"]:
                try:
                    fragments = page.locator("#native-use-source, #native-use-response").evaluate_all(
                        "(nodes) => nodes.map(node => node.outerHTML.slice(0, 4000))")
                    (evidence / "use-form-on-failure.json").write_text(json.dumps(fragments, indent=2))
                except Exception:
                    pass  # Keep the original assertion if diagnostics cannot render.
                try:
                    page.screenshot(path=str(evidence / "failure.png"), timeout=5000, animations="disabled")
                except Exception:
                    pass
            browser.close()


if __name__ == "__main__":
    run(Path(os.environ["ADVENTURE_STUDIO_USE_EVIDENCE"]),
        bound=os.environ.get("ADVENTURE_STUDIO_BOUND_USE") == "1",
        exercise_bind=os.environ.get("ADVENTURE_STUDIO_CREATE_USE_BINDINGS") == "1")
