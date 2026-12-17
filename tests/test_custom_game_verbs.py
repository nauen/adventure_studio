"""Adding a new player action does not repurpose a classic verb."""
from importlib.util import find_spec
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, compose_story_project, sequence_choices
from examples.build_station import EXAMPLE, author_project

A, B = "ASCustomVerb0", "ASCustomVerb1"


class CustomGameVerbsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as work:
            cls.story, cls.original = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))

    def test_two_added_verbs_survive_normal_save_compose_and_native_dispatch(self):
        data = json.loads(self.original)
        data["custom_verbs"] = [
            {"id": A, "label": "Scannen", "x": 10, "y": 192, "key": ord("z")},
            {"id": B, "label": "Pruefen", "x": 55, "y": 192},
        ]
        authored = json.dumps(data)
        for verb, text in (("Close", "OLD CLOSE"), (A, "SCANNED"), (B, "CHECKED")):
            authored = append_sequence_step(authored, "Service", "StatusPanel", verb,
                                            "Raummeldung anzeigen", None, None, None, None,
                                            120, 28, subtitle=text)
        story, reopened = parse_studio_project(canonical_studio_project(self.story, authored))
        document = parse_document(compose_story_project(story, reopened))
        self.assertEqual([(v.id, v.label, v.key) for v in document.custom_verbs],
                         [(A, "Scannen", ord("z")), (B, "Pruefen", None)])
        labels = {key: label for label, key in sequence_choices(reopened)}
        self.assertIn("Service / StatusPanel / Scannen", labels[f"Service|StatusPanel|{A}"])
        self.assertIn("Service / StatusPanel / Close", labels["Service|StatusPanel|Close"])
        room = next(x for x in document.rooms if x.name == "Service")
        source = inject_interaction_sequences(scummc_room_source(room), room.name,
                                              document.interaction_sequences, document.actors,
                                              document.costumes, room, document.sound_assets,
                                              inventory_rooms=document.rooms)
        for verb, text in (("Close", "OLD CLOSE"), (A, "SCANNED"), (B, "CHECKED")):
            body = source.split(f"case {verb}:")[1].split("case ")[0]
            self.assertIn(text, body)

    def test_rename_keeps_existing_binding_and_delete_requires_unbinding(self):
        from adventure_studio.studio_sequences import remove_custom_verb, save_custom_verb
        raw, one = save_custom_verb(self.original, None, "Scannen", 10, 192, ord("z"))
        raw = append_sequence_step(raw, "Service", "StatusPanel", one, "Raumfarbe setzen",
                                   None, None, None, 9, subtitle="#8ab243")
        raw, same = save_custom_verb(raw, one, "Diagnose", 14, 192, ord("v"))
        self.assertEqual(same, one)
        self.assertTrue(any(label.startswith("Service / StatusPanel / Diagnose")
                            and key.endswith(one) for label, key in sequence_choices(raw)))
        self.assertTrue(any(sequence.verb == one for sequence in parse_document(raw).interaction_sequences))
        with self.assertRaisesRegex(ValueError, "Entferne zuerst"):
            remove_custom_verb(raw, one)
        with self.assertRaisesRegex(ValueError, "klassischen Bedienung"):
            save_custom_verb(raw, None, "Andere", 60, 192, ord("o"))
        with self.assertRaisesRegex(ValueError, "dieselbe Taste"):
            save_custom_verb(raw, None, "Andere", 60, 192, ord("v"))
        with self.assertRaisesRegex(ValueError, "sichtbaren Aktionsleiste"):
            save_custom_verb(raw, None, "Andere", 60, 14)
        raw, two = save_custom_verb(raw, None, "Keine Taste", 60, 192)
        self.assertNotEqual(two, one)
        self.assertEqual([verb.id for verb in parse_document(remove_custom_verb(raw, two)).custom_verbs], [one])

    def test_bootstrap_retains_classic_list_and_routes_additional_resource(self):
        from adventure_studio.scumm_custom_verbs import CustomVerb, install_custom_verbs
        original = ("        setCurrentVerb(invUp);\n"
                    "        undim(vrb);\n"
                    "        if(isAnyOf(cmd,[Close, TalkTo, Pull ])) {\n"
                    "            resetSntc(cmd);\n")
        self.assertEqual(install_custom_verbs(original, "old header", ()), (original, "old header"))
        old, header = install_custom_verbs(original, "old header", (
            CustomVerb(A, "Scannen", 10, 192, ord("z")), CustomVerb(B, "Pruefen", 60, 192)))
        self.assertEqual(header, f"old header\nverb {A};\nverb {B};\n")
        self.assertIn('setVerbName("Scannen");\n        setVerbXY(10,192);', old)
        self.assertIn("setVerbKey(122);", old)
        self.assertIn(f"Pull ]) || cmd == {A} || cmd == {B})", old)
        self.assertIn(f"setCurrentVerb({A});\n        if(show) setVerbOn();", old)
        self.assertEqual(old.count("resetSntc(cmd);"), 1)

    @unittest.skipUnless(find_spec("gradio"), "Studio dependencies unavailable")
    def test_normal_author_form_publishes_the_new_visible_choice(self):
        from adventure_studio.studio_gradio import make_app
        app = make_app()
        handler = next(fn for fn in app.fns.values()
                       if any(getattr(app.blocks.get(widget), "elem_id", None) == "studio-custom-verb-save"
                              and event == "click" for widget, event in fn.targets))
        result = handler.fn(self.original, "", "", "Scannen", 10, 192, "z", "center", "Open")
        fields = {widget.elem_id: value for widget, value in zip(handler.outputs, result, strict=True)}
        self.assertIn(("Scannen", A), fields["native-action-verb"]["choices"])
        self.assertIn("Close", fields["native-action-verb"]["choices"])
        self.assertEqual(fields["studio-custom-verb-status"], "Spielaktion gespeichert: Scannen.")
        self.assertEqual(parse_document(result[0]).custom_verbs[0].id, A)
        self.assertTrue(parse_document(result[0]).custom_verbs[0].centered)

    def test_move_and_restore_action_position_are_typed_and_keep_the_start_anchor(self):
        from adventure_studio.scumm_custom_verbs import (
            ACTION_BAR_POSITION_LABELS, ActionBarPositionStep, install_custom_verbs,
        )
        from adventure_studio.studio_sequences import remove_custom_verb, save_custom_verb

        raw, verb = save_custom_verb(self.original, None, "Scannen", 10, 192, ord("z"))
        raw = append_sequence_step(raw, "Service", "StatusPanel", "Pull",
                                   ACTION_BAR_POSITION_LABELS["move"], None, None,
                                   "verb:" + verb, None, 100, 192)
        raw = append_sequence_step(raw, "Service", "StatusPanel", "Close",
                                   ACTION_BAR_POSITION_LABELS["restore_position"], None, None,
                                   "verb:" + verb, None)
        story, saved = parse_studio_project(canonical_studio_project(self.story, raw))
        doc = parse_document(compose_story_project(story, saved))
        self.assertEqual((doc.custom_verbs[0].x, doc.custom_verbs[0].y), (10, 192))
        actions = [step for seq in doc.interaction_sequences for step in seq.steps
                   if isinstance(step, ActionBarPositionStep)]
        self.assertCountEqual(actions, [ActionBarPositionStep("move", verb, 100, 192),
                                        ActionBarPositionStep("restore_position", verb)])
        room = next(room for room in doc.rooms if room.name == "Service")
        output = inject_interaction_sequences(scummc_room_source(room), room.name,
                                              doc.interaction_sequences, doc.actors, doc.costumes,
                                              room, doc.sound_assets, inventory_rooms=doc.rooms)
        for step in actions:
            self.assertIn(step.scummc(), output)
        start = ("        setCurrentVerb(invUp);\n"
                 "        undim(vrb);\n"
                 "        if(isAnyOf(cmd,[Close, TalkTo, Pull ])) {\n"
                 "        dimInt(invObj,8);\n"
                 "    script defaultAction(int vrb, int objA, int objB) {")
        source, header = install_custom_verbs(start, "room ResRoom {", doc.custom_verbs, position_verbs={verb})
        self.assertIn(f"if(action == {verb}) {{ x = 10; y = 192; }}", source)
        self.assertIn("if(ASRemovedActionSlot[action]) return;", source)
        self.assertIn("setVerbXY(x,y);\n        redrawVerb();", source)
        self.assertIn("ASMoveActionPosition(int action, int x, int y);", header)
        for args in (("move", verb, 320, 192), ("move", verb, 0, 143),
                     ("move", verb, 10.5, 192), ("move", "Open", 10, 192),
                     ("restore_position", verb, 10, 192)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                ActionBarPositionStep(*args)
        with self.assertRaisesRegex(ValueError, "Entferne zuerst"):
            remove_custom_verb(saved, verb)
