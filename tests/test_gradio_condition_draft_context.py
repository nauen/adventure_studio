"""Check the real condition callbacks without requiring a running browser."""

import importlib.util
from pathlib import Path
import tempfile
import unittest

from examples.build_station import EXAMPLE, author_project
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, sequence_condition_fields
from adventure_studio.studio_walkbox_predicate_choices import walkbox_condition_choices
from station_assigned_walkbox_fixture_contract import prepare


@unittest.skipUnless(importlib.util.find_spec("gradio"), "Studio dependencies unavailable")
class ConditionDraftContextTest(unittest.TestCase):
    def test_identical_refresh_keeps_pending_edit_and_stale_controls_cannot_save(self):
        import gradio as gr
        from adventure_studio.studio_gradio import make_app

        with tempfile.TemporaryDirectory() as work:
            _, original = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        raw = append_sequence_step(prepare(original), "Service", "StatusPanel", "Open",
                                   "Objektzustand setzen", None, None, "StatusPanel", 0)
        app = make_app()
        callbacks = {getattr(entry.fn, "__name__", ""): entry for entry in app.fns.values()}
        identity = "Service|StatusPanel|Open"
        update = callbacks["native_condition_update"]
        report = update.fn(raw, identity, "Service", None, None)
        mapped = dict(zip(update.outputs, report, strict=True))
        self.assertEqual(next(value for widget, value in mapped.items()
                              if getattr(widget, "elem_id", None) == "native-condition-selection"),
                         "Service / StatusPanel / Open")
        context_state, rows_state = (widget for widget in mapped if isinstance(widget, gr.State))
        loaded, draft = mapped[context_state], mapped[rows_state]
        target = "native:actor-on-walkbox:SpeakerRobot"
        box = walkbox_condition_choices(parse_document(raw), "Service")[1][1]
        repeated = update.fn(raw, identity, "Service", loaded, box)
        self.assertEqual(repeated, (gr.skip(),) * len(report))
        save = callbacks["native_condition_save_form"].fn
        saved = save(raw, identity, target, box, None, None, loaded, "Service", draft,
                     1, "==", None, 0, "==", "and", None, None, "", "")
        newer = next(iter(saved.values()))
        yes = f"{identity}|{target}:2|1"
        context = saved[context_state]
        self.assertEqual(context[0], yes)
        duplicate = callbacks["native_duplicate_variant"].fn
        result = duplicate(newer, yes, target, box, None, None, context, "Service", saved[rows_state],
                           0, "==", None, 0, "==", "and", None, None, "", "")
        copied = next(iter(result.values()))
        self.assertEqual(sequence_condition_fields(copied, f"{identity}|{target}:2|0"), (target+":2", 0))
        self.assertEqual(sequence_condition_fields(copied, yes), (target+":2", 1))
        self.assertEqual(sequence_condition_fields(newer, yes), (target+":2", 1))
        for bad_target, wrong_context, wrong_draft in (
                (None, loaded, draft), (target, None, draft), (target, loaded, saved[rows_state])):
            with self.subTest(target=bad_target, loaded=wrong_context is not None), self.assertRaises(gr.Error):
                save(raw, identity, bad_target, box, None, None, wrong_context, "Service", wrong_draft,
                     1, "==", None, 0, "==", "and", None, None, "", "")

        # A queued refresh for the same interaction cannot reset the rows draft.
        add = callbacks["edit_extra_row"].fn
        authored, *_ = add(raw, identity, loaded, draft, -1,
                            "var:AlarmAcknowledged", "and", "var:AirlockOpened", "==", 1)
        self.assertEqual(authored, (identity, (("and", "var:AirlockOpened", "==", 1),), ()))
        self.assertEqual(update.fn(raw, identity, "Service", loaded, box), (gr.skip(),) * len(report))

        # Entering value zero and creating a new action must not reuse the
        # previously selected step's value or break when no guard is selected.
        create = callbacks["add_with_use_source"]
        fields = {"native-room": "Service", "native-hotspot": "StatusPanel",
                  "native-action-verb": "Close", "native-action-kind": "Objektzustand setzen",
                  "native-action-target": "StatusPanel", "native-action-amount": 0}
        created = create.fn(None, raw, *(fields.get(getattr(widget, "elem_id", None), widget.value)
                                         for widget in create.inputs[2:]))
        created_doc = parse_document(next(iter(created.values())))
        created_step = next(s.steps[0] for s in created_doc.interaction_sequences
                            if (s.room, s.hotspot_id, s.verb) == ("Service", "StatusPanel", "Close"))
        self.assertEqual(created_step.state, 0)

        with self.assertRaises(gr.Error):
            add(newer, yes, context, authored, -1,
                "var:AlarmAcknowledged", "and", "var:AirlockOpened", "==", 0)

        left, right = "var:AirlockOpened", "var:AlarmAcknowledged"
        group = callbacks["edit_condition_group"].fn
        grouped = group(raw, identity, loaded, authored, left, right, 1, 2, None)
        self.assertEqual(grouped, (identity, authored[1], ((1, 2),)))
        with self.assertRaisesRegex(gr.Error, "Gruppe dieser Zeile auflösen"):
            add(raw, identity, loaded, grouped, 0, right, remove=True)
        changed = save(raw, identity, left, None, None, None, loaded, "Service", grouped,
                       1, "==", right, 1, "==", "or", None, None, "", "")
        self.assertEqual(changed[context_state][-1], ((1, 2),))
        self.assertEqual(changed[rows_state][2], ((1, 2),))
        self.assertEqual(group(raw, identity, loaded, grouped, left, right, None, None, "1:2", remove=True),
                         authored)

        comparison_draft, *_ = add(raw, identity, loaded, draft, -1,
                                   left, "and", left, "!=", 0, right)
        both = save(raw, identity, left, None, None, None, loaded, "Service", comparison_draft,
                    0, "==", left, 1, "<=", "or", right, right, "", "")
        result = next(iter(both.values()))
        variant_id = both[context_state][0]
        self.assertEqual(sequence_condition_fields(result, variant_id), (left, right))
        values = {getattr(widget, "elem_id", None): value for widget, value in both.items()}
        for name in ("native-condition-rhs", "native-condition-second-rhs"):
            self.assertEqual(values[name]["value"], right)
            self.assertTrue(values[name]["visible"])
        select_row = callbacks["select_extra_row"]
        row = select_row.fn(result, variant_id, both[context_state], both[rows_state], 0)
        fields = {widget.elem_id: value for widget, value in zip(select_row.outputs, row, strict=True)}
        self.assertEqual(fields["native-condition-row-rhs"]["value"], right)
        self.assertFalse(fields["native-condition-row-value"]["visible"])
        self.assertFalse(fields["native-condition-row-members"]["visible"])

        # The same editor can store an empty right side without converting it
        # to a literal zero or resurrecting a hidden variable reference.
        members = save(raw, identity, left, None, None, None, loaded, "Service", draft,
                       0, "one_of", left, 1, "one_of", "and", right, right, "41\n7", "")
        member_fields = {getattr(widget, "elem_id", None): value for widget, value in members.items()}
        for name, value in (("native-condition-members", "41\n7"), ("native-condition-second-members", "")):
            self.assertTrue(member_fields[name]["visible"])
            self.assertEqual(member_fields[name]["value"], value)
        for name in ("native-condition-rhs", "native-condition-second-rhs"):
            self.assertTrue(member_fields[name]["visible"])
            self.assertEqual(member_fields[name]["label"], "Spielwert zur Liste hinzufügen")
            self.assertIsNone(member_fields[name]["value"])
        self.assertEqual(sequence_condition_fields(next(iter(members.values())), members[context_state][0]),
                         (left, (41, 7)))


        # Pick an existing reference, keep the exact row order, and reopen it.
        pick = callbacks["choose_condition_rhs"].fn
        updated, _, textarea = pick(raw, left, right, "one_of", "41")
        self.assertIsNone(updated["value"])
        self.assertEqual(textarea["value"], "41\nVariable: AlarmAcknowledged")
        saved = save(raw, identity, left, None, None, None, loaded, "Service", draft,
                     0, "one_of", None, 0, "==", "and", None, None, textarea["value"], "")
        self.assertEqual(sequence_condition_fields(next(iter(saved.values())), saved[context_state][0]),
                         (left, (41, right)))
