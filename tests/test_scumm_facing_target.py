"""Normal Studio facing choices and ordered native turn dispatch."""
import unittest

from adventure_studio.scumm_assets import destination_fixture, scrolling_fixture
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_costume_probe import gesture_fixture
from adventure_studio.scumm_project import ActorAsset, DelayStep, GameDocument, MoveActorStep, canonical_json, parse_document
from adventure_studio.scumm_walk_target import FACE_OBJECT_KIND, FACE_ACTOR_KIND, FaceActorTargetStep
from adventure_studio.studio_sequences import append_sequence_step, sequence_step_fields, set_sequence_skippable


class FaceTargetTest(unittest.TestCase):
    def setUp(self):
        self.actors = (ActorAsset("Companion", "NativeGesture", "Harbor", 200, 100),
                       ActorAsset("Guide", "NativeGesture", "Harbor", 300, 100))
        self.rooms = (scrolling_fixture(), destination_fixture())
        self.costumes = (gesture_fixture(),)
        self.raw = canonical_json(GameDocument("Facing", self.rooms, self.costumes, self.actors))

    def test_roundtrip_does_not_replace_named_targets_with_cardinal_directions(self):
        raw = self.raw
        for kind, target in ((FACE_OBJECT_KIND, "Door"), (FACE_ACTOR_KIND, "Guide")):
            raw = append_sequence_step(raw, "Harbor", "Key", "Close", kind,
                                       "Companion", None, target, None)
        doc = parse_document(raw)
        self.assertEqual(doc.interaction_sequences[0].steps, (
            FaceActorTargetStep("Companion", "object", "Door"),
            FaceActorTargetStep("Companion", "actor", "Guide"),
        ))
        for index, (kind, target) in enumerate(((FACE_OBJECT_KIND, "Door"), (FACE_ACTOR_KIND, "Guide"))):
            self.assertEqual(sequence_step_fields(raw, "Harbor|Key|Close", index)[:4],
                             (kind, "Companion", None, target))
        with self.assertRaises(ValueError):
            append_sequence_step(raw, "Harbor", "Key", "Close", FACE_ACTOR_KIND,
                                 "Companion", None, "Companion", None)

    def test_escape_resumes_wait_without_resampling_other_figure(self):
        raw = append_sequence_step(self.raw, "Harbor", "Key", "Close", "Warten",
                                   None, None, None, 2)
        raw = append_sequence_step(raw, "Harbor", "Key", "Close", FACE_ACTOR_KIND,
                                   "Companion", None, "Guide", None)
        raw = append_sequence_step(raw, "Harbor", "Key", "Close", "Actor versetzen",
                                   "Guide", None, None, None, 470, 100)
        doc = parse_document(set_sequence_skippable(raw, "Harbor|Key|Close", True))
        self.assertEqual(doc.interaction_sequences[0].steps, (
            DelayStep(2), FaceActorTargetStep("Companion", "actor", "Guide"), MoveActorStep("Guide", 470, 100)))
        source = ("room Harbor {\n    object Key {\n"
                  "        verb(int vrb, int objA, int objB) {\n"
                  "        }\n    }\n    local script entry() {\n    }\n}\n")
        normal, skipped = inject_interaction_sequences(source, "Harbor",
                    doc.interaction_sequences, self.actors, self.costumes).split("} override {")
        operations = ("actorFace(Companion, Guide)", "waitForTurn(Companion)", "putActorAt(Guide, 470, 100")
        for path in (normal, skipped):
            indices = [path.index(op) for op in operations]
            self.assertEqual(indices, sorted(indices))
        self.assertRegex(normal, r"actorFace\(Companion, Guide\);\s*\}\s*ASCommittedSteps = 1;")
        self.assertRegex(skipped, r"if \(ASCommittedSteps < 1\) \{\s+if .+\{\s+actorFace\(Companion, Guide\);")
        self.assertRegex(skipped, r"if \(ASCommittedSteps < 2\) \{\s+if .+\{\s+waitForTurn\(Companion\);")
