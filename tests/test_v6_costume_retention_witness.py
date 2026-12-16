"""Small test fixture for a costume not yet worn by any actor."""
from pathlib import Path
from tempfile import TemporaryDirectory
import re
import unittest

from PIL import Image, ImageDraw

from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_raw_pcm_voc import encode_raw_pcm
from adventure_studio.studio_actors import create_costume
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import import_room_sound
from calibrate_v6_costume_preload import COSTUME, ROOM, costume_fixture
from test_v6_room_retention_trace import PRESSURE_ALLOCATION, PRESSURE_FINISHED
from test_v6_sound_retention_fixture import PRESSURE, SAMPLES


COSTUME_EVENT = re.compile(r"(?m)^(loadResource|nukeResource)\(Costume,\s*(\d+)\)")


def costume_pressure_fixture(folder):
    """Reuse the two independent silent allocations proved for Station 7 rooms."""
    story, native = costume_fixture(folder)
    for index, name in enumerate(PRESSURE):
        asset = folder / f"{name}.voc"
        asset.write_bytes(encode_raw_pcm(bytes([128 + index]) * SAMPLES).data)
        native = import_room_sound(native, ROOM, name, str(asset))
    return story, native


def costume_priority_fixture(folder):
    story, native = costume_pressure_fixture(folder)
    with Image.open(folder / "maintenance-coat.png") as original:
        cape = original.convert("RGBA")
    ImageDraw.Draw(cape).rectangle((2, 10, 21, 25), fill=(54, 194, 109, 255))
    asset = folder / "practice-cape.png"
    cape.save(asset)
    return story, create_costume(native, str(asset), "PracticeCape", playable=True)


def costume_priority_events(before, pressure, *, marked):
    """Two distinct unopened costumes; only the real release order changes."""
    waves = [m for m in PRESSURE_ALLOCATION.finditer(pressure) if int(m[2]) >= 600_000]
    if len(waves) != 1 or PRESSURE_FINISHED not in pressure[waves[0].end():]:
        raise AssertionError("Expected one completed, real pressure wave")
    if "triggerSound #" in pressure:
        raise AssertionError("Pressure must stay silent")
    wave, = waves
    pre = pressure[:wave.start()]
    candidates = [int(m[2]) for m in COSTUME_EVENT.finditer(pre) if m[1] == "loadResource"]
    if len(candidates) != 2 or len(set(candidates)) != 2:
        raise AssertionError("Expected two independent physically loaded costumes")
    if {int(m[2]) for m in COSTUME_EVENT.finditer(before)}.intersection(candidates):
        raise AssertionError("A costume was used before this action")
    if any(m[1] == "nukeResource" and int(m[2]) in candidates for m in COSTUME_EVENT.finditer(pre)):
        raise AssertionError("A costume was discarded before pressure")
    during = pressure[wave.end():pressure.index(PRESSURE_FINISHED, wave.end())]
    order = [int(m[2]) for m in COSTUME_EVENT.finditer(during)
             if m[1] == "nukeResource" and int(m[2]) in candidates]
    if order != (candidates[::-1] if marked else candidates):
        raise AssertionError(f"Unexpected physical costume release order: {order} for {candidates}")
    return {"preloaded": candidates, "eviction_order": order}


def costume_retention_events(before, pressure, wardrobe, costume_id, *, protected):
    """Classify physical eviction only, before any actor puts the coat on."""
    def events(log):
        return [m[1] for m in COSTUME_EVENT.finditer(log) if int(m[2]) == costume_id]

    if events(before):
        raise AssertionError("The costume already loaded before the preparation")
    waves = [m for m in PRESSURE_ALLOCATION.finditer(pressure) if int(m[2]) >= 600_000]
    if len(waves) != 2 or waves[0][1] == waves[1][1]:
        raise AssertionError("Two distinct real pressure allocations are required")
    if "triggerSound #" in pressure:
        raise AssertionError("The pressure fixtures must not be played")
    first, second = waves
    stop_one = pressure.find(PRESSURE_FINISHED, first.end(), second.start())
    stop_two = pressure.find(PRESSURE_FINISHED, second.end())
    if min(stop_one, stop_two) < 0:
        raise AssertionError("Both pressure waves must complete")
    observed = {
        "prepared": events(pressure[:first.start()]),
        "first": events(pressure[first.start():stop_one]),
        "released_before_pressure": events(pressure[stop_one:second.start()]),
        "second": events(pressure[second.start():stop_two]),
        "before_wardrobe": events(pressure[stop_two:]),
        "wardrobe": events(wardrobe),
    }
    wanted_wave = ["nukeResource"]
    expected = {
        "prepared": ["loadResource"],
        "first": [] if protected else wanted_wave,
        "released_before_pressure": [],
        "second": wanted_wave if protected else [],
        "before_wardrobe": [],
        "wardrobe": ["loadResource"],
    }
    if observed != expected:
        raise AssertionError(f"Costume {costume_id}: observed {observed}; expected {expected}")
    return observed


class V6CostumeRetentionWitnessTest(unittest.TestCase):
    def test_control_fixture_keeps_original_actors_and_two_distinct_real_vocs(self):
        with TemporaryDirectory() as work:
            folder = Path(work)
            story, raw = costume_pressure_fixture(folder)
            _, reopened = parse_studio_project(canonical_studio_project(story, raw))
        doc = parse_document(reopened)
        self.assertIn(COSTUME, {costume.name for costume in doc.costumes})
        self.assertNotIn(COSTUME, {actor.costume for actor in doc.actors} | {doc.ego_costume})
        vocs = {sound.id: sound.voc for sound in doc.sound_assets if sound.room == ROOM and sound.id in PRESSURE}
        self.assertEqual(set(vocs), set(PRESSURE))
        self.assertNotEqual(vocs[PRESSURE[0]], vocs[PRESSURE[1]])
        for data in vocs.values():
            self.assertEqual(int.from_bytes(data[27:30], "little") - 2, SAMPLES)

    def test_physical_eviction_and_reload_must_happen_in_the_claimed_windows(self):
        load = "loadResource(Costume,9)\n"
        nuke = "nukeResource(Costume,9)\n"
        room_noise = "nukeResource(Room,9)\n"
        wave_one = "_res->createResource(Sound,15,600042)\n"
        wave_two = "_res->createResource(Sound,16,600042)\n"
        end = "Expired resources, mem 100000 -> 50000\n"
        unprotected = load + wave_one + room_noise + nuke + end + wave_two + end
        protected = load + wave_one + end + wave_two + nuke + end
        self.assertEqual(costume_retention_events("", unprotected, load, 9, protected=False)["first"], ["nukeResource"])
        self.assertEqual(costume_retention_events("", protected, load, 9, protected=True)["second"], ["nukeResource"])
        for bad in (load + wave_one + end + nuke + wave_two + end,
                    protected.replace("nukeResource(Costume,9)", room_noise),
                    protected + "triggerSound #16\n"):
            with self.subTest(bad=bad), self.assertRaises(AssertionError):
                costume_retention_events("", bad, load, 9, protected=True)
        with self.assertRaises(AssertionError):
            costume_retention_events("", protected, "ensureResourceLoaded(Costume,9)\n", 9, protected=True)
        with self.assertRaises(AssertionError):
            costume_retention_events(load, protected, load, 9, protected=True)


    def test_priority_fixture_uses_two_unworn_outfits_and_demands_a_real_order_change(self):
        with TemporaryDirectory() as work:
            _, raw = costume_priority_fixture(Path(work))
        doc = parse_document(raw)
        candidates = {"PracticeCape", COSTUME}
        self.assertTrue(candidates <= {costume.name for costume in doc.costumes})
        self.assertTrue(candidates.isdisjoint({actor.costume for actor in doc.actors} | {doc.ego_costume}))
        before = "loadResource(Costume,1)\n"
        load = "loadResource(Costume,5)\nloadResource(Costume,6)\n"
        wave = "_res->createResource(Sound,15,600042)\n"
        end = "Expired resources, mem 100000 -> 50000\n"
        evictions = ["nukeResource(Costume,5)\n", "nukeResource(Costume,6)\n"]
        for marked in (False, True):
            raw_trace = load + wave + "".join(evictions[::-1] if marked else evictions) + end
            self.assertEqual(costume_priority_events(before, raw_trace, marked=marked)["eviction_order"],
                             [6, 5] if marked else [5, 6])
        with self.assertRaises(AssertionError):
            costume_priority_events(before, load + evictions[1] + wave + evictions[0] + end, marked=True)
        with self.assertRaises(AssertionError):
            costume_priority_events(before, load + wave + "".join(evictions) + end, marked=True)
