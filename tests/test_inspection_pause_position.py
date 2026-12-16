"""Contract for inspecting a test interaction before it mutates game state."""
import re
from unittest import TestCase

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_inspection_watches import NativeInspectionWatches
from adventure_studio.scumm_native_inspection import NativeInspectionPoint, bind_inspection_point
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_sequences import _identity
from station_actor_local_value_scenario import PANEL, READBACK, ROOM, seed


class InspectionPausePositionTest(TestCase):
    def setUp(self):
        _, raw = seed()
        self.document = parse_document(raw)
        self.sequence = next(s for s in self.document.interaction_sequences if
                             (s.room, s.hotspot_id, s.verb) == (ROOM, PANEL, "Close"))
        self.room = next(r for r in self.document.rooms if r.name == ROOM)

    def test_move_the_only_prompt_before_mutation_for_single_and_grouped_reads(self):
        inputs = (scummc_room_source(self.room), ROOM,
                  self.document.interaction_sequences, self.document.actors,
                  self.document.costumes, self.room)

        def generate(point=None):
            bound = (bind_inspection_point(self.document, self.document.interaction_sequences, point)
                     if point else None)
            return inject_interaction_sequences(*inputs, inventory_rooms=self.document.rooms,
                                                native_inspection=bound)

        identity = _identity(self.sequence)
        values = (READBACK[0][2], "object-state:Relay")
        for group in (False, True):
            with self.subTest(group=group):
                def selected(pause):
                    if group:
                        return NativeInspectionWatches.from_selection(
                            identity, values, "stationtest1", pause=pause)
                    return NativeInspectionPoint(identity, values[0], "stationtest1", pause=pause)

                early, late = selected("before"), selected("after")
                old, new = generate(late), generate(early)
                # The single prompt moves; its removal leaves the same paired
                # observations and game actions in the same order.
                prompt = re.search(
                    r"(?m)^ +if \(VAR_GUI_COLORS == 0\) dimInt[^\n]*\n"
                    r"(?:[^\n]+\n){7} +sysPrint\([^\n]*Testpunkt:[^\n]*\n", old).group()
                self.assertEqual(new.count(prompt), 1)
                self.assertEqual(old.replace(prompt, ""), new.replace(prompt, ""))
                points = early.points if group else (early,)
                for point in points:
                    before = new.index(f"AS-DIAG {point.marker} before")
                    after = new.index(f"AS-DIAG {point.marker} after")
                    self.assertLess(before, new.index(prompt))
                    self.assertLess(new.index(prompt), after)
                    self.assertGreater(old.index(prompt), old.index(f"AS-DIAG {point.marker} after"))
                self.assertNotIn(prompt, generate())
                self.assertNotIn("AS-DIAG", generate())

    def test_invalid_pause_mode_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "Zeitpunkt"):
            NativeInspectionPoint(_identity(self.sequence), READBACK[0][2], "stationtest1", pause="invalid")
