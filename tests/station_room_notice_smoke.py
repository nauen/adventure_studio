"""Diagnostic only: put a room notification into the generated compiler input.

The ordinary Studio author/export path would be a separate acceptance.
"""
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import sys

from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_project import parse_studio_project
from examples.build_station import EXAMPLE, author_project

ANCHOR = "        case LookAt:"
STATUS = "    object StatusPanel {"
PROBE = """        case Pull:
            printBegin();
            printAt(120,76);
            printLeft();
            print("RELAY READY");
            waitForMessage();
            printBegin();
            return;
        case Close:
            printBegin();
            print("RELAY READY");
            waitForMessage();
            return;
"""


def probe_source(source):
    start = source.index(STATUS)
    next_object = source.index("    object Technician {", start + len(STATUS))
    panel = source[start:next_object]
    if panel.count(ANCHOR) != 1 or any(f"case {verb}:" in panel for verb in ("Pull", "Close")):
        raise ValueError("Station diagnostic expects an unchanged StatusPanel with free Pull and Close")
    return source[:start] + panel.replace(ANCHOR, PROBE + ANCHOR) + source[next_object:]


def build(upstream, archive):
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    injected = []

    def step(argv, *args, **kwargs):
        filename = Path(argv[-1])
        if Path(argv[0]).name == "scc" and filename.name == "Service.scc":
            source = probe_source(filename.read_text(encoding="utf-8"))
            filename.write_text(source, encoding="utf-8")
            injected.append(filename)
        return subprocess.run(argv, *args, **kwargs)

    export_native_project(raw, upstream, archive, runner=step, story_raw=story)
    if len(injected) != 1:
        raise RuntimeError("The diagnostic source patch was not bound to exactly one compiler call")


if __name__ == "__main__":
    build(Path(sys.argv[1]), Path(sys.argv[2]))
