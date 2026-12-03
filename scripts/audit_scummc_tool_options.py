#!/usr/bin/env python3
"""Read the pinned ScummC command option declarations without launching tools."""
import argparse
import json
from pathlib import Path
import re
import subprocess

if __package__:
    from .audit_scummc_surface import snapshot
else:
    from audit_scummc_surface import snapshot


_SOURCE_NAMES = {"scc": "scc_parse.y", "sld": "scc_ld.c", "cost": "cost_parse.y"}
# Preserve quoted literals and line locations when masking source comments.
_TOKEN = re.compile(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|/\*[\s\S]*?\*/|//[^\n]*')
_ENTRY = re.compile(
    r'^\s*\{\s*"([^"]+)"\s*,\s*SCC_PARAM_(\w+)\s*,\s*([^,]+),\s*([^,]+),[^\n]*\}',
    re.MULTILINE,
)
_DECLARED = re.compile(r'\{\s*"[^"]+"\s*,\s*SCC_PARAM_')


def read_option_declarations(source):
    text = _TOKEN.sub(lambda m: re.sub(r"[^\n]", " ", m[0]) if m[0].startswith("/") else m[0], source)
    hits = list(_ENTRY.finditer(text))
    if len(hits) != len(_DECLARED.findall(text)):
        raise ValueError("A ScummC option declaration needs a new parser case")
    result = [
        {"flag": "-" + name, "argument_type": kind, "declared_min": low.strip(),
         "declared_max": high.strip(), "line": text.count("\n", 0, match.start(1)) + 1}
        for match in hits for name, kind, low, high in (match.groups(),)
    ]
    if len({r["flag"] for r in result}) != len(result):
        raise ValueError("Duplicate ScummC flags need explicit disambiguation")
    return result


def option_snapshot(checkout, revision):
    surface = snapshot(checkout, revision)
    commit = surface["upstream_commit"]
    tools = {}
    for group, programs in surface["tool_groups"].items():
        for name in programs:
            path = _SOURCE_NAMES.get(name, name + ".c")
            source = subprocess.check_output(
                ["git", "-C", str(checkout), "show", f"{commit}:{path}"], text=True)
            declarations = read_option_declarations(source)
            if not declarations and name != "rd":
                raise ValueError(f"No option declarations found for {name}: {path}")
            tools[name] = {"group": group, "file": path, "options": declarations}
    return {"schema_version": 1, "upstream_commit": commit, "tools": tools}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path)
    parser.add_argument("revision")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.write_text(json.dumps(option_snapshot(args.checkout, args.revision),
                                      indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
