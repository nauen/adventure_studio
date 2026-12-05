from pathlib import Path
import tempfile
import unittest

from examples.build_station import EXAMPLE, author_project
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project
from station_actor_direction_artwork import COSTUME, DIRECTION_COLOR, model_only_direction_costume


class StationDirectionArtworkTest(unittest.TestCase):
    def test_import_only_changes_the_declared_directional_animation(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            _, original = parse_studio_project(author_project(EXAMPLE.read_text(), folder))
            updated = model_only_direction_costume(original, folder / "poses")
        old, new = map(parse_document, (original, updated))
        self.assertEqual((old.rooms, old.actors, old.interaction_sequences),
                         (new.rooms, new.actors, new.interaction_sequences))
        old_costume, new_costume = (next(c for c in doc.costumes if c.name == COSTUME) for doc in (old,new))
        self.assertEqual(old_costume.frames, new_costume.frames[:len(old_costume.frames)])
        for frame in new_costume.frames[len(old_costume.frames):]:
            direction = frame.id[-1]
            self.assertEqual(sum(new_costume.palette[new_costume.palette_first+i] == DIRECTION_COLOR[direction]
                                 for i in frame.pixels if i), 16)
            self.assertEqual((frame.offset_x,frame.offset_y),
                             (old_costume.frames[0].offset_x,old_costume.frames[0].offset_y))
        for animation in new_costume.animations:
            if animation.name in ("init","stand"):
                self.assertEqual({d.direction:d.commands for d in animation.directions},
                                 {**{d:(f"RobotFacing{d}",) for d in DIRECTION_COLOR}, "S":("Pose0",)})
            else:
                self.assertIn(animation, old_costume.animations)
