"""A recorded room position drives an ordinary story variable."""
import importlib.util
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, sequence_step_fields, set_sequence_skippable
from examples.build_lighthouse import EXAMPLE, author_project

ACTION = "Abstand zu einem Raumpunkt speichern"
SEQUENCE = ("Harbor", "HarborNote", "Close")


class RoomPointDistanceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as work:
            _, cls.raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))

    def measure(self, x, y):
        return append_sequence_step(self.raw, *SEQUENCE, ACTION, "var:MeasuredX", "var:MeasuredY", "var:Distance", None, x=x, y=y)

    def test_roundtrip_and_escape_set_the_same_value(self):
        raw = self.measure(220, 100)
        raw = set_sequence_skippable(raw, "|".join(SEQUENCE), True)
        doc = parse_document(raw)
        self.assertEqual(raw, canonical_json(doc))
        self.assertEqual(sequence_step_fields(raw, "|".join(SEQUENCE), 0)[:7],
                         (ACTION, "var:MeasuredX", "var:MeasuredY", "var:Distance", None, 220, 100))
        room = next(r for r in doc.rooms if r.name == "Harbor")
        source = inject_interaction_sequences(scummc_room_source(room), room.name,
                                             doc.interaction_sequences, doc.actors, doc.costumes,
                                             room, inventory_rooms=doc.rooms)
        try_body, escape_body = source.split("} override {", 1)
        for part in (try_body, escape_body):
            self.assertIn("ASGameVar_Distance = getDistPtPt(ASGameVar_MeasuredX,ASGameVar_MeasuredY,220,100);", part)
            self.assertIn("ASGameVar_MeasuredX >= 0 && ASGameVar_MeasuredX < 640", part)
            self.assertIn("ASGameVar_MeasuredY >= 0 && ASGameVar_MeasuredY < ", part)

    def test_rejects_points_outside_the_room(self):
        for x, y in ((-1, 100), (640, 100), (220, 999), (220.5, 100)):
            with self.subTest(x=x, y=y), self.assertRaises(ValueError):
                self.measure(x, y)

    def test_existing_gap_json_unchanged(self):
        raw = append_sequence_step(self.raw, *SEQUENCE, "Abweichung zweier Spielwerte berechnen",
                                   "var:Left", "var:Right", "var:Difference", None)
        step = next(s for s in json.loads(raw)["interaction_sequences"] if s["hotspot_id"] == SEQUENCE[1] and s["verb"] == "Close")["steps"][0]
        self.assertEqual(step, {"type": "measure_game_value_gap", "name": "Difference", "left": "Left", "right": "Right"})

    @unittest.skipUnless(importlib.util.find_spec("gradio"), "Studio dependencies unavailable")
    def test_normal_editor_registers_the_distance_and_reopens_its_operands(self):
        from adventure_studio.studio_gradio import make_app

        app = make_app()
        ids = {x["props"].get("elem_id"): x for x in app.config["components"]}
        self.assertIn((ACTION, ACTION), map(tuple, ids["native-action-kind"]["props"]["choices"]))

        def handler(name):
            dep, = [d for d in app.config["dependencies"]
                    if getattr(app.fns[d["id"]].fn, "__name__", "") == name]
            return dep, app.fns[dep["id"]].fn

        raw = self.measure(220, 100)
        labels, describe = handler("native_action_labels")
        outputs = dict(zip(labels["outputs"], describe(ACTION, raw, "Harbor"), strict=True))
        for key, label in (("x", "Fester Raumpunkt: X"), ("y", "Fester Raumpunkt: Y"),
                           ("actor", "Gemerkter Raumpunkt: X-Spielwert"),
                           ("animation", "Gemerkter Raumpunkt: Y-Spielwert"),
                           ("target", "Abstand speichern in")):
            field = outputs[ids["native-action-" + key]["id"]]
            self.assertTrue(field["visible"], key)
            self.assertEqual(field["label"], label)
        _, target_choices = handler("refresh_action_target_options")
        self.assertIn(("Variable: Distance", "var:Distance"),
                      target_choices(raw, "Harbor", ACTION, None)["choices"])
        binding, reopen = handler("native_step_update")
        saved = dict(zip(binding["outputs"], reopen(raw, "|".join(SEQUENCE), 0), strict=True))
        self.assertEqual(saved[ids["native-action-actor"]["id"]]["value"], "var:MeasuredX")
        self.assertEqual(saved[ids["native-action-animation"]["id"]]["value"], "var:MeasuredY")
        self.assertEqual(saved[ids["native-action-target"]["id"]]["value"], "var:Distance")
