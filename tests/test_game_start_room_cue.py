"""One automatic authored event for a new Station 7 game, not room entry."""
import unittest

from adventure_studio.scumm_bootstrap import retarget_upstream_bootstrap
from adventure_studio.scumm_project import global_cue_symbol, parse_document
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
