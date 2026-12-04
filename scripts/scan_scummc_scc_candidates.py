from collections import defaultdict
import argparse
import ast
import json
import re
from pathlib import Path
parser = argparse.ArgumentParser(description="Find unreviewed Classic-v6 builtins that look like calls in Studio source. Not an acceptance report.")
parser.add_argument("repo", type=Path, nargs="?", default=Path.cwd())
src = parser.parse_args().repo
refs=src/"docs/scumm-v6-reference"
tables=json.loads((refs/"scummc-surface.json").read_text())["builtin_tables"]
evidence=json.loads((refs/"scummc-studio-evidence.json").read_text())["eintraege"]
names={row["name"] for key in ("scc_func_v6_v7","scc_func_v6_only") for row in tables[key]}
known={key.removeprefix("builtin:") for key in evidence if key.startswith("builtin:")}
matches=defaultdict(set)
for p in (src/"src/adventure_studio").glob("scumm_*.py"):
    if p.stem.endswith(("_probe","_measure","_diagnostics")):
        continue
    for node in ast.walk(ast.parse(p.read_text())):
        if isinstance(node,ast.Constant) and isinstance(node.value,str):
            for name in re.findall(r"(?<![A-Za-z0-9_])([A-Za-z][A-Za-z0-9_]*)\s*\(",node.value):
                if name in names-known:
                    matches[name].add(f"{p.relative_to(src)}:{node.lineno}")
print(f"{len(names)} built-ins, {len(known)} mapped, {len(matches)} unreviewed names with a source-string hit.")
print("Candidates only: strings may be unreachable, internal helpers or test paths.")
for name, hits in sorted(matches.items()):
    print(name+", "+", ".join(sorted(hits)[:3]))
