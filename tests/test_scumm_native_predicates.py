import json
from pathlib import Path
import unittest

from adventure_studio.scumm_native_predicates import (
    NATIVE_PREDICATES, NativePredicate, native_predicate_source,
)


class NativePredicateTest(unittest.TestCase):
    def test_selected_symbols_resolve_in_the_typed_room_context(self):
        scope={"sound":{"EvacuationSignal"},"actor":{"SpeakerPilot"}}
        self.assertEqual(native_predicate_source(NativePredicate("sound-playing","EvacuationSignal",True),scope),
                         "isSoundRunning(EvacuationSignal) != 0")
        self.assertEqual(native_predicate_source(NativePredicate("sound-playing","EvacuationSignal",False),scope),
                         "isSoundRunning(EvacuationSignal) == 0")
        self.assertEqual(native_predicate_source(NativePredicate("actor-in-current-room","SpeakerPilot",True),scope),
                         "getActorRoom(SpeakerPilot) == VAR_ROOM")
        for kind,name,want in (("actor-in-current-room","EvacuationSignal",True),
                               ("sound-playing","OtherRoomSound",True),
                               ("sound-playing","EvacuationSignal",1),
                               ("room", "SpeakerPilot",True),
                               ("sound-playing","EvacuationSignal); stopMusic();",True)):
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
