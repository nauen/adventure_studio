from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step
from examples.build_station import EXAMPLE, author_project


class PlayerSwitchTests(unittest.TestCase):
    def test_select_another_rooms_player_and_leave_native_inventory_independent(self):
        with TemporaryDirectory() as work:
            _, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        changed = append_sequence_step(raw, "Service", "StatusPanel", "Close",
                                       "Spielfigur wechseln", "SpeakerPilot", None, None, None)
        doc = parse_document(changed)
        room = next(item for item in doc.rooms if item.name == "Service")
        source = inject_interaction_sequences(scummc_room_source(room), room.name,
                         doc.interaction_sequences, doc.actors, doc.costumes, room, inventory_rooms=doc.rooms)
        self.assertIn("getActorRoom(SpeakerPilot) != 0", source)
        self.assertIn("ASPlayerSwitchArrival = getActorRoom(SpeakerPilot) != VAR_ROOM;", source)
        self.assertIn("VAR_EGO = SpeakerPilot;", source)
        self.assertIn("cameraFollowActor(VAR_EGO);", source)
        self.assertNotIn("setObjectOwner", source)
        with self.assertRaises(ValueError):
            append_sequence_step(changed, "Service", "StatusPanel", "Close",
                                 "Warten", None, None, None, 1)
        with self.assertRaises(ValueError):
            append_sequence_step(raw, "Service", "StatusPanel", "Close",
                                 "Spielfigur wechseln", "Missing", None, None, None)

    def test_native_entry_keeps_the_selected_actors_existing_position(self):
        from adventure_studio.scumm_player_switch import preserve_switch_arrival, switchable_inventory
        raw = ("    local script entry() {\n        setCurrentActor(VAR_EGO);\n"
               "        setActorFollowBoxes();\n        putActorAt(VAR_EGO, 4, 8, Control);\n"
               "        setActorStanding();\n        enterHook();\n    }\n")
        code = preserve_switch_arrival(raw)
        self.assertIn("if (ASPlayerSwitchArrival) { ASPlayerSwitchArrival = 0; } else {\n"
                      "            putActorAt(VAR_EGO, 4, 8, Control);", code)
        self.assertIn("setActorStanding();\n        enterHook();", code)
        source = ("int inventoryPage;\n    script inventoryHandler(int obj) {\n        int i, count;\n"
                  "        count = getInventoryCount(hero);\n        obj = findInventory(hero,i+1);\n"
                  "        setCurrentActor(hero);\n    }\n")
        switched, header = switchable_inventory(source, "// header")
        self.assertIn("if (ASInventoryActor != VAR_EGO) { inventoryPage = 0;", switched)
        self.assertIn("getInventoryCount(VAR_EGO);", switched)
        self.assertIn("findInventory(VAR_EGO,i+1);", switched)
        self.assertIn("setCurrentActor(hero);", switched)
        self.assertIn("int ASPlayerSwitchArrival;", header)
