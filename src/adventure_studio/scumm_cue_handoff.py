"""Resolve a terminal handoff between authored background routines."""


def cue_handoff_targets(source, cues):
    """Offer targets that can run wherever the source is allowed to run."""
    return tuple(cue for cue in cues if cue.scope == "game"
                 or (source.scope == "room" and cue.room == source.room))


def validate_cue_handoffs(cues):
    """Reject missing targets and native chains that can recurse without yielding."""
    from .scumm_cue_condition import cue_call_values, local_cue_value, walk_cue_actions
    from .scumm_cue_result import awaited_slot_count, validate_awaited_result, validate_immediate_result
    from .scumm_cue_repeat import CueRepeatAction
    from .scumm_project import DelayStep, RoomCueStep, room_cue_inputs, room_cue_layout, room_cue_temporaries
    from .scumm_frame_wait import WaitScriptUpdates

    def waits_before_handoff(steps):
        for step in steps:
            if isinstance(step, DelayStep) and step.seconds > 0:
                return True
            # A regular early finish reaches the handoff immediately. A
            # later delay, including the loop's yield, cannot protect that path.
            if any(isinstance(action, CueRepeatAction) and action.operation == "finish"
                   for action in walk_cue_actions((step,))):
                return False
        return False

    immediate = {}
    for source in cues:
        origin = source.room, source.id
        targets = {cue.id: cue for cue in cue_handoff_targets(source, cues)}
        edges = immediate.setdefault(origin, set())
        yielded = False
        for action in source.steps:
            for step in walk_cue_actions((action,)):
                if not isinstance(step, RoomCueStep):
                    continue
                target = targets.get(step.cue_id)
                if target is None or (source.start_on_exit and source.scope == "room" and target.scope == "room"):
                    raise ValueError(f"{source.label}: Wähle einen erreichbaren Hintergrundablauf.")
                if target is source:
                    raise ValueError(f"{source.label}: Benutze für denselben Ablauf die Wiederholung oder den normalen Abschluss.")
                if step.operation == "start":
                    if step.result_target is not None:
                        local = local_cue_value(step.result_target)
                        if local is not None and local not in room_cue_temporaries(source):
                            raise ValueError("Für das Ergebnis einen temporären Wert dieses Ablaufs wählen.")
                        (validate_awaited_result if step.await_result else validate_immediate_result)(target)
                    cue_call_values(room_cue_inputs(target), step.argument_bindings, locals=room_cue_temporaries(source))
                    if not yielded and not step.await_result:
                        edges.add((target.room, target.id))
            if ((isinstance(action, DelayStep) and action.seconds > 0)
                    or (isinstance(action, WaitScriptUpdates) and action.frames > 0)):
                yielded = True
        room_cue_layout(source, awaited=awaited_slot_count(source.steps, targets))
        if source.handoff_to is not None:
            target = targets.get(source.handoff_to)
            if target is None:
                raise ValueError(f"{source.label}: Wähle einen erreichbaren Hintergrundablauf.")
            if not waits_before_handoff(source.steps):
                edges.add((target.room, target.id))

    visited = set()
    active = set()

    def check(origin):
        if origin in active:
            raise ValueError("Eine Schleife aus Starts oder Übergaben braucht mindestens eine Warteaktion.")
        if origin in visited:
            return
        active.add(origin)
        for target in immediate[origin]:
            check(target)
        active.remove(origin)
        visited.add(origin)

    for origin in immediate:
        check(origin)


def emit_cue_handoff(target, symbol, arguments, indent):
    """Relocatable normal ScummC; stop the current slot before target execution."""
    return f"{indent}jumpToScript({target.native_start_flags},{symbol},[{','.join(arguments)}]);\n"
