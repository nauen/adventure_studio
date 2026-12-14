"""Export the real compiler's input list without changing the playable files."""
from io import BytesIO
import json
from hashlib import sha256
from pathlib import Path
import sys
from zipfile import ZipFile

from adventure_studio.scumm_build_dependencies import DEPENDENCY_REPORT_NAME


def run(evidence, output):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import download, open_project

    output.mkdir(parents=True, exist_ok=True)
    source = output / "station.studio.json"
    desktop, mobile = (output / name for name in ("desktop.zip", "mobile.zip"))
    with ZipFile(evidence) as archive:
        source.write_bytes(archive.read("live-notice.studio.json"))

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, out in ((1440, desktop), (430, mobile)):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, source, width == 430)
                flag = page.locator("#native-export-dependencies input[type=checkbox]")
                expect(flag).not_to_be_checked()
                flag.check()
                download(page, "native-game-export-button", "native-game-export-file", out)
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                (output / f"chrome-{width}-aria.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.context.close()
        browser.close()

    verify(evidence, output)


def verify(evidence, output):
    desktop, mobile = (output / name for name in ("desktop.zip", "mobile.zip"))
    with ZipFile(evidence) as archive:
        baseline = archive.read("adventure.zip")
        native = json.loads(archive.read("native-live-notice.json"))
        assert (output / "station.studio.json").read_bytes() == archive.read("live-notice.studio.json")
    assert native["both_endings_passed"] and native["checkpoint_unchanged"]
    assert sha256(baseline).hexdigest() == native["archive_sha256"]
    assert desktop.read_bytes() == mobile.read_bytes()
    with ZipFile(BytesIO(baseline)) as normal, ZipFile(mobile) as enhanced:
        assert set(enhanced.namelist()) == set(normal.namelist()) | {DEPENDENCY_REPORT_NAME}
        for filename in normal.namelist():
            assert enhanced.read(filename) == normal.read(filename), filename
        report = enhanced.read(DEPENDENCY_REPORT_NAME).decode()
    for room in ("Airlock", "Reactor", "Control", "Service"):
        assert f"\nRaum {room}\n" in report and f"  Projekt/{room}.bmp\n" in report
    assert "\nSpielstart\n" in report and "Projekt/bootstrap.scc" in report
    start = report.split("\nSpielstart\n", 1)[1]
    assert "  Projekt/common.sch\n" in start
    assert "  ScummC/include/scummVars6.s\n" in start
    assert "  ScummC/examples/road/StationPilotCostume.cost\n" in start
    assert "/tmp/" not in report and "../" not in report
    (output / DEPENDENCY_REPORT_NAME).write_text(report)
    (output / "evidence.json").write_text(json.dumps({
        "reopen_width": 430, "normal_archive": native["archive_sha256"],
        "enhanced_archive": sha256(mobile.read_bytes()).hexdigest(),
        "native_bytes": native["linked_sha256"], "all_regular_members_unchanged": True,
        "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    (verify if sys.argv[3:] == ["--verify-only"] else run)(Path(sys.argv[1]), Path(sys.argv[2]))
