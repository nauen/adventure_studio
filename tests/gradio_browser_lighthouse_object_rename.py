"""Use the ordinary Studio to create and revise an actual renamed object."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import tempfile
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from examples.build_lighthouse import EXAMPLE, author_project
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, replace_sequence_step


ACTION = "Objekt umbenennen"
KEY = ("Harbor", "HarborNote", "Close")
IDENTITY = "|".join(KEY)
SEQUENCE = " / ".join(KEY)


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    source = output / "original-lighthouse.studio.json"
    with tempfile.TemporaryDirectory() as work:
        source.write_text(author_project(EXAMPLE.read_text(), Path(work)), encoding="utf-8")
    story, original = parse_studio_project(source.read_text())
    first_model = append_sequence_step(original, *KEY, ACTION, None, None, KEY[1], None,
                                      subtitle="Signalhinweis")
    final_model = replace_sequence_step(first_model, IDENTITY, 0, ACTION, None, None,
                                        KEY[1], None, subtitle="Signalplan")
    final_model = append_sequence_step(final_model, *KEY, ACTION, None, None, "Door", None,
                                       subtitle="Signalsteg")

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=120000)
        page = None

        def open_project(path):
            nonlocal page
            if page is not None:
                page.context.close()
            page = browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
            page.set_default_timeout(120000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            expect(page.locator("#story-change-report textarea")).to_have_value("Gemeinsames Studio-Projekt geladen")
            tab = page.get_by_role("tab", name="Native Interaktionsabläufe", exact=True)
            tab.click(no_wait_after=True)
            expect(tab).to_have_attribute("aria-selected", "true")

        def select(control, label):
            wrapper = page.locator("#" + control)
            box = wrapper.get_by_role("combobox")
            if box.input_value() != label:
                box.click(no_wait_after=True)
                option = wrapper.get_by_role("option", name=label, exact=True)
                expect(option).to_be_visible()
                option.click(no_wait_after=True)
            expect(box).to_have_value(label)

        def download(button, box, path):
            page.locator("#" + button).click(no_wait_after=True)
            link = page.locator(f"#{box} a[download]").first
            expect(link).to_be_visible(timeout=240000)
            with page.expect_download(timeout=60000) as artifact:
                link.click(no_wait_after=True)
            artifact.value.save_as(str(path))

        def name_field():
            entry = page.locator("#native-action-subtitle textarea, #native-action-subtitle input")
            expect(entry).to_have_accessible_name("Neuer Objektname")
            return entry

        def inspect_saved_model(path, model):
            model_story, saved_native = parse_studio_project(path.read_text())
            assert model_story == story and parse_document(saved_native) == parse_document(model)

        def open_saved_step():
            select("native-condition-sequence", f"{SEQUENCE} [sonst/immer]")
            expect(page.locator("#native-action-step-selection textarea, #native-action-step-selection input")
                   ).to_have_value(f"{SEQUENCE} / Schritt 1")

        open_project(source)
        select("native-room", KEY[0])
        select("native-hotspot", KEY[1])
        select("native-action-verb", KEY[2])
        select("native-action-kind", ACTION)
        select("native-action-target", "Notiz")
        name_field().fill("Signalhinweis")
        page.locator("#native-action-add").click(no_wait_after=True)
        expect(page.locator("#native-action-steps textarea")).to_have_value(
            "1. Objekt HarborNote: Name „Signalhinweis“")
        first = output / "initial-rename.studio.json"
        download("studio-project-save", "studio-project-download", first)
        inspect_saved_model(first, first_model)

        open_project(first)
        open_saved_step()
        expect(name_field()).to_have_value("Signalhinweis")
        name_field().fill("Signalplan")
        page.locator("#native-action-replace").click(no_wait_after=True)
        expect(page.locator("#native-action-steps textarea")).to_have_value(
            "1. Objekt HarborNote: Name „Signalplan“")
        select("native-room", KEY[0])
        select("native-hotspot", KEY[1])
        select("native-action-verb", KEY[2])
        select("native-action-kind", ACTION)
        select("native-action-target", "the exit")
        name_field().fill("Signalsteg")
        page.locator("#native-action-add").click(no_wait_after=True)
        expect(page.locator("#native-action-steps textarea")).to_have_value(
            "1. Objekt HarborNote: Name „Signalplan“\n2. Objekt Door: Name „Signalsteg“")
        saved = output / "lighthouse-rename.studio.json"
        download("studio-project-save", "studio-project-download", saved)
        inspect_saved_model(saved, final_model)

        open_project(saved)
        open_saved_step()
        expect(name_field()).to_have_value("Signalplan")
        saved_step = page.get_by_role("combobox", name="Schritt auswählen", exact=True)
        saved_step.click(no_wait_after=True)
        page.get_by_role("option", name="2. Objekt Door: Name „Signalsteg“", exact=True).click(no_wait_after=True)
        expect(page.locator("#native-action-step-selection textarea, #native-action-step-selection input")
               ).to_have_value(f"{SEQUENCE} / Schritt 2")
        expect(name_field()).to_have_value("Signalsteg")
        expect(page.locator("#native-action-target").get_by_role("combobox")).to_have_value("the exit")
        page.get_by_text("Spielbares SCUMM-ZIP erzeugen (experimentell)", exact=True).click(no_wait_after=True)
        page.locator("#studio-scummc-path textarea, #studio-scummc-path input").fill(os.environ["ADVENTURE_STUDIO_SCUMMC"])
        linked = output / "adventure.zip"
        download("native-game-export-button", "native-game-export-file", linked)
        with ZipFile(linked) as bundle:
            assert parse_document(bundle.read("project.json").decode()) == parse_document(final_model)
            hashes = {name: sha256(bundle.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
        (output / "browser-object-rename.json").write_text(json.dumps({
            "passed": True, "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
            "linked_sha256": hashes, "archive_sha256": sha256(linked.read_bytes()).hexdigest(),
        }, indent=2) + "\n")
        browser.close()


if __name__ == "__main__":
    run(Path(sys.argv[1]))
