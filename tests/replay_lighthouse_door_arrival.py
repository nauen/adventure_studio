"""Play both unmodified Studio door exports and measure first Workshop arrival."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from adventure_studio.scumm_dialogue_probe import run
from adventure_studio.scumm_project import parse_document

ENTRIES = {"Back2": (120, 100), "Door2": (280, 100)}


def verify(folder, entry, expected):
    browser = json.loads((folder / "browser-report.json").read_text())
    assert browser["passed"] and browser["entry"] == entry and browser["reopen_width"] == 430
    assert sha256((folder / "lighthouse.studio.json").read_bytes()).hexdigest() == browser["saved_sha256"]
    archive = folder / "adventure.zip"
    assert sha256(archive.read_bytes()).hexdigest() == browser["archive_sha256"]
    game = folder / "game"
    game.mkdir(exist_ok=True)
    names = ("tentacle.000", "tentacle.001")
    with ZipFile(archive) as bundle:
        for name in (*names, "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(bundle.read(name))
    linked = {name: sha256((game / name).read_bytes()).hexdigest() for name in names}
    assert linked == browser["linked_sha256"]
    doc = parse_document((game / "project.json").read_text())
    assert next(obj for r in doc.rooms if r.name == "Harbor"
                for obj in r.hotspots if obj.id == "Door").arrival_object == entry
    report = run(game, folder / "gameplay", reward_rgb=(255, 220, 75),
                 bound_actor_rgb=(195, 40, 45), bound_actor_region=(192, 184, 832, 472))
    actual = report["native_workshop_arrival_x"], report["native_workshop_arrival_y"]
    ends = [report["uninterrupted_native_ending_exit_code"], report["loaded_native_ending_exit_code"]]
    assert report["passed"] and report["locked_before_reward"] and report["free_passages_and_return"]
    assert ends == [0, 0] and all(abs(a - e) <= 5 for a, e in zip(actual, expected)), (entry, actual, ends)
    assert {name: sha256((game / name).read_bytes()).hexdigest() for name in names} == linked
    (folder / "native-report.json").write_text(json.dumps({
        "passed": True, "entry": entry, "actual": actual, "locked_before_reward": True,
        "free_passages_and_return": True, "ending_exit_codes": ends, "linked_sha256": linked,
    }, indent=2) + "\n")


if __name__ == "__main__":
    output = Path(sys.argv[1])
    for entry, expected in ENTRIES.items():
        verify(output / entry, entry, expected)
