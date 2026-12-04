"""Require a later mouth rhythm with the exact same linked voice recording."""

from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from adventure_studio.scumm_classic_voice_link import project_classic_voice_plan, validate_classic_sou
from adventure_studio.scumm_project import parse_document


def inspect(case):
    browser = json.loads((case / "browser-professor-voice.json").read_text())
    native = json.loads((case / "native-professor-voice.json").read_text())
    assert browser["passed"] and native["passed"] and browser["linked_sha256"] == native["linked_sha256"]
    assert native["ending_exit_codes"] == [0, 0]
    with ZipFile(case / "adventure.zip") as bundle:
        plan = project_classic_voice_plan(parse_document(bundle.read("project.json").decode()))
        assert len(validate_classic_sou(bundle.read("tentacle.sou"), plan)) == len(plan) == 1
        voc = sha256(plan[0].voc).hexdigest()
    normal = native["normal"]
    start = normal["first_caption_seconds"]
    phases = normal["mouth_phases"]
    first = next(i for i, phase in enumerate(phases) if phase["phase"] == "open")
    # actorTalk starts the talk pose as the caption begins, before VCTL
    # toggles it. The three authored marks correspond to the next three edges.
    assert abs(phases[first]["time"] - start) < 0.20
    phases = phases[first+1:first+4]
    assert [p["phase"] for p in phases] == ["closed", "open", "closed"]
    return voc, browser["mouth_marks"], [round(phase["time"] - start, 3) for phase in phases]


if __name__ == "__main__":
    first, later = map(inspect, map(Path, sys.argv[1:3]))
    assert first[0] == later[0], (first, later)
    assert first[1] == [42, 94, 143] and later[1] == [68, 120, 169], (first, later)
    shifts = [round(b-a, 3) for a,b in zip(first[2], later[2])]
    assert all(0.20 < shift < 1.10 for shift in shifts), (first, later, shifts)
    Path(sys.argv[3]).write_text(json.dumps({
        "passed": True, "voc_sha256": first[0],
        "original_caption_aligned_seconds": first[2], "later_caption_aligned_seconds": later[2],
        "shift_seconds": shifts
    }, indent=2) + "\n")
