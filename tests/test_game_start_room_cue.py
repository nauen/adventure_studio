"""One automatic authored event for a new Station 7 game, not room entry."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import unittest
from zipfile import ZipFile

from adventure_studio.scumm_bootstrap import retarget_upstream_bootstrap
from adventure_studio.scumm_project import global_cue_symbol, parse_document
from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import save_room_cue
from test_global_puzzle_routine import authored_diagnosis


BOOTSTRAP = """room Road;
script main (int bootParam) {
    VAR_MAINMENU_KEY = 319;
    loadRoom(Road);
    lockRoom(Road);
    setupActors();
    startRoom(Road);
}
"""


class GameStartRoomCueTest(unittest.TestCase):
    def test_auto_trigger_is_saved_and_limited_to_native_new_game_entry(self):
        story, native, key = authored_diagnosis()
        native, same_key = save_room_cue(native, "Service", key, "Wartungsdiagnose",
                                         start_on_game=True)
        self.assertEqual(same_key, key)
        _, reopened = parse_studio_project(canonical_studio_project(story, native))
        cue, = parse_document(reopened).room_cues
        self.assertTrue(cue.start_on_game)
        self.assertFalse(cue.start_on_entry)
        self.assertEqual(cue.scope, "game")
        symbol = global_cue_symbol(cue)
        source = retarget_upstream_bootstrap(BOOTSTRAP, "Control", game_start_cues=(symbol,))
        self.assertEqual(source.count(f"{symbol}();"), 1)
        self.assertLess(source.index("startRoom(Control);"), source.index(f"{symbol}();"))
        self.assertNotIn(symbol, retarget_upstream_bootstrap(BOOTSTRAP, "Control"))

    def test_game_start_disallows_a_local_script_and_conflicting_entry_trigger(self):
        _, native, key = authored_diagnosis()
        with self.assertRaisesRegex(ValueError, "spielweit"):
            save_room_cue(native, "Service", None, "Lokaler Zeitplan", start_on_game=True)
        with self.assertRaisesRegex(ValueError, "Start"):
            save_room_cue(native, "Service", key, "Wartungsdiagnose",
                          start_on_game=True, start_on_entry=True)


def compiler_probe(compiler, output):
    output.mkdir(parents=True, exist_ok=True)
    story, raw, key = authored_diagnosis()
    raw, same_key = save_room_cue(raw, "Service", key, "Wartungsdiagnose", start_on_game=True)
    assert same_key == key
    saved = output / "station-start-event.studio.json"
    saved.write_text(canonical_studio_project(story, raw), encoding="utf-8")
    archive = export_native_project(raw, compiler, output / "adventure.zip", story_raw=story)
    with ZipFile(archive) as linked:
        assert parse_document(linked.read("project.json").decode()).room_cues[0].start_on_game
        hashes = {name: sha256(linked.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
    (output / "game-start-link.json").write_text(json.dumps({
        "linked_sha256": hashes, "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
        "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


if __name__ == "__main__":
    compiler_probe(*map(Path, sys.argv[1:]))
