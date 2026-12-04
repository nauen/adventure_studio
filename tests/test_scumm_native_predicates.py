import json
from pathlib import Path
import unittest

from adventure_studio.scumm_native_predicates import (
    NATIVE_PREDICATES, NativePredicate, native_predicate_source,
)


class NativePredicateTest(unittest.TestCase):
    def test_selected_symbols_resolve_in_the_typed_room_context(self):
        scope={"sound":{"EvacuationSignal"},"actor":{"SpeakerPilot"}}
        self.assertEqual(native_predicate_source(NativePredicate("sound-active","EvacuationSignal",True),scope),
                         "isSoundRunning(EvacuationSignal) != 0")
        self.assertEqual(native_predicate_source(NativePredicate("sound-active","EvacuationSignal",False),scope),
                         "isSoundRunning(EvacuationSignal) == 0")
        self.assertEqual(native_predicate_source(NativePredicate("actor-in-current-room","SpeakerPilot",True),scope),
                         "getActorRoom(SpeakerPilot) == VAR_ROOM")
        for kind,name,want in (("actor-in-current-room","EvacuationSignal",True),
                               ("sound-active","OtherRoomSound",True),
                               ("sound-active","EvacuationSignal",1),
                               ("room", "SpeakerPilot",True),
                               ("sound-active","EvacuationSignal); stopMusic();",True)):
            with self.subTest(kind=kind,subject=name,want=want),self.assertRaises(ValueError):
                native_predicate_source(NativePredicate(kind,name,want),scope)

    def test_builtins_match_first_named_entry_in_pinned_classic_v6_inventory(self):
        surface=Path(__file__).resolve().parents[1]/"docs/scumm-v6-reference/scummc-surface.json"
        if not surface.is_file():
            surface=Path("docs/scumm-v6-reference/scummc-surface.json")
        tables=json.loads(surface.read_text())["builtin_tables"]
        entries=tables["scc_func_v6_v7"]+tables["scc_func_v6_only"]
        for spec in NATIVE_PREDICATES.values():
            with self.subTest(builtin=spec.builtin):
                first=next(row for row in entries if row["name"]==spec.builtin)
                self.assertEqual((first["opcode"],first["declared_args"]),(spec.opcode,1))

    def test_existing_station_uses_free_verbs_without_replacing_evacuation(self):
        from tempfile import TemporaryDirectory
        from examples.build_station import EXAMPLE, author_project
        from station_live_predicate_fixture import SOUND, station_live_predicate_fixture

        with TemporaryDirectory() as work:
            snapshot=author_project(EXAMPLE.read_text(),Path(work))
        _,_,positive,negative=station_live_predicate_fixture(snapshot)
        self.assertEqual(positive,f"isSoundRunning({SOUND}) != 0")
        self.assertEqual(negative,f"isSoundRunning({SOUND}) == 0")

    def test_only_complementary_cases_on_the_same_native_reference_are_disjoint(self):
        from adventure_studio.scumm_native_predicates import disjoint_native_predicates

        active=NativePredicate("sound-active","EvacuationSignal",True)
        silent=NativePredicate("sound-active","EvacuationSignal",False)
        other_silent=NativePredicate("sound-active","OtherSignal",False)
        actor_elsewhere=NativePredicate("actor-in-current-room","SpeakerPilot",False)
        self.assertTrue(disjoint_native_predicates(active,silent))
        self.assertTrue(disjoint_native_predicates(silent,active))
        self.assertFalse(disjoint_native_predicates(active,active))
        self.assertFalse(disjoint_native_predicates(active,other_silent))
        self.assertFalse(disjoint_native_predicates(active,actor_elsewhere))

    def test_source_trial_keeps_symbol_guards_on_the_exact_existing_objects(self):
        from tempfile import TemporaryDirectory
        from examples.build_station import EXAMPLE, author_project
        from station_live_predicate_source_fixture import station_trial_source

        with TemporaryDirectory() as work:
            snapshot=author_project(EXAMPLE.read_text(),Path(work))
        trial=station_trial_source(snapshot)
        self.assertIn("case Pull:\n            startSound(EvacuationSignal);",trial)
        self.assertIn("if (isSoundRunning(EvacuationSignal) != 0) setObjectState(WindowPanel,2);",trial)
        self.assertIn("if (isSoundRunning(EvacuationSignal) == 0) setObjectState(WindowPanel,1);",trial)
        self.assertEqual(trial.count("case Pull:"),2)
