"""Author the native position puzzle in the ordinary Station 7 Studio."""
from contextlib import suppress
import json
import os
from hashlib import sha256
from pathlib import Path
import re
import sys
from time import monotonic
from zipfile import ZipFile

from playwright.sync_api import Error as BrowserError, expect, sync_playwright

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import (append_sequence_step, duplicate_sequence_variant,
                                               replace_sequence_step, set_sequence_condition)
from test_native_actor_position_condition import ACTOR, CASES


MARKER = 12
BRANCHES = {"x": (("<", "#fa3060"), (">=", "#30faf0")),
            "y": (("<", "#ffc060"), (">=", "#c060fa"))}
# Separate real interactions position the robot exactly on both limits and
# then below both. The old alarm and acknowledgement are never replaced.
POSITION_STEPS = (("Open", 220, 116), ("Pull", 100, 96))


def run(source, evidence):
    evidence.mkdir(parents=True, exist_ok=True)
    story, raw = parse_studio_project(source.read_text())
    expect.set_options(timeout=180000)
    with sync_playwright() as pw:
        executable = os.environ.get("ADVENTURE_STUDIO_TEST_CHROME")
        browser = pw.chromium.launch(headless=True, args=["--no-sandbox"],
                                     **({"executable_path": executable} if executable else {"channel": "chrome"}))
        page = None

        def open_project(path):
            nonlocal page
            if page is not None:
                page.close()
            page = browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
            page.set_default_timeout(120000)
            page.route("https://fonts.googleapis.com/**", lambda route: route.abort())
            page.route("https://fonts.gstatic.com/**", lambda route: route.abort())
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            expect(page.locator("#story-change-report textarea")).to_have_value("Gemeinsames Studio-Projekt geladen")
            tab = page.get_by_role("tab", name="Native Interaktionsabläufe")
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

        def summary(color):
            return f"1. Raumfarbe: Platz {MARKER} → {color}"

        def field(control):
            return page.locator(f"#{control} input, #{control} textarea").first

        def fill(control, value):
            box = field(control)
            box.fill(str(value))
            box.press("Tab")
            expect(box).to_have_value(str(value))

        def condition_name(axis):
            return f"Wartungsroboter: Position {'horizontal' if axis == 'x' else 'vertikal'} ({axis.upper()})"

        def selection(panel, axis, threshold, operator):
            return f"{' / '.join(panel)} [wenn {ACTOR}: Raum-{axis.upper()} {operator} {threshold}]"

        def select_threshold(axis, threshold, operator):
            select("native-condition-object", condition_name(axis))
            expect(field("native-condition-state")).to_have_accessible_name(f"Raumkoordinate {axis.upper()}")
            select("native-condition-operator", operator)
            fill("native-condition-state", threshold)

        try:
            saved = evidence / "station-actor-position.studio.json"
            open_project(source)
            started = monotonic()
            select("native-room", "Service")
            expect(field("native-hotspot")).to_have_value("AlarmPanel")
            print(f"Service hotspot list ready after {monotonic() - started:.1f}s", flush=True)
            steps = page.locator("#native-action-steps textarea")
            color_field = field("native-action-subtitle")
            for panel, axis, threshold, _ in CASES:
                room, hotspot, verb = panel
                identity = "|".join(panel)
                target = f"native:actor-position-{axis}:{ACTOR}"
                first, second = BRANCHES[axis]
                select("native-hotspot", hotspot)
                select("native-action-verb", verb)
                select("native-action-kind", "Raumfarbe setzen")
                expect(field("native-action-amount")).to_have_accessible_name("Palettenplatz (0–255)")
                fill("native-action-amount", MARKER)
                fill("native-action-subtitle", first[1])
                page.locator("#native-action-add").click(no_wait_after=True)
                name = " / ".join(panel)
                select("native-condition-sequence", f"{name} [sonst/immer]")
                expect(field("native-condition-selection")).to_have_value(name)
                expect(steps).to_have_value(summary(first[1]))
                select_threshold(axis, threshold, first[0])
                page.locator("#native-condition-save").click(no_wait_after=True)
                select("native-condition-sequence", selection(panel, axis, threshold, first[0]))
                expect(field("native-condition-state")).to_have_value(str(threshold))
                select_threshold(axis, threshold, second[0])
                page.locator("#native-variant-add").click(no_wait_after=True)
                select("native-condition-sequence", selection(panel, axis, threshold, second[0]))
                # The duplicate preselects the branch; that alone does not
                # exercise the user's choice callback. Open both saved branches
                # explicitly so the step form receives the exact chosen identity.
                select("native-condition-sequence", selection(panel, axis, threshold, first[0]))
                expect(field("native-condition-operator")).to_have_value(first[0])
                select("native-condition-sequence", selection(panel, axis, threshold, second[0]))
                expect(field("native-condition-operator")).to_have_value(second[0])
                expect(field("native-action-step-selection")).to_have_value(f"{name} / Schritt 1")
                expect(color_field).to_have_value(first[1])
                fill("native-action-subtitle", second[1])
                page.locator("#native-action-replace").click(no_wait_after=True)
                expect(field("native-condition-sequence")).to_have_value(selection(panel, axis, threshold, second[0]))
                expect(steps).to_have_value(summary(second[1]))

                raw = append_sequence_step(raw, *panel, "Raumfarbe setzen", None, None, None, MARKER, subtitle=first[1])
                raw = set_sequence_condition(raw, identity, target, threshold, first[0])
                raw = duplicate_sequence_variant(raw, f"{identity}|{target}|{threshold}|{first[0]}",
                                                 target, threshold, second[0])
                raw = replace_sequence_step(raw, f"{identity}|{target}|{threshold}|{second[0]}", 0,
                                            "Raumfarbe setzen", None, None, None, MARKER, subtitle=second[1])
                print(f"Authored both {axis.upper()} variants", flush=True)

            def save_verified(path):
                download("studio-project-save", "studio-project-download", path)
                saved_story, saved_raw = parse_studio_project(path.read_text())
                assert saved_story == story and parse_document(saved_raw) == parse_document(raw)
                print(f"Saved and verified {path.name}: {sha256(path.read_bytes()).hexdigest()}", flush=True)
                return saved_raw

            checkpoint = evidence / "station-axis-conditions-only.studio.json"
            save_verified(checkpoint)
            for verb, x, y in POSITION_STEPS:
                # Resume from the actual downloaded project in a fresh page:
                # the previous action's selected step must not reload over the
                # coordinate fields of the next, independent authoring action.
                open_project(checkpoint)
                select("native-room", "Service")
                expect(field("native-hotspot")).to_have_value("AlarmPanel")
                select("native-action-verb", verb)
                select("native-action-kind", "Actor versetzen")
                select("native-action-actor", ACTOR)
                fill("native-action-x", x)
                fill("native-action-y", y)
                expect(field("native-action-x")).to_have_value(str(x))
                page.locator("#native-action-add").click(no_wait_after=True)
                select("native-condition-sequence", f"Service / AlarmPanel / {verb} [sonst/immer]")
                expect(page.locator("#native-action-steps textarea")).to_have_value(
                    re.compile(rf"1\. .*{ACTOR}.*{x}.*{y}"))
                raw = append_sequence_step(raw, "Service", "AlarmPanel", verb, "Actor versetzen",
                                           ACTOR, None, None, None, x, y)
                checkpoint = saved if verb == POSITION_STEPS[-1][0] else evidence / "station-axis-boundary.studio.json"
                new_raw = save_verified(checkpoint)

            open_project(saved)
            steps = page.locator("#native-action-steps textarea")
            for panel, axis, threshold, _ in CASES:
                for operator, color in BRANCHES[axis]:
                    select("native-condition-sequence", selection(panel, axis, threshold, operator))
                    expect(steps).to_have_value(summary(color))
                    expect(field("native-condition-object")).to_have_value(condition_name(axis))
                    expect(field("native-condition-state")).to_have_value(str(threshold))
                    expect(field("native-condition-operator")).to_have_value(operator)
            linked = evidence / "adventure.zip"
            download("native-game-export-button", "native-game-export-file", linked)
            with ZipFile(linked) as bundle:
                assert parse_document(bundle.read("project.json").decode()) == parse_document(new_raw)
                hashes = {name: sha256(bundle.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
            (evidence / "browser-actor-position.json").write_text(json.dumps({
                "passed": True, "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
                "linked_sha256": hashes,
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
    run(Path(sys.argv[1]), Path(sys.argv[2]))
