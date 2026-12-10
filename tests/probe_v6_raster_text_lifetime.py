"""Isolate the native raster imprint flag without claiming a Studio control."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from unittest.mock import patch
from zipfile import ZipFile

from adventure_studio import scumm_room_notice
from adventure_studio.scumm_station_probe import run as play_station
from adventure_studio.studio_export import export_native_project
from station_raster_text_lifetime_scenario import LABELS, input_project, observe


def experiment(upstream, output):
    output.mkdir(parents=True, exist_ok=True)
    story, raw = input_project()
    original = scumm_room_notice.emit_room_notice
    counted = []
    temporary_text = LABELS[1][2]

    def native_flag(step, indent, *args, **kwargs):
        src = original(step, indent, *args, **kwargs)
        if step.presentation != "raster" or step.text != temporary_text:
            return src
        target = f'cursorPrint("{temporary_text}");'
        assert src.count(target) == 1
        counted.append(target)
        result = src.replace(target, "cursorPrintMumble();\n" + indent + target)
        (output / "temporary-native.txt").write_text(result)
        return result

    # The unmodified normal author model still calls both “Bildtext zeichnen”.
    # This research proves the separate stock command, not complete UI support.
    with patch.object(scumm_room_notice, "emit_room_notice", native_flag):
        archive = export_native_project(raw, upstream, output / "contrast.zip", story_raw=story)
    assert len(counted) == 1, counted
    game = output / "game"
    game.mkdir(exist_ok=True)
    hashes = {}
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            content = linked.read(name)
            (game / name).write_bytes(content)
            hashes[name] = sha256(content).hexdigest()
    report = play_station(game, output / "contrast", game / "project.json",
                          service_check_only=True, service_observer=observe)
    assert report["service_check_passed"]
    (output / "native-raster-text-lifetime-research.json").write_text(json.dumps({
        "ordinary_studio_author_path": False, "game_sha256": hashes,
        "stock_service_observation": report["service_observation"],
    }, indent=2) + "\n")


if __name__ == "__main__":
    experiment(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
