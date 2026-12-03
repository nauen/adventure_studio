#!/usr/bin/env python3
"""Snapshot the published ScummC surface at an explicit Git revision."""
import argparse
import json
from pathlib import Path
import re
import subprocess


ROOT = "https://github.com/AlbanBedel/scummc"
SOURCES = {"builtins": "scc_func.h", "language_rules": "scc_parse.y", "programs": "Makefile.defs"}
TABLES = ("scc_func_v6_v7", "scc_func_v6_only", "scc_func_v7_only")
ENTRY = re.compile(r'\{\s*((?:"-?[A-Za-z_][A-Za-z_0-9]*"\s*)+),\s*'
                   r'0x([0-9A-Fa-f]+),\s*\d+,\s*(\d+),\s*\d+')


def builtin_tables(expanded):
    result = {}
    for table in TABLES:
        match = re.search(rf'static scc_func_t {table}\[\]\s*=\s*\{{([\s\S]*?)^}};',
                          expanded, flags=re.MULTILINE)
        if not match:
            raise ValueError(f"Missing ScummC table: {table}")
        body = match[1]
        entries = [
            {"name": "".join(re.findall(r'"([^"]+)"', names)),
             "opcode": "0x" + opcode.upper(),
             "declared_args": int(arity)}
            for names, opcode, arity in ENTRY.findall(body)
        ]
        if not entries or '"' in ENTRY.sub("", body):
            raise ValueError(f"Unparsed ScummC table entries: {table}")
        result[table] = sorted(entries, key=lambda entry: entry["name"])
    return result


def snapshot(checkout, revision):
    def git(*args):
        return subprocess.check_output(["git", "-C", str(checkout), *args], text=True)

    commit = git("rev-parse", "--verify", f"{revision}^{{commit}}").strip()
    program = {name: git("show", f"{commit}:{path}") for name, path in SOURCES.items()}
    # Expand the upstream PRINT families and drop #if 0 entries as the
    # compiler does. This reads the header, never builds or runs ScummC.
    expanded = subprocess.run(["cc", "-E", "-P", "-nostdinc", "-x", "c", "-"],
                              input=program["builtins"], text=True, capture_output=True,
                              check=True).stdout
    make = re.sub(r"\\[ \t]*\r?\n[ \t]*", " ", program["programs"])
    groups = {}
    for group in ("PROGS", "UTILS"):
        match = re.search(rf"^{group}\s*=([^\n]*)", make, flags=re.MULTILINE)
        if not match:
            raise ValueError(f"Missing ScummC tool group: {group}")
        groups[group.lower()] = match[1].split()
    grammar = program["language_rules"].split("%%", 2)[1]
    return {
        "schema_version": 1,
        "upstream_repository": ROOT,
        "upstream_commit": commit,
        "source_files": SOURCES,
        "builtin_tables": builtin_tables(expanded),
        "compiler_grammar_rule_index": re.findall(r"^([a-zA-Z_]\w*)\s*:", grammar, flags=re.MULTILINE),
        "tool_groups": groups,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path)
    parser.add_argument("revision")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.write_text(json.dumps(snapshot(args.checkout, args.revision), indent=2) + "\n",
                           encoding="utf-8")


if __name__ == "__main__":
    main()
