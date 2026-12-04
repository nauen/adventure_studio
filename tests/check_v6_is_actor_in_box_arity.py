"""Research correction for one exactly identified Classic-v6 source declaration."""
import json
from pathlib import Path
import sys


def patch(path):
    before = path.read_text()
    old = '"isActorInBox", 0xAF, 1, 1, 0,'
    new = '"isActorInBox", 0xAF, 1, 2, 0,'
    assert before.count(old) == 1 and new not in before
    path.write_text(before.replace(old, new))


def verify(path):
    result = json.loads(path.read_text())
    values = result["reports"]
    assert values["assigned_walkbox"]["returncode"] == values["actor_planar_position"]["returncode"] == 0
    two = values["geometric_two_args"]
    one = values["geometric_one_arg_compile_only"]
    assert two["returncode"] == 0 and two["size"] > 0
    assert one["returncode"] == 1 and "needs 2 args, 1 found" in one["stderr"]
    print("The isolated corrected compiler accepts two input descriptors and rejects the under-argument spelling.")


if __name__ == "__main__":
    action, path = sys.argv[1:]
    (patch if action=="patch" else verify)(Path(path))
