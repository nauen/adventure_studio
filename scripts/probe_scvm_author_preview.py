"""Summarize what the pinned ScummC console actually observes, not a Studio gate."""
import json
from pathlib import Path
import re
import sys


def classify(log, returncode):
    """Distinguish opening the data, registering a pause, and actually pausing."""
    opened = "VM created." in log
    requested = bool(re.search(r"Added breakpoint \d+ in script 1 at 0x0", log))
    stopped = bool(re.search(r"(?im)^(?!.*(?:Added|Usage:)).*breakpoint(?: reached| hit| triggered)?[.!: ]*\s*$", log))
    snapshots = re.findall(r"(?m)^\s*Cycle\s*:\s*(\d+)", log)
    live_thread = bool(re.search(r"(?im)^\s*Thread\s+(?:id\s*)?\d+", log))
    return {"opened": opened, "requested_boot_pause": requested,
            "reported_pause": stopped, "observed_cycles": list(map(int, snapshots)),
            "thread_output_seen": live_thread, "returncode": returncode}


if __name__ == "__main__":
    path = Path(sys.argv[1])
    for game in ("prof", "station"):
        root = path / game / "reports"
        text = (root / "debugger.log").read_text(errors="replace")
        result = classify(text, int((root / "returncode.txt").read_text()))
        (root / "summary.json").write_text(json.dumps(result, indent=2) + "\n")
        print(game, result)
    # A probe may find an actual compatibility limit, which is not an
    # infrastructure failure. Require the programs and actual logs instead.
    assert all((path / game / "reports" / "debugger.log").stat().st_size
               for game in ("prof", "station"))
