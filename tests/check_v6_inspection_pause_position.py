"""Use the Studio to stop before the authored action, then prove it runs once."""
from pathlib import Path
import sys

from adventure_studio.studio_project import canonical_studio_project
from check_v6_named_native_inspection import native
from gradio_browser_v6_inspection_boot_value import PANEL, ROOM, VALUE, fixture


def run(output):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import download, open_project, select

    output.mkdir(parents=True, exist_ok=True)
    source = output / "initial.studio.json"
    saved = output / "desktop.studio.json"
    story, raw = fixture()
    source.write_text(canonical_studio_project(story, raw))
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, entry in ((1440, source), (430, saved)):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, entry, width == 430)
                select(page, "native-condition-sequence", f"{ROOM} / {PANEL} / Close [sonst/immer]")
                select(page, "native-inspection-value", VALUE)
                pause = page.locator("#native-inspection-pause")
                expect(pause.get_by_role("radio", name="Nach der Aktion")).to_be_checked()
                pause.get_by_text("Vor der Aktion", exact=True).click()
                expect(pause.get_by_role("radio", name="Vor der Aktion")).to_be_checked()
                download(page, "native-inspection-build", "native-inspection-file", output / f"test-{width}.zip")
                exported = saved if width == 1440 else output / "mobile.studio.json"
                download(page, "studio-project-save", "studio-project-download", exported)
                assert exported.read_bytes() == source.read_bytes(), "A test option must not modify the project"
                download(page, "native-game-export-button", "native-game-export-file", output / f"normal-{width}.zip")
                if width == 430:
                    normal = output / "normal-430.zip"
                    assert normal.read_bytes() == (output / "normal-1440.zip").read_bytes()
                    log = native(normal, output / "test-430.zip", output,
                                 value=VALUE, readings=(0, 1), pause="before", warmup_verb="LookAt",
                                 warmup_seconds=4, pause_color=(255, 222, 74))
                    page.locator("#native-inspection-log input[type=file]").set_input_files(str(log))
                    expect(page.locator("#native-inspection-result textarea")).to_have_value(
                        f"{VALUE}: vorher 0, nachher 1")
            except Exception:
                page.screenshot(path=str(output / f"failure-{width}.png"), timeout=10000)
                (output / f"failure-{width}.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.context.close()
        browser.close()


if __name__ == "__main__":
    run(Path(sys.argv[1]))
