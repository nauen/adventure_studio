#!/usr/bin/env python3
"""Compare source table descriptors to argc + hidden_args, not runtime stack behavior."""
import argparse
import json
from pathlib import Path
from read_scummc_v6_operand_signatures import read


def review(header, inventory):
    signatures = read(header, inventory)
    return {
        "upstream_commit": inventory["upstream_commit"],
        "table_entries": len(signatures),
        "scope": "Source descriptor count vs compiler declaration; not interpreter validation",
        "mismatches": [row for row in signatures
                       if len(row["operand_tokens"]) != row["declared_args"] + row["auxiliary_field"]],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("header", type=Path)
    parser.add_argument("inventory", type=Path)
    args = parser.parse_args()
    print(json.dumps(review(args.header.read_text(), json.loads(args.inventory.read_text())), indent=2))

if __name__ == "__main__":
    main()
