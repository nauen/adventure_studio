"""Normal interactions can react to a named native actor animation."""
from pathlib import Path
import tempfile
import unittest

from examples.build_station import EXAMPLE, author_project
from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    append_sequence_step, sequence_choices, sequence_condition_form, set_sequence_condition,
)

ACTOR, COSTUME = "SpeakerTechnician", "StationTechnicianCostume"
PANEL = ("Service", "StatusPanel", "Close")
KEY, CONDITION = "|".join(PANEL), f"native:actor-current-animation:{ACTOR}:{COSTUME}:gesture"


class ActorAnimationConditionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as work:
            cls.story, cls.original = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))

    def test_complementary_condition_is_kept_and_uses_the_named_costume_slot(self):
        raw = self.original
        for want, color in ((1, "#fa3060"), (0, "#30faf0")):
            raw = append_sequence_step(raw, *PANEL, "Raumfarbe setzen", None, None, None, 12, subtitle=color)
            raw = set_sequence_condition(raw, KEY, CONDITION, want)
        story, reloaded = parse_studio_project(canonical_studio_project(self.story, raw))
        self.assertEqual(story, self.story)
        doc = parse_document(reloaded)
        forms = [sequence_condition_form(doc, identity)[:2]
                 for _, identity in sequence_choices(reloaded) if identity.startswith(KEY + "|")]
        self.assertCountEqual(forms, [(CONDITION, 1), (CONDITION, 0)])
        service = next(room for room in doc.rooms if room.name == PANEL[0])
        source = inject_interaction_sequences(
            scummc_room_source(service), service.name, doc.interaction_sequences,
            doc.actors, doc.costumes, service, (*doc.sound_assets, *doc.device_sound_assets),
            inventory_rooms=doc.rooms)
        self.assertIn(f"getActorRoom({ACTOR}) == VAR_ROOM", source)
        self.assertIn(f"getActorCostume({ACTOR}) == ResRoom::{COSTUME}Cost", source)
        self.assertIn(f"getActorFrame({ACTOR}) == 24", source)
        self.assertNotIn(f"getActorAnimCounter1({ACTOR})", source)

        # A predicate alone must make the runtime costume symbol linkable;
        # the test scene never selects or preloads that costume in a step.
        from adventure_studio.scumm_toolchain import _runtime_costumes
        self.assertIn(COSTUME, _runtime_costumes(doc))
