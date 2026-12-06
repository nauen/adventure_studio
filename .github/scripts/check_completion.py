#!/usr/bin/env python3
"""Check documented phase consistency; --release requires every recorded phase accepted."""
import argparse
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch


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


def acceptance_counts(document, phases):
    marker = "## Pflichtabnahmen\n"
    if document.count(marker) != 1:
        raise ValueError("Expected exactly one Pflichtabnahmen section")
    counts = {phase: [0, 0, 0] for phase in phases}
    ids = set()
    body = document.split(marker, 1)[1].split("\n## ", 1)[0]
    for line in body.splitlines():
        if not line.startswith("| ") or line.startswith(("| ID ", "| ---")):
            continue
        row = [value.strip() for value in line.strip("|").split("|")]
        if len(row) != 5 or not all(row):
            raise ValueError(f"Invalid acceptance row: {line}")
        key, _title, _test, state, evidence = row
        phase = key.split("-", 1)[0]
        if not re.fullmatch(r"[1-9][0-9]*-[A-Z][A-Z0-9]*", key) or key in ids or phase not in counts:
            raise ValueError(f"Invalid or duplicate acceptance ID: {key}")
        if state not in ("Offen", "Umgesetzt", "Abgenommen"):
            raise ValueError(f"Unknown acceptance state for {key}: {state}")
        link = "https://github.com/nauen/adventure_studio/"
        required = (("actions/runs/",) if state == "Abgenommen" else
                    ("pull/", "commit/") if state == "Umgesetzt" else ())
        if required and not any(link + pattern in evidence for pattern in required):
            raise ValueError(f"{key} lacks evidence for {state}")
        ids.add(key)
        total = counts[phase]
        total[0] += 1
        total[1] += state in ("Umgesetzt", "Abgenommen")
        total[2] += state == "Abgenommen"
    if any(not count[0] for count in counts.values()):
        raise ValueError("Acceptance baseline must account for every roadmap phase")
    return counts


class CompletionTests(unittest.TestCase):
    roadmap = "## Verbindliche Produktphasen und Abnahme\n\n| 1 | Workflow | Evidence |\n| 2 | Editor | Evidence |\n"
    status = "## Produktphasen – Abnahmestand\n\n| 1 | abgenommen | [Run](https://github.com/nauen/adventure_studio/actions/runs/123) |\n| 2 | offen | Noch nicht abgenommen |\n"

    manifest = ("## Pflichtabnahmen\n| ID | Name | Test | Stand | Nachweis |\n"
                    "| 1-OLD | Alt | Speichern | Abgenommen | https://github.com/nauen/adventure_studio/actions/runs/10 |\n"
                    "| 1-NEW | Neu | Öffnen | Umgesetzt | https://github.com/nauen/adventure_studio/pull/20 |\n"
                    "| 2-EDITOR | Aktion | Export | Offen | Noch nicht vollständig. |")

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


    def test_acceptance_separates_implemented_from_accepted(self):
        self.assertEqual(acceptance_counts(self.manifest, ("1", "2")), {"1": [2, 2, 1], "2": [1, 0, 0]})
        with self.assertRaisesRegex(ValueError, "lacks evidence"):
            acceptance_counts(self.manifest.replace("Umgesetzt", "Abgenommen"), ("1", "2"))
        with self.assertRaisesRegex(ValueError, "duplicate acceptance"):
            acceptance_counts(self.manifest.replace("1-NEW", "1-OLD"), ("1", "2"))


    def test_progress_totals_do_not_confuse_accepted_with_implemented(self):
        with TemporaryDirectory() as folder:
            docs = Path(folder) / "docs"
            docs.mkdir()
            (docs / "roadmap.md").write_text(self.roadmap, encoding="utf-8")
            (docs / "PROJECT_STATUS.md").write_text(self.status, encoding="utf-8")
            (docs / "PRODUCT_ACCEPTANCE.md").write_text(self.manifest, encoding="utf-8")
            stdout = StringIO()
            with patch.object(sys, "argv", ["check_completion", "--progress", "--root", folder]), redirect_stdout(stdout):
                self.assertEqual(main(), 0)
        self.assertIn("Pflichtabnahmen gesamt: 2/3 umgesetzt; 1/3 abgenommen (33 % der Pflichtabnahmen).",
                      stdout.getvalue())
        self.assertIn("kein Gesamtprozentsatz", stdout.getvalue())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--release", action="store_true")
    parser.add_argument("--progress", action="store_true")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    args = parser.parse_args()
    if args.self_test:
        return int(not unittest.TextTestRunner(verbosity=2).run(
            unittest.defaultTestLoader.loadTestsFromTestCase(CompletionTests)).wasSuccessful())
    try:
        roadmap = (args.root / "docs/roadmap.md").read_text(encoding="utf-8")
        incomplete = check(roadmap, (args.root / "docs/PROJECT_STATUS.md").read_text(encoding="utf-8"), args.release)
        if args.progress:
            phases = phase_rows(roadmap, "Verbindliche Produktphasen und Abnahme")
            rows = acceptance_counts((args.root / "docs/PRODUCT_ACCEPTANCE.md").read_text(encoding="utf-8"), phases)
            print("Pflichtabnahmen je Phase (Messbasis; kein Gesamtprozentsatz):")
            for phase, (total, implemented, accepted) in rows.items():
                print(f"Phase {phase}: {implemented}/{total} umgesetzt; {accepted}/{total} abgenommen")
            total, implemented, accepted = map(sum, zip(*rows.values()))
            print(f"Pflichtabnahmen gesamt: {implemented}/{total} umgesetzt; "
                  f"{accepted}/{total} abgenommen ({100 * accepted / total:.0f} % der Pflichtabnahmen).")
    except (ValueError, OSError) as exc:
        print(exc, file=sys.stderr)
        return 1
    print("Recorded incomplete phases: " + (", ".join(incomplete) or "none"))
    print("Documentation consistency only; actual acceptance evidence must be verified separately.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
