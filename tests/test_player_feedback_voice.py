"""One basic-function test per ordinary voiced feedback path, no parameter matrix."""
from dataclasses import replace
import unittest

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.story import Chapter, Scene, Item, Puzzle, Story
from adventure_studio.story_document import canonical_story_json
from adventure_studio.studio_service import change_puzzle
from adventure_studio.studio_sequences import author_object_feedback, compose_story_project
from adventure_studio.studio_role_voices import (
    apply_role_voice, prepare_role_voice, role_plan, voice_targets,
)


class VoicedPlayerFeedbackTest(unittest.TestCase):
    def test_role_feedback_preview_adopt_native_and_stale_sources(self):
        story = Story(
            (Chapter("Chapter","Chapter","A chapter"),),
            (Scene("Hall","Chapter","Hall","A room"), Scene("Lab","Chapter","Lab","Laboratory")),
            (), (Item("Badge","Badge","A badge","Hall"), Item("Key","Key","Reward","Lab")),
            (Puzzle("Access","Access granted","Hall",("Badge",),opens_scene_id="Lab"),
             Puzzle("Goal","Solved","Lab",("Key",))), "Hall","Goal",
        )
        source = canonical_story_json(story)
        raw = compose_story_project(source)
        raw = author_object_feedback(raw,"Hall","Badge","Picked up the badge.","Not the badge.")
        raw = author_object_feedback(raw,"Hall","DoorRouteAccess",None,"The door needs a badge.")
        self.assertNotIn("room.hall.object.badge.pickup",{t.id for t in voice_targets(raw)})
        rows = role_plan(raw,"Ego",False,include_feedback=True)
        ids = {row[0] for row in rows}
        self.assertTrue({"room.hall.object.badge.description","room.hall.object.badge.pickup",
                         "room.hall.object.badge.use_miss","room.hall.object.doorrouteaccess.use_miss",
                         "room.hall.use.0.response"} <= ids)
        self.assertNotIn("room.hall.object.doorrouteaccess.locked",ids)
        synthesize = lambda text: (bytes(range(256))*6)
        preview = prepare_role_voice(raw,"Ego",False,rows,synthesize,include_feedback=True)
        with self.assertRaisesRegex(ValueError,"Projekt, Rolle"):
            apply_role_voice(raw,"Ego",False,rows,preview)
        voiced = apply_role_voice(raw,"Ego",False,rows,preview,include_feedback=True)
        doc = parse_document(voiced)
        self.assertEqual(role_plan(voiced,"Ego",False,include_feedback=True),[])
        cues = {c.line_id:c for c in doc.dialogue_voice_cues}
        self.assertEqual(ids,set(cues))
        hall = next(r for r in doc.rooms if r.name=="Hall")
        code = scummc_room_source(hall,dialogue_voice_cues=tuple(c for c in doc.dialogue_voice_cues
                                                               if c.line_id.startswith("room.hall.")))
        for key in ("room.hall.object.badge.description","room.hall.object.badge.pickup",
                    "room.hall.object.badge.use_miss","room.hall.object.doorrouteaccess.use_miss",
                    "room.hall.use.0.response"):
            cue = cues[key]
            self.assertIn(f'startSound({cue.sound_id});',code)
            self.assertIn(f'egoSay("{cue.source_text}");',code)
            self.assertIn(f'stopSound({cue.sound_id});',code)
        walk = code[code.index("        case WalkTo:"):]
        self.assertIn('egoSay("The door needs a badge.");',walk)
        # Native edits retain every other recording and offer only the changed one.
        changed = author_object_feedback(voiced,"Hall","Badge","The new badge.", "Not the badge.")
        self.assertEqual([r[0] for r in role_plan(changed,"Ego",False,include_feedback=True)],
                         ["room.hall.object.badge.pickup"])
        new_doc = parse_document(changed)
        self.assertEqual(new_doc.sound_assets,doc.sound_assets)
        self.assertEqual(set(c.line_id for c in new_doc.dialogue_voice_cues),
                         ids-{"room.hall.object.badge.pickup"})
        updated = change_puzzle(source,"Access","A new grant",("Badge",),"Access","Needs a badge").story_json
        edited = parse_document(compose_story_project(updated,voiced))
        self.assertNotIn("room.hall.use.0.response",{c.line_id for c in edited.dialogue_voice_cues})
        self.assertIn("room.hall.object.badge.description",{c.line_id for c in edited.dialogue_voice_cues})


if __name__=="__main__":
    unittest.main()
