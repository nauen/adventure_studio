"""Author ordinary Professor conditions, then save/reopen and export on desktop and phone."""
from dataclasses import replace
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import CHOICE_GAME_VALUE_KIND, SelectGameValueStep, parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, sequence_choices, set_sequence_condition
from gradio_browser_v6_costume_preload import download, select
from professor_archive_membership_fixture import MEMBERS, source_project


DYNAMIC = "Werteliste: Archivregister · Platz aus Lesefach"
PRIMARY = "Office / Notebook / LookAt"
PHOTO = "Office / Photo / LookAt"
MEMBERS_TEXT = "\n".join(map(str, MEMBERS))


def authoring_fixture():
    packed, list_id = source_project()
    story, raw = parse_studio_project(packed)
    for hotspot, value, text, y in (("Notebook", 12, "ERSATZABTEIL", 37),
                                    ("Notebook", -9, "ERSATZCODE", 54),
                                    ("Notebook", None, "ARCHIV OFFEN", 20),
                                    ("Photo", None, "REGISTER OFFEN", 71)):
        raw = append_sequence_step(raw, "Office", hotspot, "LookAt", "Raummeldung anzeigen",
                                   None, None, None, None, 180, y, subtitle=text)
        if value is not None:
            raw = set_sequence_condition(raw, f"Office|{hotspot}|LookAt", "var:Code", value)
    return canonical_studio_project(story, raw), list_id


def check_game(document, list_id):
    lookup = {(s.hotspot_id, s.verb, s.condition_state): s for s in document.interaction_sequences if s.room == "Office"}
    match = lookup["Notebook", "LookAt", MEMBERS]
    assert (match.condition_variable, match.condition_operator, match.condition_second_value) == ("Code", "one_of", MEMBERS)
    assert match.additional_conditions == (("or", "var:Code", "one_of", ()),)
    slot = lookup["Photo", "LookAt", (7, 0)]
    assert slot.condition_variable == f"cellvar:{list_id}:Lesefach" and slot.condition_operator == "one_of"
    for verb, fallback in (("Open", None), ("Close", -9)):
        assert lookup["Notebook", verb, None].steps[-1] == SelectGameValueStep("Code", "Lesefach", (), fallback)
    for value in (12, -9):
        assert lookup["Notebook", "LookAt", value].condition_operator == "=="


def run(output, from_desktop=None, *, author_only=False):
    output.mkdir(parents=True, exist_ok=True)
    mobile = from_desktop is not None
    original = output / "professor-original.studio.json"
    initial, list_id = authoring_fixture()
    if not mobile:
        original.write_text(initial)
    saved, game = output / "professor-membership.studio.json", output / "adventure.zip"
    with sync_playwright() as pw:
        local_browser = os.environ.get("CHROMIUM_EXECUTABLE")
        browser = pw.chromium.launch(**({"executable_path": local_browser} if local_browser else {"channel": "chrome"}),
                                     headless=True, args=["--no-sandbox"])
        page = None

        def control(item):
            return page.locator(f"#{item} input, #{item} textarea").first

        def load(path):
            nonlocal page
            if page is not None:
                page.context.close()
            page = browser.new_page(viewport={"width": 390 if mobile else 1440, "height": 900}, accept_downloads=True)
            page.set_default_timeout(45000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            expect(control("story-change-report")).to_have_value("Gemeinsames Studio-Projekt geladen")
            name = "Native Interaktionsabläufe"
            tab = page.get_by_role("tab", name=name, exact=True)
            more = page.get_by_role("button", name="More tabs", exact=True)
            expect(tab.or_(more).first).to_be_visible()
            if tab.is_visible():
                tab.click()
            else:
                more.click()
                page.get_by_role("button", name=name, exact=True).click()
            expect(tab).to_have_attribute("aria-selected", "true")
            expect(control("native-project-report")).to_have_value(re.compile("Story, Actors, Costumes und Interaktionen gemeinsam geladen"))
            select(page, "native-room", "Office")

        def open_sequence(label, step=1):
            select(page, "native-condition-sequence", label)
            field = page.locator("#native-condition-sequence").get_by_role("combobox")
            field.focus()
            field.press("Tab")
            summary = " / ".join(label.split(" / ")[:2]) + " / " + label.split(" / ")[2].split(" [")[0]
            # A fresh load can still be building room previews independently
            # of the available dropdown choices. Read the actual drafts too.
            expect(control("native-condition-selection")).to_have_value(summary, timeout=30000)
            expect(control("native-action-step-selection")).to_have_value(f"{summary} / Schritt {step}", timeout=30000)

        def edit_membership(lhs, operator, rhs, number, label, values):
            select(page, lhs, label)
            select(page, operator, "ist einer von")
            expect(control(number)).to_be_hidden()
            field = control(rhs)
            expect(field).to_be_visible()
            field.fill(values)
            field.press("Tab")

        def author():
            open_sequence(PRIMARY + " [sonst/immer]")
            edit_membership("native-condition-object", "native-condition-operator",
                            "native-condition-members", "native-condition-state", "Variable: Code", MEMBERS_TEXT)
            edit_membership("native-second-target", "native-second-operator", "native-condition-second-members",
                            "native-second-value", "Variable: Code", MEMBERS_TEXT)
            select(page, "native-condition-row", "Neue Zeile")
            select(page, "native-condition-row-join", "ODER")
            edit_membership("native-condition-row-target", "native-condition-row-operator",
                            "native-condition-row-members", "native-condition-row-value", "Variable: Code", "")
            page.locator("#native-condition-row-apply").click()
            expect(control("native-condition-row")).to_have_value(re.compile("ODER.*keine Werte"))
            page.locator("#native-condition-save").click()
            expect(control("native-condition-sequence")).to_have_value(re.compile("41, 7, 83"))
            open_sequence(PHOTO + " [sonst/immer]")
            edit_membership("native-condition-object", "native-condition-operator",
                            "native-condition-members", "native-condition-state", DYNAMIC, "7\n0")
            page.locator("#native-condition-save").click()
            expect(control("native-condition-sequence")).to_have_value(re.compile(r"Lesefach ist einer von 7, 0"))
            for verb, fallback in (("Open", None), ("Close", -9)):
                open_sequence(f"Office / Notebook / {verb} [sonst/immer]")
                select(page, "native-action-kind", CHOICE_GAME_VALUE_KIND)
                select(page, "native-action-actor", "Variable: Lesefach")
                select(page, "native-action-target", "Variable: Code")
                control("native-action-subtitle").fill("")
                amount = control("native-action-amount")
                if fallback is not None:
                    amount.fill(str(fallback))
                    amount.press("Tab")
                else:
                    expect(amount).to_have_value("")
                page.locator("#native-action-add-selected").click()
                expect(control("native-action-step-selection")).to_have_value(f"Office / Notebook / {verb} / Schritt 2")
                expect(control("native-action-steps")).to_have_value(re.compile("Lesefach → Code"))

        def check_loaded(path):
            raw = parse_studio_project(path.read_text())[1]
            labels = [label for label, _ in sequence_choices(raw)]
            open_sequence("Office / Notebook / Open [sonst/immer]")
            open_sequence(next(label for label in labels if label.startswith(PRIMARY) and "41, 7, 83" in label))
            expect(control("native-condition-members")).to_have_value(MEMBERS_TEXT)
            expect(control("native-condition-second-members")).to_have_value(MEMBERS_TEXT)
            row = page.locator("#native-condition-row").get_by_role("combobox")
            row.click()
            entry = page.locator("#native-condition-row").get_by_role("option", name=re.compile("ODER.*keine Werte"))
            entry.click()
            expect(control("native-condition-row-members")).to_have_value("")
            expect(control("native-condition-row-operator")).to_have_value("ist einer von")
            open_sequence(next(label for label in labels if label.startswith(PHOTO) and "7, 0" in label))
            expect(control("native-condition-members")).to_have_value("7\n0")
            assert control("native-condition-members").is_visible()
            if mobile:
                assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1")
            check_game(parse_document(raw), list_id)

        try:
            if mobile:
                load(from_desktop / saved.name)
                check_loaded(from_desktop / saved.name)
                download(page, "studio-project-save", "studio-project-download", saved)
            else:
                load(original)
                author()
                download(page, "studio-project-save", "studio-project-download", saved)
                source_story, source_raw = parse_studio_project(initial)
                saved_story, saved_raw = parse_studio_project(saved.read_text())
                original_document, new = map(parse_document, (source_raw, saved_raw))
                assert source_story == saved_story
                assert replace(new, interaction_sequences=original_document.interaction_sequences) == original_document
                load(saved)
                check_loaded(saved)
            if mobile:
                assert saved.read_bytes() == (from_desktop / saved.name).read_bytes()
            if author_only:
                return
            download(page, "native-game-export-button", "native-game-export-file", game)
            if mobile:
                assert game.read_bytes() == (from_desktop / game.name).read_bytes()
            with ZipFile(game) as linked:
                check_game(parse_document(linked.read("project.json").decode()), list_id)
                hashes = {name: sha256(linked.read(name)).hexdigest()
                          for name in ("project.json", "tentacle.000", "tentacle.001")}
            (output / "browser-professor-membership.json").write_text(json.dumps({
                "project_sha256": sha256(saved.read_bytes()).hexdigest(),
                "archive_sha256": sha256(game.read_bytes()).hexdigest(), "linked_sha256": hashes,
            }, indent=2) + "\n")
        except Exception:
            if page is not None:
                page.screenshot(path=str(output / "browser-failure.png"), timeout=10000)
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    opts = [item for item in sys.argv[1:] if not item.startswith("--")]
    run(Path(opts[0]), Path(opts[1]) if len(opts) > 1 else None, author_only="--author-only" in sys.argv)
