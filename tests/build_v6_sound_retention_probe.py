"""Generate pressure probe projects through editor handlers, not a browser claim."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import SOUND_EFFECT_LABELS, append_sequence_step
from test_v6_sound_retention_fixture import PRESSURE, ROOM, TARGET, retention_fixture


def steps(locked):
    prelude = [("load", TARGET)]
    if locked:
        prelude.append(("lock", TARGET))
    return {
        "AlarmPanel": [*prelude, ("nuke", TARGET), ("wait", None), ("load", PRESSURE[0])],
        "StatusPanel": [("unlock", TARGET), ("wait", None), ("load", PRESSURE[1]),
                        ("wait", None), ("start", TARGET)],
    }


def run(compiler, output):
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as work:
        saved, _ = retention_fixture(Path(work))
    story, source = parse_studio_project(saved)
    for case in ("locked", "unprotected"):
        native = source
        for hotspot, plan in steps(case == "locked").items():
            for operation, target in plan:
                native = append_sequence_step(
                    native, ROOM, hotspot, "Pull", "Warten" if operation == "wait" else SOUND_EFFECT_LABELS[operation],
                    None, None, target, 1 if operation == "wait" else None,
                )
        export_native_project(native, compiler, output / f"{case}.zip", story_raw=story)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:3]))
