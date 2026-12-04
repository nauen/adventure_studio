#!/usr/bin/env python3
"""Read raw operand signatures from the pinned Classic-v6 compiler header.

This is inventory metadata only. An operand token does not say which game
resource a command expects, and a return value does not imply a pure query.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import subprocess


TABLES = ("scc_func_v6_v7", "scc_func_v6_only")
ENTRY = re.compile(
    r'\{\s*((?:"-?[A-Za-z_][A-Za-z_0-9]*"\s*)+),\s*'
    r'(0x[0-9A-Fa-f]+),\s*(\d+),\s*(\d+),\s*(\d+),\s*\{([^{}]*)\}'
)


def read(header, expected_inventory):
    expanded = subprocess.run(["cc", "-E", "-P", "-nostdinc", "-x", "c", "-"],
                              input=header, check=True, capture_output=True, text=True).stdout
    signatures = []
    for table in TABLES:
        segment = re.search(rf'static scc_func_t {table}\[\]\s*=\s*\{{(.*?)\n\s*\}};', expanded, re.S)
        if not segment:
            raise ValueError(f"Missing Classic-v6 table: {table}")
        parsed = []
        for parts in ENTRY.findall(segment[1]):
            names, opcode, result, arity, auxiliary, arguments = parts
            name = ''.join(re.findall(r'"([^"]+)"', names))
            tokens = [arg.strip() for arg in arguments.split(",") if arg.strip()]
            parsed.append({"name": name, "opcode": opcode, "declared_args": int(arity)})
            signatures.append({
                "table": table, "name": name, "opcode": opcode,
                "result_field": int(result), "declared_args": int(arity),
                "auxiliary_field": int(auxiliary), "operand_tokens": tokens,
            })
        # The checked-in inventory sorts names; preserve real source order here
        # because lookup chooses the first occurrence of a duplicate name.
        normalize = lambda items: Counter((row["name"], row["opcode"], row["declared_args"])
                                          for row in items)
        if normalize(parsed) != normalize(expected_inventory["builtin_tables"][table]):
            raise ValueError(f"Operand parse did not reproduce the pinned name/opcode/arity inventory: {table}")
    return signatures


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("header", type=Path)
    parser.add_argument("pinned_inventory", type=Path)
    parser.add_argument("--json", type=Path)
    opts = parser.parse_args()
    existing = json.loads(opts.pinned_inventory.read_text())
    rows = read(opts.header.read_text(), existing)
    occurrences = Counter(row["name"] for row in rows)
    first = {}
    for row in rows:
        first.setdefault(row["name"], row)
    field_counts = Counter(row["result_field"] for row in first.values())
    tokens = Counter(re.findall(r"SCC_FA_[A-Z0-9_]+",
                                ",".join(token for row in first.values() for token in row["operand_tokens"])))
    print(f"{len(rows)} table entries, {len(first)} first-resolved names, "
          f"{sum(count > 1 for count in occurrences.values())} duplicate names.")
    print("Raw result flags:", dict(sorted(field_counts.items())))
    print("Raw operand token occurrences:", dict(sorted(tokens.items())))
    if opts.json:
        opts.json.write_text(json.dumps({
            "upstream_commit": existing["upstream_commit"],
            "scope": "raw Classic-v6 signatures only; no gameplay or Studio claim",
            "signatures": rows,
        }, indent=2) + "\n")


if __name__ == "__main__":
    main()
