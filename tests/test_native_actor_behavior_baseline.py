"""Small first-use contract for reusable figure reactions in the ordinary editor."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from examples.build_station import EXAMPLE, author_project
from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import edit_room_cue_action, save_room_cue
from adventure_studio.studio_actors import set_actor_talk_cue


class NativeActorBehaviorBaseline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as work:
            _, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        for when, label in (("Walk", "Gang erreicht"), ("Talk", "Meldung gesprochen")):
            raw, cue = save_room_cue(raw, "Service", None, label, scope="game")
            raw = edit_room_cue_action(
                raw, "Service", cue, "steps", "append", kind="Spielvariable setzen",
                target_id=f"var:Actor{when}Witness", amount=1,
            )
            setattr(cls, f"{when.lower()}_cue", cue)
        raw, cls.local_cue = save_room_cue(raw, "Service", None, "Nur in diesem Raum")
        cls.raw = raw

    def authored(self, **refs):
        project = json.loads(self.raw)
        actor = next(item for item in project["actors"] if item["id"] == "SpeakerTechnician")
        actor.update(refs)
        return json.dumps(project)

    def test_existing_actor_and_shared_routines_need_no_bindings(self):
        doc = parse_document(self.raw)
        self.assertIn("SpeakerTechnician", {actor.id for actor in doc.actors})
        self.assertEqual({(cue.id, cue.scope) for cue in doc.room_cues},
                         {(self.walk_cue, "game"), (self.talk_cue, "game"), (self.local_cue, "room")})

    def test_lauf_and_speech_bind_different_saved_routines_and_clear_independently(self):
        baseline = set_actor_talk_cue(self.raw, "SpeakerTechnician", self.talk_cue)
        saved = json.loads(baseline)
        actor = next(item for item in saved["actors"] if item["id"] == "SpeakerTechnician")
        actor["walk_cue"] = self.walk_cue
        doc = parse_document(json.dumps(saved))
        reopened = parse_document(canonical_json(doc))
        actor = next(item for item in reopened.actors if item.id == "SpeakerTechnician")
        self.assertEqual((actor.walk_cue, actor.talk_cue), (self.walk_cue, self.talk_cue))
        cleared = parse_document(self.authored(talk_cue=self.talk_cue))
        actor = next(item for item in cleared.actors if item.id == "SpeakerTechnician")
        self.assertEqual((actor.walk_cue, actor.talk_cue), (None, self.talk_cue))

    def test_dangling_actor_routine_is_rejected_as_a_reference_error(self):
        for cue in ("MissingRoutine", self.local_cue):
            with self.subTest(cue=cue), self.assertRaisesRegex(ValueError, cue):
                parse_document(self.authored(walk_cue=cue))
