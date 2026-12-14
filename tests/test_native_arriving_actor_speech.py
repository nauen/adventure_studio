"""Use an authorized room transfer in the normal speech authoring path."""
from unittest import TestCase

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, sequence_step_fields
from check_v6_named_actor_room import ACTOR, DESTINATION, seed


def speak(raw, actor=ACTOR, text="Der Roboter ist jetzt hier."):
    return append_sequence_step(raw, DESTINATION, "Tool", "Open", "Gesprochene Zeile",
                                actor, None, None, None, subtitle=text)


class ArrivingActorSpeechTest(TestCase):
    def test_arriving_actor_can_speak_after_save_and_reopen(self):
        story, raw = seed()
        raw = speak(raw)
        _, reopened = parse_studio_project(canonical_studio_project(story, raw))
        fields = sequence_step_fields(reopened, f"{DESTINATION}|Tool|Open", 0)
        self.assertEqual(fields[:2], ("Gesprochene Zeile", ACTOR))
        doc = parse_document(reopened)
        room = next(room for room in doc.rooms if room.name == DESTINATION)
        native = inject_interaction_sequences(scummc_room_source(room), room.name,
                                             doc.interaction_sequences, doc.actors, doc.costumes,
                                             room, doc.sound_assets, inventory_rooms=doc.rooms)
        self.assertIn(f'actorSay({ACTOR},"Der Roboter ist jetzt hier.");', native)

    def test_actor_without_room_route_still_cannot_be_chosen(self):
        _, raw = seed()
        with self.assertRaisesRegex(ValueError, "vorhandene Figur dieses Raums"):
            speak(raw, "SpeakerPilot")
