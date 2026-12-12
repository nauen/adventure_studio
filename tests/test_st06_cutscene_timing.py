import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.studio_cutscene_timing import cutscene_timing
from adventure_studio.studio_project import parse_studio_project
from check_station_timeline_contract import _evacuation
from examples.build_station import EXAMPLE, author_project


class CutsceneTiming(unittest.TestCase):
    def test_existing_station_cut_tracks_fixed_delay_and_distinct_native_wait_gates(self):
        with TemporaryDirectory() as work:
            _, native = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        actions = _evacuation(json.loads(native))["steps"]
        moments = cutscene_timing(actions)
        self.assertEqual([x.step_index for x in moments], list(range(len(actions))))
        walk = moments[3]
        signal = moments[1]
        self.assertEqual((signal.epoch, signal.offset), (walk.epoch, walk.offset))
        self.assertEqual((signal.track, walk.track), ("Ton und Musik", "Figuren"))
        self.assertEqual(moments[4].duration, 3)
        self.assertEqual((moments[6].offset, moments[6].waits_for), (3, "wait_actor"))
        self.assertIsNone(moments[6].duration)
        self.assertEqual((moments[7].epoch, moments[7].offset), (1, 0))
        self.assertEqual(moments[8].waits_for, "wait_camera")
        self.assertIsNone(moments[8].duration)
        self.assertEqual((moments[9].epoch, moments[9].offset), (2, 0))
        self.assertEqual(moments[11].duration, 6)
        self.assertEqual((moments[12].epoch, moments[12].offset), (2, 6))

    def test_decimal_waits_are_not_rounded_and_event_search_has_no_duration(self):
        a,b,c = cutscene_timing([{"type": "delay_seconds", "seconds": .125},
                                  {"type": "wait_actor"}, {"type": "animate_actor"}])
        self.assertEqual(str(b.offset), "0.125")
        self.assertEqual((b.duration, c.epoch, c.offset), (None, 1, 0))
