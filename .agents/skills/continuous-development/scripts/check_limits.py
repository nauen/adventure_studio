#!/usr/bin/env python3
"""Review newly added Python collection-size rejection guards, not native semantics."""
import argparse
import ast
from collections import Counter
from pathlib import Path
import re
import subprocess
import sys
import unittest

CLASSIFICATION = re.compile(r"# limit: (native|domain|resource):\s*\S.+")


def length(node):
    return (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
            and node.func.id == "len" and len(node.args) == 1)


def number(node):
    return (isinstance(node, ast.Constant) and type(node.value) is int
            and node.value >= 2)


def bounded(test, negated=False):
    if isinstance(test, ast.UnaryOp) and isinstance(test.op, ast.Not):
        return bounded(test.operand, not negated)
    if isinstance(test, ast.BoolOp):
        return any(bounded(value, negated) for value in test.values)
    if not isinstance(test, ast.Compare):
        return False
    terms = [test.left, *test.comparators]
    for left, op, right in zip(terms, test.ops, terms[1:]):
        forward = (ast.Lt, ast.LtE) if negated else (ast.Gt, ast.GtE)
        reverse = (ast.Gt, ast.GtE) if negated else (ast.Lt, ast.LtE)
        if ((length(left) and number(right) and isinstance(op, forward))
                or (number(left) and length(right) and isinstance(op, reverse))):
            return True
    return False


def rejection_branches(test):
    # A top-level OR rejects independently for each branch. Keep conjunctions
    # intact: removing a conjunct can strengthen a previously conditional limit.
    if isinstance(test, ast.BoolOp) and isinstance(test.op, ast.Or):
        for value in test.values:
            yield from rejection_branches(value)
    else:
        yield test


def candidates(source):
    lines = source.splitlines()
    for node in sorted(ast.walk(ast.parse(source)), key=lambda n: getattr(n, "lineno", 0)):
        if not isinstance(node, ast.If) or not bounded(node.test):
            continue
        if not any(isinstance(statement, ast.Raise) for statement in node.body):
            continue
        context = lines[max(0, node.lineno - 2):node.lineno]
        classified = any(CLASSIFICATION.search(line) for line in context)
        for branch in rejection_branches(node.test):
            if bounded(branch):
                yield ast.dump(branch, include_attributes=False), node.lineno, classified


def additions(before, after):
    # Compare ASTs rather than line numbers so moving code within a file is harmless.
    old = Counter(key for key, _, _ in candidates(before))
    for key, line, classified in candidates(after):
        if old[key]:
            old[key] -= 1
        elif not classified:
            yield line


def git(root, *args):
    return subprocess.run(["git", "-C", str(root), *args], check=True,
                          capture_output=True, text=True).stdout


def scan(root, baseline, directory):
    git(root, "rev-parse", "--verify", baseline + "^{commit}")
    old_paths = set(git(root, "ls-tree", "-r", "--name-only", baseline, "--", directory).splitlines())
    for path in sorted((root / directory).rglob("*.py")):
        relative = path.relative_to(root).as_posix()
        before = git(root, "show", f"{baseline}:{relative}") if relative in old_paths else ""
        for line in additions(before, path.read_text(encoding="utf-8")):
            yield f"{relative}:{line}: new literal collection-size rejection requires documented classification"


class LimitTests(unittest.TestCase):
    def test_new_upper_guard(self):
        for test in ("len(items) > 3", "3 < len(items)", "not 1 <= len(items) <= 3",
                     "not len(items) < 3", "bad or len(items) >= 3"):
            with self.subTest(test=test):
                self.assertEqual(list(additions("", f"if {test}:\n    raise ValueError()\n")), [1])

    def test_not_an_upper_rejection(self):
        for source in ("if len(items) < 3:\n    raise ValueError()\n",
                       "if len(items) != 3:\n    raise ValueError()\n",
                       "if len(items) > 3:\n    process(items)\n",
                       "if len(items) > 0:\n    raise ValueError()\n"):
            self.assertEqual(list(additions("", source)), [])

    def test_removed_unrelated_rejection_does_not_make_existing_limit_new(self):
        before = ("if len(chapters) != 1 or not 1 <= len(rooms) < 64 or invalid:\n"
                  "    raise ValueError()\n")
        after = "if not 1 <= len(rooms) < 64 or invalid:\n    raise ValueError()\n"
        self.assertEqual(list(additions(before, after)), [])
        self.assertEqual(list(additions(before, after.replace("< 64", "< 32"))), [1])
        self.assertEqual(list(additions(before, after.replace("or invalid", "or len(items) > 3"))), [1])

    def test_removing_conjunct_can_introduce_a_new_rejection(self):
        before = "if invalid and len(items) > 3:\n    raise ValueError()\n"
        after = "if len(items) > 3:\n    raise ValueError()\n"
        self.assertEqual(list(additions(before, after)), [1])

    def test_classification_and_unchanged_guards(self):
        source = "if len(items) > 3:\n    raise ValueError()\n"
        self.assertEqual(list(additions(source, "\n" + source)), [])
        self.assertEqual(list(additions(source, source + source)), [3])
        self.assertEqual(list(additions("", "# limit: native: format specification section 4\n" + source)), [])
        self.assertEqual(list(additions("", "# limit: fixture: convenient demo\n" + source)), [2])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--baseline")
    parser.add_argument("--directory", default="src")
    parser.add_argument("--strict", action="store_true", help="fail for new unclassified candidates")
    args = parser.parse_args()
    if args.self_test:
        return int(not unittest.TextTestRunner(verbosity=2).run(
            unittest.defaultTestLoader.loadTestsFromTestCase(LimitTests)).wasSuccessful())
    if not args.baseline:
        parser.error("--baseline is required unless --self-test is selected")
    found = list(scan(args.root.resolve(), args.baseline, args.directory))
    for item in found:
        print(item)
    print(f"{len(found)} new unclassified count-guard candidates (heuristic; not a semantic proof)")
    return int(args.strict and bool(found))


if __name__ == "__main__":
    sys.exit(main())
