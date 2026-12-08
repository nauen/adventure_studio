"""Small Chrome regression for action drafts and reopened interaction selection."""
from pathlib import Path
import os
import re
import sys
import tempfile

from playwright.sync_api import expect, sync_playwright
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import sequence_condition_fields, sequence_steps

ACTION = "Service|StatusPanel|Close"
expect.set_options(timeout=90000)


def verify(source, chromium, reopen_sound=False):
    with tempfile.TemporaryDirectory() as work, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=chromium, headless=True, args=["--no-sandbox"])
        page = None

        def field(id):
            return page.locator(f"#{id} input, #{id} textarea").first

        def pick(id, label):
            print(f"Select {id}: {label}", flush=True)
            value = field(id)
            if value.input_value(timeout=60000) != label:
                try:
                    value.click(timeout=90000, no_wait_after=True)
                except Exception:
                    if evidence := os.environ.get("STUDIO_TEST_EVIDENCE"):
                        page.screenshot(path=str(Path(evidence) / f"{id}.png"), timeout=8000)
                    raise
                page.locator(f"#{id}").get_by_role("option", name=label, exact=True).click(
                    timeout=60000, no_wait_after=True)
            expect(value).to_have_value(label, timeout=60000)

        def open_studio(path):
            nonlocal page
            if page is not None:
                page.close()
            page = browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
            page.set_default_timeout(90000)
            page.route("https://fonts.googleapis.com/**", lambda route: route.abort())
            page.route("https://fonts.gstatic.com/**", lambda route: route.abort())
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            expect(field("story-change-report")).to_have_value("Gemeinsames Studio-Projekt geladen",
                                                              timeout=90000)
            tab = page.get_by_role("tab", name="Native Interaktionsabläufe")
            tab.click(timeout=90000)
            expect(tab).to_have_attribute("aria-selected", "true", timeout=60000)
            expect(field("native-project-report")).to_have_value(
                re.compile("Interaktionen gemeinsam geladen"), timeout=90000)

        def click(id):
            target = page.locator(f"#{id}")
            try:
                target.click(no_wait_after=True)
            except Exception:
                if evidence := os.environ.get("STUDIO_TEST_EVIDENCE"):
                    page.screenshot(path=str(Path(evidence) / f"{id}.png"), timeout=8000)
                raise

        def set_value(value):
            amount = field("native-action-amount")
            amount.press("ControlOrMeta+a")
            amount.press(str(value))
            amount.press("Tab")
            expect(amount).to_have_value(str(value), timeout=60000)

        def submit_action(id, value):
            # Capture only the action's numeric argument, not the project
            # carried in the same Gradio request. The input's visible value
            # and the queued value must agree.
            config = page.request.get("http://127.0.0.1:7860/config").json()
            widgets = {w["props"].get("elem_id"): w["id"] for w in config["components"]}
            endpoint, = (action for action in config["dependencies"]
                         if [widgets[id], "click"] in action["targets"])
            offset = endpoint["inputs"].index(widgets["native-action-amount"])

            def inspect(request):
                if request.method != "POST" or "queue/join" not in request.url:
                    return
                payload = request.post_data_json
                if str(payload.get("fn_index")) == str(endpoint["id"]):
                    sent_value = payload["data"][offset]
                    print(f"{id}: Studio queued amount {sent_value!r}; requested {value}", flush=True)

            page.on("request", inspect)
            try:
                click(id)
                step(value)
            finally:
                page.remove_listener("request", inspect)

        def step(value):
            expect(field("native-action-steps")).to_have_value(
                f"1. Objekt StatusPanel: Zustand {value}", timeout=90000)

        if reopen_sound:
            open_studio(source)
            pick("native-condition-sequence", "Airlock / WindowPanel / Close [sonst/immer]")
            expect(field("native-action-steps")).to_have_value(
                "1. Sound EvacuationSignal: stoppen", timeout=90000)
            print("Reopened existing saved Sound Stop selects the correct action.", flush=True)
            browser.close()
            return

        print("Load prior authored project; select a saved action with value 1", flush=True)
        open_studio(source)
        pick("native-condition-sequence", "Service / AlarmPanel / Close [sonst/immer]")
        step(1)
        expect(field("native-action-amount")).to_have_value("1")
        print("Create a different action with value 0, then replace it with value 1", flush=True)
        pick("native-room", "Service")
        pick("native-hotspot", "StatusPanel")
        pick("native-action-verb", "Close")
        pick("native-action-kind", "Objektzustand setzen")
        pick("native-action-target", "Objekt: StatusPanel")
        set_value(0)
        submit_action("native-action-add", 0)
        step(0)
        expect(field("native-action-step-selection")).to_have_value(
            "Service / StatusPanel / Close / Schritt 1", timeout=90000)
        print("New action 0 was saved; prepare replacement", flush=True)
        set_value(1)
        submit_action("native-action-replace", 1)
        step(1)
        positive = "Service / StatusPanel / Close [wenn AlarmPanel=1]"
        negative = "Service / StatusPanel / Close [wenn AlarmPanel=0]"
        condition = field("native-condition-state")
        pick("native-condition-object", "AlarmPanel")
        condition.fill("1")
        page.keyboard.press("Tab")
        expect(condition).to_have_value("1")
        click("native-condition-save")
        expect(field("native-condition-sequence")).to_have_value(positive)
        condition.fill("0")
        page.keyboard.press("Tab")
        expect(condition).to_have_value("0")
        click("native-variant-add")
        expect(field("native-condition-sequence")).to_have_value(negative)
        step(1)
        set_value(0)
        submit_action("native-action-replace", 0)
        step(0)
        click("studio-project-save")
        link = page.locator("#studio-project-download a[download]").first
        expect(link).to_be_visible(timeout=90000)
        saved = Path(work)/"short-regression.studio.json"
        with page.expect_download() as download:
            link.click()
        download.value.save_as(str(saved))
        raw = parse_studio_project(saved.read_text())[1]
        for value in (0, 1):
            identity = f"{ACTION}|AlarmPanel|{value}"
            assert sequence_condition_fields(raw, identity) == ("AlarmPanel", value)
            assert sequence_steps(raw, identity) == (f"Objekt StatusPanel: Zustand {value}",)
        print("Reopen the downloaded save and choose the exact stored interaction", flush=True)
        open_studio(saved)
        for label, value in ((positive, 1), (negative, 0)):
            pick("native-condition-sequence", label)
            step(value)
            expect(field("native-action-amount")).to_have_value(str(value))
            expect(field("native-condition-state")).to_have_value(str(value))
        browser.close()
        print("Browser create, replace, save and reopen passed.", flush=True)


if __name__ == "__main__":
    verify(Path(sys.argv[1]), sys.argv[2], "--reopen-sound" in sys.argv[3:])

