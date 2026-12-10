"""Prove the two native operations at their actual saved width boundaries."""
import json
import os
from pathlib import Path
import re
from subprocess import Popen, STDOUT, TimeoutExpired, run
import sys
import time

from adventure_studio.scumm_actor_approach_width import SetActorApproachWidthStep, SampleActorApproachWidthStep

EXPECTED = (0, 32767, 32768, 65535)


def check(upstream, output):
    output.mkdir(parents=True, exist_ok=True)
    road = upstream / "examples/road"
    common = road / "common.scc"
    original = common.read_text(encoding="utf-8")
    start = "    script setupActors() {"
    reference = "        setActorWidth(40);"
    assert original.count(start) == original.count(reference) == 1
    code = []
    for value in EXPECTED:
        code.extend(SetActorApproachWidthStep("hero", value).scummc())
        code.append(f"widthWitness = {SampleActorApproachWidthStep('hero', 'widthWitness').scummc()};")
        code.append('dbgPrint("AS-ACTOR-WIDTH %i{widthWitness}");')
    common.write_text(original.replace(start, start + "\n        int widthWitness;")
                               .replace(reference, "\n".join("        " + line for line in code) + "\n" + reference))
    run(["make", "-C", str(road), "tentacle.000", "tentacle.001"], cwd=upstream, check=True, timeout=180)
    log = output / "width-native.log"
    command = ["scummvm", f"--path={road}", f"--savepath={output}",
               f"--config={output / 'scummvm.ini'}", "-d1", "tentacle"]
    with log.open("wb") as stream:
        process = Popen(command, stdout=stream, stderr=STDOUT, env={**os.environ, "SDL_AUDIODRIVER": "dummy"})
        try:
            until = time.monotonic() + 30
            observed = ()
            while time.monotonic() < until:
                raw = log.read_text(errors="replace")
                observed = tuple(int(value) for value in re.findall(r"DEBUG: AS-ACTOR-WIDTH (-?[0-9]+)", raw))
                if len(observed) >= len(EXPECTED):
                    break
                assert process.poll() is None, raw[-1800:]
                time.sleep(.15)
            assert observed == EXPECTED, observed
        finally:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except TimeoutExpired:
                    process.kill()
                    process.wait(timeout=5)
    (output / "native-actor-width-bound.json").write_text(json.dumps({
        "observed": observed, "ordinary_studio_author_path": False,
    }, indent=2) + "\n")


if __name__ == "__main__":
    check(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
