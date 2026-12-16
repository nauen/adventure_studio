"""Diagnostic only: observe the lifetime of ScummC's native script result."""
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
import time
from zipfile import ZipFile

from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_project import parse_studio_project
from examples.build_station import EXAMPLE, author_project

ENTRY = "    script main (int bootParam) {\n        int i,j;\n"
SCRIPTS = """    script ASResultNow(int inputValue) {
        return inputValue + 1;
    }

    script ASResultLater(int inputValue) {
        delaySeconds(1);
        return inputValue + 2;
    }

    script ASProbeScriptResults() {
        int direct, pending, separate;
        direct = ASResultNow(19);
        VAR_RETURN = 77;
        pending = ASResultLater(40);
        separate = ASResultNow(31);
        dbgPrintBegin();
        dbgPrint("ASRESULT_START=%i{direct},%i{pending},%i{separate}");
        dbgPrintEnd();
        delaySeconds(3);
        dbgPrintBegin();
        dbgPrint("ASRESULT_LATE=%i{VAR_RETURN}");
        dbgPrintEnd();
    }

"""
HOOK = "        ASProbeScriptResults();\n"


def diagnostic_source(bootstrap):
    if bootstrap.count(ENTRY) != 1 or "ASProbeScriptResults" in bootstrap:
        raise ValueError("Unexpected Station 7 diagnostic insertion point")
    return bootstrap.replace(ENTRY, SCRIPTS + ENTRY + HOOK, 1)


def snapshot(log):
    start = re.findall(r"ASRESULT_START=(\d+),(\d+),(\d+)", log)
    late = re.findall(r"ASRESULT_LATE=(\d+)", log)
    if not start or not late:
        return None
    if len(start) != 1 or len(late) != 1:
        raise AssertionError((start, late))
    return {"immediate": int(start[0][0]), "yielding_call_read_immediately": int(start[0][1]),
            "unrelated_call": int(start[0][2]), "shared_slot_after_yield": int(late[0])}


def run(compiler, output):
    output.mkdir(parents=True, exist_ok=True)
    story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), output / "fixture"))
    seen = []

    def diagnostic_tool(args, **options):
        source = Path(args[-1])
        if Path(args[0]).name == "scc" and source.name == "bootstrap.scc":
            source.write_text(diagnostic_source(source.read_text()), encoding="utf-8")
            (output / "diagnostic-bootstrap.scc").write_bytes(source.read_bytes())
            seen.append(source.name)
        return subprocess.run(args, **options)

    archive = export_native_project(raw, compiler, output / "diagnostic.zip",
                                    runner=diagnostic_tool, story_raw=story)
    assert seen == ["bootstrap.scc"], seen
    target = output / "game"
    target.mkdir()
    with ZipFile(archive) as zipped:
        for name in ("tentacle.000", "tentacle.001"):
            (target / name).write_bytes(zipped.read(name))
    log = output / "scummvm.log"
    with log.open("w") as stream:
        process = subprocess.Popen(
            ["scummvm", f"--path={target.resolve()}", f"--savepath={target.resolve()}",
             f"--config={target.resolve() / 'clean.ini'}", "--music-volume=0", "-d1", "tentacle"],
            stdout=stream, stderr=subprocess.STDOUT,
        )
        try:
            for _ in range(160):
                values = snapshot(log.read_text(errors="replace"))
                if values is not None or process.poll() is not None:
                    break
                time.sleep(.125)
            else:
                raise RuntimeError("ScummVM did not report both return checkpoints")
            assert values is not None, log.read_text(errors="replace")[-4000:]
            expected = {"immediate": 20, "yielding_call_read_immediately": 77,
                        "unrelated_call": 32, "shared_slot_after_yield": 42}
            assert values == expected, values
        finally:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=5)
    (output / "script-results.json").write_text(json.dumps({
        "observed": values,
        "diagnostic_only": True,
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
