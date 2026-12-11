"""A named Studio test point can inspect the engine's active background work."""
from dataclasses import replace
from unittest import TestCase

from adventure_studio.scumm_native_inspection import inspection_value_choices
from adventure_studio.scumm_project import DelayStep, RoomCue, parse_document
from station_actor_local_value_scenario import seed


class InspectionRunningRoomCuesTests(TestCase):
    @classmethod
    def setUpClass(cls):
        _, raw = seed()
        doc = parse_document(raw)
        cls.document = replace(doc, room_cues=(
            RoomCue("Service", "TestServiceCue", "Wartungsablauf", (DelayStep(3),)),
            RoomCue("Control", "TestControlCue", "Kontrolllicht", (DelayStep(3),)),
            RoomCue("Control", "TestGlobalCue", "Stationsalarm", (DelayStep(3),), scope="game"),
        ))

    def test_selects_room_and_game_cues_by_name_not_a_native_slot(self):
        choices = dict(inspection_value_choices(self.document, "Service|StatusPanel|Open"))
        self.assertEqual(choices["Ablauf läuft: Wartungsablauf"], "cue-running:TestServiceCue")
        self.assertEqual(choices["Ablauf läuft: Stationsalarm"], "cue-running:TestGlobalCue")
        self.assertNotIn("Ablauf läuft: Kontrolllicht", choices)
