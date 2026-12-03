"""Verify the exact Chrome redo export and its original Lighthouse endings."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from .scumm_assets import _native_box_file
from .scumm_boxedit_io import read_boxedit
from .scumm_dialogue_probe import run as play_lighthouse
from .scumm_lighthouse_walkbox_exchange_probe import verify_linked_room
from .scumm_project import parse_document


def run(evidence: Path) -> dict:
    browser = json.loads((evidence / "browser-walkbox-history.json").read_text())
    output = evidence / "native-walkbox-history.json"
    output.unlink(missing_ok=True)
    restored = (evidence / "workshop-history-restored.box").read_bytes()
    restored_data = read_boxedit(restored)
    expected_routes = ((0, None, None), (None, 1, 2), (None, 1, 2))
    if (browser.get("passed") is not True
            or browser.get("restored_file_sha256") != sha256(restored).hexdigest()
            or len(restored_data.boxes) != 2 or restored_data.boxes[1].flags != 128
            or restored_data.matrix != expected_routes):
        raise ValueError("The Chrome Undo did not restore the invisible, connected side box.")
    game = evidence / "game"
    game.mkdir(exist_ok=True)
    hashes = {}
    with ZipFile(evidence / "adventure.zip") as archive:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            payload = archive.read(name)
            (game / name).write_bytes(payload)
            if name in ("tentacle.000", "tentacle.001"):
                hashes[name] = sha256(payload).hexdigest()
    if browser.get("linked_sha256") != hashes:
        raise ValueError("Native game differs from the exact Chrome redo export.")
    document = parse_document((game / "project.json").read_text())
    workshop = next(r for r in document.rooms if r.name == "Workshop")
    if len(workshop.walkboxes) != 1 or workshop.walkboxes[0].corners[0] != (56, 80):
        raise ValueError("Redo must export only the intended workshop geometry.")
    linked = verify_linked_room((game / "tentacle.001").read_bytes(), _native_box_file(workshop))
    report = {"passed": False, "linked_sha256": hashes, "resources": linked}
    try:
        replay = play_lighthouse(game, evidence / "gameplay", reward_rgb=(255, 220, 75),
                                  bound_actor_rgb=(195, 40, 45),
                                  bound_actor_region=(192, 184, 832, 472))
        for key in ("native_workshop_boundary_x", "uninterrupted_native_ending_exit_code", "loaded_native_ending_exit_code"):
            report[key] = replay[key]
        report["passed"] = replay["passed"]
        return report
    finally:
        output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    result = run(Path(sys.argv[1]))
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result["passed"] else 1)
