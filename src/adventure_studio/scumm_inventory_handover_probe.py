"""Author an inventory-consuming Use rule and prove real stock-ScummVM gameplay."""
from __future__ import annotations

import json
import sys
from pathlib import Path

from .scumm_launch import launch_smoke
from .scumm_project import export_document, parse_document
from .scumm_toolchain import compile_story_game
from .studio_project import canonical_studio_project, parse_studio_project
from .studio_sequences import author_use_consumption, compose_story_project


def author_handover_project(story: str) -> str:
    raw = author_use_consumption(compose_story_project(story), "Cellar", "Door2", True)
    saved = canonical_studio_project(story, raw)
    reloaded_story, reloaded = parse_studio_project(saved)
    if compose_story_project(reloaded_story, reloaded) != raw:
        raise RuntimeError("Inventory handover did not survive Studio reload and Story sync")
    return saved


def run_handover(upstream: Path, story_path: Path, output: Path) -> dict:
    build = output / "build"
    build.mkdir(parents=True, exist_ok=True)
    saved = author_handover_project(story_path.read_text(encoding="utf-8"))
    (build / "studio.json").write_text(saved, encoding="utf-8")
    story, raw = parse_studio_project(saved)
    (build / "story.json").write_text(story, encoding="utf-8")
    (build / "project.json").write_text(raw, encoding="utf-8")
    export_document(parse_document(raw), build / "resources")
    game = compile_story_game(build, upstream, output / "game")
    frames = output / "screenshots"
    launch_smoke(game, frames, verify_chain=True, consume_chain_second_item=True)
    report = json.loads((frames / "scummvm-chain-report.json").read_text(encoding="utf-8"))
    if not (report["returns_preserved"] and report["goal_reached"]
            and set(report.get("handover", {})) ==
            {"handover-wrong-before", "successful", "returned", "handover-wrong-after"}):
        raise RuntimeError(f"Native handover incomplete: {report}")
    return report


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit("Usage: python -m adventure_studio.scumm_inventory_handover_probe SCUMMC STORY.json OUTPUT")
    print(json.dumps(run_handover(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])), indent=2))
