"""Normal Studio export, controlled ScummC room error, then successful retry."""
from hashlib import sha256
import json
from pathlib import Path
import shlex
import shutil
import sys
import tempfile


def failing_scummc(real: Path, proxy: Path):
    """Shadow just the compiler, in scratch, without changing the installed toolchain."""
    from adventure_studio.scumm_toolchain import _tool

    compiler = _tool(real, "scc")
    shutil.copytree(real, proxy, dirs_exist_ok=True, symlinks=True, ignore=shutil.ignore_patterns(".git"))
    shim = proxy / "scc"  # The Studio selects this before searching nested tools.
    shim.unlink(missing_ok=True)
    shim.write_text('''#!/bin/sh
for argument do
    case "$argument" in
      */Service.scc|*/Service.compiler.scc)
        printf '%s:41: FixtureMissing is not a declared resource.\\n' "$argument" >&2
        exit 1
        ;;
    esac
done
exec ''' + shlex.quote(str(compiler.resolve())) + ' "$@"\n')
    shim.chmod(0o700)


def run(source: Path, compiler: Path, output: Path):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import download, open_project

    source, compiler = source.resolve(strict=True), compiler.resolve(strict=True)
    output.mkdir(parents=True, exist_ok=True)
    first, again, saved = (output / name for name in ("before.zip", "after.zip", "after.studio.json"))
    original = source.read_bytes()
    with tempfile.TemporaryDirectory(prefix="studio-compiler-probe-") as work, sync_playwright() as pw:
        failing_scummc(compiler, Path(work))
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
        page.set_default_timeout(60000)
        expect.set_options(timeout=60000)
        try:
            open_project(page, source, False)
            compiler_field = page.locator("#studio-scummc-path :is(textarea,input)")
            if not compiler_field.is_visible():
                page.get_by_text("Spielbares SCUMM-ZIP erzeugen (experimentell)", exact=True).click()
            compiler_field.fill(str(compiler))
            download(page, "native-game-export-button", "native-game-export-file", first)
            compiler_field.fill(work)
            page.locator("#native-game-export-button").click()
            error = page.get_by_text("Nativer SCUMM-Export fehlgeschlagen: ScummC in Service:41: "
                                     "Ressource FixtureMissing ist nicht deklariert.", exact=True)
            expect(error).to_be_visible(timeout=120000)
            expect(page.locator("#native-game-export-file a[download]")).to_have_count(0)
            page.screenshot(path=str(output / "expected-compiler-error.png"))
            compiler_field.fill(str(compiler))
            download(page, "native-game-export-button", "native-game-export-file", again)
            download(page, "studio-project-save", "studio-project-download", saved)
        except Exception:
            page.screenshot(path=str(output / "failure.png"), timeout=10000)
            raise
        finally:
            browser.close()
    assert first.read_bytes() == again.read_bytes(), "The successful retry did not reproduce the first build"
    assert saved.read_bytes() == original, "The failed export changed the saved project"
    (output / "recovery.json").write_text(json.dumps({
        "passed": True, "room": "Service", "line": 41, "resource": "FixtureMissing",
        "archive_sha256": sha256(first.read_bytes()).hexdigest(),
        "project_sha256": sha256(original).hexdigest(),
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
