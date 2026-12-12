"""Render progress through a yielding interaction branch and its native override."""
from .scumm_cue_condition import BranchCue
from .scumm_cue_cases import CueCases

BRANCH_PROGRESS = "ASBranchProgress"


def timed_branch_source(root, indent, condition, atomic, wait, *, skippable, case_symbol=None):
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
        if isinstance(step, CueCases):
            return render_cases(step, pad)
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
            return branch(test, yes_normal, no_normal, pad), ""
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
                + branch(f"{BRANCH_PROGRESS} < {no_start}", yes_skip, no_skip, inner)
                + f"{inner}{BRANCH_PROGRESS} = {end};\n{pad}}}\n")
        return normal, skip

    def render_cases(step, pad):
        def dispatch(at, bodies):
            labels, inner = at + "    ", at + "        "
            rows = [f"{at}switch ({case_symbol(step.name)}) {{\n"]
            for case, body in zip(step.cases, bodies[:-1], strict=True):
                rows.extend((f"{labels}case {case.value}:\n", body, f"{inner}break;\n"))
            if bodies[-1]:
                rows.extend((f"{labels}default:\n", bodies[-1]))
            return "".join((*rows, f"{at}}}\n"))

        def compile_arm(steps):
            start = position()
            regular, pending = actions(steps, pad + "        ")
            return start, regular, pending

        if not step.cases:
            return actions(step.otherwise, pad)
        arms = [compile_arm(case.steps) for case in step.cases] + [compile_arm(step.otherwise)]
        if not skippable:
            return dispatch(pad, [regular for _, regular, _ in arms]), ""

        def entered(at, start):
            return f"{at}{BRANCH_PROGRESS} = {start};\n"

        end = position()
        normal = dispatch(pad, [entered(pad + "        ", start) + regular
                                for start, regular, _ in arms]) + entered(pad, end)
        # Re-evaluate only if no arm was chosen before Escape. The cursor
        # otherwise identifies the original interval even if it changed the selector.
        inner = pad + "    "
        skip = (f"{pad}if ({BRANCH_PROGRESS} < {end}) {{\n"
                f"{inner}if ({BRANCH_PROGRESS} < {arms[0][0]}) {{\n"
                + dispatch(inner + "    ", [entered(inner + "            ", start) for start, _, _ in arms])
                + f"{inner}}}\n")
        # ScummC accepts no empty statement blocks. Skip arms with only
        # waits or no steps, and test both bounds so they never fall through.
        next_starts = [arm[0] for arm in arms[1:]] + [end]
        for (start, _, pending), stop in zip(arms, next_starts, strict=True):
            if pending:
                skip += (f"{inner}if ({BRANCH_PROGRESS} >= {start} && {BRANCH_PROGRESS} < {stop}) {{\n"
                         + pending + f"{inner}}}\n")
        return normal, skip + entered(inner, end) + f"{pad}}}\n"

    def branch(test, yes, no, pad):
        if not yes:
            return f"{pad}unless ({test}) {{\n{no}{pad}}}\n" if no else ""
        out = f"{pad}if ({test}) {{\n{yes}{pad}}}"
        return out + (f" else {{\n{no}{pad}}}" if no else "") + "\n"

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
