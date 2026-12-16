"""Normal Studio can convert a file without a project, matching pinned raw2voc."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

from adventure_studio.scumm_raw_pcm_voc import encode_raw_pcm
from adventure_studio.scumm_toolchain import _tool


def author_browser(upstream, output):
    from playwright.sync_api import expect, sync_playwright

    output.mkdir(parents=True, exist_ok=True)
    raw = output / "sample.bin"
    raw.write_bytes(bytes((i * 13 + 19) % 256 for i in range(1103)))
    reference = {}
    for rate in (22050, 8000):
        name = f"reference-{rate}.voc"
        path = output / name
        subprocess.run([str(_tool(upstream, "raw2voc")), "-r", str(rate), "-o", str(path), str(raw)],
                       check=True, timeout=30)
        reference[rate] = path.read_bytes()
        assert reference[rate] == encode_raw_pcm(raw.read_bytes(), rate).data

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        evidence = {}
        for width, rate, requested, visible in ((1440, 22050, "", "output.voc"),
                                                 (430, 8000, "Ansage", "Ansage.voc")):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
                tab = page.get_by_role("tab", name="Native Interaktionsabläufe", exact=True)
                if width == 430:
                    page.get_by_role("button", name="More tabs", exact=True).click()
                    page.get_by_role("button", name="Native Interaktionsabläufe", exact=True).click()
                else:
                    tab.click()
                expect(tab).to_have_attribute("aria-selected", "true")
                page.get_by_text("Rohes 8-Bit-Mono-PCM als VOC importieren", exact=True).click()
                page.locator("#native-raw-pcm-file input[type=file]").set_input_files(str(raw))
                rate_input = page.locator("#native-raw-pcm-rate input")
                rate_input.fill(str(rate))
                rate_input.press("Tab")
                name_input = page.locator("#native-raw-pcm-filename textarea, #native-raw-pcm-filename input")
                name_input.fill(requested)
                name_input.press("Tab")
                page.locator("#native-raw-pcm-convert").click()
                expect(page.locator("#native-raw-pcm-download-status textarea, #native-raw-pcm-download-status input")
                       ).to_have_value(f"VOC-Datei erstellt: {rate} Hz gewählt, "
                                       + ("22222,22" if rate == 22050 else "8000") + " Hz kodiert. Kein Projekt geändert.")
                link = page.locator("#native-raw-pcm-download a[download]").first
                expect(link).to_be_visible()
                with page.expect_download() as downloaded:
                    link.click()
                output_file = output / f"studio-{width}-{visible}"
                assert downloaded.value.suggested_filename == visible
                downloaded.value.save_as(output_file)
                got = output_file.read_bytes()
                assert got == reference[rate]
                evidence[str(width)] = {"name": visible, "requested_hz": rate, "sha256": sha256(got).hexdigest()}
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                raise
            finally:
                page.context.close()
        browser.close()
    (output / "browser-standalone-voc.json").write_text(json.dumps({
        "without_project": True, "input_extension_not_required": True, "exact_upstream_bytes": True, "views": evidence,
    }, indent=2) + "\n")


if __name__ == "__main__":
    author_browser(Path(sys.argv[1]), Path(sys.argv[2]))
