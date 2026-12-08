"""Typed inline SCUMM v6 membership and compact exact value domains."""
ChoiceValue = int | str


def membership_values(items: tuple[ChoiceValue, ...] | list[ChoiceValue]) -> tuple[ChoiceValue, ...]:
    # limit: native: ScummVM 2.8.1 script_v6.cpp:2527–2532 (o6_isAnyOf uses int list[100]).
    if not isinstance(items, (tuple, list)) or len(items) > 100:
        raise ValueError("Eine Auswahl darf höchstens 100 Einträge enthalten.")
    if any(not (type(value) is int and -32768 <= value <= 32767)
           and not (isinstance(value, str) and value.startswith("var:")) for value in items):
        raise ValueError("Jeder Eintrag braucht eine ganze SCUMM-Zahl oder einen gewählten Spielwert.")
    return tuple(items)


def choice_label(label: str) -> str:
    """Keep author-visible resource labels on one editable line without collisions."""
    return label.replace("\\", "\\\\").replace("\n", "\\n").replace("\r", "\\r")


def membership_text(text: str, choices=()) -> tuple[ChoiceValue, ...]:
    references = {choice_label(label): key for label, key in choices if isinstance(key, str) and key.startswith("var:")}
    try:
        values = tuple(references[line] if line in references else int(line)
                       for line in (line.strip() for line in text.splitlines()) if line)
    except (AttributeError, ValueError) as error:
        raise ValueError("Pro Zeile eine ganze Zahl eingeben oder einen vorhandenen Spielwert hinzufügen.") from error
    return membership_values(values)


def choices_text(items, choices=()) -> str:
    labels = {key: choice_label(label) for label, key in choices}
    return "\n".join(labels.get(item, str(item)) for item in items)


def membership_ranges(values: tuple[int, ...]) -> tuple[tuple[int, int], ...]:
    """Union of exact member values, joining adjacent points but never gaps."""
    result = []
    for value in sorted(set(values)):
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
