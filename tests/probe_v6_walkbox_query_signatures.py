"""Research only: compile the classic-v6 walkbox query spellings in Harbor.

The one-operand isActorInBox output is never executed. Stock v6 consumes two
stack arguments for 0xAF, so a syntax-success result alone isn't safe evidence.
"""
from pathlib import Path
import json
import subprocess
import sys

from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_project import parse_studio_project


TARGET = "Harbor"
QUERIES = {
    "assigned_walkbox": "getActorWalkBox(VAR_EGO) == 1",
    "geometric_two_args": "isActorInBox(VAR_EGO,1)",
    "geometric_one_arg_compile_only": "isActorInBox(VAR_EGO)",
    "actor_planar_position": "getObjectX(VAR_EGO) > 24 && getObjectY(VAR_EGO) < 145",
}


def run(studio_file, scummc, output):
    output.mkdir(parents=True, exist_ok=True)
    story, raw = parse_studio_project(studio_file.read_text())
    reports = {}

    def record(args, **kw):
        file = Path(args[-1])
        if file.name == f"{TARGET}.scc" and "-V" in args:
            text = file.read_text()
            start = "    local script entry() {\n"
            assert text.count(start) == 1
            for key, expression in QUERIES.items():
                trial = file.with_name(f"{TARGET}-{key}.scc")
                command = start + f"        if ({expression}) {{\n            setObjectState(HarborMaster,1);\n        }}\n"
                trial.write_text(text.replace(start, command))
                (output / trial.name).write_text(trial.read_text())
                binary = trial.with_suffix(".roobj")
                isolated = list(args)
                isolated[isolated.index("-o") + 1] = str(binary)
                isolated[-1] = str(trial)
                result = subprocess.run(isolated, capture_output=True, text=True)
                reports[key] = {"returncode": result.returncode, "size": binary.stat().st_size if binary.is_file() else 0,
                                "stdout": result.stdout, "stderr": result.stderr}
                if binary.is_file():
                    (output / binary.name).write_bytes(binary.read_bytes())
        return subprocess.run(args, **kw)

    # Export an unmodified real title as the build control. Probe objects are separate
    # files, never passed to the linker or native interpreter.
    export_native_project(raw, scummc, output / "control.zip", runner=record, story_raw=story)
    assert set(reports) == set(QUERIES)
    assert all(reports[name]["returncode"] == 0 and reports[name]["size"] > 0
               for name in ("assigned_walkbox", "actor_planar_position"))
    (output / "classic-spatial-query-compiler.json").write_text(json.dumps({
        "passed": True, "scope": "Compiler only, no candidate object was linked or executed", "reports": reports
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
