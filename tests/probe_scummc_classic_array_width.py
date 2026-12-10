"""Different compiler DIM spellings against one untouched classic SCUMM v6 VM."""

import json
import os
from pathlib import Path
import re
from subprocess import Popen, STDOUT, TimeoutExpired, run
import sys
import time

CASES = (
    ("Bit", "dimBit", "1", "[0]", 513),
    ("Nibble", "dimNibble", "1", "[0]", 513),
    ("Byte", "dimByte", "1", "[0]", 513),
    ("Int", "dimInt", "1", "[0]", 513),
    ("Bit2", "dimBit2", "1, 1", "[1,1]", 513),
    ("Nibble2", "dimNibble2", "1, 1", "[1,1]", 513),
    ("Byte2", "dimByte2", "1, 1", "[1,1]", 513),
    ("Int2", "dimInt2", "1, 1", "[1,1]", 513),
    ("Char", "dimChar", "1", "[0]", 1),
    ("Char2", "dimChar2", "1, 1", "[1,1]", 1),
)


def check(upstream, output):
    output.mkdir(parents=True, exist_ok=True)
    road = upstream / "examples/road"
    common = road / "common.scc"
    original = common.read_text(encoding="utf-8")
    before = "    // some startup scripts"
    boot = "        setupActors();\n        setupVerbs();"
    assert original.count(before) == original.count(boot) == 1
    code = ["    script ASArrayWidthProbe() {", "        int* row;", "        int seen;"]
    expected = {}
    for label, fn, dims, access, value in CASES:
        code.extend((f"        {fn}(row, {dims});", f"        row{access} = 513;",
                     f"        seen = row{access};",
                     f'        dbgPrint("AS-WIDTH {label} %i{{seen}}");', "        undim(row);"))
        expected[label] = value
    code.extend(('        seen = row;', '        dbgPrint("AS-WIDTH Cleared %i{seen}");', "    }", ""))
    expected["Cleared"] = 0
    common.write_text(original.replace(before, "\n".join(code) + before).replace(boot, "        ASArrayWidthProbe();\n" + boot))
    run(["make", "-C", str(road), "tentacle.000", "tentacle.001"], cwd=upstream, check=True, timeout=180)
    assert (road / "tentacle.000").is_file() and (road / "tentacle.001").is_file()
    log = output / "classic-array-width-scummvm.log"
    command = ["scummvm", f"--path={road}", f"--savepath={output}", f"--config={output / 'scummvm.ini'}", "-d1", "tentacle"]
    with log.open("wb") as stream:
        process = Popen(command, stdout=stream, stderr=STDOUT, env={**os.environ, "SDL_AUDIODRIVER": "dummy"})
        try:
            until = time.monotonic() + 30
            observed = {}
            while time.monotonic() < until:
                raw = log.read_text(errors="replace")
                pairs = re.findall(r"DEBUG: AS-WIDTH (\w+) (-?[0-9]+)", raw)
                if pairs and pairs[-1][0] == "Cleared":
                    observed = {label: int(value) for label, value in pairs}
                    assert len(pairs) == len(expected), pairs
                    break
                assert process.poll() is None, raw[-1800:]
                time.sleep(.15)
            assert observed == expected, (observed, expected)
        finally:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except TimeoutExpired:
                    process.kill()
                    process.wait(timeout=5)
    (output / "classic-array-width.json").write_text(json.dumps({
        "observed": observed, "equal_word_types": [k for k, v in observed.items() if v == 513],
        "byte_string_types": [k for k, v in observed.items() if v == 1],
        "undim_clears_pointer": observed["Cleared"] == 0,
        "ordinary_studio_author_path": False,
    }, indent=2) + "\n")


if __name__ == "__main__":
    check(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
