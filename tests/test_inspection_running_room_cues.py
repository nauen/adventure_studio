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

    def test_reads_real_symbols_in_the_selected_room_only(self):
        from adventure_studio.scumm_assets import scummc_room_source
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.scumm_inspection_watches import NativeInspectionWatches
        from adventure_studio.scumm_native_inspection import NativeInspectionPoint, bind_inspection_point
        from adventure_studio.studio_sequences import _identity

        doc = self.document
        seq = next(s for s in doc.interaction_sequences if
                   (s.room, s.hotspot_id, s.verb) == ("Service", "StatusPanel", "Close"))
        room = next(r for r in doc.rooms if r.name == seq.room)
        identity = _identity(seq)
        bad = NativeInspectionPoint(identity, "cue-running:TestControlCue", "onlyonecue12")
        with self.assertRaisesRegex(ValueError, "Spielzustand"):
            bind_inspection_point(doc, doc.interaction_sequences, bad)
        with self.assertRaises(ValueError):
            NativeInspectionPoint(identity, "cue-running:Test+Other", "onlyonecue12")
        watches = NativeInspectionWatches.from_selection(
            identity, ("cue-running:TestServiceCue", "cue-running:TestGlobalCue"), "onlyonecue12")
        bound = bind_inspection_point(doc, doc.interaction_sequences, watches)
        args = (scummc_room_source(room), room.name, doc.interaction_sequences, doc.actors, doc.costumes, room)
        ordinary = inject_interaction_sequences(*args, inventory_rooms=doc.rooms, room_cues=doc.room_cues)
        watched = inject_interaction_sequences(*args, inventory_rooms=doc.rooms, room_cues=doc.room_cues,
                                              native_inspection=bound)
        self.assertNotIn("ASInspectionValue", ordinary)
        for symbol in ("ASRoomCue0", "Control::ASGlobalCue_TestGlobalCue"):
            self.assertEqual(watched.count(f"ASInspectionValue = isScriptRunning({symbol});"), 2)
        self.assertEqual(watched.count("sysPrint("), ordinary.count("sysPrint(") + 1)
        self.assertEqual(watches.points[0].display_value(1), "ja")
        self.assertEqual(watches.points[1].display_value(0), "nein")

    def test_same_visible_name_in_distinct_scopes_is_not_ambiguous(self):
        local, foreign, glob = self.document.room_cues
        same = replace(self.document, room_cues=(local, foreign, replace(glob, label=local.label)))
        choices = dict(inspection_value_choices(same, "Service|StatusPanel|Open"))
        self.assertEqual(choices["Ablauf läuft: Wartungsablauf (Service)"], "cue-running:TestServiceCue")
        self.assertEqual(choices["Ablauf läuft: Wartungsablauf (Control, spielweit)"], "cue-running:TestGlobalCue")
