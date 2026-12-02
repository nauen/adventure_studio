#!/usr/bin/env python3
"""Check documented phase consistency; --release requires every recorded phase accepted."""
import argparse
from pathlib import Path
import re
import sys
import unittest


def phase_rows(document, section):
    marker = f"## {section}\n"
    if document.count(marker) != 1:
        raise ValueError(f"Expected exactly one section: {section}")
    body = document.split(marker, 1)[1].split("\n## ", 1)[0]
    rows = {}
    for line in body.splitlines():
        match = re.fullmatch(r"\|\s*(\d+)\s*\|\s*(.*?)\s*\|\s*(.*?)\s*\|", line)
        if match:
            phase, value, evidence = match.groups()
            if phase in rows or not value or not evidence:
                raise ValueError(f"Invalid or duplicate phase {phase} in {section}")
            rows[phase] = (value, evidence)
    if not rows:
        raise ValueError(f"No phase rows in {section}")
    return rows


def check(roadmap, status, release=False):
    planned = phase_rows(roadmap, "Verbindliche Produktphasen und Abnahme")
    actual = phase_rows(status, "Produktphasen – Abnahmestand")
    if planned.keys() != actual.keys():
        raise ValueError("Project status must account for every roadmap phase")
    for phase, (state, evidence) in actual.items():
        if state not in ("offen", "in Arbeit", "abgenommen"):
            raise ValueError(f"Unknown phase state {phase}: {state}")
        if state == "abgenommen" and not re.search(r"\]\(https://github\.com/nauen/adventure_studio/(?:actions/runs|commit|pull)/[^)]+\)", evidence):
            raise ValueError(f"Accepted phase {phase} requires a concrete repository evidence link")
    incomplete = [phase for phase, (state, _) in actual.items() if state != "abgenommen"]
    if release and incomplete:
        raise ValueError("Release blocked by incomplete phases: " + ", ".join(incomplete))
    return incomplete


class CompletionTests(unittest.TestCase):
    roadmap = "## Verbindliche Produktphasen und Abnahme\n\n| 1 | Workflow | Evidence |\n| 2 | Editor | Evidence |\n"
    status = "## Produktphasen – Abnahmestand\n\n| 1 | abgenommen | [Run](https://github.com/nauen/adventure_studio/actions/runs/123) |\n| 2 | offen | Noch nicht abgenommen |\n"

    def test_partial_not_complete(self):
        self.assertEqual(check(self.roadmap, self.status), ["2"])
        with self.assertRaisesRegex(ValueError, "Release blocked"):
            check(self.roadmap, self.status, release=True)

    def test_missing_phase_and_evidence(self):
        with self.assertRaisesRegex(ValueError, "every roadmap phase"):
            check(self.roadmap, self.status.split("| 2 |", 1)[0])
        with self.assertRaisesRegex(ValueError, "evidence link"):
            check(self.roadmap, self.status.replace("[Run](https://github.com/nauen/adventure_studio/actions/runs/123)", "claimed"))

    def test_all_recorded_accepted(self):
        complete = self.status.replace("offen | Noch nicht abgenommen", "abgenommen | [PR](https://github.com/nauen/adventure_studio/pull/42)")
        self.assertEqual(check(self.roadmap, complete, release=True), [])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--release", action="store_true")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    args = parser.parse_args()
    if args.self_test:
        return int(not unittest.TextTestRunner(verbosity=2).run(
            unittest.defaultTestLoader.loadTestsFromTestCase(CompletionTests)).wasSuccessful())
    try:
        incomplete = check((args.root / "docs/roadmap.md").read_text(encoding="utf-8"),
                           (args.root / "docs/PROJECT_STATUS.md").read_text(encoding="utf-8"), args.release)
    except (ValueError, OSError) as exc:
        print(exc, file=sys.stderr)
        return 1
    print("Recorded incomplete phases: " + (", ".join(incomplete) or "none"))
    print("Documentation consistency only; actual acceptance evidence must be verified separately.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
