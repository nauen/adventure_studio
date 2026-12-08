"""Typed inline SCUMM v6 membership and compact exact value domains."""
from collections.abc import Iterable


def membership_values(items: Iterable[int]) -> tuple[int, ...]:
    if not isinstance(items, (tuple, list)) or len(items) > 100:
        # Stock v6's getStackList accepts an empty list and up to 100 entries.
        raise ValueError("Für »ist einer von« höchstens 100 ganze Zahlen eingeben.")
    if any(type(value) is not int or not -32768 <= value <= 32767 for value in items):
        raise ValueError("Die Auswahl benötigt ganze SCUMM-Zahlen von −32768 bis 32767.")
    return tuple(items)


def membership_text(text: str) -> tuple[int, ...]:
    try:
        values = tuple(int(line) for line in text.splitlines() if line.strip())
    except (AttributeError, ValueError) as error:
        raise ValueError("Für »ist einer von« eine ganze Zahl je Zeile eingeben.") from error
    return membership_values(values)


def membership_ranges(values: tuple[int, ...]) -> tuple[tuple[int, int], ...]:
    """Union of exact member values, joining adjacent points but never gaps."""
    result = []
    for value in sorted(set(membership_values(values))):
        if result and result[-1][1] == value - 1:
            result[-1] = (result[-1][0], value)
        else:
            result.append((value, value))
    return tuple(result)


def intersect_ranges(left, right) -> tuple[tuple[int, int], ...]:
    """Intersect two sorted interval unions without enumerating game values."""
    i = j = 0
    result = []
    while i < len(left) and j < len(right):
        a, b = left[i]
        c, d = right[j]
        if max(a, c) <= min(b, d):
            result.append((max(a, c), min(b, d)))
        if b <= d:
            i += 1
        if d <= b:
            j += 1
    return tuple(result)


def intersect_domains(left, right):
    """Combine two conjunctions; each operand retains its own interval union."""
    if any(not values for domain in (left, right) for values in domain.values()):
        return None
    combined = {**left, **right}
    for key in left.keys() & right.keys():
        common = intersect_ranges(left[key], right[key])
        if not common:
            return None
        combined[key] = common
    return combined
