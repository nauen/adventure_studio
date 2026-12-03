"""Verify that the named browser export preserves the native Lighthouse walkboxes."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from .scumm_boxedit_io import read_boxedit
from .scumm_dialogue_probe import run as play_lighthouse
from .scumm_lighthouse_walkbox_exchange_probe import verify_linked_room


def run(evidence: Path, reference_zip: Path) -> dict:
    browser = json.loads((evidence / "browser-walkbox-name.json").read_text())
    resource = (evidence / "workshop-named.box").read_bytes()
    name = "Südgang".encode("utf-8")
    project = read_boxedit(resource)
    if (browser.get("passed") is not True or browser.get("name_hex") != name.hex()
            or len(project.boxes) != 1 or project.boxes[0].name != name
            or browser.get("name_file_sha256") != sha256(resource).hexdigest()):
        raise ValueError("The Chrome download does not contain the authored UTF-8 name.")
    parts = ("tentacle.000", "tentacle.001")
    game = evidence / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(reference_zip) as previous:
        before = {p: previous.read(p) for p in parts}
    with ZipFile(evidence / "adventure.zip") as current:
        after = {p: current.read(p) for p in parts}
        for filename in (*parts, "game-goal.json", "project.json", "story.json"):
            (game / filename).write_bytes(current.read(filename))
    hashes = {p: sha256(after[p]).hexdigest() for p in parts}
    if browser.get("linked_sha256") != hashes:
        raise ValueError("The native validation is not reading the exact Chrome export.")
    linked = verify_linked_room(after["tentacle.001"], resource)
    if verify_linked_room(before["tentacle.001"], resource) != linked:
        raise ValueError("Naming a walkbox changed the linked native room resource.")
    identical = before == after
    result = {"runtime_files_identical_to_accepted_lighthouse": identical,
              "linked_sha256": hashes, "resources": linked, "passed": False}
    try:
        if not identical:
            replay = play_lighthouse(game, evidence / "gameplay", reward_rgb=(255, 220, 75),
                                      bound_actor_rgb=(195, 40, 45),
                                      bound_actor_region=(192, 184, 832, 472))
            if replay.get("passed") is not True:
                raise RuntimeError("The linked name variant failed the stock Lighthouse endings.")
            result["native_ending_exit_code"] = replay["native_ending_exit_code"]
            result["loaded_ending_exit_code"] = replay["loaded_native_ending_exit_code"]
        result["passed"] = True
        return result
    finally:
        (evidence / "native-walkbox-name.json").write_text(json.dumps(result, indent=2) + "\n",
                                                         encoding="utf-8")


if __name__ == "__main__":
    result = run(Path(sys.argv[1]), Path(sys.argv[2]))
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result["passed"] else 1)
