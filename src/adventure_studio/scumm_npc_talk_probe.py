"""Author and click a real imported NPC COST instead of its Story placeholder."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from .dialogue_demo import dialogue_fixture
from .scumm_dialogue_probe import run
from .scumm_project import export_document, parse_document
from .scumm_toolchain import compile_story_game
from .studio_actors import (add_actor, create_costume, set_actor_initial_animation,
                            set_actor_talk_target)
from .studio_project import canonical_studio_project, parse_studio_project
from .studio_sequences import compose_story_project

NPC_RGB = (180, 40, 245)


def author_npc_talk_project(story_raw: str, output: Path) -> tuple[str, str]:
    from PIL import Image, ImageDraw

    output.mkdir(parents=True, exist_ok=True)
    story = dialogue_fixture(story_raw, choices=True)
    raw = compose_story_project(story)
    image = Image.new("RGBA", (24, 32), (0, 0, 0, 0))
    ImageDraw.Draw(image).rectangle((5, 3, 18, 31), fill=(*NPC_RGB, 255))
    png = output / "npc.png"
    image.save(png)
    raw = create_costume(raw, str(png), "CustomKeeperCostume")
    raw = add_actor(raw, "CustomKeeper", "CustomKeeperCostume", "Harbor",
                    215, 90, "S", "Hafenwaechter")
    raw = set_actor_initial_animation(raw, "CustomKeeper", "stand")
    raw = set_actor_talk_target(raw, "CustomKeeper", "Harbor", "HarborKeeper")
    saved = canonical_studio_project(story, raw)
    (output / "studio.json").write_text(saved, encoding="utf-8")
    reloaded_story, reloaded = parse_studio_project(saved)
    if compose_story_project(reloaded_story, reloaded) != raw:
        raise RuntimeError("NPC Talk binding did not survive Studio reload and Story sync")
    return story, raw


def run_npc_talk(upstream: Path, story_path: Path, output: Path) -> dict:
    build = output / "build"
    story, raw = author_npc_talk_project(story_path.read_text(encoding="utf-8"), build)
    (build / "story.json").write_text(story, encoding="utf-8")
    (build / "project.json").write_text(raw, encoding="utf-8")
    export_document(parse_document(raw), build / "resources")
    game = compile_story_game(build, upstream, output / "game")
    # The default Ego shares COST palette slots; the NPC stands above and
    # to the right of the old click target, separated from Ego's approach.
    report = run(game, output / "screenshots", bound_actor_rgb=NPC_RGB,
                 bound_actor_region=(600, 300, 644, 370))
    if not report["passed"] or not report.get("bound_actor_click"):
        raise RuntimeError(f"Native visible NPC Talk was not proven: {report}")
    return report


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit("Usage: python -m adventure_studio.scumm_npc_talk_probe SCUMMC STORY.json OUTPUT")
    print(json.dumps(run_npc_talk(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])), indent=2))
