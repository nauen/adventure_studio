"""Play the exact accepted, then normally edited AI proposal in stock ScummVM."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from adventure_studio.scumm_dialogue_probe import run as play_lighthouse
from adventure_studio.scumm_project import parse_document
from check_v6_named_native_inspection import extract


def run(output):
    archive = output / "430.zip"
    assert archive.read_bytes() == (output / "1440.zip").read_bytes()
    game = extract(archive, output / "game")
    from gradio_browser_review_ai_story import HARBOR, SEAL
    room = next(r for r in parse_document((game / "project.json").read_text()).rooms if r.name == HARBOR)
    seal, = [item for item in room.hotspots if item.id == SEAL]
    assert (seal.x, seal.y) == (136, 100)
    old_key, = [item for item in room.hotspots if item.id == "WorkshopKey"]
    rgb = room.palette[old_key.sprite_pixels[0]]
    result = play_lighthouse(game, output / "native", reward_rgb=rgb, bound_actor_rgb=(195, 40, 45),
                            bound_actor_region=(192, 184, 832, 472), lighthouse_key_replacement=SEAL)
    assert result["passed"] and result["old_reward_did_not_open_workshop"] and result["workshop_arrived"]
    codes = [result.get("uninterrupted_native_ending_exit_code"), result.get("loaded_native_ending_exit_code")]
    assert codes == [0, 0]
    (output / "reviewed-ai-native.json").write_text(json.dumps({
        "passed": True, "old_reward_did_not_open_workshop": True,
        "replacement": result["lighthouse_replacement_pickup"], "ending_exit_codes": codes,
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
        "linked_sha256": {p.name: sha256(p.read_bytes()).hexdigest() for p in game.glob("tentacle.*")},
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
