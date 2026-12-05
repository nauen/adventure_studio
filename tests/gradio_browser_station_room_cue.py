"""Author Station's normal warning cue through Chrome, then save/reopen/export."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import DelayStep, RoomCueStep, parse_document
from adventure_studio.studio_project import parse_studio_project
from examples.build_station import EXAMPLE, author_project


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    source = output / "station-existing.studio.json"
    with TemporaryDirectory() as work:
        source.write_text(author_project(EXAMPLE.read_text(), Path(work)), encoding="utf-8")
    initial_story, _ = parse_studio_project(source.read_text())

    with sync_playwright() as pw:
        exe = os.environ.get("ADVENTURE_STUDIO_TEST_CHROME")
        browser = pw.chromium.launch(headless=True, args=["--no-sandbox"],
                                     **({"executable_path": exe} if exe else {"channel": "chrome"}))
        page = browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
        expect.set_options(timeout=60000)
        page.set_default_timeout(60000)
        for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
            page.route(f"https://{host}/**", lambda route: route.abort())

        def field(id):
            return page.locator(f"#{id} textarea, #{id} input").first

        def pointer(locator):
            # Center the actual control and check the visible hit before
            # clicking. Playwright's automatic scrolling hung on this long
            # form at the sound picker even after its actionability checks.
            expect(locator).to_be_visible(timeout=15000)
            coords = locator.evaluate("""node => {
                node.scrollIntoView({block: 'center', inline: 'nearest'});
                const r = node.getBoundingClientRect();
                const x = r.x + r.width / 2, y = r.y + r.height / 2;
                const hit = document.elementFromPoint(x, y);
                return {x, y, receives: node.contains(hit),
                        hit: hit?.outerHTML.slice(0, 250)};
            }""", timeout=15000)
            assert coords["receives"], f"{locator}: {coords}"
            page.mouse.click(coords["x"], coords["y"])

        def click(id):
            pointer(page.locator("#" + id))

        def select(id, name, *, label=None):
            root = page.locator("#" + id)
            box = root.get_by_role("combobox", name=label, exact=label is not None).first
            # Gradio displays the selected action before its queued operand
            # update. Never open or type into the previous action's field.
            expect(box).to_be_visible(timeout=15000)
            if not isinstance(name, str) or box.input_value() != name:
                pointer(box)
                pointer(root.get_by_role("option", name=name, exact=True))
            if isinstance(name, str):
                expect(box).to_have_value(name)

        def download(button, wrapper, file):
            click(button)
            link = page.locator(f"#{wrapper} a[download]").first
            expect(link).to_be_visible(timeout=240000)
            with page.expect_download() as downloaded:
                link.click(no_wait_after=True)
            downloaded.value.save_as(str(file))

        def load(path):
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            expect(field("story-change-report")).to_have_value("Gemeinsames Studio-Projekt geladen")
            tab = page.get_by_role("tab", name="Native Interaktionsabläufe", exact=True)
            tab.click(no_wait_after=True)
            expect(tab).to_have_attribute("aria-selected", "true")
            select("native-room", "Service")

        def section(name):
            page.locator("#room-cue-section").get_by_role("radio", name=name, exact=True).check()

        def value(id, data, *, label=None, role="textbox"):
            box = (field(id) if label is None else
                   page.locator("#" + id).get_by_role(role, name=label, exact=True))
            expect(box).to_be_visible(timeout=15000)
            box.fill(str(data))
            box.press("Tab")
            expect(box).to_have_value(str(data))

        def append(kind, rendered_label, number=None, target=None, color=None):
            select("room-cue-action", kind)
            if target:
                select("room-cue-target", target, label="Objekt" if kind == "Objektzustand setzen" else "Ton")
            if number is not None:
                value("room-cue-value", number, label={
                    "Objektzustand setzen": "Objektzustand", "Warten": "Sekunden",
                    "Raumfarbe setzen": "Palettenplatz",
                }[kind], role="spinbutton")
            if color:
                value("room-cue-color", color, label="Farbe (Hex)")
            click("room-cue-add")
            count = int(rendered_label[0])
            expect(field("room-cue-status")).to_have_value(
                f"Aktionen gespeichert: {count} {'Schritt' if count == 1 else 'Schritte'}.")
            chooser = page.locator("#room-cue-step")
            pointer(chooser.get_by_role("combobox"))
            expect(chooser.get_by_role("option", name=re.compile(rendered_label))).to_be_visible()
            chooser.get_by_role("combobox").press("Escape")

        load(source)
        value("room-cue-name", "Warnsignal")
        click("room-cue-save")
        expect(field("room-cue-status")).to_have_value("Hintergrundablauf gespeichert.")
        expect(field("room-cue-select")).to_have_value("Warnsignal")
        append("Sound starten", r"1[.] Sound StationSiren: starten", target="StationSiren")
        append("Warten", r"2[.] Warten: 3 s", number=3)
        append("Sound stoppen", r"3[.] Sound StationSiren: stoppen", target="StationSiren")
        append("Objektzustand setzen", r"4[.] .*AlarmPanel.*", number=1, target="Alarm ausloesen (AlarmPanel)")
        append("Raumfarbe setzen", r"5[.] Raumfarbe: Platz 9", number=9, color="#de50aa")
        section("Beim Stoppen")
        append("Sound stoppen", r"1[.] Sound StationSiren: stoppen", target="StationSiren")
        append("Objektzustand setzen", r"2[.] .*AlarmPanel.*", number=1, target="Alarm ausloesen (AlarmPanel)")

        select("native-condition-sequence", re.compile("^Service / AlarmPanel / Push"))
        choice = page.get_by_role("combobox", name="Schritt auswählen", exact=True)
        pointer(choice)
        pointer(page.get_by_role("option", name="3. Sound StationSiren: starten", exact=True))
        expect(field("native-action-step-selection")).to_have_value("Service / AlarmPanel / Push / Schritt 3")
        select("native-action-kind", "Hintergrundablauf starten")
        select("native-action-target", "Warnsignal", label="Hintergrundablauf")
        click("native-action-replace")
        expect(field("native-action-steps")).to_have_value(re.compile("3[.] Hintergrundablauf starten: Warnsignal"))

        select("native-condition-sequence", re.compile("^Service / StatusPanel / Push"))
        select("native-action-kind", "Hintergrundablauf stoppen")
        select("native-action-target", "Warnsignal", label="Hintergrundablauf")
        click("native-action-add-selected")
        expect(field("native-action-steps")).to_have_value(re.compile("Hintergrundablauf stoppen: Warnsignal"))

        saved = output / "station-warning.studio.json"
        download("studio-project-save", "studio-project-download", saved)
        story, native = parse_studio_project(saved.read_text())
        assert story == initial_story
        doc = parse_document(native)
        cue, = doc.room_cues
        assert cue.room == "Service" and cue.label == "Warnsignal"
        assert isinstance(cue.steps[1], DelayStep) and cue.steps[1].seconds == 3
        assert len(cue.steps) == 5 and len(cue.on_cancel) == 2
        for target, operation in (("AlarmPanel", "start"), ("StatusPanel", "stop")):
            seq, = [item for item in doc.interaction_sequences if (item.room, item.hotspot_id, item.verb)
                    == ("Service", target, "Push")]
            assert [step for step in seq.steps if isinstance(step, RoomCueStep)] == [RoomCueStep(cue.id, operation)]

        load(saved)
        select("room-cue-select", "Warnsignal")
        section("Ablauf")
        select("room-cue-step", "2. Warten: 3 s")
        expect(page.locator("#room-cue-value").get_by_role("spinbutton", name="Sekunden", exact=True)).to_have_value("3")
        select("native-condition-sequence", re.compile("^Service / StatusPanel / Push"))
        expect(field("native-action-steps")).to_have_value(re.compile("Hintergrundablauf stoppen: Warnsignal"))

        page.get_by_text("Spielbares SCUMM-ZIP erzeugen (experimentell)", exact=True).click(no_wait_after=True)
        field("studio-scummc-path").fill(os.environ["ADVENTURE_STUDIO_SCUMMC"])
        linked = output / "station-warning.zip"
        download("native-game-export-button", "native-game-export-file", linked)
        with ZipFile(linked) as bundle:
            assert parse_document(bundle.read("project.json").decode()) == doc
            hashes = {name: sha256(bundle.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
        (output / "browser-room-cue.json").write_text(json.dumps({
            "passed": True, "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
            "archive_sha256": sha256(linked.read_bytes()).hexdigest(), "linked_sha256": hashes,
        }, indent=2) + "\n")
        browser.close()


if __name__ == "__main__":
    run(Path(sys.argv[1]))
