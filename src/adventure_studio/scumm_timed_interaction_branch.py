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

    def render_cases(step, pad):
        def dispatch(at, bodies):
            labels, inner = at + "    ", at + "        "
            rows = [f"{at}switch ({case_symbol(step.name)}) {{\n"]
            for case, body in zip(step.cases, bodies[:-1], strict=True):
                rows.extend((f"{labels}case {case.value}:\n", body, f"{inner}break;\n"))
            rows.extend((f"{labels}default:\n", bodies[-1], f"{at}}}\n"))
            return "".join(rows)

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
        for i, (_, _, pending) in enumerate(arms):
            if i + 1 < len(arms):
                keyword = "if" if i == 0 else "else if"
                skip += f"{inner}{keyword} ({BRANCH_PROGRESS} < {arms[i + 1][0]}) {{\n"
            else:
                skip += f"{inner}else {{\n"
            skip += pending + f"{inner}}}\n"
        return normal, skip + entered(inner, end) + f"{pad}}}\n"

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
