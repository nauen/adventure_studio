"""Choose an authored starting image and reopen the Studio document on mobile."""
import argparse
import os
from pathlib import Path
import re
from tempfile import TemporaryDirectory

from PIL import Image
from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import ObjectStateStep, parse_document
from adventure_studio.studio_project import parse_studio_project
from examples.build_station import EXAMPLE, author_project
from gradio_browser_v6_costume_preload import download, open_project, select

ROOM, OBJECT = "Service", "StatusPanel"


def get_object(path):
    story, raw = parse_studio_project(path.read_text())
    doc = parse_document(raw)
    room, = (r for r in doc.rooms if r.name == ROOM)
    obj, = (h for h in room.hotspots if h.id == OBJECT)
    return story, doc, room, obj


def browser(output, linked):
    output.mkdir(parents=True, exist_ok=True)
    source, saved, mobile = (output / name for name in
                             ("source.studio.json", "saved.studio.json", "mobile.studio.json"))
    with TemporaryDirectory() as work:
        source.write_text(author_project(EXAMPLE.read_text(), Path(work)))
    story, _, room, obj = get_object(source)
    slots = (4, 5, 6)
    for state, slot in zip((2, 3, 4), slots):
        Image.new("RGB", (obj.width, obj.height), room.palette[slot]).save(output / f"state-{state}.png")
    with sync_playwright() as pw:
        launch = ({"executable_path": os.environ["CHROME_EXECUTABLE"]} if os.environ.get("CHROME_EXECUTABLE")
                  else {"channel": "chrome"})
        engine = pw.chromium.launch(**launch, headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, entry in ((1440, source), (430, saved)):
            page = engine.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, entry, width == 430)
                select(page, "native-hotspot", OBJECT)
                report = page.locator("#native-project-report textarea, #native-project-report input")
                if width == 1440:
                    for state in (2, 3, 4):
                        widget = "open" if state == 2 else "third"
                        if state > 2:
                            select(page, "native-object-extra-state", f"Bildzustand {state} hinzufügen")
                        page.locator(f"#native-object-{widget}-file input[type=file]").set_input_files(
                            str(output / f"state-{state}.png"))
                        page.locator(f"#native-object-{widget}-add").click()
                        expect(report).to_have_value(re.compile(f"IM{state:02} für {OBJECT} gespeichert"))
                    select(page, "native-object-initial-image", "Bild 4")
                    expect(report).to_have_value("Startbild übernommen.")
                    for verb, state in (("Open", 4), ("Close", 1)):
                        select(page, "native-action-verb", verb)
                        field = page.locator("#native-action-kind [role=combobox]")
                        field.click()
                        field.fill("Objektzustand setzen")
                        field.press("ArrowDown")
                        page.get_by_role("option", name="Objektzustand setzen", exact=True).click()
                        select(page, "native-action-target", f"Objekt: {OBJECT}")
                        amount = page.locator("#native-action-amount input")
                        amount.fill(str(state))
                        amount.press("Tab")
                        page.locator("#native-action-add").click()
                        expect(page.locator("#native-action-steps textarea")).to_have_value(re.compile(OBJECT))
                    select(page, "native-condition-sequence", f"{ROOM} / {OBJECT} / Close [sonst/immer]")
                    select(page, "native-condition-object", OBJECT)
                    value = page.locator("#native-condition-state input")
                    value.fill("4")
                    value.press("Tab")
                    page.locator("#native-condition-save").click()
                select(page, "native-condition-sequence", f"{ROOM} / {OBJECT} / Close [wenn {OBJECT}=4]")
                expect(page.locator("#native-condition-state input")).to_have_value("4")
                expect(page.locator("#native-object-initial-image [role=combobox]")).to_have_value("Bild 4")
                select(page, "native-object-extra-state", "Bildzustand 4 ersetzen")
                select(page, "native-object-zplane-state", "Bildzustand 4")
                goal = saved if width == 1440 else mobile
                download(page, "studio-project-save", "studio-project-download", goal)
                actual_story, doc, _, changed = get_object(goal)
                assert actual_story == story and changed.sprite_pixels == obj.sprite_pixels
                assert changed.initial_image_state == 4
                images = [changed.image_state(i).pixels for i in (2, 3, 4)]
                assert len(set(images + [obj.sprite_pixels])) == 4
                for verb, state in (("Open", 4), ("Close", 1)):
                    seq, = (seq for seq in doc.interaction_sequences
                            if (seq.room, seq.hotspot_id, seq.verb) == (ROOM, OBJECT, verb))
                    assert seq.steps == (ObjectStateStep(OBJECT, state),)
                    if verb == "Close":
                        assert (seq.condition_hotspot_id, seq.condition_state) == (OBJECT, 4)
                if linked:
                    download(page, "native-game-export-button", "native-game-export-file", output / f"{width}.zip")
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                (output / f"chrome-{width}-aria.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.context.close()
        engine.close()
    assert saved.read_bytes() == mobile.read_bytes()
    if linked:
        assert (output / "1440.zip").read_bytes() == (output / "430.zip").read_bytes()


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("out", type=Path)
    cli.add_argument("--linked", action="store_true")
    args = cli.parse_args()
    browser(args.out, args.linked)
