"""Play both existing endings from the same Studio export as the language proof."""
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from adventure_studio.scumm_dialogue_probe import run as play_lighthouse

output = Path(sys.argv[1])
game = output / "game"
with ZipFile(output / "adventure.zip") as bundle:
    for name in ("game-goal.json", "project.json", "story.json"):
        (game / name).write_bytes(bundle.read(name))
report = play_lighthouse(game, output / "gameplay", reward_rgb=(255, 220, 75),
                         bound_actor_rgb=(195, 40, 45), bound_actor_region=(192, 184, 832, 472))
codes = [report.get("uninterrupted_native_ending_exit_code"), report.get("loaded_native_ending_exit_code")]
assert report["passed"] and codes == [0, 0]
(output / "native-lighthouse-endings.json").write_text(json.dumps({"ending_exit_codes": codes}) + "\n")
