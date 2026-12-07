"""Author the two protection actions in normal Studio and compare stored exports."""
from contextlib import suppress
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from playwright.sync_api import Error as BrowserError, expect, sync_playwright

from adventure_studio.scumm_project import DelayStep, SoundEffectStep, parse_document
from adventure_studio.studio_project import canonical_studio_project
from adventure_studio.studio_sequences import _describe, append_sequence_step
from calibrate_v6_costume_preload import ACTOR, CHANGE_PANEL, COSTUME, PREP_PANEL, ROOM, VERB
from gradio_browser_v6_costume_preload import download, open_project, select
from replay_station_v6_costume_preload import LINKED
from test_v6_costume_protection import PROTECT, RELEASE
from test_v6_costume_retention_witness import costume_pressure_fixture
from test_v6_sound_retention_fixture import PRESSURE


def actions(locked):
    return [
        ("Kostüm vorladen", COSTUME, None),
        *([(PROTECT, COSTUME, None)] if locked else []),
        ("Warten", None, DelayStep(7)),
        ("Sound vorladen", PRESSURE[0], SoundEffectStep(PRESSURE[0], "load")),
        *([(RELEASE, COSTUME, None)] if locked else []),
        ("Warten", None, DelayStep(7)),
        ("Sound vorladen", PRESSURE[1], SoundEffectStep(PRESSURE[1], "load")),
    ]


def without_protection(project):
    native = project.get("native", project)
    seq, = (seq for seq in native["interaction_sequences"] if
            (seq["room"], seq["hotspot_id"], seq["verb"]) == (ROOM, PREP_PANEL, VERB))
    protected = [step for step in seq["steps"] if step["type"] == "costume_protection"]
    assert protected == [{"type": "costume_protection", "costume": COSTUME, "operation": op}
                         for op in ("lock", "unlock")], protected
    seq["steps"] = [step for step in seq["steps"] if step not in protected]
    return project


def run(output, from_desktop=None):
    output.mkdir(parents=True, exist_ok=True)
    mobile = from_desktop is not None
    original = output / "station-existing.studio.json"
    if not mobile:
        with TemporaryDirectory() as work:
            story, raw = costume_pressure_fixture(Path(work))
        raw = append_sequence_step(raw, ROOM, CHANGE_PANEL, VERB, "Kostüm wechseln", ACTOR, None, COSTUME, None)
        original.write_text(canonical_studio_project(story, raw))
    evidence = {}
    with sync_playwright() as pw:
        expect.set_options(timeout=60000)
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 390 if mobile else 1440, "height": 900}, accept_downloads=True)
        page.set_default_timeout(60000)
        for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
            page.route(f"https://{host}/**", lambda route: route.abort())

        def expect_steps(plan):
            field = page.locator("#native-action-steps textarea, #native-action-steps input")
            for number, (label, target, step) in enumerate(plan, 1):
                caption = _describe(step) if step else f"{label}: {target}"
                expect(field).to_have_value(re.compile(rf"^{number}\. {re.escape(caption)}(?:\s|$)", re.M))

        def author(plan):
            select(page, "native-hotspot", PREP_PANEL)
            select(page, "native-action-verb", VERB)
            for index, (label, target, step) in enumerate(plan, 1):
                select(page, "native-action-kind", label)
                if isinstance(step, DelayStep):
                    duration = page.locator("#native-action-amount input")
                    expect(duration).to_be_visible()
                    duration.fill("7")
                    duration.press("Tab")
                else:
                    field_label = "Ton in diesem Raum" if isinstance(step, SoundEffectStep) else (
                        "Kostüm zum Vorladen" if label == "Kostüm vorladen" else "Kostüm")
                    expect(page.locator("#native-action-target input").first).to_have_accessible_name(field_label)
                    select(page, "native-action-target", f"Sound: {target}" if isinstance(step, SoundEffectStep) else target)
                page.locator("#native-action-add").click()
                expect_steps(plan[:index])

        try:
            for case in (("locked",) if mobile else ("unprotected", "locked")):
                plan = actions(case == "locked")
                path = output / f"{case}.studio.json"
                if mobile:
                    open_project(page, from_desktop / path.name, mobile)
                else:
                    open_project(page, original, mobile)
                    author(plan)
                    download(page, "studio-project-save", "studio-project-download", path)
                    open_project(page, path, mobile)
                select(page, "native-condition-sequence", f"{ROOM} / {PREP_PANEL} / {VERB} [sonst/immer]")
                expect_steps(plan)
                if mobile:
                    download(page, "studio-project-save", "studio-project-download", path)
                archive = output / f"{case}.zip"
                download(page, "native-game-export-button", "native-game-export-file", archive)
                with ZipFile(archive) as linked:
                    doc = parse_document(linked.read("project.json").decode())
                    assert COSTUME not in {actor.costume for actor in doc.actors}
                    hashes = {name: sha256(linked.read(name)).hexdigest() for name in LINKED}
                if mobile:
                    assert path.read_bytes() == (from_desktop / path.name).read_bytes()
                    assert archive.read_bytes() == (from_desktop / archive.name).read_bytes()
                evidence[case] = {"project_sha256": sha256(path.read_bytes()).hexdigest(),
                                  "archive_sha256": sha256(archive.read_bytes()).hexdigest(), "linked_sha256": hashes}
            if not mobile:
                assert without_protection(json.loads((output / "locked.studio.json").read_text())) == json.loads(
                    (output / "unprotected.studio.json").read_text())
                with ZipFile(output / "locked.zip") as left, ZipFile(output / "unprotected.zip") as right:
                    assert without_protection(json.loads(left.read("project.json"))) == json.loads(right.read("project.json"))
            (output / "browser-v6-costume-retention.json").write_text(json.dumps(evidence, indent=2) + "\n")
        except Exception:
            with suppress(BrowserError):
                page.screenshot(path=str(output / "costume-retention-browser-failure.png"), timeout=10000)
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]) if len(sys.argv) > 2 else None)
