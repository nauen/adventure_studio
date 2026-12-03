"""Observe an authored Workshop-to-Harbor transition in unmodified ScummVM."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from .scumm_dialogue_probe import run as play_lighthouse
from .scumm_project import ChangeRoomStep, DelayStep, ScreenTransitionStep, parse_document


def run(evidence: Path) -> dict:
    browser = json.loads((evidence / "browser-room-transition.json").read_text())
    if (browser.get("passed") is not True or browser.get("incoming") != 128
            or browser.get("outgoing") != 135 or browser.get("source_room") != "Workshop"
            or browser.get("target_room") != "Harbor"):
        raise ValueError("The exact authored Workshop transition is missing.")
    game = evidence / "game"
    game.mkdir(exist_ok=True)
    hashes = {}
    with ZipFile(evidence / "adventure.zip") as archive:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            data = archive.read(name)
            (game / name).write_bytes(data)
            if name in ("tentacle.000", "tentacle.001"):
                hashes[name] = sha256(data).hexdigest()
    if hashes != browser.get("linked_sha256"):
        raise ValueError("The VM is not using the exact Chrome-linked files.")
    document = parse_document((game / "project.json").read_text())
    selected, = (seq for seq in document.interaction_sequences
                 if (seq.room, seq.hotspot_id, seq.verb) == ("Workshop", "Back2", "Pull"))
    if not selected.skippable or selected.steps != (ScreenTransitionStep(128, 135), DelayStep(3), ChangeRoomStep("Harbor")):
        raise ValueError("The saved native project does not carry the authored transition.")
    report = play_lighthouse(game, evidence / "gameplay", reward_rgb=(255, 220, 75),
                            bound_actor_rgb=(195, 40, 45),
                            bound_actor_region=(192, 184, 832, 472),
                            workshop_room_transition=True)
    result = {"passed": report["passed"], "linked_sha256": hashes,
              "native_room_transition": report.get("native_room_transition"),
              "native_ending_exit_code": report.get("uninterrupted_native_ending_exit_code"),
              "loaded_ending_exit_code": report.get("loaded_native_ending_exit_code")}
    (evidence / "native-room-transition.json").write_text(json.dumps(result, indent=2) + "\n",
                                                          encoding="utf-8")
    return result


if __name__ == "__main__":
    result = run(Path(sys.argv[1]))
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result["passed"] else 1)
