"""One ordinary figure speech behavior, preserving ScummVM's mouth frames."""
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from examples.build_professor import EXAMPLE, author_project
from adventure_studio.scumm_bootstrap import inject_actor_bindings
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_actors import set_actor_talk_cue
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import edit_room_cue_action, remove_room_cue, save_room_cue

ACTOR, ROOM = "SpeakerAssistant", "Office"


def fixture():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    raw, cue = save_room_cue(raw, ROOM, None, "Aussage protokollieren", scope="game")
    raw = edit_room_cue_action(raw, ROOM, cue, "steps", "append", kind="Spielvariable setzen",
                               target_id="var:AssistantSpoke", amount=1)
    return story, raw, cue


class NativeActorTalkBehavior(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _, cls.raw, cls.cue = fixture()

    def source(self, document):
        src = ('room ' + document.rooms[0].name + ';\nroom ResRoom {\n'
               '    cost egoCost = "devil.cost";\n    script setupActors() {\n'
               '        // set VAR_EGO so we can use the *Ego* functions\n    }\n}\n')
        return inject_actor_bindings(src, "// define an actor for our hero\n", document.actors,
                                     document.costumes, tuple(r.name for r in document.rooms),
                                     room_cues=document.room_cues)[0]

    def test_existing_talk_frame_and_existing_routine_share_the_runtime_callback(self):
        raw = set_actor_talk_cue(self.raw, ACTOR, self.cue)
        doc = parse_document(raw)
        self.assertEqual(next(actor.talk_cue for actor in doc.actors if actor.id == ACTOR), self.cue)
        source = self.source(doc)
        self.assertIn(f"setActorTalkScript(ASTalk_{ACTOR});", source)
        script = source.split(f"script ASTalk_{ACTOR}(", 1)[1].split("\n    }", 1)[0]
        self.assertLess(script.index("animateActor(ASTalkActor, ASTalkFrame);"),
                        script.index(f"{ROOM}::ASGlobalCue_{self.cue}();"))
        self.assertNotIn("setActorTalkScript", self.source(parse_document(
            set_actor_talk_cue(raw, ACTOR, None))))
        with self.assertRaisesRegex(ValueError, ACTOR):
            remove_room_cue(raw, ROOM, self.cue)
        with self.assertRaisesRegex(ValueError, "NotARoutine"):
            set_actor_talk_cue(raw, ACTOR, "NotARoutine")

    def test_reserved_chore_values_use_native_talk_role_redirect(self):
        doc = parse_document(set_actor_talk_cue(self.raw, ACTOR, self.cue))
        actor = next(a for a in doc.actors if a.id == ACTOR)
        costume = next(c for c in doc.costumes if c.name == actor.costume)
        modified = replace(costume, animations=(replace(costume.animations[0],name="talk_start",index=248),
                                                replace(costume.animations[0],name="talk_stop",index=252)))
        source = self.source(replace(doc, costumes=tuple(modified if c.name == costume.name else c
                                                        for c in doc.costumes)))
        self.assertIn(f"getActorCostume(ASTalkActor) == {costume.name}Cost && ASTalkFrame == 248", source)
        self.assertIn("animateActor(ASTalkActor, 59);", source)
        self.assertIn("animateActor(ASTalkActor, 60);", source)
