"""Deterministic consumption-aware recipe planning for ScummVM gameplay probes."""
from __future__ import annotations

from collections import deque


def plan_recipes(combinations: list[dict], required_item_id: str) -> tuple[dict, ...]:
    """Choose one playable recipe path in the fixture's initial inventory.

    All non-produced ingredients are available pickups in this probe contract.
    The live runner still checks inventory ownership for each operation.
    """
    if not combinations or not isinstance(required_item_id, str) or not required_item_id:
        raise ValueError("Recipe plan needs combinations and a required result")
    producers = {}
    pairs = set()
    rules = []
    for combination in combinations:
        if (not isinstance(combination, dict)
                or set(combination) != {"room_id", "ingredients", "result"}
                or not isinstance(combination["ingredients"], list)
                or len(combination["ingredients"]) != 2):
            raise ValueError("Invalid recipe plan manifest")
        inputs = [item.get("item_id") if isinstance(item, dict) else None
                  for item in combination["ingredients"]]
        result = combination["result"].get("item_id") if isinstance(combination["result"], dict) else None
        if (not isinstance(result, str) or not result
                or any(not isinstance(item, str) or not item for item in inputs)
                or len(set((*inputs, result))) != 3):
            raise ValueError("Invalid recipe inputs or result")
        pair = frozenset(inputs)
        if pair in pairs:
            raise ValueError("Ambiguous recipe ingredient pair")
        pairs.add(pair)
        index = len(rules)
        rules.append((pair, result))
        producers.setdefault(result, []).append(index)

    if required_item_id not in producers:
        raise ValueError("Final puzzle item is not produced by a recipe")
    # Retain the old dependency-first and declared ingredient ordering for
    # unambiguous graphs; search alternative orders only when necessary.
    order = []
    seen = set()

    def visit(item):
        if item in seen:
            return
        seen.add(item)
        for index in producers.get(item, ()):
            for ingredient in combinations[index]["ingredients"]:
                visit(ingredient["item_id"])
            order.append(index)

    visit(required_item_id)
    if len(order) != len(rules):
        raise ValueError("Unreachable recipe is not part of a potential final solution")

    initial = frozenset(item for ingredients, _ in rules for item in ingredients
                        if item not in producers)
    queue = deque([(initial, ())])
    visited = {initial}
    while queue:
        owned, path = queue.popleft()
        if required_item_id in owned:
            return tuple(combinations[index] for index in path)
        for index in order:
            ingredients, result = rules[index]
            if ingredients <= owned and result not in owned:
                state = (owned - ingredients) | {result}
                if state not in visited:
                    visited.add(state)
                    queue.append((state, (*path, index)))
    raise ValueError("Cyclic or unreachable recipe dependency: no consumable solution")
