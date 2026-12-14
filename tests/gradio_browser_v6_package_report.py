"""Read the same actual Studio package report via generated and uploaded sources."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from check_v6_live_action_bar import download_game
from examples.build_station import EXAMPLE, author_project
from gradio_browser_v6_costume_preload import open_project, select


def run(output):
    from playwright.sync_api import expect, sync_playwright

    output.mkdir(parents=True, exist_ok=True)
    seed = output / "station.studio.json"
    with TemporaryDirectory() as tmp:
        seed.write_text(author_project(EXAMPLE.read_text(), Path(tmp)))
    archive = output / "desktop.zip"
    mobile = output / "mobile.zip"
    with sync_playwright() as pw:
        app = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, game in ((1440, archive), (430, mobile)):
            page = app.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, seed, width == 430)
                download_game(page, game)
                status = page.locator("#native-export-inspect-status textarea, #native-export-inspect-status input")
                source = page.locator("#native-export-inspect-source")
                report = page.locator("#native-export-inspect-report-file a[download]")
                if width == 430:
                    assert archive.read_bytes() == mobile.read_bytes()
                    source.locator("input[type=file]").set_input_files(str(archive))
                    expect(source.get_by_text(archive.name, exact=False).first).to_be_visible()
                page.locator("#native-export-inspect").click()
                expect(status).to_have_value(re.compile(r"5 Räume, \d+ Ressourcen\."))
                expect(report).to_have_count(1)
                select(page, "native-export-inspect-room", "Raum 5")
                expect(report).to_have_count(1)
                path = output / f"report-{width}.json"
                with page.expect_download() as downloaded:
                    report.click()
                downloaded.value.save_as(str(path))
                assert json.loads(path.read_text())["archive_sha256"] == sha256(game.read_bytes()).hexdigest()
                broken = output / "missing-index.zip"
                with ZipFile(game) as stock, ZipFile(broken, "w") as fixture:
                    fixture.writestr("tentacle.001", stock.read("tentacle.001"))
                if width == 430:
                    source.get_by_role("button", name=re.compile("Clear", re.I)).click()
                source.locator("input[type=file]").set_input_files(str(broken))
                expect(source.get_by_text(broken.name, exact=False).first).to_be_visible()
                expect(report).to_have_count(0)
                page.locator("#native-export-inspect").click()
                expect(status).to_have_value(re.compile(r"Kein Spielpaket geprüft: tentacle\.000"))
                expect(report).to_have_count(0)
            except Exception:
                page.screenshot(path=str(output / f"report-failure-{width}.png"), timeout=10000)
                (output / f"report-failure-{width}.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.context.close()
        app.close()
    assert (output / "report-1440.json").read_bytes() == (output / "report-430.json").read_bytes()


if __name__ == "__main__":
    run(Path(sys.argv[1]))
