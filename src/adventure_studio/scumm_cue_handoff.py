"""Resolve a terminal handoff between authored background routines."""


def cue_handoff_targets(source, cues):
    """Offer targets that can run wherever the source is allowed to run."""
    return tuple(cue for cue in cues if cue.scope == "game"
                 or (source.scope == "room" and cue.room == source.room))


def validate_cue_handoffs(cues):
    """Reject missing targets and native chains that can recurse without yielding."""
    from .scumm_cue_condition import walk_cue_actions
    from .scumm_cue_repeat import CueRepeatAction
    from .scumm_project import DelayStep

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
        if source.handoff_to is None:
            continue
        target = next((cue for cue in cue_handoff_targets(source, cues)
                       if cue.id == source.handoff_to), None)
        if target is None:
            raise ValueError(f"{source.label}: Wähle einen erreichbaren Hintergrundablauf.")
        if not waits_before_handoff(source.steps):
            immediate[source.room, source.id] = (target.room, target.id)

    visited = set()
    for origin in immediate:
        if origin in visited:
            continue
        path = set()
        current = origin
        while current in immediate and current not in visited:
            if current in path:
                raise ValueError("Eine Schleife aus Übergaben braucht mindestens eine Warteaktion.")
            path.add(current)
            current = immediate[current]
        visited.update(path)


def emit_cue_handoff(target, symbol, arguments, indent):
    """Relocatable normal ScummC; stop the current slot before target execution."""
    return f"{indent}jumpToScript({target.native_start_flags},{symbol},[{','.join(arguments)}]);\n"
