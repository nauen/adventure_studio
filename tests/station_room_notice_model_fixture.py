"""Use the validated Studio model and normal exporter, not a source rewrite."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from adventure_studio.scumm_room_notice import ROOM_NOTICE_KIND
from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step
from examples.build_station import EXAMPLE, author_project


def build(upstream, output):
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as work:
        story, native = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    for verb, x, y in (("Pull", 120, 76), ("Close", None, None)):
        native = append_sequence_step(native, "Service", "StatusPanel", verb, ROOM_NOTICE_KIND,
                                      None, None, None, None, x, y, subtitle="RELAY READY")
    saved = output / "station-room-notice.studio.json"
    saved.write_text(canonical_studio_project(story, native), encoding="utf-8")
    reopened_story, reopened_native = parse_studio_project(saved.read_text(encoding="utf-8"))
    export_native_project(reopened_native, upstream, output / "adventure.zip", story_raw=reopened_story)


if __name__ == "__main__":
    build(Path(sys.argv[1]), Path(sys.argv[2]))
