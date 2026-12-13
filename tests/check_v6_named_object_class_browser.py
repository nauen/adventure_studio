"""Assign initial object properties through the regular desktop and mobile editor."""
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project
from check_v6_named_object_class_index import index_class_masks
from examples.build_station import EXAMPLE, author_project
from gradio_browser_v6_costume_preload import download, open_project, select

COMMON = "Prüfpflichtig"
FRAGILE = "Zerbrechlich"
OBJECTS = (("Service", "Relay", (COMMON,)), ("Control", "Tool", (COMMON, FRAGILE)))


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    source, saved, mobile = (output / name for name in ("source.studio.json", "saved.studio.json", "mobile.studio.json"))
    with TemporaryDirectory() as work:
        source.write_text(author_project(EXAMPLE.read_text(), Path(work)), encoding="utf-8")
    story, _ = parse_studio_project(source.read_text())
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
                open_project(page, entry, mobile=width == 430)
                box = page.locator("#object-starting-classes")
                selector = box.get_by_role("combobox")
                new_name = page.locator("#object-new-class textarea, #object-new-class input")
                submit = page.locator("#object-classes-save")
                for room, item, wanted in OBJECTS:
                    select(page, "native-room", room)
                    select(page, "native-hotspot", item)
                    expect(page.locator("#object-class-context")).to_have_text(f"Eigenschaften für {room} / {item}")
                    expect(new_name).to_be_enabled()
                    if width == 1440:
                        if item == "Tool":
                            # Wait for the new object's context rather than silently
                            # submitting while the previous selection is still loaded.
                            expect(box.get_by_text(COMMON, exact=True)).to_have_count(0)
                            selector.click()
                            box.get_by_role("option", name=COMMON, exact=True).click()
                        new_name.fill(wanted[-1])
                        new_name.press("Tab")
                        submit.click()
                    for name in wanted:
                        expect(box.get_by_text(name, exact=True)).to_be_visible()
                    if item == "Relay":
                        expect(box.get_by_text(FRAGILE, exact=True)).to_have_count(0)
                select(page, "native-room", "Service")
                select(page, "native-hotspot", "Relay")
                expect(page.locator("#object-class-context")).to_have_text("Eigenschaften für Service / Relay")
                relay = next(h for r in parse_document(parse_studio_project(source.read_text())[1]).rooms
                             if r.name == "Service" for h in r.hotspots if h.id == "Relay")
                action_choice = f"{relay.label} (Relay): {COMMON}"
                condition_choice = f"{relay.label} (Relay): hat {COMMON}"
                step = page.locator("#native-action-steps textarea")
                if width == 1440:
                    select(page, "native-action-verb", "Push")
                    select(page, "native-action-kind", "Objektklasse entfernen")
                    select(page, "native-action-target", action_choice)
                    expect(page.locator("#native-action-amount input")).to_be_hidden()
                    page.locator("#native-action-add").click()
                    expect(step).to_have_value(f"1. Objekt Relay: {COMMON} entfernen")

                    select(page, "native-action-verb", "Close")
                    select(page, "native-action-kind", "Raumfarbe setzen")
                    field = page.locator("#native-action-amount input")
                    expect(field).to_have_accessible_name("Palettenplatz (0–255)")
                    field.fill("12")
                    field.press("Tab")
                    color = page.locator("#native-action-subtitle input, #native-action-subtitle textarea").first
                    color.fill("#fa3060")
                    color.press("Tab")
                    page.locator("#native-action-add").click()
                    expect(step).to_have_value("1. Raumfarbe: Platz 12 → #fa3060")
                    select(page, "native-condition-sequence", "Service / Relay / Close [sonst/immer]")
                    # Gradio initially renders only the first 100 options.
                    # Type in the real search field before selecting a late match.
                    condition = page.locator("#native-condition-object")
                    field = condition.get_by_role("combobox")
                    field.click()
                    field.fill(condition_choice)
                    field.press("ArrowDown")
                    condition.get_by_role("option", name=condition_choice, exact=True).click()
                    expect(field).to_have_value(condition_choice)
                    expect(page.locator("#native-condition-state input")).to_be_hidden()
                    page.locator("#native-condition-save").click()

                select(page, "native-condition-sequence", f"Service / Relay / Close [wenn Relay hat {COMMON}]")
                expect(page.locator("#native-condition-object [role=combobox]")).to_have_value(condition_choice)
                select(page, "native-condition-sequence", "Service / Relay / Push [sonst/immer]")
                expect(step).to_have_value(f"1. Objekt Relay: {COMMON} entfernen")
                expect(page.locator("#native-action-target [role=combobox]")).to_have_value(action_choice)
                authored = saved if width == 1440 else mobile
                download(page, "studio-project-save", "studio-project-download", authored)
                project_story, raw = parse_studio_project(authored.read_text())
                document = parse_document(raw)
                labels = {item.slot: item.label for item in document.object_classes}
                assert project_story == story and set(labels.values()) == {COMMON, FRAGILE}
                for room, target, wanted in OBJECTS:
                    room_asset, = (r for r in document.rooms if r.name == room)
                    item, = (h for h in room_asset.hotspots if h.id == target)
                    assert item.pickup and {labels[slot] for slot in item.initial_object_classes} == set(wanted)
                mutation, = (seq for seq in document.interaction_sequences
                             if (seq.room, seq.hotspot_id, seq.verb) == ("Service", "Relay", "Push"))
                check, = (seq for seq in document.interaction_sequences
                          if (seq.room, seq.hotspot_id, seq.verb) == ("Service", "Relay", "Close"))
                assert mutation.steps[0].hotspot_id == "Relay" and not mutation.steps[0].enabled
                assert check.condition_native.subject == "Relay" and check.condition_native.want
                assert labels[mutation.steps[0].class_id] == labels[check.condition_native.class_id] == COMMON
                download(page, "native-game-export-button", "native-game-export-file", output / f"{width}.zip")
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                (output / f"chrome-{width}-aria.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.context.close()
        engine.close()
    assert saved.read_bytes() == mobile.read_bytes()
    assert (output / "1440.zip").read_bytes() == (output / "430.zip").read_bytes()
    with ZipFile(output / "1440.zip") as archive:
        target = output / "tentacle.000"
        target.write_bytes(archive.read("tentacle.000"))
    masks = index_class_masks(target)
    by_name = {label: 1 << (slot - 1) for slot, label in labels.items()}
    assert masks.count(1 | by_name[COMMON]) == 1
    assert masks.count(1 | by_name[COMMON] | by_name[FRAGILE]) == 1


if __name__ == "__main__":
    run(Path(sys.argv[1]))
