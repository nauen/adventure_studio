"""A departure starts its game-wide routine in the native exit hook."""
import unittest

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import global_cue_symbol, parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import save_room_cue
from test_global_puzzle_routine import authored_diagnosis


class RoomExitCueTest(unittest.TestCase):
    def test_roundtrip_starts_only_in_the_authored_rooms_exit_hook(self):
        story, native, cue_id = authored_diagnosis()
        native, same_id = save_room_cue(native, "Service", cue_id, "Wartungsdiagnose",
                                        start_on_exit=True)
        self.assertEqual(same_id, cue_id)
        _, reopened = parse_studio_project(canonical_studio_project(story, native))
        doc = parse_document(reopened)
        cue, = doc.room_cues
        self.assertTrue(cue.start_on_exit)
        self.assertFalse(cue.start_on_entry or cue.start_on_game)
        launch = f"if (!isScriptRunning({global_cue_symbol(cue)})) {global_cue_symbol(cue)}();"
        for room_name in ("Service", "Control"):
            room = next(item for item in doc.rooms if item.name == room_name)
            program = inject_interaction_sequences(
                scummc_room_source(room), room.name, (), doc.actors, doc.costumes,
                room, doc.sound_assets, inventory_rooms=doc.rooms, room_cues=doc.room_cues,
            )
            header = "    local script exit() {\n"
            if room_name == "Service":
                self.assertEqual(program.count(launch), 1)
                self.assertIn(launch, program.split(header, 1)[1].split("\n    }", 1)[0])
            else:
                self.assertNotIn(launch, program)

    def test_requires_a_portable_routine_and_one_chosen_automatic_trigger(self):
        _, native, cue_id = authored_diagnosis()
        with self.assertRaisesRegex(ValueError, "spielweit"):
            save_room_cue(native, "Service", None, "Beim Spielstart im Raum bleiben", start_on_game=True)
        for setting in ("start_on_entry", "start_on_game"):
            with self.subTest(setting=setting), self.assertRaisesRegex(ValueError, "Startauslösung"):
                save_room_cue(native, "Service", cue_id, "Wartungsdiagnose",
                              start_on_exit=True, **{setting: True})
