import json
from unittest import TestCase

from adventure_studio.scumm_costume import costume_source
from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.studio_actors import edit_costume_timeline, set_actor_costume_sound
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from station_costume_sound_cues_scenario import ACTIONS, ACTOR, COSTUME, DIRECTION, SOUNDS, seed


class CostumeSoundAuthoringContractTest(TestCase):
    def test_normal_editor_commands_survive_reopening_without_changing_original_tracks(self):
        story, raw = seed()
        original = parse_document(raw)
        for _, name, _, slot in ACTIONS:
            if slot is not None:
                raw = set_actor_costume_sound(raw, ACTOR, slot, SOUNDS[slot][0])
                raw = edit_costume_timeline(raw, COSTUME, name, DIRECTION, None, "Anhängen", f"SOUND({slot})")
        _, reopened = parse_studio_project(canonical_studio_project(story, raw))
        saved = parse_document(reopened)
        actor = next(a for a in saved.actors if a.id == ACTOR)
        self.assertEqual([(b.slot, b.sound_id) for b in actor.costume_sounds], [(n, a[0]) for n, a in SOUNDS.items()])
        costume = next(c for c in saved.costumes if c.name == COSTUME)
        old = next(c for c in original.costumes if c.name == COSTUME)
        self.assertEqual(costume.animations[:len(old.animations) - 3], old.animations[:-3])
        self.assertIn("Pose0, Pose0, SOUND(8), Pose0", costume_source(costume))
        raw_actor = next(a for a in json.loads(canonical_json(original))["actors"] if a["id"] == ACTOR)
        self.assertNotIn("costume_sounds", raw_actor)
        raw = set_actor_costume_sound(reopened, ACTOR, 1, None)
        self.assertEqual(len(next(a for a in parse_document(raw).actors if a.id == ACTOR).costume_sounds), 1)
        with self.assertRaisesRegex(ValueError, "Spielton"):
            set_actor_costume_sound(reopened, ACTOR, 8, "MissingSound")
