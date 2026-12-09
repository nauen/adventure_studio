"""Author a camera cut and pan sequence in the ordinary Lighthouse Studio."""
from contextlib import suppress
import json
import os
from hashlib import sha256
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from playwright.sync_api import Error as BrowserError, expect, sync_playwright

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (CAMERA_SAVED_POSITION_KIND, CAMERA_SAVED_PAN_KIND, append_sequence_step,
                                               compose_story_project, replace_sequence_step, set_sequence_skippable)
from lighthouse_camera_cut_contract import SEQUENCE, SHOTS


def saved_shots():
    def write(x):
        return "Spielvariable setzen", x, f"Spielvariable Focus = {x}"
    saved = CAMERA_SAVED_POSITION_KIND, None, "Kamera direkt zu gemerktem X: Focus"
    hold = "Warten", 2, "Warten: 2 s"
    return (write(480), saved, hold, write(-1), saved, hold, write(240),
            saved, hold, write(160), saved, write(480))


def saved_pans():
    def write(x):
        return "Spielvariable setzen", x, f"Spielvariable Focus = {x}"
    saved = CAMERA_SAVED_PAN_KIND, None, "Kamera zu gemerktem X schwenken: Focus"
    wait = "Auf Kamera warten", 1, "Auf Kamera warten"
    hold = "Warten", 2, "Warten: 2 s"
    return (write(480), saved, write(240), wait, hold, write(-1), saved, wait, hold,
            ("Kamera direkt setzen", 160, "Kamera direkt zu X=160"))


def seed_saved_camera(raw, shots=saved_shots(), saved_kind=CAMERA_SAVED_POSITION_KIND):
    for kind, value, _ in shots:
        output = "var:Focus" if kind == "Spielvariable setzen" else None
        if kind == saved_kind:
            kind, value = ("Kamera schwenken" if saved_kind == CAMERA_SAVED_PAN_KIND else "Kamera direkt setzen"), 160
        x = value if kind in ("Kamera schwenken", "Kamera direkt setzen") else None
        raw = append_sequence_step(raw, *SEQUENCE, kind, None, None, output, value, x=x)
    return raw


def run(source, evidence, *, sequence=SEQUENCE, shots=SHOTS, proof="camera-cut", reopen_width=1440):
    evidence.mkdir(parents=True, exist_ok=True)
    story, raw = parse_studio_project(source.read_text())
    room, hotspot, verb = sequence
    saved_kind = {"camera-saved": CAMERA_SAVED_POSITION_KIND, "camera-saved-pan": CAMERA_SAVED_PAN_KIND}.get(proof)
    is_pan = saved_kind == CAMERA_SAVED_PAN_KIND
    expect.set_options(timeout=180000)
    with sync_playwright() as pw:
        executable = os.environ.get("ADVENTURE_STUDIO_TEST_CHROME")
        browser = pw.chromium.launch(headless=True, args=["--no-sandbox"],
                                     **({"executable_path": executable} if executable else {"channel": "chrome"}))
        page = None

        def open_project(path, width=1440):
            nonlocal page
            if page is not None:
                page.close()
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(120000)
            page.route("https://fonts.googleapis.com/**", lambda route: route.abort())
            page.route("https://fonts.gstatic.com/**", lambda route: route.abort())
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            expect(page.locator("#story-change-report textarea")).to_have_value("Gemeinsames Studio-Projekt geladen")
            tab = page.get_by_role("tab", name="Native Interaktionsabläufe")
            if width < 500:
                page.get_by_role("button", name="More tabs", exact=True).click()
                page.get_by_role("button", name="Native Interaktionsabläufe", exact=True).click()
            else:
                tab.click()
            expect(tab).to_have_attribute("aria-selected", "true")
            expect(page.locator("#native-project-report textarea, #native-project-report input")).to_have_value(
                re.compile("Story, Actors, Costumes und Interaktionen gemeinsam geladen"))

        def select(control, label):
            print(f"Selecting {control}: {label}", flush=True)
            wrapper = page.locator("#" + control)
            box = wrapper.locator("input").first
            current = box.input_value()
            if current != label:
                box.click(no_wait_after=True)
                option = wrapper.get_by_role("option", name=label, exact=True)
                if control == "native-action-target" and saved_kind:
                    # The action switch redraws this picker asynchronously. Do
                    # not select an identically labelled entry in the old menu.
                    expect(wrapper.get_by_role("option", name=re.compile(r"^Objekt: "))).to_have_count(0)
                    expect(option).to_have_count(1)
                expect(option).to_be_visible()
                option.click(no_wait_after=True)
            expect(box).to_have_value(label)

        def download(button, wrapper, file):
            page.locator("#" + button).click(timeout=90000, no_wait_after=True)
            link = page.locator(f"#{wrapper} a[download]").first
            expect(link).to_be_visible(timeout=240000)
            with page.expect_download(timeout=60000) as artifact:
                link.click(timeout=90000, no_wait_after=True)
            artifact.value.save_as(str(file))

        def fill(control, value):
            field = page.locator(f"#{control} input, #{control} textarea").first
            field.fill(str(value))
            field.press("Tab")

        try:
            saved = evidence / f"lighthouse-{proof}.studio.json"
            open_project(source)
            select("native-room", room)
            select("native-hotspot", hotspot)
            select("native-action-verb", verb)
            steps = page.locator("#native-action-steps textarea")
            identity = "|".join(sequence)
            if saved_kind:
                select("native-condition-sequence", f"{room} / {hotspot} / {verb} [sonst/immer]")
                placeholder = "Kamera zu X=160" if is_pan else "Kamera direkt zu X=160"
                summary = [f"{number}. " + (placeholder if kind == saved_kind else label)
                           for number, (kind, _, label) in enumerate(shots, 1)]
                expect(steps).to_have_value("\n".join(summary))
                for number, (kind, _, label) in enumerate(shots, 1):
                    if kind != saved_kind:
                        continue
                    select("native-action-step-pick", summary[number - 1])
                    expect(page.locator("#native-action-step-selection :is(textarea,input)")).to_have_value(
                        f"{room} / {hotspot} / {verb} / Schritt {number}")
                    expect(page.locator("#native-action-kind input")).to_have_value("Kamera schwenken" if is_pan else "Kamera direkt setzen")
                    select("native-action-kind", kind)
                    expect(page.locator("#native-action-target").get_by_text("X-Spielwert", exact=True)).to_be_visible()
                    select("native-action-target", "Variable: Focus")
                    page.locator("#native-action-replace").click(no_wait_after=True)
                    summary[number - 1] = f"{number}. {label}"
                    expect(steps).to_have_value("\n".join(summary))
                    raw = replace_sequence_step(raw, identity, number - 1, kind, None, None, "var:Focus", None)
            else:
                summary = []
                for number, (kind, value, label) in enumerate(shots, 1):
                    select("native-action-kind", kind)
                    x = None
                    duration = 1
                    if kind in ("Kamera direkt setzen", "Kamera schwenken"):
                        x = value
                        fill("native-action-x", x)
                        camera = page.locator("#native-action-camera-pan-info textarea, #native-action-camera-pan-info input")
                        expect(camera).to_have_value(re.compile(f"Wunsch-X {x}; begrenzte Mitte X{x};"))
                    elif kind == "Warten":
                        duration = value
                        fill("native-action-amount", duration)
                    page.locator("#native-action-add").click(no_wait_after=True)
                    summary.append(f"{number}. {label}")
                    expect(steps).to_have_value("\n".join(summary))
                    raw = append_sequence_step(raw, *sequence, kind, None, None, None, duration, x=x)
            select("native-condition-sequence", f"{room} / {hotspot} / {verb} [sonst/immer]")
            skip = page.get_by_role("checkbox", name="Mit Escape überspringbar")
            skip.check()
            expect(skip).to_be_checked()
            page.get_by_role("button", name="Skip-Einstellung speichern").click(no_wait_after=True)
            expect(page.locator("#native-project-report textarea, #native-project-report input")).to_have_value("Escape-Überspringen gespeichert")
            raw = set_sequence_skippable(raw, "|".join(sequence), True)
            download("studio-project-save", "studio-project-download", saved)
            new_story, new_raw = parse_studio_project(saved.read_text())
            assert new_story == story and parse_document(new_raw) == parse_document(raw)
            open_project(saved, reopen_width)
            select("native-condition-sequence", f"{room} / {hotspot} / {verb} [sonst/immer]")
            expect(page.locator("#native-action-steps textarea")).to_have_value("\n".join(summary))
            expect(page.get_by_role("checkbox", name="Mit Escape überspringbar")).to_be_checked()
            linked = evidence / "adventure.zip"
            download("native-game-export-button", "native-game-export-file", linked)
            with ZipFile(linked) as bundle:
                assert parse_document(bundle.read("project.json").decode()) == parse_document(compose_story_project(new_story, new_raw))
                hashes = {name: sha256(bundle.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
            (evidence / f"browser-{proof}.json").write_text(json.dumps({
                "passed": True, "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
                "linked_sha256": hashes, "archive_sha256": sha256(linked.read_bytes()).hexdigest(),
                "reopen_width": reopen_width,
            }, indent=2) + "\n")
        except Exception:
            if page is not None:
                # A screenshot failure must not mask the real assertion.
                with suppress(BrowserError):
                    page.screenshot(path=str(evidence / "browser-last.png"), timeout=20000, animations="disabled")
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    source, evidence = map(Path, sys.argv[1:3])
    if "--saved" in sys.argv[3:] or "--saved-pan" in sys.argv[3:]:
        pan = "--saved-pan" in sys.argv[3:]
        shots, kind = (saved_pans(), CAMERA_SAVED_PAN_KIND) if pan else (saved_shots(), CAMERA_SAVED_POSITION_KIND)
        evidence.mkdir(parents=True, exist_ok=True)
        story, raw = parse_studio_project(source.read_text())
        seeded = seed_saved_camera(raw, shots, kind)
        source = evidence / "seed.studio.json"
        source.write_text(canonical_studio_project(story, seeded))
        run(source, evidence, shots=shots, proof="camera-saved-pan" if pan else "camera-saved", reopen_width=430)
    else:
        run(source, evidence)
