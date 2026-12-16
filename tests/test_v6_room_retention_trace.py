"""Contract for the targeted stock ScummVM room-retention witness.

The input slices are bounded by actual status-panel and door clicks.
Synthetic lines here test the classifier, not ScummVM or the feature.
"""
import re
import unittest


ROOM_EVENT = re.compile(r"(?m)^(loadResource|nukeResource)\(Room,\s*(\d+)\)")
PRESSURE_ALLOCATION = re.compile(r"_res->createResource\(Sound,\s*(\d+),\s*(\d+)\)")
PRESSURE_FINISHED = "Expired resources, mem"


def room_retention_events(before_door, at_door, target, *, protected, resource="Room"):
    resource_event = (ROOM_EVENT if resource == "Room" else
                      re.compile(rf"(?m)^(loadResource|nukeResource)\({re.escape(resource)},\s*(\d+)\)"))
    allocations = [(event, int(event[1]), int(event[2]))
                   for event in PRESSURE_ALLOCATION.finditer(before_door) if int(event[2]) >= 600_000]
    if len(allocations) != 2 or allocations[0][1] == allocations[1][1]:
        raise AssertionError("Expected two distinct real pressure allocations")
    first, second = (row[0] for row in allocations)
    first_end = before_door.find(PRESSURE_FINISHED, first.end(), second.start())
    second_end = before_door.find(PRESSURE_FINISHED, second.end())
    if min(first_end, second_end) < 0:
        raise AssertionError("Both pressure waves must finish")
    if "triggerSound #" in before_door:
        raise AssertionError("The pressure fixtures must not be played")

    def events(segment):
        return [event[1] for event in resource_event.finditer(segment) if int(event[2]) == target]

    observed = {
        "prepared": events(before_door[:first.start()]),
        "first_wave": events(before_door[first.start():first_end]),
        "between_waves": events(before_door[first_end:second.start()]),
        "second_wave": events(before_door[second.start():second_end]),
        "before_door": events(before_door[second_end:]),
        "entered": events(at_door),
    }
    wanted_wave = ["nukeResource"]
    expected = {
        "prepared": ["loadResource"],
        "first_wave": [] if protected else wanted_wave,
        "between_waves": [],
        "second_wave": wanted_wave if protected else [],
        "before_door": [],
        "entered": ["loadResource"],
    }
    if observed != expected:
        raise AssertionError(f"{resource} {target}: observed {observed}; expected {expected}")
    return observed | {"pressure_ids": [row[1] for row in allocations],
                       "pressure_bytes": [row[2] for row in allocations]}


class V6RoomRetentionTraceTest(unittest.TestCase):
    prep = "loadResource(Room,1)\n"
    evict = "nukeResource(Room,1)\n"
    unrelated = "nukeResource(Room,4)\n"
    wave_finish = "Expired resources, mem 620042\n"

    def segment(self, first="", between="", second="", after=""):
        return (self.prep + "_res->createResource(Sound,15,600042)\n" + self.unrelated +
                first + self.wave_finish + between +
                "_res->createResource(Sound,16,600042)\n" + second + self.wave_finish + after)

    def test_roundtrip_requires_physical_room_reload_after_the_door(self):
        for protected in (False, True):
            with self.subTest(protected=protected):
                log = self.segment(first="" if protected else self.evict, second=self.evict if protected else "")
                report = room_retention_events(log, self.prep, 1, protected=protected)
                self.assertEqual(report["pressure_ids"], [15, 16])
                self.assertEqual(report["entered"], ["loadResource"])
                with self.assertRaisesRegex(AssertionError, "entered"):
                    room_retention_events(log, "ensureResourceLoaded(Room,1)\n", 1, protected=protected)

    def test_unlock_is_not_physical_eviction_and_first_wave_cannot_drop_locked_room(self):
        for bad in (self.segment(first=self.evict), self.segment(between=self.evict)):
            with self.subTest(bad=bad), self.assertRaisesRegex(AssertionError, "expected"):
                room_retention_events(bad, self.prep, 1, protected=True)

    def test_pressure_must_be_real_distinct_completed_and_silent(self):
        log = self.segment(first=self.evict)
        for bad in (log.replace("Sound,16", "Sound,15"), log[:log.rfind(self.wave_finish)],
                    log.replace("600042", "3021"), log + "triggerSound #16\n"):
            with self.subTest(bad=bad), self.assertRaises(AssertionError):
                room_retention_events(bad, self.prep, 1, protected=False)
