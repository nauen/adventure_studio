"""Finite repetition of already-authored steps in one native cue slot."""
MAX_NATIVE_CUE_REPEAT = 2 ** 31 - 1
CUE_INDEX = "ASCueIteration"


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


def emit_cue_repeat(value: int, body: str, indent: str) -> str:
    """Wrap a named cue body without changing its serialized action sequence."""
    value = checked_repetitions(value)
    if value == 1 or not body:
        return body
    amount = positive_operand(value)
    nested = "".join("    " + line if line.strip() else line for line in body.splitlines(keepends=True))
    return (f"{indent}int {CUE_INDEX};\n"
            f"{indent}for ({CUE_INDEX} = 0; {CUE_INDEX} < {amount}; {CUE_INDEX} += 1) {{\n"
            f"{nested}"
            f"{indent}    if ({CUE_INDEX} + 1 < {amount}) breakScript();\n"
            f"{indent}}}\n")
