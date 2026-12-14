"""Scope and commands for native actor reset, independently of editor bindings."""
import re
from unittest import TestCase

from adventure_studio.scumm_actor_reset import ActorResetStep


class ActorResetContract(TestCase):
    def test_selects_an_actor_before_exactly_one_reset(self):
        for mode, command in (("keep_heading", "initActor"), ("face_south", "initActorQuick"),
                              ("animation_roles", "setActorDefaultFrames")):
            with self.subTest(mode=mode):
                self.assertEqual(ActorResetStep("Technician", mode).scummc(),
                                 ("setCurrentActor(Technician);", f"{command}();"))

    def test_ordinary_default_preserves_heading_and_invalid_modes_do_not_fall_through(self):
        self.assertEqual(ActorResetStep("Technician").scummc()[-1], "initActor();")
        with self.assertRaises(ValueError):
            ActorResetStep("Technician", "unknown")
        with self.assertRaises(ValueError):
            ActorResetStep("Actor);other(")



    def test_regular_model_roundtrip_and_escape_keeps_reset_after_prior_setting(self):
        from adventure_studio.scumm_assets import scummc_room_source
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.scumm_project import canonical_json, parse_document
        from adventure_studio.studio_sequences import (ACTOR_DRAW_LAYER_KIND, append_sequence_step,
                                                       set_sequence_skippable)
        from station_live_caption_scenario import PANEL, ROOM, seed

        _, raw = seed()
        actor, verb = "SpeakerTechnician", "Close"
        raw = append_sequence_step(raw, ROOM, PANEL, verb, ACTOR_DRAW_LAYER_KIND,
                                   actor, None, None, 2)
        raw = append_sequence_step(raw, ROOM, PANEL, verb, "Warten", None, None, None, 1)
        raw = append_sequence_step(raw, ROOM, PANEL, verb, "Figurzustand zurücksetzen",
                                   actor, None, "face_south", None)
        raw = set_sequence_skippable(raw, f"{ROOM}|{PANEL}|{verb}", True)
        doc = parse_document(raw)
        self.assertEqual(raw, canonical_json(doc))
        room = next(item for item in doc.rooms if item.name == ROOM)
        emitted = inject_interaction_sequences(scummc_room_source(room), ROOM, doc.interaction_sequences,
                                               doc.actors, doc.costumes, room, inventory_rooms=doc.rooms)
        self.assertEqual(emitted.count("setActorLayer(2);"), 2)
        self.assertEqual(emitted.count("initActorQuick();"), 2)
        layer = [m.start() for m in re.finditer(r"setActorLayer\(2\);", emitted)]
        reset = [m.start() for m in re.finditer(r"initActorQuick\(\);", emitted)]
        self.assertLess(layer[0], reset[0])
        self.assertLess(layer[1], reset[1])

    def test_normal_author_fixture_is_valid_before_reset_cards_are_added(self):
        from check_v6_actor_reset import CASES, PANEL, ROOM, source
        from adventure_studio.scumm_project import parse_document

        _, raw = source()
        doc = parse_document(raw)
        for verb, *_ in CASES:
            [seq] = [item for item in doc.interaction_sequences
                     if (item.room, item.hotspot_id, item.verb) == (ROOM, PANEL, verb)]
            self.assertEqual(len(seq.steps), 4)
