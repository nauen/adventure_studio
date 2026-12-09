"""Save, restore and discard classic verb groups through the normal editor."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.scumm_verb_presentation import SCREEN_VERBS
from examples.build_lighthouse import EXAMPLE, author_project
from gradio_browser_v6_costume_preload import download, select

ROOM, DOOR = "Harbor", "Door"
LABELS = {"save": "Menüsatz merken", "restore": "Menüsatz zurückholen", "delete": "Menüsatz verwerfen"}
SETTINGS = {
    "Push": (("save", ("Open", "LookAt"), 9), ("save", ("Give", "Close"), 10),
             ("delete", ("Give", "Close"), 10)),
    "Pull": (("restore", ("Open", "LookAt"), 9), ("restore", ("Give", "Close"), 10)),
}
VERBS = ("Open", "LookAt", "Give", "Close")


def verify_fields(raw):
    for trigger, expected in SETTINGS.items():
        sequence, = (item for item in json.loads(raw)["interaction_sequences"]
                     if (item["room"], item["hotspot_id"], item["verb"]) == (ROOM, DOOR, trigger))
        steps = sequence["steps"]
        assert len(steps) == len(expected)
        for actual, (operation, verbs, bank) in zip(steps, expected):
            assert (actual["type"], actual["operation"], set(actual["verbs"]), actual["bank"]) == (
                "verb_snapshot", operation, set(verbs), bank)


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    seed, saved, archive = (output / name for name in ("seed.studio.json", "verb-snapshot.studio.json", "adventure.zip"))
    with TemporaryDirectory() as work:
        seed.write_text(author_project(EXAMPLE.read_text(), Path(work)))
    story, original = parse_studio_project(seed.read_text())
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        for width, entry in ((1440, seed), (430, saved)):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            expect.set_options(timeout=60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
                page.locator("#studio-project-file input[type=file]").set_input_files(str(entry))
                expect(page.locator("#story-change-report textarea")).to_have_value("Gemeinsames Studio-Projekt geladen")
                native = page.get_by_role("tab", name="Native Interaktionsabläufe", exact=True)
                if width == 430:
                    page.get_by_role("button", name="More tabs", exact=True).click()
                    page.get_by_role("button", name="Native Interaktionsabläufe", exact=True).click()
                else:
                    native.click()
                expect(native).to_have_attribute("aria-selected", "true")
                report = page.locator("#native-project-report :is(textarea,input)").first
                expect(report).to_have_value(re.compile("Story, Actors, Costumes und Interaktionen gemeinsam geladen"))
                select(page, "native-room", ROOM)
                select(page, "native-hotspot", DOOR)
                steps = page.locator("#native-action-steps textarea")
                for trigger, edits in SETTINGS.items():
                    if width == 1440:
                        for index, (operation, verbs, bank) in enumerate(edits, 1):
                            select(page, "native-action-verb", trigger)
                            select(page, "native-action-kind", LABELS[operation])
                            for verb in VERBS:
                                field = page.locator("#native-snapshot-verbs").get_by_role(
                                    "checkbox", name=SCREEN_VERBS[verb], exact=True)
                                expect(field).to_be_visible()
                                field.set_checked(verb in verbs)
                            page.locator("#native-action-amount input").fill(str(bank))
                            page.locator("#native-action-add" if index == 1
                                         else "#native-action-add-selected").click()
                            expect(steps).to_have_value(re.compile(rf"^{index}\. {LABELS[operation]}", re.MULTILINE))
                    select(page, "native-condition-sequence", f"{ROOM} / {DOOR} / {trigger} [sonst/immer]")
                    expect(steps).to_have_value(re.compile(rf"^{len(edits)}\. {LABELS[edits[-1][0]]}", re.MULTILINE))
                if width == 1440:
                    download(page, "studio-project-save", "studio-project-download", saved)
                    actual_story, raw = parse_studio_project(saved.read_text())
                    assert actual_story == story and parse_document(raw).rooms == parse_document(original).rooms
                    verify_fields(raw)
                else:
                    download(page, "native-game-export-button", "native-game-export-file", archive)
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                raise
            finally:
                page.context.close()
        browser.close()
    with ZipFile(archive) as linked:
        verify_fields(linked.read("project.json").decode())
        hashes = {name: sha256(linked.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
    (output / "browser-verb-snapshot-report.json").write_text(json.dumps({
        "passed": True, "reopen_width": 430, "linked_sha256": hashes,
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
        "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
