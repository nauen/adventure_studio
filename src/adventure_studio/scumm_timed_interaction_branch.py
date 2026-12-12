"""Render progress through a yielding interaction branch and its native override."""
from .scumm_cue_condition import BranchCue

BRANCH_PROGRESS = "ASBranchProgress"


def timed_branch_source(root, indent, condition, atomic, wait, *, skippable):
    """Use one script-local cursor for both arms and their nested branches.

    Each arm owns a disjoint interval. An override in a wait can identify
    the chosen arm and replay only its pending non-yielding actions.
    """
    next_position = 0

    def position():
        nonlocal next_position
        next_position += 1
        return next_position

    def render(step, pad):
        if (delay := wait(step)) is not None:
            return f"{pad}{delay}\n", ""
        if not isinstance(step, BranchCue):
            normal = atomic(step, pad)
            if not skippable:
                return normal, ""
            done = position()
            return (normal + f"{pad}{BRANCH_PROGRESS} = {done};\n",
                    f"{pad}if ({BRANCH_PROGRESS} < {done}) {{\n"
                    + atomic(step, pad + "    ")
                    + f"{pad}    {BRANCH_PROGRESS} = {done};\n{pad}}}\n")

        inner = pad + "    "
        yes_start = position()
        yes_normal, yes_skip = actions(step.when_true, inner)
        no_start = position()
        no_normal, no_skip = actions(step.when_false, inner)
        test = condition(step)
        if not skippable:
            return (f"{pad}if ({test}) {{\n{yes_normal}{pad}}} else {{\n"
                    f"{no_normal}{pad}}}\n"), ""
        end = position()
        normal = (f"{pad}if ({test}) {{\n"
                  f"{inner}{BRANCH_PROGRESS} = {yes_start};\n{yes_normal}"
                  f"{pad}}} else {{\n"
                  f"{inner}{BRANCH_PROGRESS} = {no_start};\n{no_normal}{pad}}}\n"
                  f"{pad}{BRANCH_PROGRESS} = {end};\n")
        yes_skip = shifted(yes_skip)
        no_skip = shifted(no_skip)
        skip = (f"{pad}if ({BRANCH_PROGRESS} < {end}) {{\n"
                f"{inner}if ({BRANCH_PROGRESS} < {yes_start}) {{\n"
                f"{inner}    if ({test}) {BRANCH_PROGRESS} = {yes_start};\n"
                f"{inner}    else {BRANCH_PROGRESS} = {no_start};\n{inner}}}\n"
                f"{inner}if ({BRANCH_PROGRESS} < {no_start}) {{\n"
                f"{yes_skip}{inner}}} else {{\n{no_skip}{inner}}}\n"
                f"{inner}{BRANCH_PROGRESS} = {end};\n{pad}}}\n")
        return normal, skip

    def shifted(source):
        return "".join("    " + line for line in source.splitlines(keepends=True))

    def actions(steps, pad):
        compiled = [render(step, pad) for step in steps]
        return ("".join(ordinary for ordinary, _ in compiled),
                "".join(override for _, override in compiled))

    normal, skip = render(root, indent)
    if skippable:
        reset = f"{indent}{BRANCH_PROGRESS} = 0;\n"
        normal += reset
        skip += reset
    return normal, skip
