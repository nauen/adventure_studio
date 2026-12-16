"""One automatic patrol in the ordinary named room-cue editor."""
import re
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import edit_room_cue_action, save_room_cue
from examples.build_station import EXAMPLE, author_project


class BackgroundActorMovementTest(TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as work:
            cls.story, cls.raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        cls.area = next(room for room in parse_document(cls.raw).rooms if room.name == "Service")
        cls.actor = next(actor.id for actor in parse_document(cls.raw).actors if actor.room == cls.area.name)

    def test_arrival_after_walk_and_wait_in_an_independent_room_script(self):
        raw, cue = save_room_cue(self.raw, self.area.name, None, "Wartungsrunde", start_on_entry=True)
        for action in (dict(kind="Actor laufen lassen", target_id=self.actor, x=84, y=105),
                       dict(kind="Auf Actor warten", target_id=self.actor),
                       dict(kind="Raummeldung anzeigen", subtitle="Wartungsrunde fertig.")):
            raw = edit_room_cue_action(raw, self.area.name, cue, "steps", "append", **action)
        raw = edit_room_cue_action(raw, self.area.name, cue, "on_cancel", "append",
                                   kind="Figur anhalten", target_id=self.actor)
        _, reopened = parse_studio_project(canonical_studio_project(self.story, raw))
        project = parse_document(reopened)
        self.assertEqual(project.room_cues[-1].steps, parse_document(raw).room_cues[-1].steps)
        source = inject_interaction_sequences(
            scummc_room_source(self.area), self.area.name, project.interaction_sequences,
            project.actors, project.costumes, self.area, project.sound_assets,
            inventory_rooms=project.rooms, room_cues=project.room_cues)
        body = re.search(r"local script ASRoomCue\w*\(\).*?(?=\n    \})", source, re.S).group()
        self.assertLess(body.index(f"walkActorTo({self.actor}, 84, 105)"),
                        body.index(f"waitForActor({self.actor})"))
        self.assertLess(body.index(f"waitForActor({self.actor})"),
                        body.index('print("Wartungsrunde fertig.")'))
        self.assertEqual(body.count(f"getActorRoom({self.actor}) == VAR_ROOM"), 2)

    def test_only_live_room_cues_can_wait_and_invalid_destinations_do_not_save(self):
        room = self.area.name
        raw, cue = save_room_cue(self.raw, room, None, "Runde beim Verlassen", start_on_exit=True)
        with self.assertRaisesRegex(ValueError, "beim Verlassen sofort enden"):
            edit_room_cue_action(raw, room, cue, "steps", "append",
                                 kind="Auf Actor warten", target_id=self.actor)
        raw, cue = save_room_cue(self.raw, room, None, "Runde")
        with self.assertRaisesRegex(ValueError, "Zielpunkt"):
            edit_room_cue_action(raw, room, cue, "steps", "append", kind="Actor laufen lassen",
                                 target_id=self.actor, x=self.area.geometry.room_width, y=0)
        with self.assertRaisesRegex(ValueError, "laufende"):
            edit_room_cue_action(raw, room, cue, "on_cancel", "append",
                                 kind="Auf Actor warten", target_id=self.actor)
