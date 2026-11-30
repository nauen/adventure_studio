"""Conservative merge scope. Unknown/shared product paths require the full regression."""
import json
import os
from pathlib import PurePosixPath
import subprocess
import sys

NATIVE = ["mask","geometry-motion-a","geometry-motion-b","geometry-masks","geometry-gates","geometry-gate-return","geometry-clipping","actors","story"]
STUDIO = ["routing","objects","dialogue"]
EXTRA = ("dialogue", "inventory", "font", "language")

# Only isolated test entry points and the UI boundary can narrow the gate.
# New or shared source paths deliberately have no default narrow scope.
BROWSER = {
    "tests/gradio_browser_boxm.py": "routing",
    "tests/gradio_browser_zplanes.py": "routing",
    "tests/gradio_browser_scal.py": "routing",
    "tests/gradio_browser_object_zmask.py": "objects",
    "tests/gradio_browser_room_background.py": "objects",
    "tests/gradio_browser_dialogue.py": "dialogue",
}


def full_scope():
    return {"native": NATIVE, "studio": STUDIO, **dict.fromkeys(EXTRA, True)}


def select_scope(paths):
    if not paths:
        return full_scope()
    native, studio, extra = set(), set(), set()
    for path in paths:
        if path in ("README.md", "AGENTS.md") or (
            path.startswith("docs/") and PurePosixPath(path).suffix == ".md"
        ):
            continue
        if path in BROWSER:
            studio.add(BROWSER[path])
            native.add("story")
        elif path == "src/adventure_studio/studio_gradio.py":
            studio.update(STUDIO)
            native.add("story")
            extra.update(("dialogue", "inventory"))
        else:
            return full_scope()
    return {
        "native": [shard for shard in NATIVE if shard in native],
        "studio": [shard for shard in STUDIO if shard in studio],
        **{job: job in extra for job in EXTRA},
    }


def changed_paths(base):
    # Compare PR merge checkout with its actual base; --no-renames includes
    # both old and new names, so deletion/rename cannot hide a shared change.
    if not base:
        return []
    try:
        if subprocess.check_output(["git", "rev-parse", "HEAD^1"], text=True).strip() != base:
            return []
        raw = subprocess.check_output(["git", "diff", "--name-only", "--no-renames", "-z", base, "HEAD"])
    except subprocess.CalledProcessError:
        return []
    return [os.fsdecode(path) for path in raw.split(b"\0") if path]


if __name__ == "__main__":
    scope = select_scope(changed_paths(sys.argv[1])) if len(sys.argv) == 2 else full_scope()
    print(json.dumps(scope, indent=2))
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
        for name, value in scope.items():
            output.write(f"{name}={json.dumps(value, separators=(',', ':'))}\n")
