"""Native repetition of already-authored steps in one cue slot."""
from dataclasses import dataclass

MAX_NATIVE_CUE_REPEAT = 2 ** 31 - 1
CUE_INDEX = "ASCueIteration"
CUE_LOOP_LABEL = "ASRepeatCue"
CUE_REPEAT_ACTIONS = {"Nächster Durchlauf": "next", "Wiederholung beenden": "finish"}


@dataclass(frozen=True)
class CueRepeatAction:
    operation: str

    def __post_init__(self):
        if self.operation not in CUE_REPEAT_ACTIONS.values():
            raise ValueError("Bitte eine gültige Wiederholungsaktion wählen.")

    @property
    def label(self):
        return next(label for label, action in CUE_REPEAT_ACTIONS.items() if action == self.operation)

    def scummc(self, repetitions, indent, *, until_stopped=False):
        if not until_stopped and repetitions < 2:
            raise ValueError("Die Aktion braucht eine Wiederholung.")
        if self.operation == "finish":
            return f"{indent}break {CUE_LOOP_LABEL};\n"
        wait = "breakScript();" if until_stopped else _yield_before_next(repetitions)
        return f"{indent}{wait}\n{indent}continue {CUE_LOOP_LABEL};\n"


def _yield_before_next(repetitions):
    return f"if ({CUE_INDEX} + 1 < {positive_operand(repetitions)}) breakScript();"


def checked_repetitions(value: int) -> int:
    if type(value) is not int or not 1 <= value <= MAX_NATIVE_CUE_REPEAT:
        raise ValueError(f"Wähle eine ganze Anzahl von 1 bis {MAX_NATIVE_CUE_REPEAT}.")
    return value


def positive_operand(value: int) -> str:
    """ScummC pushes a signed word; preserve larger native int32 values."""
    value = checked_repetitions(value)
    if value <= 32767:
        return str(value)
    high, low = divmod(value, 256)
    return f"({positive_operand(high)} * 256 + {low})"


def emit_cue_repeat(value: int, body: str, indent: str, *, until_stopped=False, has_boundary_actions=False) -> str:
    """Wrap a named cue body without changing its serialized action sequence."""
    value = checked_repetitions(value)
    if not body or (value == 1 and not until_stopped):
        return body
    nested = "".join("    " + line if line.strip() else line for line in body.splitlines(keepends=True))
    label = CUE_LOOP_LABEL + ": " if has_boundary_actions else ""
    if until_stopped:
        return f"{indent}{label}while (1) {{\n{nested}{indent}    breakScript();\n{indent}}}\n"
    amount = positive_operand(value)
    return (f"{indent}int {CUE_INDEX};\n"
            f"{indent}{label}for ({CUE_INDEX} = 0; {CUE_INDEX} < {amount}; {CUE_INDEX} += 1) {{\n"
            f"{nested}"
            f"{indent}    {_yield_before_next(value)}\n"
            f"{indent}}}\n")


def _operand_bytes(value):
    """Match the pinned compiler's pushes and left-to-right arithmetic."""
    if value <= 255:
        return bytes((0x00, value))
    if value <= 32767:
        return b"\x01" + value.to_bytes(2, "little")
    high, low = divmod(value, 256)
    return _operand_bytes(high) + _operand_bytes(256) + b"\x16" + _operand_bytes(low) + b"\x14"


def _loop_edges(captures, count):
    address = (0x4000 + captures).to_bytes(2, "little")
    read, write = b"\x03" + address, b"\x43" + address
    amount = _operand_bytes(count)
    initialize = b"\x00\x00" + write
    prefix = initialize + read + amount + b"\x11\x5d"
    add_one = read + b"\x00\x01\x14"
    # Preserve the expected scheduler guard and post-expression as a natural
    # marker. No extra opcode is executed only for the benefit of the check.
    tail = add_one + amount + b"\x11\x5d\x01\x00\x6c" + add_one + write + b"\x73"
    return prefix, tail, len(initialize)


def _check_script_edges(code, captures, count, open_handoff=False):
    if count is None:
        # while(1): push 1, branch over the body, yield, jump back.
        if not code.startswith(b"\x00\x01\x5d") or len(code) < 10 or code[-1] != 0x66:
            return False
        if open_handoff:
            # The only suffix emitted here pushes flags, a script reference, up
            # to 16 three-byte variables and the count, then jumpToScript and
            # return. Find the end in that finite suffix, not by accepting a
            # wrapped compiler forward offset as an instruction boundary.
            if code[-2] != 0xD5:
                return False
            candidates = [end for end in range(max(9, len(code) - 60), len(code) - 1)
                          if code[end - 4:end - 2] == b"\x6c\x73"]
            if not candidates:
                return False
        else:
            end = len(code) - 1
            if code[end - 4:end - 2] != b"\x6c\x73":
                return False
            candidates = [end]
        stored_forward = int.from_bytes(code[3:5], "little", signed=True)
        for end in candidates:
            if -end >= -32768 and (end - 5, -end) == (
                    stored_forward, int.from_bytes(code[end - 2:end], "little", signed=True)):
                return True
        if all(end > 32768 for end in candidates):
            raise ValueError("Die kompilierten Schritte des Hintergrundablaufs sind für einen nativen Schleifensprung zu lang.")
        raise ValueError("ScummC hat ungültige Sprungziele für den Wiederholungsblock erzeugt.")
    prefix, tail, loop_start = _loop_edges(captures, count)
    if not code.startswith(prefix):
        return False
    forward_operand = len(prefix)
    loop_end = code.find(tail, forward_operand + 2)
    if loop_end < 0:
        return False
    backward_operand = loop_end + len(tail)
    if backward_operand + 2 > len(code) or code.find(tail, loop_end + 1) != -1:
        raise ValueError("Der native Wiederholungsblock hat keinen eindeutigen Abschluss.")
    next_script_pc = backward_operand + 2
    distances = (next_script_pc - forward_operand - 2, loop_start - next_script_pc)
    if not all(-32768 <= n <= 32767 for n in distances):
        raise ValueError("Die kompilierten Schritte des Hintergrundablaufs sind für einen nativen Schleifensprung zu lang.")
    stored = tuple(int.from_bytes(code[pos:pos + 2], "little", signed=True)
                   for pos in (forward_operand, backward_operand))
    if stored != distances:
        raise ValueError("ScummC hat ungültige Sprungziele für den Wiederholungsblock erzeugt.")
    return True


def verify_compiled_cue_repeats(roobj, plans):
    """Check exact signed branch spans in compiler output before linking.

    Plans contain scope, preceding local slots, iterations (or None), and
    optionally whether an open loop ends with a handoff. An identical
    plan may be present more than once in a room; check each native script.
    """
    from collections import Counter
    from .scumm_binary import parse_chunks

    expected = Counter(("lscr" if scope == "room" else "scrp", captures if count is not None else 0, count,
                        bool(handoff and handoff[0]))
                       for scope, captures, count, *handoff in plans)
    if not expected:
        return
    [root] = parse_chunks(roobj)
    if root.tag != "room" or roobj[root.offset + 8] != 6:
        raise ValueError("Der Wiederholungsblock benötigt ein ScummC-v6-Raumobjekt.")
    children = roobj[root.offset + 9:root.end]
    found = Counter()
    for chunk in parse_chunks(children):
        candidates = [plan for plan in expected if plan[0] == chunk.tag]
        if not candidates:
            continue
        chunks = children[chunk.offset + 10:chunk.end]
        [body] = [part for part in parse_chunks(chunks) if part.tag == "scob"]
        code = chunks[body.offset + 8:body.end]
        for plan in sorted(candidates, key=lambda plan: not plan[-1]):
            if _check_script_edges(code, *plan[1:]):
                found[plan] += 1
                break
    if expected != found:
        raise ValueError("ScummC hat nicht alle vorbereiteten nativen Wiederholungsblöcke ausgegeben.")
