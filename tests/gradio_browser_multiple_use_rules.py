"""Real Chrome: add, selectively consume and reopen two Use rules on one target."""
import json
import os
from pathlib import Path
import re
import time

from playwright.sync_api import expect, sync_playwright
from adventure_studio.story_document import canonical_story_json
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import compose_story_project, author_use_rule
from adventure_studio.scumm_project import parse_document, DelayStep
from test_multiple_use_rules import use_story


def run(evidence, bound=False):
    evidence.mkdir(parents=True, exist_ok=True)
    story = canonical_story_json(use_story())
    initial = author_use_rule(compose_story_project(story), "Workshop", "Console",
                              "TokenA", "First token accepted.")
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
        summary = page.locator("#native-use-consumptions textarea, #native-use-consumptions input")

        def load(path):
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded", timeout=30000)
            config = page.request.get("http://127.0.0.1:7860/config").json()
            state_ids = {row["id"] for row in config["components"]
                         if row["props"].get("elem_id") in ("native-use-response", "native-use-source")}
            report["use_handler_ids"] = [row["id"] for row in config["dependencies"]
                                         if any(arg[0] in state_ids and arg[1] == "change"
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

        def open_picker(control):
            # Playwright's stability wait has timed out even with a visible,
            # mounted combobox. Use a normal mouse click, only after verifying
            # that its actual viewport position is exposed and unobstructed.
            selector = f"#{control} input[role=combobox]"
            page.evaluate("s => document.querySelector(s)?.scrollIntoView({block: 'center'})", selector)
            hit_test = """s => {
                const node = document.querySelector(s);
                if (!node || node.disabled) return false;
                const rect = node.getBoundingClientRect();
                const x = rect.x + rect.width / 2, y = rect.y + rect.height / 2;
                return document.elementFromPoint(x, y) === node ? {x, y} : false;
            }"""
            deadline = time.monotonic() + 10
            while time.monotonic() < deadline:
                point = page.evaluate(hit_test, selector)
                if point:
                    page.mouse.click(point["x"], point["y"])
                    return
                time.sleep(.1)
            report["picker_geometry"] = page.evaluate("""s => {
                const node = document.querySelector(s);
                if (!node) return null;
                const rect = node.getBoundingClientRect();
                const cover = document.elementFromPoint(rect.x + rect.width/2, rect.y + rect.height/2);
                return {rect: rect.toJSON(), disabled: node.disabled, sameNode: cover === node,
                        cover: cover?.outerHTML.slice(0, 500)};
            }""", selector)
            raise AssertionError(f"Native picker cannot be clicked: {control}")

        def select(control, label):
            dropdown = page.locator(f"#{control}")
            combo = dropdown.get_by_role("combobox")
            if combo.input_value() == label:
                return
            report["last_picker"] = {"control": control, "expected": label, "stage": "open"}
            open_picker(control)
            option = dropdown.get_by_role("option", name=label, exact=True)
            report["last_picker"]["stage"] = "choose"
            expect(option).to_be_visible(timeout=15000)
            option.click(no_wait_after=True)
            report["last_picker"]["stage"] = "selected"
            expect(combo).to_have_value(label, timeout=30000)

        def save(path):
            previous = link.get_attribute("href") if link.count() else None
            page.locator("#studio-project-save").click()
            expect(link).to_be_visible(timeout=60000)
            if previous:
                expect(link).not_to_have_attribute("href", previous, timeout=60000)
            with page.expect_download(timeout=60000) as download:
                link.click()
            download.value.save_as(str(path))
            return parse_studio_project(path.read_text(encoding="utf-8"))

        try:
            load(fixture)
            expect(response).to_have_value("First token accepted.", timeout=30000)
            report["initial_native_answer_loaded"] = True
            if bound:
                select("native-action-verb", "Use")
                select("native-action-kind", "Warten")
                page.locator("#native-action-amount input").fill("1")
                page.locator("#native-action-add").click()
                expect(status).to_have_value("Interaktionsablauf geändert und validiert", timeout=30000)
                page.locator("#native-bind-use").click()
                expect(status).to_have_value("Interaktionsablauf geändert und validiert", timeout=30000)
            select("native-use-source", "Workshop: TokenB")
            expect(response).to_have_value("", timeout=30000)
            response.fill("Second token accepted.")
            page.locator("#native-use-save").click()
            expect(status).to_have_value("Use-Regel gespeichert", timeout=30000)
            expect(summary).to_have_value(re.compile("TokenA.*behalten.*TokenB.*behalten", re.S), timeout=30000)
            select("native-use-source", "Workshop: TokenB")
            expect(response).to_have_value("Second token accepted.", timeout=30000)
            page.locator("#native-use-consume").click()
            expect(status).to_have_value(re.compile("TokenB.*verbrauchen"), timeout=30000)
            expect(summary).to_have_value(re.compile("TokenA.*behalten.*TokenB.*verbrauchen", re.S), timeout=30000)
            if bound:
                select("native-use-source", "Workshop: TokenB")
                select("native-action-verb", "Use")
                select("native-action-kind", "Warten")
                page.locator("#native-action-amount input").fill("2")
                page.locator("#native-action-add").click()
                expect(status).to_have_value("Interaktionsablauf geändert und validiert", timeout=30000)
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
            expect(summary).to_have_value(re.compile("TokenA.*behalten.*TokenB.*verbrauchen", re.S), timeout=30000)
            report["reopened_use_form_ready"] = True
            select("native-use-source", "Workshop: TokenA")
            expect(response).to_have_value("First token accepted.", timeout=30000)
            select("native-use-source", "Workshop: TokenB")
            expect(response).to_have_value("Second token accepted.", timeout=30000)
            source_picker = page.locator("#native-use-source").get_by_role("combobox")
            open_picker("native-use-source")
            expect(source_picker).to_be_focused()
            page.keyboard.press("Home")
            choices = page.locator("#native-use-source").get_by_role("option")
            expect(choices.filter(has_text=re.compile(r"^Workshop: TokenA$"))).to_be_visible()
            labels = [label.strip() for label in choices.all_text_contents()]
            for _ in range(labels.index("Workshop: TokenA")):
                page.keyboard.press("ArrowDown")
            page.keyboard.press("Enter")
            expect(source_picker).to_have_value("Workshop: TokenA", timeout=30000)
            expect(response).to_have_value("First token accepted.", timeout=30000)
            select("native-use-source", "Workshop: TokenB")
            expect(response).to_have_value("Second token accepted.", timeout=30000)
            response.screenshot(path=str(evidence / "multiple-use-reopened.png"))
            if bound:
                select("native-condition-sequence", "Workshop / Console / Use [sonst/immer] [Quelle: TokenB]")
                page.locator("#native-condition-sequence").screenshot(
                    path=str(evidence / "bound-sequence-reopened.png"))
                assert save(evidence / "reopened.studio.json") == (raw, native)
                report.update(passed=True, reopened=True, explicit_source_binding=True)
                return
            page.locator("#native-use-remove").click()
            expect(status).to_have_value("Use-Regel entfernt", timeout=30000)
            _, removed = save(evidence / "removed.studio.json")
            remaining = [r for r in parse_document(removed).rooms[0].use_rules if r.target_id == "Console"]
            assert [(r.item_id, r.response, r.consume_item) for r in remaining] == [
                ("TokenA", "First token accepted.", False)]
            report.update(passed=True, reopened=True, selective_removal=True)
        finally:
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
        bound=os.environ.get("ADVENTURE_STUDIO_BOUND_USE") == "1")
