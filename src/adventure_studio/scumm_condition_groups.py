"""One interpretation of authored condition rows for both validation and export."""
from collections import Counter


def condition_group_spans(spans, count):
    """Normalize closed, zero-based ranges into a non-crossing nesting."""
    if not isinstance(spans, (list, tuple)) or any(
        not isinstance(pair, (list, tuple)) or len(pair) != 2
        or any(type(index) is not int for index in pair)
        or not 0 <= pair[0] < pair[1] < count for pair in spans
    ):
        raise ValueError("Eine Bedingungsgruppe braucht mindestens zwei vorhandene Zeilen.")
    ordered = tuple(sorted(map(tuple, spans), key=lambda pair: (pair[0], -pair[1])))
    ancestors = []
    for group in ordered:
        start, stop = group
        while ancestors and ancestors[-1][1] < start:
            ancestors.pop()
        if ancestors and (group == ancestors[-1] or stop > ancestors[-1][1]):
            raise ValueError("Bedingungsgruppen dürfen sich nicht überschneiden oder doppeln.")
        ancestors.append(group)
    return ordered


def fold_condition_rows(first, tail, groups, combine):
    """Fold rows in author order; a visible group is one operand in its parent."""
    starts = Counter(i for i, _ in groups)
    ends = Counter(j for _, j in groups)
    pending = []
    result = None
    for i, (join, row) in enumerate(((None, first), *tail)):
        for _ in range(starts[i]):
            pending.append((result, join))
            result = None
        result = row if result is None else combine(join, result, row)
        for _ in range(ends[i]):
            before, connector = pending.pop()
            if before is not None:
                result = combine(connector, before, result)
    return result
