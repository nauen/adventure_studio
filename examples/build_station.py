"""Author Station 7 through the regular combined Story/Studio project."""
from pathlib import Path
import sys

from adventure_studio.scumm_project import export_document, parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import compose_story_project

EXAMPLE = Path(__file__).with_name("station_story.json")


def author_project(story: str, directory: Path) -> str:
    directory.mkdir(parents=True, exist_ok=True)
    raw = compose_story_project(story)
    return canonical_studio_project(story, raw)


def main():
    if len(sys.argv) != 2:
        raise SystemExit("Usage: PYTHONPATH=src python examples/build_station.py OUTPUT_DIRECTORY")
    directory = Path(sys.argv[1])
    saved = author_project(EXAMPLE.read_text(encoding="utf-8"), directory)
    (directory / "station.studio.json").write_text(saved, encoding="utf-8")
    story, native = parse_studio_project(saved)
    native = compose_story_project(story, native)
    (directory / "story.json").write_text(story, encoding="utf-8")
    (directory / "project.json").write_text(native, encoding="utf-8")
    export_document(parse_document(native), directory / "resources")


if __name__ == "__main__":
    main()
