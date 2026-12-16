"""Saved list slots are ordinary choices for actions and conditions."""
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from examples.build_professor import EXAMPLE, author_project
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, sequence_steps


@unittest.skipUnless(find_spec("gradio"), "Studio dependencies unavailable")
class StateListFormTest(unittest.TestCase):
    def test_existing_form_can_define_select_and_preserve_a_list(self):
        import gradio as gr
        from adventure_studio.studio_gradio import make_app

        with TemporaryDirectory() as work:
            _, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        handlers = {getattr(entry.fn, "__name__", ""): entry for entry in make_app().fns.values()}
        callbacks = {name: entry.fn for name, entry in handlers.items()}
        saved, option, snapshot, status = callbacks["save_list"](raw, None, "Archivcodes", [[2], [0], [-3]], None)
        self.assertIn("gespeichert", status)
        self.assertEqual(callbacks["show_list"](saved, option["value"]), ("Archivcodes", [[2], [0], [-3]], snapshot, "word"))
        label, target = "Werteliste: Archivcodes · Platz 2", "var:cell:List1:2"
        labels = handlers["native_action_labels"]
        target_index = next(i for i, control in enumerate(labels.outputs)
                            if control.elem_id == "native-action-target")
        update = labels.fn("Spielvariable setzen", saved, "Office")[target_index]
        self.assertIn((label, target), update["choices"])
        revised = append_sequence_step(saved, "Office", "Photo", "Pull", "Spielvariable setzen",
                                       None, None, target, 7)
        self.assertEqual(sequence_steps(revised, "Office|Photo|Pull"), ("Archivcodes · Platz 2 = 7",))
        primary, *rest = callbacks["native_condition_update"](revised, "Office|Photo|Pull", "Office", None, None)
        self.assertIn((label, target), primary["choices"])
        self.assertIn((label, target), rest[2]["choices"])
        with self.assertRaisesRegex(gr.Error, "Listenplatz"):
            callbacks["save_list"](revised, option["value"], "Archivcodes", [[2]], snapshot)
        with self.assertRaisesRegex(gr.Error, "Listenplatz"):
            callbacks["delete_list"](revised, option["value"], snapshot)
        with self.assertRaisesRegex(gr.Error, "erneut auswählen"):
            callbacks["save_list"](revised, option["value"], "Archivcodes", [[2]], None)
