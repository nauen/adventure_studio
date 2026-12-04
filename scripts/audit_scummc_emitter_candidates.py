"""Find review candidates in the Studio's native source emitters.

A text site is not a reachable authoring control, a compiled invocation, or a
runtime observation. The audit never writes the canonical coverage inventory.
"""
import argparse
import ast
import json
from pathlib import Path
import re

EMITTERS = tuple("src/adventure_studio/" + name + ".py" for name in (
    "scumm_actor_cadence", "scumm_actor_palette_mapping", "scumm_actor_scale",
    "scumm_assets", "scumm_bootstrap", "scumm_native_predicates",
    "scumm_room_cycle_speed", "scumm_room_palette_actions",
    "scumm_room_palette_sets", "scumm_room_transitions",
))
_PATTERN = re.compile(r"(?<![A-Za-z0-9_])([A-Za-z_][A-Za-z0-9_]*)\s*\(")


def _literal_sites(tree, names, filename):
    hits = {}
    docstrings = {id(node.body[0].value) for node in ast.walk(tree)
                  if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
                  and node.body and isinstance(node.body[0], ast.Expr)
                  and isinstance(node.body[0].value, ast.Constant)
                  and isinstance(node.body[0].value.value, str)}

    def crawl(node, scope):
        if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            scope = (*scope, node.name)
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docstrings:
            for match in _PATTERN.finditer(node.value):
                if (name := match[1]) in names:
                    hits.setdefault(name, set()).add((filename, node.lineno, ".".join(scope)))
        for child in ast.iter_child_nodes(node):
            crawl(child, scope)

    crawl(tree, ())
    return hits


def compile_candidates(root, inventory, evidence, modules=EMITTERS):
    tables = inventory["builtin_tables"]
    names = {builtin["name"] for key in ("scc_func_v6_v7", "scc_func_v6_only")
             for builtin in tables[key]}
    merged = {}
    for filename in modules:
        tree = ast.parse((root/filename).read_text(encoding="utf-8"), filename=filename)
        for name, sites in _literal_sites(tree, names, filename).items():
            merged.setdefault(name, set()).update(sites)
    return {
        name: {"crosswalk_status": evidence["eintraege"].get(f"builtin:{name}", {}).get("status", "Nicht geprüft"),
               "sites": [{"file": file, "line": line, "scope": scope or "<module>"}
                         for file, line, scope in sorted(sites)]}
        for name, sites in sorted(merged.items())
    }


def render_report(candidates, revision):
    lines = [
        "# ScummC v6: vorhandene Exportstellen zur Prüfung", "",
        f"Quellinventur: ScummC `{revision}`.", "",
        "Diese Stichprobe scannt Zeichenketten in den regulären Studio-Emittern.",
        "Eine Fundstelle ist **kein** Nachweis für Bedienung, Export oder Spiel.",
        "Feste Startscripts, berechnete Codepfade und Ressourcen müssen separat",
        "geprüft werden; ein fehlender Treffer ist ebenfalls kein Negativnachweis.",
        "Der Status kommt unverändert aus dem kanonischen ScummC-Abgleich.", "",
    ]
    for unknown in (True, False):
        group = [(name, row) for name, row in candidates.items()
                 if (row["crosswalk_status"] == "Nicht geprüft") == unknown]
        lines.extend([f"## {'Vorrangig zu prüfen' if unknown else 'Bereits eingeordnet'} ({len(group)})",
                      "", "| ScummC-Funktion | Stand | Erste Exportstelle | Stellen |",
                      "| --- | --- | --- | ---: |"])
        for name, row in group:
            sites = row["sites"]
            first = sites[0]
            link = f"../../{first['file']}#L{first['line']}"
            lines.append(f"| `{name}` | {row['crosswalk_status']} | "
                         f"[`{first['scope']}`]({link}) | {len(sites)} |")
        lines.append("")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--json", action="store_true", help="List all source sites in JSON")
    args = parser.parse_args()
    ref = args.root/"docs/scumm-v6-reference"
    inventory = json.loads((ref/"scummc-surface.json").read_text(encoding="utf-8"))
    evidence = json.loads((ref/"scummc-studio-evidence.json").read_text(encoding="utf-8"))
    result = compile_candidates(args.root, inventory, evidence)
    print(json.dumps(result, indent=2, ensure_ascii=False) if args.json else
          render_report(result, inventory["upstream_commit"]))


if __name__ == "__main__":
    main()
