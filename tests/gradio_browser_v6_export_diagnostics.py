"""The regular Studio surfaces a real pinned ScummC failure and then recovers."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.studio_project import canonical_studio_project
from adventure_studio.studio_sequences import compose_story_project

EXAMPLE = Path(__file__).resolve().parents[1] / "examples/mini_story.json"
PNG = "browser-export-diagnostics-failure.png"


def run(clean, broken, proof):
    proof.mkdir(parents=True, exist_ok=True)
    story = EXAMPLE.read_text()
    fixture = proof / "mini.studio.json"
    fixture.write_text(canonical_studio_project(story, compose_story_project(story)))
    checks = {}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        try:
            for width in (1440, 430):
                page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
                page.set_default_timeout(60000)
                expect.set_options(timeout=60000)
                for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                    page.route(f"https://{host}/**", lambda route: route.abort())
                page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
                page.locator("#studio-project-file input[type=file]").set_input_files(str(fixture))
                expect(page.locator("#story-change-report textarea")).to_have_value("Gemeinsames Studio-Projekt geladen")

                def toolchain(value):
                    panel = page.get_by_text("Spielbares SCUMM-ZIP erzeugen (experimentell)", exact=True)
                    box = page.locator("#studio-scummc-path :is(input,textarea)").first
                    if not box.is_visible():
                        panel.click()
                    expect(box).to_be_visible()
                    box.fill(str(value))
                    box.press("Tab")
                    expect(box).to_have_value(str(value))

                toolchain(broken)
                native = page.get_by_role("tab", name="Native Interaktionsabläufe", exact=True)
                more = page.get_by_role("button", name="More tabs", exact=True)
                expect(native.or_(more).first).to_be_visible()
                if native.is_visible():
                    native.click()
                else:
                    more.click()
                    page.get_by_role("button", name="Native Interaktionsabläufe", exact=True).click()
                expect(native).to_have_attribute("aria-selected", "true")
                build = page.locator("#native-game-export-button")
                link = page.locator("#native-game-export-file a[download]").first
                build.click()
                notice = page.get_by_text(re.compile(r"Nativer SCUMM-Export fehlgeschlagen: scc:"))
                expect(notice).to_be_visible(timeout=120000)
                cause = notice.inner_text()
                assert re.search(r"common\.sch.*\d+", cause, flags=re.S), cause
                assert "adventure-studio-native-" not in cause, cause
                expect(link).to_have_count(0)
                toolchain(clean)
                build.click()
                expect(link).to_be_visible(timeout=180000)
                with page.expect_download() as downloaded:
                    link.click()
                destination = proof / f"clean-{width}.zip"
                downloaded.value.save_as(str(destination))
                with ZipFile(destination) as capsule:
                    assert capsule.read("tentacle.000") and capsule.read("tentacle.001")
                checks[str(width)] = {"native_cause": cause, "export_sha256": sha256(destination.read_bytes()).hexdigest()}
                page.context.close()
        except Exception:
            page.screenshot(path=str(proof / PNG), timeout=10000)
            raise
        finally:
            browser.close()
    assert checks["1440"]["export_sha256"] == checks["430"]["export_sha256"]
    (proof / "browser-export-diagnostics.json").write_text(json.dumps(checks, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:4]))
