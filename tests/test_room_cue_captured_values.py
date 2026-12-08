"""Named cues keep the game values they read at the instant they start."""
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    ROOM_CUE_START, append_sequence_step, edit_room_cue_action, save_room_cue,
)
from examples.build_station import EXAMPLE, author_project

CAPTURE = "Spielwert vom Ablaufstart übernehmen"


class RoomCueCapturedValuesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as work:
            cls.story, cls.original = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))

    def test_selected_cue_captures_distinct_inputs_once_and_reopens(self):
        raw, cue = save_room_cue(self.original, "Service", None, "Wartungsabfrage")
        raw = edit_room_cue_action(raw, "Service", cue, "steps", "append", kind="Warten", amount=4)
        for source, target in (("ProbeInput", "ProbeResult"), ("ProbeOther", "ProbeOtherResult"),
                               ("ProbeInput", "ProbeAgain")):
            raw = edit_room_cue_action(raw, "Service", cue, "steps", "append", kind=CAPTURE,
                                       source="var:" + source, target_id="var:" + target)
        for verb, level in (("Pull", 7), ("Open", 41)):
            raw = append_sequence_step(raw, "Service", "StatusPanel", verb, "Spielvariable setzen",
                                       None, None, "var:ProbeInput", level)
            raw = append_sequence_step(raw, "Service", "StatusPanel", verb, ROOM_CUE_START,
                                       None, None, cue, None)
        _, reopened = parse_studio_project(canonical_studio_project(self.story, raw))
        self.assertEqual(raw, reopened)
        doc = parse_document(reopened)
        room = next(item for item in doc.rooms if item.name == "Service")
        source = inject_interaction_sequences(scummc_room_source(room), room.name,
                                              doc.interaction_sequences, doc.actors, doc.costumes,
                                              room, doc.sound_assets, room_cues=doc.room_cues)
        self.assertIn("local script ASRoomCue0(int ASCueInput0,int ASCueInput1)", source)
        self.assertIn("delaySeconds(4);\n        ASGameVar_ProbeResult = ASCueInput0;", source)
        self.assertIn("ASGameVar_ProbeOtherResult = ASCueInput1;", source)
        self.assertIn("ASGameVar_ProbeAgain = ASCueInput0;", source)
        self.assertEqual(source.count(
            "if (!isScriptRunning(ASRoomCue0)) ASRoomCue0(ASGameVar_ProbeInput,ASGameVar_ProbeOther);"), 2)

    def test_capture_is_not_available_without_a_running_cue_frame(self):
        raw, cue = save_room_cue(self.original, "Service", None, "Wartungsabfrage")
        with self.assertRaisesRegex(ValueError, "beim Stoppen"):
            edit_room_cue_action(raw, "Service", cue, "on_cancel", "append", kind=CAPTURE,
                                 source="var:ProbeInput", target_id="var:ProbeResult")
        with self.assertRaisesRegex(ValueError, "Hintergrundablauf"):
            append_sequence_step(raw, "Service", "StatusPanel", "Pull", CAPTURE,
                                 "var:ProbeInput", None, "var:ProbeResult", None)

    def test_automatic_cues_use_current_inputs_without_new_shared_state(self):
        from adventure_studio.scumm_bootstrap import inject_game_start_cues, retarget_upstream_bootstrap
        from adventure_studio.scumm_project import game_variable_symbol, global_cue_symbol, room_cue_inputs
        from test_game_start_room_cue import BOOTSTRAP

        for mode in ("entry", "exit", "game"):
            with self.subTest(mode=mode):
                raw, cue_id = save_room_cue(self.original, "Service", None, "Wartungsabfrage",
                                            scope="room" if mode == "entry" else "game",
                                            **{"start_on_" + mode: True})
                raw = edit_room_cue_action(raw, "Service", cue_id, "steps", "append", kind=CAPTURE,
                                           source="var:ProbeInput", target_id="var:ProbeResult")
                doc = parse_document(raw)
                cue, = doc.room_cues
                arguments = tuple(map(game_variable_symbol, room_cue_inputs(cue)))
                room = next(item for item in doc.rooms if item.name == "Service")
                source = inject_interaction_sequences(scummc_room_source(room), room.name,
                                                      doc.interaction_sequences, doc.actors, doc.costumes, room,
                                                      doc.sound_assets, room_cues=doc.room_cues)
                if mode == "game":
                    startup = retarget_upstream_bootstrap(BOOTSTRAP, "Control")
                    emitted = inject_game_start_cues(startup, "Control", ((global_cue_symbol(cue), arguments, cue.continue_during_scene),))
                    self.assertIn(f"{global_cue_symbol(cue)}(ASGameVar_ProbeInput);", emitted)
                    self.assertLess(emitted.index("startRoom(Control);"),
                                    emitted.index("(ASGameVar_ProbeInput);"))
                else:
                    section = source.split(f"local script {mode}()")[1]
                    native = "ASRoomCue0" if mode == "entry" else global_cue_symbol(cue)
                    self.assertIn(f"{native}(ASGameVar_ProbeInput);", section)

    def test_compiler_input_boundary_counts_distinct_sources_not_actions(self):
        from dataclasses import replace
        from adventure_studio.scumm_project import SetGameVariableStep, canonical_json, room_cue_inputs

        raw, _ = save_room_cue(self.original, "Service", None, "Wartungsabfrage")
        doc = parse_document(raw)
        cue, = doc.room_cues
        steps = tuple(SetGameVariableStep("ProbeResult", f"Probe{i}", capture_at_cue_start=True)
                      for i in range(16))
        full = replace(doc, room_cues=(replace(cue, steps=(*steps, steps[0])),))
        self.assertEqual(len(room_cue_inputs(parse_document(canonical_json(full)).room_cues[0])), 16)
        too_many = replace(doc, room_cues=(replace(cue, steps=(*steps, replace(steps[-1], value="Probe16"))),))
        with self.assertRaisesRegex(ValueError, "16 verschiedene Spielwerte"):
            parse_document(canonical_json(too_many))


    @unittest.skipUnless(find_spec("gradio"), "Studio dependencies unavailable")
    def test_existing_cue_form_exposes_named_sources_only_in_the_cue_body(self):
        from adventure_studio.studio_gradio import make_app
        raw, cue = save_room_cue(self.original, "Service", None, "Wartungsabfrage")
        raw = edit_room_cue_action(raw, "Service", cue, "steps", "append", kind=CAPTURE,
                                   source="var:ProbeInput", target_id="var:ProbeResult")
        app = make_app()
        available = {getattr(f.fn, "__name__", ""): f for f in app.fns.values()}
        form = available["operands"]
        fields = dict(zip((widget.elem_id for widget in form.outputs),
                          form.fn(raw, "Service", CAPTURE, "var:ProbeResult", source="var:ProbeInput"),
                          strict=True))
        self.assertIn(("ProbeInput", "var:ProbeInput"), fields["room-cue-source"]["choices"])
        self.assertEqual(fields["room-cue-source"]["value"], "var:ProbeInput")
        self.assertEqual(fields["room-cue-source"]["label"], "Spielwert beim Start merken")
        self.assertEqual(fields["room-cue-target"]["value"], "var:ProbeResult")
        self.assertFalse(fields["room-cue-value"]["visible"])
        scope = available["refresh_action_scope"].fn
        self.assertIn(CAPTURE, scope(raw, "Service", "game", CAPTURE, "steps")[0]["choices"])
        self.assertNotIn(CAPTURE, scope(raw, "Service", "game", CAPTURE, "on_cancel")[0]["choices"])


def compiler_probe(compiler, output):
    """Compile the automatic global caller as well as a max-arity room routine."""
    from dataclasses import replace
    import json
    from zipfile import ZipFile
    from adventure_studio.scumm_project import SetGameVariableStep, canonical_json
    from adventure_studio.studio_export import export_native_project

    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    raw, automatic = save_room_cue(raw, "Service", None, "Bereitschaft", scope="game", start_on_game=True)
    raw = edit_room_cue_action(raw, "Service", automatic, "steps", "append", kind=CAPTURE,
                               source="var:ProbeStart", target_id="var:ProbeResult")
    raw, maximum = save_room_cue(raw, "Service", None, "Wartungsabfrage", start_on_entry=True)
    doc = parse_document(raw)
    steps = tuple(SetGameVariableStep("ProbeResult", f"Probe{i}", capture_at_cue_start=True)
                  for i in range(16))
    model = replace(doc, room_cues=tuple(replace(cue, steps=steps) if cue.id == maximum else cue
                                         for cue in doc.room_cues))
    archive = export_native_project(canonical_json(model), compiler, output / "automatic-and-capacity.zip",
                                    story_raw=story)
    with ZipFile(archive) as linked:
        actual = parse_document(linked.read("project.json").decode())
        assert len(next(cue for cue in actual.room_cues if cue.id == maximum).steps) == 16
    (output / "compile-only.json").write_text(json.dumps({
        "passed": True, "scope": "compiled game-wide automatic start and 16-input room entry",
        "gameplay_claim": False,
    }, indent=2) + "\n")


if __name__ == "__main__":
    import sys
    compiler_probe(*map(Path, sys.argv[1:]))
