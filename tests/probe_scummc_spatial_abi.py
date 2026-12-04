"""Research: can the selected scc emit a complete v6 polygon-membership call?

Compiles a self-contained, never-linked probe. No room resources or network
are needed for the probe itself.
"""
from itertools import product
import json
from pathlib import Path
import subprocess
import sys


SOURCE = """room WalkboxABI {
    local script check() {
        if (isActorInBox(3,241)) { return; }
    }
}
"""


def pushed(number):
    # v6 pushByte and pushWord, with 16-bit words in little-endian order.
    return (bytes((0, number)), bytes((1, number, 0)))


def run(compiler: Path, folder: Path):
    folder.mkdir(parents=True, exist_ok=True)
    source, obj = folder/"probe.scc", folder/"probe.roobj"
    source.write_text(SOURCE)
    outcome = subprocess.run([str(compiler),"-V","6","-o",str(obj),str(source)],
                             cwd=folder,capture_output=True,text=True,timeout=20)
    binary = obj.read_bytes() if obj.exists() else b""
    sequences = tuple(a + b + b"\xAF" for a, b in product(pushed(3), pushed(241)))
    verified = [x.hex() for x in sequences if x in binary]
    return {"returncode":outcome.returncode,"emitted_stack_operands_then_0xaf":verified,
            "stdout":outcome.stdout,"stderr":outcome.stderr,"object_bytes":len(binary)}


def main():
    before, after, out = (Path(s).resolve() for s in sys.argv[1:])
    old, corrected = run(before,out/"old"),run(after,out/"corrected")
    assert old["returncode"]!=0 and "needs 1 args, 2 found" in old["stderr"]
    assert not old["emitted_stack_operands_then_0xaf"]
    assert corrected["returncode"]==0 and len(corrected["emitted_stack_operands_then_0xaf"])==1
    (out/"report.json").write_text(json.dumps({
        "passed":True,"scope":"compiler probe, no runtime or Studio outcome",
        "old":old,"corrected":corrected,
    },indent=2)+"\n")

if __name__=="__main__":
    main()
