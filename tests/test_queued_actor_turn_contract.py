from unittest import TestCase

from adventure_studio.scumm_queued_actor_turn import ActorTurnPolicyStep, QueuedActorTurnStep


class QueuedActorTurnContract(TestCase):
    def test_queued_west_is_not_an_immediate_heading_set(self):
        self.assertEqual(QueuedActorTurnStep("Guide", "W").scummc(),
                         ("setCurrentActor(Guide);", "actorTurnToDirection(270);"))

    def test_explicit_lock_and_release_are_distinct(self):
        self.assertEqual(ActorTurnPolicyStep("Guide", False).scummc()[-1], "setActorIgnoreTurnsOn();")
        self.assertEqual(ActorTurnPolicyStep("Guide", True).scummc()[-1], "setActorIgnoreTurnsOff();")
        with self.assertRaises(ValueError):
            ActorTurnPolicyStep("Guide", 1)
        with self.assertRaises(ValueError):
            QueuedActorTurnStep("Guide", "Northwest")



    def test_normal_modes_roundtrip_and_escape_keeps_turn_order(self):
        from adventure_studio.scumm_assets import scummc_room_source
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.scumm_project import canonical_json, parse_document
        from adventure_studio.studio_sequences import append_sequence_step, set_sequence_skippable
        from station_queued_turn_author_fixture import PANEL, ROOM, FIGURE, source

        _, raw = source()
        for kind, direction in (("Automatische Figurendrehung freigeben", None),
                                ("Figur zur Richtung wenden", "W"), ("Auf Actor warten", None)):
            raw = append_sequence_step(raw, ROOM, PANEL, "Open", kind, FIGURE,
                                       None, None, None, direction=direction)
        raw = set_sequence_skippable(raw, f"{ROOM}|{PANEL}|Open", True)
        doc = parse_document(raw)
        self.assertEqual(raw, canonical_json(doc))
        room = next(item for item in doc.rooms if item.name == ROOM)
        emitted = inject_interaction_sequences(scummc_room_source(room), ROOM, doc.interaction_sequences,
                                               doc.actors, doc.costumes, room, inventory_rooms=doc.rooms)
        normal, escape = emitted.split("case Open:", 1)[1].split("} override {", 1)
        for part in (normal, escape):
            self.assertLess(part.index("setActorIgnoreTurnsOff();"),
                            part.index("actorTurnToDirection(270);"))
            self.assertIn("waitForActor(SpeakerTechnician);", part.split("actorTurnToDirection(270);", 1)[1])
