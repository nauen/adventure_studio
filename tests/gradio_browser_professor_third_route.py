"""Author the Professor's notebook route in the real browser and reopen it."""
import json
import os
from pathlib import Path
import re

from playwright.sync_api import expect, sync_playwright
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import sequence_choices
from test_professor_third_route import EXAMPLE, author_project, extend_professor


def run(evidence):
    evidence.mkdir(parents=True, exist_ok=True)
    base = author_project(EXAMPLE.read_text(encoding="utf-8"), evidence / "assets")
    base_file = evidence / "professor-original.studio.json"
    base_file.write_text(base, encoding="utf-8")
    expected = parse_studio_project(extend_professor(base))
    _, base_native = parse_studio_project(base)
    base_labels = {identity: label for label, identity in sequence_choices(base_native)}
    witness, = (actor for actor in parse_document(base_native).actors if actor.id == "SpeakerWitness")
    witness_label = witness.display_name or witness.id
    expected_labels = {identity: label for label, identity in sequence_choices(expected[1])}
    report = {"passed": False, "steps": []}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            **({"executable_path": os.environ["STUDIO_TEST_CHROMIUM"]} if "STUDIO_TEST_CHROMIUM" in os.environ
               else {"channel": "chrome"}), headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
        status = page.locator("#native-project-report textarea, #native-project-report input")
        steps = page.locator("#native-action-steps textarea, #native-action-steps input")
        response = page.locator("#native-use-response textarea, #native-use-response input")
        download_link = page.locator("#studio-project-download a[download]").first

        def load(path):
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded", timeout=30000)
            page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            page.get_by_role("tab", name="Native Interaktionsabläufe").click()
            expect(status).to_have_value(re.compile("Story, Actors, Costumes und Interaktionen gemeinsam geladen"),
                                         timeout=60000)
            page.locator("#native-sync").click()
            expect(status).to_have_value(re.compile("Story-Räume übernommen"), timeout=60000)

        def field(control):
            return page.locator(f"#{control} input")

        def select(control, label):
            if isinstance(label, str) and field(control).input_value() == label:
                return
            field(control).click(no_wait_after=True)
            page.locator(f"#{control}").get_by_role(
                "option", name=label, exact=isinstance(label, str)).click(no_wait_after=True)

        def choose_sequence(label):
            select("native-condition-sequence", label)

        def click(control):
            page.locator(f"#{control}").click()

        def room_target(room, target):
            select("native-room", room)
            select("native-hotspot", target)

        def complete(label):
            expect(status).to_have_value("Interaktionsablauf geändert und validiert", timeout=30000)
            report["steps"].append(label)

        def fill_variable(name, value, button, *, existing=False):
            select("native-action-kind", "Spielvariable setzen")
            target = field("native-action-target")
            if existing:
                select("native-action-target", f"Variable: {name}")
                expect(target).to_have_value(f"Variable: {name}", timeout=30000)
            else:
                target.click()
                target.fill(f"var:{name}")
                target.press("Enter")
            amount = field("native-action-amount")
            amount.fill(str(value))
            amount.press("Tab")
            expect(amount).to_have_value(str(value))
            if existing:
                expect(target).to_have_value(f"Variable: {name}", timeout=30000)
            click(button)
            expect(steps).to_have_value(re.compile(f"Spielvariable {name} = {value}"), timeout=30000)
            complete(f"{name}={value}")

        def replace_inherited_line(previous, label, speaker):
            subtitle = page.locator("#native-action-subtitle textarea, #native-action-subtitle input")
            expect(subtitle).to_have_value(previous, timeout=30000)
            expect(field("native-action-kind")).to_have_value("Gesprochene Zeile")
            expect(field("native-action-target")).to_have_value("")
            expect(field("native-action-actor")).to_have_value(speaker, timeout=30000)
            subtitle.fill(label)
            click("native-action-replace")
            expect(steps).to_have_value(re.compile(re.escape(label)), timeout=30000)
            complete("changed-reply")

        def save(path):
            previous = download_link.get_attribute("href") if download_link.count() else None
            click("studio-project-save")
            expect(download_link).to_be_visible(timeout=60000)
            if previous:
                expect(download_link).not_to_have_attribute("href", previous, timeout=60000)
            with page.expect_download(timeout=60000) as artifact:
                download_link.click()
            artifact.value.save_as(str(path))
            return parse_studio_project(path.read_text(encoding="utf-8"))

        try:
            load(base_file)
            room_target("Cafe", "Witness")
            choose_sequence(base_labels["Cafe|Witness|Use"])
            # Binding uses the sequence's own source without requiring the
            # separate Use-rule form to finish loading its source dropdown.
            click("native-bind-use")
            expect(field("native-condition-sequence")).to_have_value(
                expected_labels["Cafe|Witness|Use|item:Office::Photo"], timeout=30000)
            complete("bound-photo")
            fill_variable("LabLead", 1, "native-action-add-selected")
            choose_sequence(base_labels["Archive|DoorLocalCompareArchive|Use"])
            # Wait for the selected interaction's step form, not just its
            # dropdown label, or a late load can replace the draft target.
            expect(steps).to_have_value("1. Spielvariable ArchiveHint = 1", timeout=30000)
            expect(field("native-action-target")).to_have_value("Variable: ArchiveHint", timeout=30000)
            fill_variable("LabLead", 1, "native-action-add-selected", existing=True)

            # Confirm a different target is displayed before switching back.
            # Opening the source menu before the response refresh closes it.
            room_target("Archive", "DoorLocalCompareArchive")
            expect(response).to_have_value("Die Spur zum Labor", timeout=30000)
            room_target("Cafe", "Witness")
            expect(response).to_have_value("Ich zeige das Foto.", timeout=30000)
            select("native-use-source", "Office: Notizbuch")
            expect(response).to_have_value("", timeout=30000)
            response.fill("Ich zeige das Notizbuch.")
            click("native-use-save")
            expect(status).to_have_value("Use-Regel gespeichert", timeout=30000)
            report["steps"].append("saved-notebook-rule")
            # Saving a second Use rule must keep its operand and response
            # selected. The next click must not silently edit the photo rule.
            expect(field("native-room")).to_have_value("Cafe", timeout=30000)
            expect(field("native-hotspot")).to_have_value("Witness", timeout=30000)
            expect(field("native-use-source")).to_have_value("Office: Notizbuch", timeout=30000)
            expect(response).to_have_value("Ich zeige das Notizbuch.", timeout=30000)
            select("native-action-verb", "Use")
            fill_variable("NotebookHint", 1, "native-action-add")

            choose_sequence(base_labels["Cafe|Witness|TalkTo|var:WitnessHint|1"])
            loaded_condition = page.locator("#native-condition-selection textarea, #native-condition-selection input")
            expect(loaded_condition).to_have_value("Cafe / Witness / TalkTo", timeout=30000)
            expect(field("native-condition-object")).to_have_value("Variable: WitnessHint", timeout=30000)
            select("native-condition-object", "Variable: NotebookHint")
            field("native-condition-state").fill("1")
            field("native-condition-state").press("Tab")
            select("native-second-target", "Variable: WitnessHint")
            field("native-second-value").fill("1")
            select("native-second-operator", "!=")
            select("native-condition-join", "UND")
            expect(field("native-condition-object")).to_have_value("Variable: NotebookHint", timeout=30000)
            click("native-variant-add")
            notebook_reply, = (label for identity, label in expected_labels.items()
                               if identity.startswith("Cafe|Witness|TalkTo|var:NotebookHint|"))
            expect(field("native-condition-sequence")).to_have_value(notebook_reply, timeout=30000)
            complete("duplicated-dialogue")
            replace_inherited_line("Das Labor ist sein Versteck. Mit dem Passierschein kommst du hinein.",
                                   "Das Notizbuch weist mir den Weg ins Labor.", witness_label)
            fill_variable("LabLead", 2, "native-action-add-selected", existing=True)

            old_exit = "Cafe|Door3|WalkTo|var:ArchiveHint|1|==|or|var:WitnessHint|==|1"
            choose_sequence(base_labels[old_exit])
            expect(loaded_condition).to_have_value("Cafe / Door3 / WalkTo", timeout=30000)
            expect(field("native-condition-object")).to_have_value("Variable: ArchiveHint", timeout=30000)
            select("native-condition-object", "Variable: LabLead")
            field("native-condition-state").fill("1")
            field("native-condition-state").press("Tab")
            select("native-second-target", "Keine")
            click("native-condition-save")
            expect(field("native-condition-sequence")).to_have_value(
                expected_labels["Cafe|Door3|WalkTo|var:LabLead|1"], timeout=30000)
            complete("preserved-original-gate")
            # Saving changes the sequence identity. Wait for its dependent
            # condition form to reload (the old second value was 1) before
            # entering the next branch, otherwise Gradio can overwrite the edit.
            expect(field("native-second-value")).to_have_value("0", timeout=30000)
            condition_value = field("native-condition-state")
            condition_value.fill("2")
            condition_value.press("Tab")  # commit the numeric input before clicking
            expect(condition_value).to_have_value("2")
            click("native-variant-add")
            expect(field("native-condition-sequence")).to_have_value(
                expected_labels["Cafe|Door3|WalkTo|var:LabLead|2"], timeout=30000)
            complete("added-notebook-gate")
            replace_inherited_line("Ich kenne den Ort.", "Jetzt kenne ich den Zugang aus dem Notizbuch.",
                                   "Spielfigur")

            saved = evidence / "professor-pf06-browser.studio.json"
            assert save(saved) == expected, "Browser-authored project differs from validated PF06 contract"
            load(saved)
            choose_sequence(notebook_reply)
            expect(steps).to_have_value(re.compile("Das Notizbuch weist mir den Weg ins Labor."),
                                        timeout=30000)
            assert save(evidence / "professor-pf06-reopened.studio.json") == expected
            page.screenshot(path=str(evidence / "professor-pf06-reopened.png"), full_page=True)
            report.update(passed=True, reopened=True, authored_dialogue_and_exit_in_browser=True)
        finally:
            (evidence / "browser-report.json").write_text(json.dumps(report, indent=2) + "\n",
                                                           encoding="utf-8")
            if not report["passed"]:
                page.screenshot(path=str(evidence / "failure.png"), full_page=True)
            browser.close()


if __name__ == "__main__":
    run(Path(os.environ["ADVENTURE_STUDIO_PROFESSOR_EVIDENCE"]))
