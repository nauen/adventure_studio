"""Supply real per-invocation values when a routine starts another routine."""

from dataclasses import replace
from hashlib import sha256
from math import isfinite

from .scumm_cue_cases import CueCases
from .scumm_cue_condition import BranchCue
from .scumm_cue_handoff import cue_handoff_targets
from .scumm_project import (
    RoomCueStep, canonical_json, game_variable_names, parse_document, room_cue_inputs, room_cue_temporaries,
)


def nested_cue_input_selection(raw, room, cue_id, branch_path, position):
    if not raw or type(position) is not int:
        return None
    document = parse_document(raw)
    owner = next((cue for cue in document.room_cues if (cue.room, cue.id) == (room, cue_id)), None)
    if owner is None:
        return None
    actions = owner.steps
    for index, arm in branch_path:
        if index not in range(len(actions)):
            return None
        branch = actions[index]
        if isinstance(branch, BranchCue) and arm in ("when_true", "when_false"):
            actions = getattr(branch, arm)
        elif isinstance(branch, CueCases) and arm in dict((token, steps) for token, _, steps in branch.arm_lists()):
            actions = next(steps for token, _, steps in branch.arm_lists() if token == arm)
        else:
            return None
    if position not in range(len(actions)):
        return None
    step = actions[position]
    if not isinstance(step, RoomCueStep) or step.operation != "start":
        return None
    target = next(item for item in cue_handoff_targets(owner, document.room_cues) if item.id == step.cue_id)
    inputs = room_cue_inputs(target)
    options = [
        ("Vorgabe des Zielablaufs", "default"), ("Feste Zahl", "number"),
        *((f"Spielwert: {name}", f"var:{name}") for name in game_variable_names(document)),
        *((f"Temporärer Wert: {name}", f"local:{name}") for name in room_cue_temporaries(owner)),
    ]
    signature = sha256(raw.encode()).hexdigest(), room, cue_id, branch_path, position
    return document, owner, step, inputs, options, signature


def save_nested_cue_input(raw, room, cue_id, branch_path, position, checked, input_name, source, value):
    from .studio_sequences import edit_action_tree

    selected = nested_cue_input_selection(raw, room, cue_id, branch_path, position)
    if selected is None or checked != selected[-1] or input_name not in selected[3]:
        raise ValueError("Der Schritt wurde geändert. Bitte den aktuellen Startschritt erneut wählen.")
    document, owner, step, inputs, options, _ = selected
    if source not in {key for _, key in options}:
        raise ValueError("Bitte einen vorhandenen Wert, eine Zahl oder die Vorgabe wählen.")
    bindings = dict(step.argument_bindings)
    if source == "default":
        bindings.pop(input_name, None)
    elif source == "number":
        if type(value) not in (int, float) or not isfinite(value) or int(value) != value or not -32768 <= value <= 32767:
            raise ValueError("Bitte eine ganze Zahl im nativen Wertebereich wählen.")
        bindings[input_name] = int(value)
    else:
        bindings[input_name] = source
    updated = replace(step, argument_bindings=tuple((key, bindings[key]) for key in inputs if key in bindings))
    actions = edit_action_tree(owner.steps, branch_path, "replace", position, None, lambda _: updated)
    return canonical_json(replace(document, room_cues=tuple(
        replace(owner, steps=actions) if cue is owner else cue for cue in document.room_cues)))


def nested_cue_result_choices(document, owner, step):
    from .scumm_cue_result import validate_awaited_result

    target = next(item for item in cue_handoff_targets(owner, document.room_cues) if item.id == step.cue_id)
    try:
        validate_awaited_result(target)
    except ValueError:
        return ()
    return (
        ("Unabhängig starten (nicht warten)", "independent"),
        *((f"Spielwert: {name}", f"var:{name}") for name in game_variable_names(document)),
        *((f"Temporärer Wert: {name}", f"local:{name}") for name in room_cue_temporaries(owner)),
    )


def save_nested_cue_result(raw, room, cue_id, branch_path, position, checked, destination):
    from .studio_sequences import edit_action_tree

    selected = nested_cue_input_selection(raw, room, cue_id, branch_path, position)
    if selected is None or checked != selected[-1]:
        raise ValueError("Der Schritt wurde geändert. Bitte den aktuellen Startschritt erneut wählen.")
    document, owner, step, _, _, _ = selected
    if destination not in {key for _, key in nested_cue_result_choices(document, owner, step)}:
        raise ValueError("Für das wartende Ergebnis einen vorhandenen Wert wählen.")
    target = None if destination == "independent" else destination.removeprefix("var:")
    updated = replace(step, result_target=target, await_result=target is not None)
    actions = edit_action_tree(owner.steps, branch_path, "replace", position, None, lambda _: updated)
    result = canonical_json(replace(document, room_cues=tuple(
        replace(owner, steps=actions) if cue is owner else cue for cue in document.room_cues)))
    parse_document(result)
    return result
