"""Strict check for a future real runtime trace; synthetic examples are unit tests only."""

import re


def observed_pair(trace: str, marker: str) -> tuple[int, int]:
    if not re.fullmatch(r"[a-z0-9]{12}", marker):
        raise ValueError("Invalid diagnostic run marker")
    prefix = f"DEBUG: AS-DIAG {marker} "
    entries = []
    for line in trace.splitlines():
        # Stock output can include a timestamp before DEBUG; only the
        # exact run marker and grammar describe this selected checkpoint.
        if prefix not in line:
            continue
        event = line.split(prefix, 1)[1]
        match = re.fullmatch(r"(before|after) (-?(?:0|[1-9][0-9]{0,9}))", event)
        if not match:
            raise ValueError("Malformed native diagnostic observation")
        value = int(match[2])
        if not -(2**31) <= value < 2**31:
            raise ValueError("Malformed native game value")
        entries.append((match[1], value))
    if [phase for phase, _ in entries] != ["before", "after"]:
        raise ValueError("Expected one native before/after pair at the chosen event")
    return entries[0][1], entries[1][1]
