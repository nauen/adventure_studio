"""Test the normal optional package and link again from only its own inputs."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from adventure_studio.scumm_link_bundle import LINK_BUNDLE_NAME, MANIFEST
from adventure_studio.scumm_toolchain import _tool
from examples.build_station import EXAMPLE, author_project


def _open_lighthouse(page, source, phone):
    from playwright.sync_api import expect

    page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
    page.locator("#studio-project-file input[type=file]").set_input_files(str(source))
    expect(page.locator("#story-change-report textarea")).to_have_value("Gemeinsames Studio-Projekt geladen")
    tab = page.get_by_role("tab", name="Native Interaktionsabläufe", exact=True)
    if phone:
        page.get_by_role("button", name="More tabs", exact=True).click()
        page.get_by_role("button", name="Native Interaktionsabläufe", exact=True).click()
    else:
        tab.click()
    expect(tab).to_have_attribute("aria-selected", "true")


def browser(output, *, voice=False):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import download, open_project

    output.mkdir(parents=True, exist_ok=True)
    if voice:
        from adventure_studio.scumm_classic_voice_link import project_classic_voice_plan
        from adventure_studio.scumm_project import parse_document
        from adventure_studio.studio_classic_voice_marks import edit_voice_native_marks
        from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
        from gradio_browser_saved_language_catalog import prepare

        story_file, catalog, _, _ = prepare(output)
        story, native = parse_studio_project(story_file.read_text())
        identity = "Harbor|HarborNote|Close"
        # Ordinary voice playback alone is a room SOUN resource. Enable the
        # native mouth-mark path explicitly so this fixture really emits SOU.
        native = edit_voice_native_marks(native, identity, 0, True, "42, 94, 143")
        native = edit_voice_native_marks(native, identity, 0, True, "56, 103, 158", language="de")
        assert len(project_classic_voice_plan(parse_document(native))) == 2
        source = output / "lighthouse-with-language.studio.json"
        source.write_text(canonical_studio_project(story, native, catalog.read_text()))
        catalog.unlink()
    else:
        source = output / "station.studio.json"
        with TemporaryDirectory() as work:
            source.write_text(author_project(EXAMPLE.read_text(), Path(work)))
    with sync_playwright() as pw:
        app = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, name in ((1440, "desktop.zip"), (430, "mobile.zip")):
            page = app.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                (_open_lighthouse if voice else open_project)(page, source, width == 430)
                flag = page.locator("#native-export-linker-bundle input[type=checkbox]")
                expect(flag).not_to_be_checked()
                if width == 1440:
                    download(page, "native-game-export-button", "native-game-export-file", output / "baseline.zip")
                flag.check()
                download(page, "native-game-export-button", "native-game-export-file", output / name)
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                (output / f"chrome-{width}-aria.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.context.close()
        app.close()


def relink(output, upstream):
    packaged = output / "mobile.zip"
    assert packaged.read_bytes() == (output / "desktop.zip").read_bytes()
    relinked = output / "relinked"
    relinked.mkdir(exist_ok=True)
    with ZipFile(output / "baseline.zip") as base, ZipFile(packaged) as enhanced:
        assert set(enhanced.namelist()) == set(base.namelist()) | {LINK_BUNDLE_NAME}
        for name in base.namelist():
            assert base.read(name) == enhanced.read(name), name
        for name in ("project.json", "story.json", "game-goal.json"):
            (relinked / name).write_bytes(enhanced.read(name))
        with ZipFile(BytesIO(enhanced.read(LINK_BUNDLE_NAME))) as bundle:
            manifest = json.loads(bundle.read(MANIFEST))
            linker = _tool(upstream, "sld")
            assert sha256(linker.read_bytes()).hexdigest() == manifest["linker_sha256"]
            for item in manifest["inputs"]:
                name = item["file"]
                target = (relinked / name).resolve()
                assert target.is_relative_to(relinked.resolve()) and target.suffix == ".roobj"
                payload = bundle.read(name)
                assert sha256(payload).hexdigest() == item["sha256"]
                target.parent.mkdir(exist_ok=True)
                target.write_bytes(payload)
        # Rebuild from these objects alone in an otherwise empty directory.
        subprocess.run([str(linker), *manifest["arguments"]], cwd=relinked, check=True, timeout=30)
        for name, digest in manifest["output_sha256"].items():
            data = (relinked / name).read_bytes()
            assert data == enhanced.read(name) and sha256(data).hexdigest() == digest
    return relinked, manifest


def reproduce(output, upstream):
    from adventure_studio.scumm_station_probe import run as play_station

    relinked, manifest = relink(output, upstream)
    result = play_station(relinked, output / "relinked-play", relinked / "project.json")
    assert result["passed"] and result["native_both_endings_same_visible_consequence"] and result["native_checkpoint_unchanged"]
    (output / "link-bundle-proof.json").write_text(json.dumps({
        "relinked_bytes": manifest["output_sha256"],
        "input_count": len(manifest["inputs"]),
        "browser_archive_sha256": sha256((output / "mobile.zip").read_bytes()).hexdigest(),
        "both_endings_passed": True, "checkpoint_unchanged": True}, indent=2) + "\n")


def reproduce_voice(output, upstream):
    relinked, manifest = relink(output, upstream)
    expected = manifest["output_sha256"]
    assert set(expected) == {"tentacle.000", "tentacle.001", "tentacle.sou"}
    # The replay helper must play the new files, not the original browser export.
    with ZipFile(output / "adventure.zip", "w") as replay:
        for name in expected:
            replay.write(relinked / name, name)
    restored = output / "lighthouse-with-language.studio.json"
    (output / "browser-localization.json").write_text(json.dumps({
        "passed": True, "saved_sha256": sha256(restored.read_bytes()).hexdigest(),
        "linked_sha256": {name: expected[name] for name in ("tentacle.000", "tentacle.001")},
    }, indent=2) + "\n")
    verify_relinked_voice(output)


def verify_relinked_voice(output):
    """Reuse only an already verified browser bundle and its exact re-link."""
    from replay_saved_language_catalog import run as play_language

    with ZipFile(output / "mobile.zip") as original, ZipFile(output / "adventure.zip") as played:
        with ZipFile(BytesIO(original.read(LINK_BUNDLE_NAME))) as bundle:
            manifest = json.loads(bundle.read(MANIFEST))
        expected = manifest["output_sha256"]
        assert set(expected) == {"tentacle.000", "tentacle.001", "tentacle.sou"}
        for name, digest in expected.items():
            assert played.read(name) == original.read(name)
            assert sha256(played.read(name)).hexdigest() == digest
    play_language(output, require_visible_selector=True, force_subtitles=True)
    (output / "voiced-link-bundle-proof.json").write_text(json.dumps({
        "relinked_bytes": expected, "input_count": len(manifest["inputs"]),
        "browser_archive_sha256": sha256((output / "mobile.zip").read_bytes()).hexdigest(),
        "both_selected_languages_played": True, "saved_language_restored": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    mode, directory, *args = sys.argv[1:]
    if mode in ("browser", "browser-voice"):
        browser(Path(directory), voice=mode == "browser-voice")
    elif mode == "native-voice":
        reproduce_voice(Path(directory), Path(args[0]))
    elif mode == "verify-voice":
        verify_relinked_voice(Path(directory))
    else:
        reproduce(Path(directory), Path(args[0]))
