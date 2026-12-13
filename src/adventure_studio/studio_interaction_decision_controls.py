"""Edit value decisions at their actual position in a running interaction."""
import re

from .scumm_cue_condition import BRANCH_CUE_KIND, COMPARISONS
from .scumm_cue_cases import CASES_CUE_KIND
from .scumm_frame_wait import FRAME_WAIT_KIND
from .scumm_game_state_sample import game_state_expression, game_state_source_choices
from .scumm_project import game_variable_names, parse_document
from .scumm_value_calculation import CALCULATE_GAME_VALUE_KIND, CALCULATION_OPERATORS
from .studio_room_cue_controls import ROOT_BRANCH, _branch_lists
from .studio_sequences import (COPY_GAME_VALUE_KIND, INTERACTION_BRANCH_VALUE_KINDS, _describe,
                               _identity, _step_fields, edit_interaction_value_decision)


DECISION_KINDS = (BRANCH_CUE_KIND, CASES_CUE_KIND)

def _values(raw, identity, arm):
    doc = parse_document(raw) if raw else None
    sequence = next((item for item in doc.interaction_sequences
                     if not item.story_generated and _identity(item) == identity), None) if doc else None
    arms = _branch_lists(sequence.steps if sequence else ())
    token = arm if arm in arms else ROOT_BRANCH
    _, address, steps = arms[token]
    names = game_variable_names(doc) if sequence else ()
    room = next(item for item in doc.rooms if item.name == sequence.room) if sequence else None
    objects = [(f"{obj.label or obj.id} ({obj.id})", obj.id) for obj in room.hotspots] if room else []
    sources = game_state_source_choices(doc, sequence.room) if sequence else ()
    return sequence, arms, token, address, steps, (names, objects, sources)


def _operand(value):
    value = value.strip()
    if not value:
        raise ValueError("Eine ganze Zahl oder einen Spielwert eingeben.")
    if game_state_expression(value) is not None:
        return value
    return int(value) if re.fullmatch(r"[+-]?[0-9]+", value) else "var:" + value


def build_interaction_decision_controls(gr):
    with gr.Group(visible=False, elem_id="interaction-value-decisions") as panel:
        select_context = gr.Markdown(elem_id="interaction-decision-context")
        arm = gr.Dropdown(label="Abschnitt", elem_id="interaction-decision-arm")
        step = gr.Dropdown(label="Vorhandener Schritt", elem_id="interaction-decision-step")
        kind = gr.Dropdown(label="Aktion", choices=DECISION_KINDS, value=BRANCH_CUE_KIND, elem_id="interaction-decision-kind")
        with gr.Row():
            target = gr.Dropdown(label="Spielwert prüfen", allow_custom_value=True, elem_id="interaction-decision-target")
            comparison = gr.Dropdown(label="Vergleich", choices=COMPARISONS, value="==", elem_id="interaction-decision-comparison")
            source = gr.Textbox(label="Ganze Zahl oder Spielwert", elem_id="interaction-decision-source")
            right = gr.Textbox(label="Zweiter Wert", visible=False, elem_id="interaction-decision-right")
        with gr.Row():
            add = gr.Button("Schritt anhängen", elem_id="interaction-decision-add")
            save = gr.Button("Schritt ändern", elem_id="interaction-decision-save")
            up = gr.Button("Nach oben", elem_id="interaction-decision-up")
            down = gr.Button("Nach unten", elem_id="interaction-decision-down")
            remove = gr.Button("Schritt entfernen", elem_id="interaction-decision-remove")
        loaded = gr.State(None)

    def bind(raw, identity, native_edit, publish, outputs):
        def form(kind_value, choices, current=None, op=None, first="", second=""):
            names, objects, sources = choices
            object_state = kind_value == "Objektzustand setzen"
            decision = kind_value == BRANCH_CUE_KIND
            cases = kind_value == CASES_CUE_KIND
            calculation = kind_value == CALCULATE_GAME_VALUE_KIND
            random = kind_value == "Spielvariable zufällig setzen"
            waiting = kind_value in ("Warten", FRAME_WAIT_KIND)
            operators = COMPARISONS if decision else CALCULATION_OPERATORS if calculation else ()
            return (gr.update(label="Raumobjekt" if object_state else "Wert prüfen" if decision or cases else "Spielwert ändern",
                              choices=objects if object_state else [*names, *sources] if decision or cases else names, visible=not waiting,
                              value=current, allow_custom_value=not object_state),
                    gr.update(label="Vergleich" if decision else "Rechenart", visible=bool(operators),
                              choices=operators, value=op or ("==" if decision else "+" if calculation else None)),
                    gr.update(label="Sekunden" if kind_value == "Warten" else "Spielbilder" if waiting
                              else "Objektzustand" if object_state else "Kleinster Wert" if random else "Ganze Zahl oder Spielwert"
                              if decision or calculation else "Fallwerte, durch Kommas getrennt" if cases else "Quellspielwert" if kind_value == COPY_GAME_VALUE_KIND
                              else "Ganze Zahl", value=first),
                    gr.update(label="Größter Wert" if random else "Zweiter Wert",
                              visible=calculation or random, value=second))

        def load_form(project, selected, path, number, current_kind):
            _, _, token, _, steps, names = _values(project, selected, path)
            kinds = DECISION_KINDS if token == ROOT_BRANCH else (*DECISION_KINDS, *INTERACTION_BRANCH_VALUE_KINDS)
            chosen = steps[number] if type(number) is int and 0 <= number < len(steps) else None
            if chosen is None:
                current_kind = current_kind if current_kind in kinds else BRANCH_CUE_KIND
                return gr.update(choices=kinds, value=current_kind), *form(current_kind, names)
            k, a, b, t, amount, x, _, operator, *rest = _step_fields(chosen)
            if k not in kinds:
                return gr.update(choices=kinds, value=BRANCH_CUE_KIND), *form(BRANCH_CUE_KIND, names)
            first = (str(a).removeprefix("var:") if a not in (None, "literal")
                     else str(amount) if amount is not None else "")
            if k == CASES_CUE_KIND:
                first = rest[0]
            second = (str(b).removeprefix("var:") if k == CALCULATE_GAME_VALUE_KIND
                      else str(x) if k == "Spielvariable zufällig setzen" else "")
            op = rest[0] if k == CALCULATE_GAME_VALUE_KIND else operator if k == BRANCH_CUE_KIND else None
            return gr.update(choices=kinds, value=k), *form(k, names, t.removeprefix("var:") if t else None, op, first, second)

        def refresh(project, selected, path, previous, current_kind):
            sequence, arms, key, _, steps, _ = _values(project, selected, path)
            # Editing a different routine doesn't invalidate this loaded
            # branch; the selected interaction and path still must match.
            stamp = (sequence, key) if sequence else None
            if stamp == previous:
                return (gr.skip(),) * len(view_outputs)
            choices = [(f"{i + 1} · {_describe(item)}", i) for i, item in enumerate(steps)
                       if key != ROOT_BRANCH or _step_fields(item)[0] in DECISION_KINDS]
            heading = (f"**Wertentscheidungen im Ablauf: {sequence.room} / {sequence.hotspot_id} / {sequence.verb}**\n"
                       "Der Vergleich verwendet den tatsächlichen Wert an dieser Stelle, auch nach einem Wartepunkt."
                       if sequence else "")
            return (gr.update(visible=sequence is not None), heading,
                    gr.update(choices=[(row[0], k) for k, row in arms.items()], value=key),
                    gr.update(choices=choices, value=None), stamp,
                    *load_form(project, selected, key, None, current_kind))

        form_outputs = [kind, target, comparison, source, right]
        view_outputs = [panel, select_context, arm, step, loaded, *form_outputs]
        gr.on([raw.change, identity.change, arm.input], refresh,
              [raw, identity, arm, loaded, kind], view_outputs,
              trigger_mode="always_last", show_progress="hidden")
        step.input(load_form, [raw, identity, arm, step, kind], form_outputs, show_progress="hidden")
        kind.input(lambda project, selected, path, mode: form(mode, _values(project, selected, path)[-1]),
                   [raw, identity, arm, kind], form_outputs[1:], show_progress="hidden")

        def edit(operation):
            def apply(project, selected, path, number, stamp, mode, name, op, left, rhs):
                sequence, _, key, address, _, _ = _values(project, selected, path)
                if sequence is None or stamp != (sequence, key):
                    raise gr.Error("Der Abschnitt hat sich geändert. Bitte erneut auswählen.")
                try:
                    data = {}
                    if operation in ("append", "replace"):
                        operand = None if mode == CASES_CUE_KIND else _operand(left or "")
                        target_value = (name or "").strip()
                        if mode not in DECISION_KINDS or game_state_expression(target_value) is None:
                            target_value = "var:" + target_value
                        data = {"kind": mode, "target": target_value, "comparison": op}
                        if mode == CASES_CUE_KIND:
                            data.update(cases_text=left or "")
                        elif mode == "Objektzustand setzen":
                            data.update(target=name, amount=operand)
                        elif mode == CALCULATE_GAME_VALUE_KIND:
                            data.update(source=operand, right=_operand(rhs or ""))
                        elif mode in (BRANCH_CUE_KIND, COPY_GAME_VALUE_KIND):
                            data.update(source=operand if isinstance(operand, str) else None,
                                        amount=operand if type(operand) is int else None)
                        else:
                            data["amount"] = operand
                            if mode == "Spielvariable zufällig setzen":
                                data["random_upper"] = _operand(rhs or "")
                    result = native_edit(edit_interaction_value_decision, project, selected, address,
                                         operation, number, **data)
                    # Keep the existing interaction selected and refresh its ordinary step list.
                    return publish(result)
                except ValueError as error:
                    raise gr.Error(str(error)) from error
            return apply

        for button, operation in ((add, "append"), (save, "replace"), (up, "up"), (down, "down"), (remove, "remove")):
            button.click(edit(operation), [raw, identity, arm, step, loaded, kind, target, comparison, source, right],
                         outputs, concurrency_id="native-step-editor", concurrency_limit=1)
    return bind
