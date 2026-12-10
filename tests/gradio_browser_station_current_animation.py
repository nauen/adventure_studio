"""Use the normal Studio to write two branches on a named animation."""
from hashlib import sha256
import json
from pathlib import Path
import re
from shutil import copyfile
import sys
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import compose_story_project
from gradio_browser_v6_costume_preload import download, open_project, select
from gradio_browser_v6_script_cache import choose_action
from station_animation_marker_fixture import ACTOR, RESULT_COLORS, color_hex
from station_current_animation_fixture import COSTUME, expected, seed

ACTION = "Service / StatusPanel / Close"
PICK = "Aktive Animation von Signalgeber"
RESOURCE = COSTUME + " / gesture"


def title(want):
    return f"{ACTION} [wenn {ACTOR}: {RESOURCE} {'aktiv' if want else 'nicht aktiv'}]"


def run(output, frozen_authoring=None):
    output.mkdir(parents=True, exist_ok=True)
    seed_path, saved, desktop, mobile = (output / name for name in
                                         ("seed.studio.json", "station-current-animation.studio.json",
                                          "adventure.zip", "mobile.zip"))
    story, raw = seed()
    target = expected(raw)
    if frozen_authoring is not None:
        frozen_story, frozen_raw = parse_studio_project(frozen_authoring.read_text())
        assert frozen_story == story and parse_document(frozen_raw) == parse_document(target)
        copyfile(frozen_authoring, saved)
    else:
        seed_path.write_text(canonical_studio_project(story, raw))
    desktop_input = saved if frozen_authoring is not None else seed_path
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, start, archive in ((1440, desktop_input, desktop), (430, saved, mobile)):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, start, width == 430)
                select(page, "native-hotspot", "StatusPanel")
                selection = page.locator("#native-condition-sequence input")
                action_text = page.locator("#native-action-steps textarea")
                active = page.locator("#native-condition-state input")
                resource = page.locator("#native-condition-box input")

                def color(word):
                    choose_action(page, "Raumfarbe setzen")
                    page.locator("#native-action-amount input").fill("9")
                    page.locator("#native-action-subtitle textarea").fill(word)

                def find_option(element, option):
                    picker = page.locator("#" + element)
                    field = picker.get_by_role("combobox")
                    if field.input_value() != option:
                        field.click()
                        field.fill(option)
                        field.press("ArrowDown")
                        picker.get_by_role("option", name=option, exact=True).click()
                    expect(field).to_have_value(option)

                def choose_condition(want, button):
                    find_option("native-condition-object", PICK)
                    find_option("native-condition-box", RESOURCE)
                    active.fill(str(int(want)))
                    active.press("Tab")
                    page.locator("#" + button).click()
                    expect(selection).to_have_value(title(want))

                if width == 1440 and frozen_authoring is None:
                    select(page, "native-action-verb", "Close")
                    color(color_hex(RESULT_COLORS[0]))
                    page.locator("#native-action-add").click()
                    expect(action_text).to_have_value(re.compile(color_hex(RESULT_COLORS[0]), re.I))
                    find_option("native-condition-sequence", ACTION + " [sonst/immer]")
                    choose_condition(False, "native-condition-save")
                    choose_condition(True, "native-variant-add")
                    # Loading the other branch and back confirms the editor has loaded
                    # the selected action before replacing its color.
                    find_option("native-condition-sequence", title(False))
                    find_option("native-condition-sequence", title(True))
                    expect(page.locator("#native-action-step-selection textarea")).to_have_value(ACTION + " / Schritt 1")
                    color(color_hex(RESULT_COLORS[1]))
                    page.locator("#native-action-replace").click()
                    expect(action_text).to_have_value(re.compile(color_hex(RESULT_COLORS[1]), re.I))
                    download(page, "studio-project-save", "studio-project-download", saved)
                else:
                    for want in (False, True):
                        find_option("native-condition-sequence", title(want))
                        expect(resource).to_have_value(RESOURCE)
                        expect(active).to_have_value(str(int(want)))
                        bounds = resource.bounding_box()
                        assert bounds and bounds["x"] + bounds["width"] <= width + 1
                download(page, "native-game-export-button", "native-game-export-file", archive)
            except Exception:
                page.screenshot(path=str(output / f"current-animation-{width}-failure.png"), timeout=10000)
                raise
            finally:
                page.context.close()
        browser.close()
    assert desktop.read_bytes() == mobile.read_bytes()
    saved_story, saved_raw = parse_studio_project(saved.read_text())
    assert saved_story == story and parse_document(saved_raw) == parse_document(target)
    with ZipFile(desktop) as linked:
        assert parse_document(linked.read("project.json").decode()) == parse_document(compose_story_project(story, target))
        hashes = {name: sha256(linked.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
    (output / "browser-current-animation.json").write_text(json.dumps({
        "passed": True, "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
        "archive_sha256": sha256(desktop.read_bytes()).hexdigest(), "linked_sha256": hashes,
        "mobile_identical": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]) if len(sys.argv) > 2 else None)
