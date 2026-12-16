"""Diagnostic only: verify joined in-slot continuations under classic-v6 scheduling."""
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
SCRIPTS = """    script ASProbeAwaitedCaller(int inputValue, int pauseLength, int callNumber) {
        int inlineInput, inlineValue, destination;
        destination = 90;
        inlineInput = inputValue;
        inlineValue = inlineInput * 2;
        dbgPrintBegin();
        dbgPrint("ASAWAIT_START=%i{callNumber},%i{inlineValue}");
        dbgPrintEnd();
        delaySeconds(pauseLength);
        inlineValue = inlineValue + 1;
        destination = inlineValue;
        dbgPrintBegin();
        dbgPrint("ASAWAIT_DONE=%i{callNumber},%i{destination},%i{VAR_RETURN}");
        dbgPrintEnd();
    }

    script ASProbeCanceledCaller(int inputValue) {
        int inlineInput, destination;
        inlineInput = inputValue;
        destination = 90;
        dbgPrintBegin();
        dbgPrint("ASAWAIT_CANCEL_START=%i{destination}");
        dbgPrintEnd();
        delaySeconds(2);
        destination = inlineInput + 1;
        dbgPrintBegin();
        dbgPrint("ASAWAIT_CANCEL_BAD=%i{destination}");
        dbgPrintEnd();
    }

    script ASProbeAwaitedResults() {
        startScript(2,ASProbeAwaitedCaller,[11,2,1]);
        startScript(2,ASProbeAwaitedCaller,[34,1,2]);
        ASProbeCanceledCaller(44);
        stopScript(ASProbeCanceledCaller);
        VAR_RETURN = 98;
        delaySeconds(4);
        dbgPrintBegin();
        dbgPrint("ASAWAIT_END");
        dbgPrintEnd();
    }

"""
HOOK = "        ASProbeAwaitedResults();\n"


def diagnostic_source(bootstrap):
    if bootstrap.count(ENTRY) != 1 or "ASProbeAwaitedResults" in bootstrap:
        raise ValueError("Unexpected Station 7 diagnostic insertion point")
    return bootstrap.replace(ENTRY, SCRIPTS + ENTRY + HOOK, 1)


def snapshot(log):
    markers = re.findall(r"ASAWAIT_(?:START=\d+,\d+|DONE=\d+,\d+,\d+|CANCEL_(?:START|BAD)=\d+|END)", log)
    return markers if markers and markers[-1] == "ASAWAIT_END" else None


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
                raise RuntimeError("ScummVM did not report the awaited-call checkpoints")
            assert values is not None, log.read_text(errors="replace")[-4000:]
            expected = [
                "ASAWAIT_START=1,22", "ASAWAIT_START=2,68",
                "ASAWAIT_CANCEL_START=90",
                "ASAWAIT_DONE=2,69,98", "ASAWAIT_DONE=1,23,98", "ASAWAIT_END",
            ]
            assert values == expected, values
        finally:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=5)
    (output / "awaited-results.json").write_text(json.dumps({
        "observed": values,
        "diagnostic_only": True,
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
