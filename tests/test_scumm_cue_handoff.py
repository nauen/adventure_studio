from dataclasses import dataclass
from unittest import TestCase

from adventure_studio.scumm_cue_handoff import cue_handoff_targets, emit_cue_handoff, validate_cue_handoffs
from adventure_studio.scumm_project import DelayStep


@dataclass(frozen=True)
class Cue:
    id: str
    room: str = "Service"
    scope: str = "room"
    handoff_to: str | None = None
    steps: tuple = ()
    native_start_flags: int = 0

    @property
    def label(self):
        return self.id


class CueHandoff(TestCase):
    def test_local_references_are_resolved_in_the_source_room(self):
        source = Cue("Inspect", handoff_to="Result")
        local = Cue("Result")
        elsewhere = Cue("Result", room="Control")
        named = Cue("Independent", room="Control", scope="game")
        self.assertEqual(cue_handoff_targets(source, (local, elsewhere, named)), (local, named))
        self.assertEqual(cue_handoff_targets(named, (local, elsewhere, named)), (named,))
        validate_cue_handoffs((source, local, elsewhere, named))
        with self.assertRaisesRegex(ValueError, "erreichbaren"):
            validate_cue_handoffs((source, elsewhere, named))

    def test_reject_only_cycles_without_a_native_yield(self):
        with self.assertRaisesRegex(ValueError, "Schleife"):
            validate_cue_handoffs((Cue("Start", handoff_to="Start"),))
        with self.assertRaisesRegex(ValueError, "Schleife"):
            validate_cue_handoffs((Cue("A", handoff_to="B"), Cue("B", handoff_to="A")))
        validate_cue_handoffs((Cue("A", handoff_to="B", steps=(DelayStep(1),)), Cue("B", handoff_to="A")))
        validate_cue_handoffs((Cue("A", handoff_to="B"), Cue("B", handoff_to="C"), Cue("C")))

    def test_transfer_keeps_native_flags_and_captured_values(self):
        self.assertEqual(emit_cue_handoff(Cue("A", native_start_flags=3), "Control::Target",
                                          ("ASGameVar_Signal",), "    "),
                         "    jumpToScript(3,Control::Target,[ASGameVar_Signal]);\n")
